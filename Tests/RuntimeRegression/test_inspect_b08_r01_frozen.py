import copy
import unittest
from inspect_b08_r01_frozen import frozen


def witness():
    n=62500; ports=[2578,2585]; active=list(range(1001,1249))+list(range(1251,1498))
    assert len(active)==495
    mask=[0.]*n; alpha=[0.]*n; pressure=[0.]*n; rhs=[0.]*n
    for i in active+ports: mask[i]=alpha[i]=1.
    pressure[ports[0]]=50.;rhs[ports[0]]=2.
    groups=[active[i*38:(i+1)*38] for i in range(12)]+[active[456:]]
    return dict(stage='prepared_before_first_sweep',width=250,height=250,configuredSweeps=24,recorded=False,transportAuthorized=False,pressureLimitPa=2000,flowLimitQ=20,recordLimitQ=6,paPerUnit=12.,fPerQ=.125,dt=.2,portCells=ports,activeGrilles=[0,1],components=[0,0],f0=[0.,0.],y=[.125,-.125,-.125,.125],nativeFlow=[6.25,-6.25],storedFlow=[6.25,-6.25],pressure=pressure,operatorWitnessVersion=1,mask=mask,alpha=alpha,beta=[0.]*n,pn=[0.]*n,rhs=rhs,x=[0.]*n,z=[0.]*n,omega=[1.625]*n,coarseGroups=groups)


class Frozen(unittest.TestCase):
    def test_reference(self):
        r=frozen(witness()); self.assertAlmostEqual(r['reference']['ref_max_q'],1.6); self.assertTrue(r['referenceWithinRecordLimit']);self.assertFalse(r['initial']['initialObserveWouldPass']);self.assertFalse(r['terminalRecordEvaluated']); self.assertFalse(r['transportAuthorized'])
    def test_missing_version(self):
        w=witness();del w['operatorWitnessVersion'];self.assertRaises(ValueError,frozen,w)
    def test_duplicate_group(self):
        w=witness();w['coarseGroups'][1][0]=w['coarseGroups'][0][0];self.assertRaises(ValueError,frozen,w)
    def test_nonrepresentable(self):
        w=witness();w['alpha'][1001]=.1;self.assertRaises(ValueError,frozen,w)
    def test_fixed_seed(self):
        w=witness();w['pressure'][0]=1;self.assertRaises(ValueError,frozen,w)
    def test_nonpassive(self):
        w=witness();w['y'][1]=0;self.assertRaises(ValueError,frozen,w)
