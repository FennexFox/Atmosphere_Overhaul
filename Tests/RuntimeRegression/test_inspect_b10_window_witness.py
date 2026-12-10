import unittest
import numpy as np
from inspect_b10_window_witness import verify, SCHEDULE

def fixture():
    n=250*250; p=np.zeros(n,dtype=np.float32); one=np.ones(n,dtype=np.float32)
    a=dict(schema='ao.b10.direct-terminal.v1',solve=1,width=250,height=250,coarseGroups=[],ductGroups=[],
           open=[1,1],portCells=[2578,2585],order=[0,1],counts=[2],starts=[0],offsets=[0],
           exactFlow=[0.,0.],recordedFlow=[0.,0.],pressure=p,mask=one,omega=one,x=one,z=one,beta=p,rhs=p,
           fPerQ=1.)
    a['windowWitness']=[dict(first=i,last=j,epoch=1,ports=a['portCells'],pressureIn=p,pressureOut=p,
                             x=one,z=one,beta=p,rhs=p,flowIn=[0.,0.],flowOut=[0.,0.]) for i,j in SCHEDULE]
    a['epochTransitions']=[dict(sweep=j,before=1,after=1,change=0,final=k==5) for k,(_,j) in enumerate(SCHEDULE[:-1])]
    return a
class WindowWitnessTests(unittest.TestCase):
    def test_nominal(self):
        self.assertEqual(verify(fixture())['epochs'],[1]*7)
    def test_omega_invalid(self):
        a=fixture();a['omega']=a['omega'].copy();a['omega'][2578]=2
        with self.assertRaises(ValueError):verify(a)
    def test_missing_window(self):
        a=fixture();a['windowWitness'].pop()
        with self.assertRaises(ValueError):verify(a)
    def test_changed_pressure(self):
        a=fixture();a['windowWitness'][2]['pressureIn']=a['pressure'].copy();a['windowWitness'][2]['pressureIn'][2578]=1
        with self.assertRaises(ValueError):verify(a)
    def test_changed_flow(self):
        a=fixture();a['windowWitness'][2]['flowIn']=[1.,-1.]
        with self.assertRaises(ValueError):verify(a)
    def test_hidden_coefficient_change(self):
        a=fixture();a['windowWitness'][2]['rhs']=a['rhs'].copy();a['windowWitness'][2]['rhs'][2578]=1
        with self.assertRaises(ValueError):verify(a)
    def test_false_epoch_change(self):
        a=fixture();a['epochTransitions'][0]['change']=1
        with self.assertRaises(ValueError):verify(a)
    def test_terminal_mismatch(self):
        a=fixture();a['pressure']=a['pressure'].copy();a['pressure'][2578]=1
        with self.assertRaises(ValueError):verify(a)
    def test_coarse_reject(self):
        a=fixture();a['coarseGroups']=[[2578]]
        with self.assertRaises(ValueError):verify(a)
    def test_last_update_identity(self):
        a=fixture();a['epochTransitions'][-1]['final']=False
        with self.assertRaises(ValueError):verify(a)
