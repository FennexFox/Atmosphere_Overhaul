import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from audit_schedule_holdout import synthetic
from audit_schedule_native import sweep32, simulate_fast, verify_export
from audit_correction_schedule import simulate
from audit_sor_arithmetic import sweep


class NativeHoldoutTests(unittest.TestCase):
    def test_binary32_sweep_matches_rational(self):
        for spec in ((4,3,1/64,1,16),(6,4,1/4096,0.25,2)):
            d=synthetic(*spec); rows=d['before']; w=d['width']; om=d['roundoffHistory']['omega']
            for packed in (True,False):
                p=[r[7] for r in rows]
                for _ in range(4):
                    q=sweep32(rows,w,om,p,packed)
                    self.assertEqual(q,list(map(float,sweep(rows,w,om,p,packed))))
                    p=q

    def test_fast_schedule_matches_rational(self):
        d=synthetic(4,3,1/64,1,16)
        for schedule in ((8,16,24),(4,12,20)):
            for legacy in (True,False):
                self.assertEqual(simulate_fast(d,schedule,legacy),simulate(d,schedule,legacy))

    def test_invalid_schedule(self):
        with self.assertRaises(ValueError): simulate_fast(synthetic(4,3,1/64,1,16),(4,4,20),False)

    def test_manifest_checks_tampering_and_extra_files(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); p=root/'run'/'test.txt'; p.parent.mkdir(); p.write_bytes(b'hello')
            m=dict(schema='ao.regression-export.v1',warnings=[],runs=[dict(runId='run',files=[dict(path='test.txt',bytes=5,sha256=hashlib.sha256(b'hello').hexdigest())])])
            (root/'manifest.json').write_text(json.dumps(m))
            self.assertEqual(verify_export(root),1)
            p.write_bytes(b'world')
            with self.assertRaises(ValueError): verify_export(root)
            p.write_bytes(b'hello'); (root/'extra').write_bytes(b'')
            with self.assertRaises(ValueError): verify_export(root)


    def test_mixed_base_requires_explicit_opt_in_and_exact_warning(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); runs=[]; bases=['a'*64,'b'*64]
            for i,base in enumerate(bases):
                rid=str(i); p=root/rid/'launcher.json'; p.parent.mkdir()
                b=json.dumps(dict(baseSaveSha256=base)).encode(); p.write_bytes(b)
                runs.append(dict(runId=rid,baseSaveSha256=base,files=[dict(path=p.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())]))
            m=dict(schema='ao.regression-export.v1',warnings=['Mixed baseSaveSha256: '+', '.join(bases)],runs=runs)
            mp=root/'manifest.json'; mp.write_text(json.dumps(m))
            with self.assertRaises(ValueError): verify_export(root)
            self.assertEqual(verify_export(root,allow_mixed_base=True),2)
            m['warnings'].append('Mixed revision: x, y'); mp.write_text(json.dumps(m))
            with self.assertRaises(ValueError): verify_export(root,allow_mixed_base=True)
            m['warnings'].pop(); m['runs'][0]['baseSaveSha256']='c'*64
            m['warnings']=['Mixed baseSaveSha256: '+', '.join(sorted(['c'*64,bases[1]]))]; mp.write_text(json.dumps(m))
            with self.assertRaises(ValueError): verify_export(root,allow_mixed_base=True)

    def test_geometry_aggregate_cap_is_opt_in(self):
        from audit_roundoff_history import Model
        from audit_coarse_arithmetic import correction
        for n in (19,20):
            data=synthetic(n,1,1/64,1,16); rows=data['before']
            for i,r in enumerate(rows): r[15]=i+1; r[17]=1
            w=data['width']; omega=data['roundoffHistory']['omega']; p=[r[7] for r in rows]
            with self.assertRaises(ValueError): Model(rows,w,omega)
            with self.assertRaises(ValueError): correction(rows,w,p,True)
            if n==19:
                self.assertEqual(len(Model(rows,w,omega,max_aggregates=19).groups),19)
                for legacy in (True,False):
                    self.assertEqual(len(correction(rows,w,p,legacy,max_aggregates=19)[0]),19)
            else:
                with self.assertRaises(ValueError): correction(rows,w,p,True,max_aggregates=19)


if __name__=='__main__': unittest.main()
