"""Make one dated receipt only after all required downloads and offline transforms succeed."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib, json, subprocess, sys
root=Path(__file__).resolve().parents[1]
def main():
    cfg=json.loads((root/'collection.json').read_text())
    started=datetime.now(timezone.utc)
    for program in cfg['programs']:
        subprocess.run([sys.executable,program],cwd=root,check=True)
    subprocess.run([sys.executable,'build.py'],cwd=root,check=True)
    web=root/'web'
    payload=(web/'data.js').read_text().split('=',1)[1].strip().removesuffix(';')
    data=json.loads(payload)
    if not data or not isinstance(data,(dict,list)):
        raise ValueError('No usable visitor data')
    receipt={'checked_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),
             'started_at':started.isoformat(timespec='seconds'),
             'source_scope':cfg['scope'],'programs':cfg['programs'],
             'sha256':hashlib.sha256(payload.encode()).hexdigest()}
    folder=root/'checks'/started.strftime('%Y')
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/started.strftime('%Y%m%dT%H%M%SZ.json')).open('x') as file:
        file.write(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    (web/'status.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
