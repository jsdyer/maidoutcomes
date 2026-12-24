"""Extract only published aggregate counts from Health Canada's annual reports."""
from datetime import datetime, timezone
from pathlib import Path
import csv, hashlib, html, io, json, re, subprocess

BASE = 'https://www.canada.ca/en/health-canada/services/publications/health-system-services/'
REPORTS = {**{y:f'annual-report-medical-assistance-dying-{y}.html' for y in range(2019,2024)},
           2024:'annual-report-medical-assistance-dying-2024.html',
           2025:'seventh-annual-report-medical-assistance-dying.html'}

def tables(page):
    for table in re.findall(r'<table\b[^>]*>(.*?)</table>', page, re.I|re.S):
        rows = []
        for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', table, re.I|re.S):
            cells = re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', row, re.I|re.S)
            if cells:
                rows.append([' '.join(html.unescape(re.sub('<[^>]+>',' ',cell)).split()) for cell in cells])
        if rows:
            yield rows

def read(year, url):
    raw = subprocess.check_output(['curl','-fsSL','--max-time','90','--retry','2','--proto','=https',url])
    source = list(tables(raw.decode('utf8')))
    output = []
    def add(table, period, area, measure, text):
        v = text.split()[0].replace(',','')
        if not v.isdigit() and v not in ('X','NA'):
            raise ValueError(text)
        output.append(dict(report_year=year, observation_year=period, source_table=table,
            geography=area, measure=measure, count=int(v) if v.isdigit() else '',
            status={'X':'suppressed','NA':'NA'}.get(v,'reported')))
    if year<=2022:
        series, = [t for t in source if t[0]==['Year','MAID Deaths']]
        by_geo, = [t for t in source if t[0][0]=='MAID' and t[0][-1]=='Canada']
        if [r[0] for r in series[1:]]!=[str(i) for i in range(2016,year+1)]:
            raise ValueError('Check annual coverage')
        for r in series[1:]:
            matching, = [b for b in by_geo if b[0]==r[0]]
            if matching[-1] != r[1]:
                if (year, r[0], r[1], matching[-1])!=(2021,'2020','7,603','7,630'):
                    raise ValueError('Review changed difference within historical report')
                add('Chart 3.1 text', int(r[0]),'Canada','provided_chart',r[1])
            add('Table 3.1',int(r[0]),'Canada','provided',matching[-1])
        return output, dict(url=url, sha256=hashlib.sha256(raw).hexdigest())
    national, = [t for t in source if t[0][:2]==['Requests or provisions','All cases']]
    if year==2023:
        row, = [r for r in national if r[0]=='MAID provisions in 2023']
        add('2.1a',year,'Canada','provided',row[1])
        return output, dict(url=url, sha256=hashlib.sha256(raw).hexdigest())
    regions, = [t for t in source if len(t[0])==5 and t[0][1]==f'MAID provisions in {year}']
    series, = [t for t in source if t[0][:4]==['Year','Track 1','Track 2','Total']]
    def kind(title):
        for phrase, key in [('MAID provisions','provided'),('withdrawn','withdrawn'),
                             ('ineligible','ineligible'),('died of another cause','other_death')]:
            if phrase in title:
                return key
        raise ValueError(title)
    totals = {}
    for r in national[2:]:
        label = 'resolved_requests' if r[0]=='Total' else kind(r[0])
        add('2.1a', year, 'Canada', label, r[1])
        totals[label] = output[-1]['count']
    keys = [kind(field) for field in regions[0][1:]]
    if len(totals)!=5 or len(set(keys))!=4 or sum(totals[k] for k in keys)!=totals['resolved_requests']:
        raise ValueError('Unexpected national totals')
    for r in regions[2:]:
        if len(r)!=9:
            raise ValueError('Review regional data')
        if r[0]=='Total':
            if [int(v.replace(',','')) for v in r[1::2]]!=[totals[k] for k in keys]:
                raise ValueError('Outcomes disagree')
            break
        for key, val in zip(keys,r[1::2]):
            add('C.1', year, r[0], key, val)
    else:
        raise ValueError('Missing regional totals')
    if len({r['geography'] for r in output})<13:
        raise ValueError('Incomplete coverage')
    if year==2025 and not any(r['geography']=='Nvt.' for r in output):
        words=' '.join(html.unescape(re.sub('<[^>]+>',' ',raw.decode('utf8'))).split())
        if 'Nunavut, where no MAID provisions took place in 2025' not in words:
            raise ValueError('Recheck 2025 Nunavut note')
        add('2.2 narrative',year,'Nvt.','provided','0')
    for r in series[1:]:
        when = int(r[0])
        for i in [1,2]:
            add('2.2 time series',when,'Canada',f'track_{i}',r[i])
        if sum(x['count'] for x in output[-2:] if x['count']!='')!=int(r[3].replace(',','')):
            raise ValueError('Check track data')
        if when < year:
            add('2.2 time series',when,'Canada','provided',r[3])
        elif when!=year or int(r[3].replace(',',''))!=totals['provided']:
            raise ValueError('Review annual provisions')
    return output, dict(url=url, sha256=hashlib.sha256(raw).hexdigest())

def main():
    rows, sources = [], {}
    for year, name in REPORTS.items():
        data, sources[year] = read(year, BASE+name)
        rows.extend(data)
    if len({(r['report_year'],r['observation_year'],r['geography'],r['measure']) for r in rows})!=len(rows):
        raise ValueError('Duplicate observation')
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    payload = buffer.getvalue().encode()
    digest = hashlib.sha256(payload).hexdigest()
    out = Path(__file__).resolve().parent/'editions'/digest[:16]
    captured = datetime.now(timezone.utc).isoformat(timespec='seconds')
    if out.exists():
        if (out/'counts.csv').read_bytes()!=payload:
            raise ValueError('Conflicting archive contents')
    else:
        out.mkdir(parents=True)
        (out/'counts.csv').write_bytes(payload)
        (out/'sources.json').write_text(json.dumps(dict(captured_utc=captured,sha256=digest,
            sources=sources),indent=2)+'\n', encoding='utf-8')
    check = out.parent/'checks'
    check.mkdir(exist_ok=True)
    (check/(captured.replace(':','-')+'.json')).write_text(json.dumps(dict(captured_utc=captured, edition=out.name, sources=sources),indent=2)+'\n',encoding='utf8')
    print(captured, out.name, len(rows), 'rows')

if __name__ == '__main__':
    main()
