"""Final consolidated PR4 regression reader and ownership review cases."""
import csv
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import audit_b04d_controls as archive
from inspect_affine_epoch import check_selected
from inspect_b08_r01_admission import equal, classify
from inspect_b08_r01_controls import archive_traces, require_seed_identity
from inspect_b08_r01_frozen import frozen, passive_reference_input
from inspect_b08_r01_detached import terminal
from inspect_b07_timing import (FIELDS, CORE_COUNTS, SCHEMA, BOUND_SCHEMA,
                                inspect, inspect_core, inspect_evaluation)
from test_inspect_affine_epoch import sample as epoch_sample
from test_inspect_b08_r01_admission import sample as admission_sample
from test_inspect_b08_r01_detached import sample as detached_sample
from test_inspect_b08_r01_frozen import witness
from test_inspect_b07_timing import rows


class FinalEvidence(unittest.TestCase):
    def test_passive_rhs(self):
        r=epoch_sample({4:[('rhs',4,1.)]}); r['arm']='R11Open'; r['baseRhs'][4]=1.
        # Both independently hashed histories are coherent; only their cross-identity is wrong.
        from inspect_affine_epoch import digest
        for receipt in r['epochAudit']:
            h=digest(r['baseRhs']); receipt['baseRhs']=dict(beforeSha256=h,afterSha256=h,delta=[])
        with self.assertRaisesRegex(ValueError,'passive RHS receipt identity'):
            check_selected(r)
        r['arm']='R12Inlet'; self.assertEqual(check_selected(r)[0]['mask'],2)
        r=epoch_sample({4:[('rhs',4,1.),('baseRhs',4,1.)]});r['arm']='R10'
        self.assertEqual(check_selected(r)[0]['mask'],2)

    def test_passive_reference_no_pump_branch(self):
        w=witness();expected=frozen(w)
        w.update(baseRhs=[0.]*62500,nozzlePumps=[{'not':'valid pump'}],protocol='b05-v4-jet')
        self.assertEqual(frozen(w),expected)
        self.assertNotIn('baseRhs',passive_reference_input(w,w['nativeFlow']))
        s,t=detached_sample();expected=terminal(s,t);t.update(baseRhs=[0.]*62500,nozzlePumps=[{}])
        self.assertEqual(terminal(s,t),expected)

    def test_declared_json_types(self):
        for k,v in [('recorded',0),('configuredSweeps',24.),('activeGrilles',[False,True]),('flowLimitQ',True)]:
            w=admission_sample();w[k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):classify(w)
        with self.assertRaisesRegex(ValueError,'integer field'):equal({'failedCoupledSolves':True},{'failedCoupledSolves':1})
        with self.assertRaisesRegex(ValueError,'boolean field'):equal({'ownedRestored':1},{'ownedRestored':True})
        equal({'pressureLimitPa':2000.},{'pressureLimitPa':2000})

    def test_seed_binding(self):
        l=dict(ductPressurePa=600,lobePressureDifferencePa=200)
        f=dict(schema='ao.regression-fixture.v1',fixture='C',roomGaugePa=600,lobePressureDifferencePa=200)
        require_seed_identity(l,f)
        with self.assertRaisesRegex(ValueError,'seed identity'):require_seed_identity(dict(l,ductPressurePa=1600),f)
        with self.assertRaisesRegex(ValueError,'seed identity'):require_seed_identity(l,None)
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w') as z:
            for p,obj in [('launcher.json',l),('result/run.json',{}),('result/matrix-trace.json',{}),('result/fixture.json',f)]:
                z.writestr('root/'+p,json.dumps(obj))
        with zipfile.ZipFile(data) as z:self.assertEqual(list(archive_traces(z)),[(l,{},{},f)])

    def test_archive_snapshot(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('manifest.json','[]')
        raw=b.getvalue();h=hashlib.sha256(raw).hexdigest()
        real=zipfile.ZipFile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'old.zip';p.write_bytes(raw)
            def opening(snapshot,*a,**kw):
                self.assertIsInstance(snapshot,io.BytesIO); self.assertEqual(snapshot.getvalue(),raw)
                p.write_bytes(b'changed after snapshot')
                return real(snapshot,*a,**kw)
            with patch.object(archive.zipfile,'ZipFile',side_effect=opening) as opened:
                # The minimal archive lacks completed.json. It still reaches the old snapshot's reader.
                with self.assertRaisesRegex(KeyError,'completed.json'):archive.run_review(p,h)
                self.assertEqual(opened.call_count,1)
            with self.assertRaisesRegex(ValueError,'archive identity'):archive.run_review(p,h)


class TimingIdentity(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'result').mkdir()
        self.cap='a'*32;self.mvid='mock-mvid'
        self.launch=dict(scenario='R10',fixture='C',solver='RhsOnly',assemblyMvid=self.mvid,b07Timing='Detailed')
        self.run=dict(scenario='R10',status='completed',measurementCompleted=40,measurementTarget=40,solver='RhsOnly',assemblyMvid=self.mvid,armTick=1,startTick=1,endTick=241,b07TimingCaptureId=self.cap)
        self.json('launcher.json',self.launch);self.json('result/run.json',self.run)
        self.csv('result/trajectory.csv',[['cycle','gameTick']]+[[i,1+6*i] for i in range(41)])
        self.outer=rows(True)
        self.core=[[str(i),str(j),str(n),'0' if j else '2'] for i in range(1,41) for j,n in enumerate(CORE_COUNTS)]
        self.evaluation=[[str(i),str(j),'83','1'] for i in range(1,41) for j in range(6)]
        self.headers(version=2)
    def json(self,p,obj): (self.root/p).write_text(json.dumps(obj),encoding='utf-8')
    def csv(self,p,data):
        with (self.root/p).open('w',encoding='utf-8',newline='') as f:csv.writer(f).writerows(data)
    def headers(self,version):
        tail=[self.mvid,'1000']+([self.cap] if version==2 else [])
        self.csv('b07-timing.csv',[[BOUND_SCHEMA if version==2 else SCHEMA,'Detailed',*tail],FIELDS]+self.outer)
        self.csv('b07-core.csv',[[f'ao.b07.r10-core.v{version}',*tail],['solve','stage','count','ticks']]+self.core)
        self.csv('b07-evaluation.csv',[[f'ao.b07.r10-evaluation.v{version}',*tail],['solve','stage','count','ticks']]+self.evaluation)
    def test_bound(self):
        for report in (inspect(self.root),inspect_core(self.root),inspect_evaluation(self.root,0)):
            self.assertEqual(report['captureId'],self.cap);self.assertEqual(report['captureIdentity'],'BOUND_TO_RUN')
    def test_mixed_run_and_nested(self):
        for name,reader in [('core',inspect_core),('evaluation',lambda r:inspect_evaluation(r,0))]:
            p=self.root/f'b07-{name}.csv';raw=p.read_bytes();p.write_bytes(raw.replace(self.cap.encode(),b'b'*32,1))
            with self.assertRaisesRegex(ValueError,name+' capture identity'):reader(self.root)
            p.write_bytes(raw)
        self.run['b07TimingCaptureId']='b'*32;self.json('result/run.json',self.run)
        with self.assertRaisesRegex(ValueError,'timing capture identity'):inspect(self.root)
    def test_historical_unbound_and_no_downgrade(self):
        self.headers(1)
        with self.assertRaisesRegex(ValueError,'legacy timing header identity'):inspect(self.root)
        del self.run['b07TimingCaptureId'];self.json('result/run.json',self.run)
        for report in (inspect(self.root),inspect_core(self.root),inspect_evaluation(self.root,0)):
            self.assertIsNone(report['captureId']);self.assertEqual(report['captureIdentity'],'HISTORICAL_UNBOUND')


class OwnershipLayout(unittest.TestCase):
    def test_marker_setup_only(self):
        src=Path(__file__).resolve().parents[2]/'1.6/Source/AtmosphereOverhaul/Simulation'
        control=(src/'LocalAtmosphereEngine.B04ControlRows.cs').read_text(encoding='utf-8')
        trace=(src/'LocalAtmosphereEngine.MatrixTrace.cs').read_text(encoding='utf-8')
        setup,worker=control.split('private void B05RequireControlScope',1)
        self.assertIn('File.ReadAllText(marker)',setup);self.assertIn('File.Exists(marker)',setup)
        self.assertNotIn('File.ReadAllText',worker);self.assertNotIn('File.Exists',worker)
        self.assertIn('root == session.ControlRoot && session.ControlMarkerExists',worker)
        self.assertIn('session.ControlMarkerValid',worker);self.assertIn('PrepareControlMarker(matrixTrace)',trace)
    def test_project_once(self):
        src=Path(__file__).resolve().parents[2]/'1.6/Source/AtmosphereOverhaul/Simulation/AffineDynamicSolve.cs'
        s=src.read_text(encoding='utf-8')
        self.assertEqual(s.count('layout.ProjectFlows(full)'),1)
        self.assertNotIn('ProjectFlows(evaluate(',s);self.assertIn('Array.Copy(compact,f,f.Length)',s)
        self.assertIn('evaluate(result.Final.Pressure,out _,terminal:true)',s)
        self.assertIn('portEvaluator=terminal?null:evaluatePortUnits',s)
        self.assertIn('expanded[g]==fullFinal[g]',s)
