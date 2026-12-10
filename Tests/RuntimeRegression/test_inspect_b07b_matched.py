import copy
import tempfile
import unittest
from pathlib import Path
from inspect_b07b_matched import delta_series, verify_archive


class MatchedComparisonTests(unittest.TestCase):
    def setUp(self):
        self.a = {'observations': {'thermo.csv': [dict(cycle=i,gameTick=1 if i==0 else 6*i+1,values={'A':{'meanTempC':21-i/100}}) for i in range(41)]}}
        self.b = copy.deepcopy(self.a)

    def compare(self):
        return delta_series(self.a,self.b,'thermo.csv','A','meanTempC')

    def test_identical(self):
        self.assertEqual(self.compare()['maxAbs'],0)

    def test_peak_and_final(self):
        self.a['observations']['thermo.csv'][5]['values']['A']['meanTempC']-=2
        self.a['observations']['thermo.csv'][-1]['values']['A']['meanTempC']+=1
        d=self.compare()
        self.assertEqual(d['peak']['cycle'],5)
        self.assertEqual(d['maxAbs'],2)
        self.assertEqual(d['final']['delta'],1)

    def test_missing_sample(self):
        self.b['observations']['thermo.csv'].pop()
        with self.assertRaises(ValueError):self.compare()

    def test_wrong_tick(self):
        self.b['observations']['thermo.csv'][5]['gameTick']+=1
        with self.assertRaises(ValueError):self.compare()

    def test_nonfinite(self):
        self.a['observations']['thermo.csv'][2]['values']['A']['meanTempC']=float('nan')
        with self.assertRaises(ValueError):self.compare()

    def test_wrong_archive_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.zip';p.write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'SHA256'):verify_archive(p,'0'*64)
