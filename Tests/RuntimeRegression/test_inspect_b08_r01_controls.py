import unittest
from inspect_b08_r01_controls import state_row, stages, archive_traces
from unittest.mock import patch
import io, zipfile, json

class R01Audit(unittest.TestCase):
    def test_scale_and_sign(self):
        row=state_row(dict(exactFlow=[-2,1],recordedFlow=[0,3],portPressureUnits=[-4,2],recorded=True),dict(fPerQ=.1,paPerUnit=12),1,8,'before')
        self.assertEqual(row['maxExactQ'],20)
        self.assertEqual(row['maxRecordedQ'],30)
        self.assertEqual(row['maxPortPa'],48)
    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            state_row(dict(exactFlow=[float('nan')],recordedFlow=[0],portPressureUnits=[0],recorded=False),dict(fPerQ=1,paPerUnit=1),1,8,'before')
    def test_nested_archive(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            for n in ('root/launcher.json','root/result/run.json','root/result/matrix-trace.json'):
                z.writestr(n,'{}')
        o=io.BytesIO()
        with zipfile.ZipFile(o,'w') as z:z.writestr('inner.zip',b.getvalue())
        with zipfile.ZipFile(o) as z:self.assertEqual(list(archive_traces(z)),[({},{},{},None)])
    def test_missing_identity(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('result/matrix-trace.json','{}')
        with zipfile.ZipFile(b) as z:
            with self.assertRaises(ValueError):list(archive_traces(z))
    def test_short_trace(self):
        with patch('inspect_b08_r01_controls.inspect'):
            with self.assertRaises(ValueError):stages(dict(solveEnds=[],corrections=[]),'Legacy',dict(assemblyMvid='x'))

if __name__=='__main__':unittest.main()
