"""Build only from immutable local extracts. Source retrieval is a separate step."""
import csv, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
WEB=ROOT/'web' if (ROOT/'web').is_dir() else ROOT

def csvrows(p):
    with p.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))

def emit(payload):
    text=json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
    (WEB/'data.js').write_text('"use strict";\nconst DATA='+text+';\n',encoding='utf8')

def archive(folder):
    root=ROOT/folder
    saves={p.parent.name:json.loads(p.read_text()) for p in root.glob('*/sources.json')}
    times=[(m['captured_utc'],k)for k,m in saves.items()]
    for p in (root/'checks').glob('*.json'):
        c=json.loads(p.read_text())
        times.append((c['captured_utc'],c['edition']))
    for date,key in sorted(times):
        folderpath=root/key
        f=folderpath/'counts.csv'
        materials=f.read_bytes()+b''.join(p.read_bytes()for p in sorted(folderpath.glob('*_MetaData.csv')))
        if not key==hashlib.sha256(materials).hexdigest()[:16] or key not in saves:
            raise ValueError('Archive mismatch')
        yield date[:10],key,csvrows(f)
def build():
    checked,key,rows=list(archive('editions'))[-1]
    links=json.loads((ROOT/'editions'/key/'sources.json').read_text())['sources']
    data={'checked':checked,'edition':key,'links':{k:v['url'] for k,v in links.items()},'national':{},'regions':{},'conflicts':{},'tracks':{}}
    for r in rows:
        year,period,area,measure=r['report_year'],r['observation_year'],r['geography'],r['measure']
        count=int(r['count']) if r['count'] else None
        if (count is None)!=(r['status']!='reported'):raise ValueError('Inconsistent source flag')
        if area=='Canada':
            if measure in ('track_1','track_2'):
                data['tracks'].setdefault(year,{}).setdefault(period,{})[measure]=count
                continue
            if measure in ('provided','provided_chart'):
                data['national' if measure=='provided' else 'conflicts'].setdefault(period,{})[year]=count
            if year!=period or int(year)<2024:continue
        data['regions'].setdefault(year,{}).setdefault(area,{})[measure]=count
    if len(data['links'])<7 or len(data['national'])<10:raise ValueError('Review historical coverage')
    for year,regions in data['regions'].items():
        ca=regions['Canada']
        if ca['resolved_requests']!=sum(ca[f]for f in ['provided','other_death','withdrawn','ineligible']):raise ValueError('Check national outcome totals')
    emit(data)
if __name__=='__main__':build()
