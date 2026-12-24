"""Independent checks on the scope and units of the published data."""
from pathlib import Path
import json,unittest
class Data(unittest.TestCase):
    def test_published_values(self):
        text=(Path(__file__).resolve().parents[1]/'web/data.js').read_text()
        data=json.loads(text.split('=',1)[1].strip().removesuffix(';'))
        self.assertTrue(data)
        for year,series in data['national'].items():
            for report,count in series.items():
                assert year<=report and count>=0
        for year,editions in data['conflicts'].items():
            for report,value in editions.items():
                assert value!=data['national'][year][report]
