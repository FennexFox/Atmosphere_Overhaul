import unittest
from inspect_b08_r01_admission import classify


def sample():
    p=[0.0]*62500;p[2578]=30.0
    return dict(stage='prepared_before_first_sweep',width=250,height=250,configuredSweeps=24,
                recorded=False,transportAuthorized=False,pressureLimitPa=2000,flowLimitQ=20,recordLimitQ=6,
                paPerUnit=20.,fPerQ=1.,dt=.2,portCells=[2578,2585],activeGrilles=[0,1],components=[0,0],
                pressure=p,y=[1.,-1.,-1.,1.],f0=[0.,0.],nativeFlow=[30.,-30.],storedFlow=[0.,0.])


class AdmissionTests(unittest.TestCase):
    def test_flow_rejection(self):
        r=classify(sample());self.assertEqual(r['firstObserveRejection']['guard'],'working flow envelope');self.assertEqual(r['maxPressurePa'],600);self.assertFalse(r['terminalRecordLimitEvaluated'])

    def test_pressure_first(self):
        w=sample();w['pressure'][10]=101.;r=classify(w);self.assertEqual(r['firstObserveRejection']['cell'],10)

    def test_pass_not_admission(self):
        w=sample();w['pressure'][2578]=20.;w['nativeFlow']=[20.,-20.];r=classify(w);self.assertTrue(r['initialObserveWouldPass']);self.assertEqual(r['completedCycles'],0);self.assertFalse(r['fullOperatorValidationEvaluated'])

    def test_disagreement(self):
        w=sample();w['pressure'][2578]=10.;w['nativeFlow']=[9.,-10.];self.assertEqual(classify(w)['firstObserveRejection']['guard'],'native affine disagreement')

    def test_nonfinite_and_wrong_shape(self):
        for bad in ([0.], [float('nan')]*62500):
            w=sample();w['pressure']=bad
            with self.assertRaises(ValueError):classify(w)

    def test_no_relaxed_cap_or_record(self):
        for k,v in [('flowLimitQ',21),('pressureLimitPa',2001),('recordLimitQ',7),('recorded',True),('transportAuthorized',True)]:
            w=sample();w[k]=v
            with self.assertRaises(ValueError):classify(w)

    def test_affine_port_order(self):
        w=sample();w['portCells']=[2585,2578];w['activeGrilles']=[1,0];w['nativeFlow']=[-30.,30.];self.assertEqual(classify(w)['affineMismatchPorts'],[])
