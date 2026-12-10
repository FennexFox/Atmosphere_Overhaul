"""PR4 non-inline evidence integrity regressions (no new physics gates)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import inspect_b05_jet_rollback as jet_rollback
import inspect_b06_aggregate_rollback as aggregate_rollback
import inspect_b07b_pacing as pacing
import inspect_b07b_accounting as accounting
import inspect_b07b_legacy_rate as rate
import inspect_b07b_jet_paced as jet
import inspect_b09_tracer_control as tracer
import inspect_b06_projection as projection
from test_inspect_b05_jet_rollback import sample as jet_sample
from test_inspect_b06_aggregate_rollback import sample as aggregate_sample
import test_inspect_b07b_pacing as pacing_tests
import test_inspect_b07b_accounting as accounting_tests
import test_inspect_b07b_legacy_rate as rate_tests
from test_inspect_b09_tracer_control import example


class ReaderIntegrity(unittest.TestCase):
    def test_rollback_binary32_positivity(self):
        for value in (1e-50, 1e-40):
            a=jet_sample('AfterRecord'); r=a[3]
            r['jetRateProposals'][-1]=[value]*len(r['jetOutlets']); r['jetRatesAtFault']=r['jetRateProposals'][-1].copy()
            if value==1e-50:
                with self.assertRaisesRegex(ValueError,'positive proposal'): jet_rollback.validate(*a)
            else: self.assertGreater(jet_rollback.validate(*a)['maxLiveRateAtFault'],0)

    def test_null_proposal(self):
        a=jet_sample('AfterRecord'); a[3]['proposal']=a[3]['jetRateProposals'][0]; a[3]['jetRateProposals'][0]=None
        with self.assertRaises(ValueError): jet_rollback.validate(*a)

    def test_rollback_thermo(self):
        for mod,sample,name in ((jet_rollback,jet_sample('AfterRecord'),'b05-reject-0001.json'),(aggregate_rollback,aggregate_sample(),'b06-r10-reject-0001.json')):
            with self.subTest(mod=mod.__name__), tempfile.TemporaryDirectory() as d:
                root=Path(d)/sample[-1]; r=root/'result'; r.mkdir(parents=True)
                for path,obj in ((root/'launcher.json',sample[0]),(r/'run.json',sample[1]),(r/'evidence.json',sample[2]),(r/name,sample[3])):
                    path.write_text(json.dumps(obj),encoding='utf-8')
                args=(root,'AfterRecord') if mod is jet_rollback else (root,)
                (r/'thermo.csv').write_text('cycle\n0\n',encoding='utf-8'); mod.check(*args)
                (r/'thermo.csv').write_text('cycle\n0\n1\n',encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'completed cycle'): mod.check(*args)

    def test_bounded_tick_window(self):
        a,b=pacing_tests.PacingCases().fixture()
        with self.assertRaisesRegex(ValueError,'pre-tick window'): pacing.validate_ticks(a,b,1,10**12)
        self.assertEqual(pacing.validate_ticks(a,b,1,241)['producerTicks'],240)

    def test_incomplete_pacing_target(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'result').mkdir()
            (root/'launcher.json').write_text(json.dumps(dict(b07bPacing='PreTickV1',scenario='R10')),encoding='utf-8')
            for changes in (dict(measurementTarget=41),dict(reason='cancelled')):
                run=dict(scenario='R10',status='completed',reason='target_reached',measurementTarget=40,measurementCompleted=40,intervalTicks=6); run.update(changes)
                (root/'result/run.json').write_text(json.dumps(run),encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'incomplete run'): pacing.inspect(root)

    def test_csv_headers(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'gas.csv'; p.write_text('requested,requested\n1,2\n',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'duplicate CSV headers'): accounting.rows(p)
            p.write_text('requested,before,after\n',encoding='utf-8'); self.assertEqual(accounting.rows(p),[])

    def test_queue_projection_dt(self):
        t,c=accounting_tests.AccountingTests().fixture()
        for row in t['queue']: row['dt']='.4'
        with self.assertRaisesRegex(ValueError,'queue/projection dt'): accounting.validate(t,c)

    def test_take_without_intake(self):
        t,c=accounting_tests.AccountingTests().fixture()
        for row in t['queue']:
            if row['port']=='0': row['standardFlow']='0'
        for row in t["thermal"]:
            if row["port"]=="0": row.update(eligible="0",proposedContent="0",acceptedContent="0")
        with self.assertRaisesRegex(ValueError,'without intake'): accounting.validate(t,c)

    def test_legacy_rate_identity(self):
        for key,value in (('path','PackedSor'),('ambientPa','101'),('paPerUnit','2')):
            a=rate_tests.LegacyRateWitnessTests(); a.setUp(); a.rows[-1][key]=value
            with self.assertRaisesRegex(ValueError,'within cycle'): rate.inspect_rows(a.rows,a.control,1,1)

    def test_jet_mvid(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'result').mkdir()
            (root/'launcher.json').write_text(json.dumps(dict(solver='Legacy',assemblyMvid='a')),encoding='utf-8')
            (root/'result/run.json').write_text(json.dumps(dict(solver='Legacy',assemblyMvid='b')),encoding='utf-8')
            (root/'result/fixture.json').write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'loaded assembly'): jet.collect(root,False)

    def test_duplicate_enqueue(self):
        a=list(example()); a[1].append(a[1][0].copy())
        with self.assertRaisesRegex(ValueError,'duplicate/missing enqueue'): tracer.validate(*a)
        with self.assertRaisesRegex(ValueError,'duplicate/missing enqueue'): tracer.enqueue_by_port(a[1])

    def test_thermal_order(self):
        t=dict(thermalContent=[dict(cycle=i,port='0',field='temperature',proposedContent=i,acceptedContent=0) for i in range(40,0,-1)])
        self.assertEqual(tracer.thermal_series(t,'0','temperature'),list(range(1,41)))
        t['thermalContent'][-1]['cycle']=2
        with self.assertRaisesRegex(ValueError,'coverage'): tracer.thermal_series(t,'0','temperature')

    def test_projection_size(self):
        with tempfile.TemporaryDirectory() as d, patch('inspect_b03b_observation.CAP',8):
            p=Path(d)/'w.bin'; p.write_bytes(b'a'*12); self.assertEqual(len(projection.read_witness(p)),12)
            p.write_bytes(b'a'*13)
            with self.assertRaisesRegex(ValueError,'size'): projection.read_witness(p)

    def test_projection_units(self):
        projection.check_units(dict(paPerUnit=12,fPerQ=.1),dict(pa=12,fq=.1))
        for rec in (dict(paPerUnit=6,fPerQ=.1),dict(paPerUnit=12,fPerQ=.2)):
            with self.assertRaisesRegex(ValueError,'unit scales'): projection.check_units(rec,dict(pa=12,fq=.1))

    def test_projection_skip_ports(self):
        projection.check_skip_ports(dict(coarsePorts=[2,1]),[1,2],[7,6])
        with self.assertRaisesRegex(ValueError,'port pressures'): projection.check_skip_ports(dict(coarsePorts=[1,2]),[1,2],[7,6])
