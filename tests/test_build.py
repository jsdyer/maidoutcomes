import unittest, json, hashlib, sys, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build import ROOT,metadata,read_data,build

class Evidence(unittest.TestCase):
    def test_public_bundle(self):
        tool=metadata()
        verified=read_data(ROOT/'web')
        self.assertTrue(verified)
        self.assertNotIn('template', tool['id'])
        build()
        index=(ROOT/'dist/index.html').read_text()
        for t in ['<main','<h1','application/ld+json','tool-metrics.js','data.json','status.json','By Jeffrey Dyer','How CoolCode works', 'https://coolcode.ca/'+tool['id']+'/']:
            self.assertIn(t,index,t)
        self.assertEqual(json.loads((ROOT/'dist/data.json').read_text()),json.loads(verified))
        self.assertFalse(list((ROOT/'dist').rglob('*.py')))
    def test_reject_changes_and_truncation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            source='{"new":[1,2,3]}'
            (root/'status.json').write_text(json.dumps(dict(sha256=hashlib.sha256(source.encode()).hexdigest())))
            (root/'data.js').write_text('const example='+source+';')
            self.assertEqual(json.loads(read_data(root)),{'new':[1,2,3]})
            for damaged in ['[]','{"new":', '{"new":[3]}']:
                (root/'data.js').write_text('const example='+damaged+';')
                with self.assertRaises(ValueError):read_data(root)
