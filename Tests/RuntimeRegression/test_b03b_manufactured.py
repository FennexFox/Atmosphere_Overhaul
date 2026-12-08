"""Wire and reference controls for the detached native manufactured sequence."""
import unittest
from array import array
from inspect_b03b_manufactured import (target,inputs,inspect_manufactured,AMBIENT,
    DEPRESSION,VELOCITY,TEMPERATURE)
from inspect_b03b_observation import replay, f32
from test_b03b_observation import fixture, Writer


def make(bad=None,version=1):
    h,s=fixture();h.update(ports=[16,17],mvid='12345678-1234-1234-1234-123456789abc',runId='run',solver='Legacy',sweeps=24,k=f32(.4),toPa=12.)
    h['resetVersion']=version
    h['bs'][6]=0;s['beta'][6]=0;h['holes'][6]=0;s['holes']=array('i')
    code=target(h,s);p,vx,vz,t=inputs(h,code);w=Writer();w.i(0x4230334D,version);w.text(h['mvid']);w.text(h['runId']);w.i(code if bad!='target' else code+1)
    w.f(AMBIENT,DEPRESSION if bad!='input' else -900,VELOCITY,TEMPERATURE);w.state(s)
    state=s
    for step in range(3):
        state=dict(state)
        if step==1:p=array('f',[0.])*h['n']
        if step==2:state['stamp']=-2147483648 if bad!='reset' else h['encStamp']
        w.i(step);w.state(state);state,change,_=replay(dict(h,ambient=AMBIENT),state,p,vx,vz,t)
        if bad=='rhs' and step==0:state['rhs'][6]=0.
        w.f(change);w.state(state)
    w.u(bad!='rollback');w.state(s if bad!='restored' else state);w.u(255)
    data=w.b.getvalue()
    if bad=='extra':data+=b'x'
    if bad=='truncated':data=data[:-10]
    return data,h,s,dict(b03bManufactured=bad!='request',b03bObserve=True)


class TestManufactured(unittest.TestCase):
    def test_sequence(self):
        out=inspect_manufactured(*make());a,b,c=out['steps']
        self.assertGreater(a['factor'],.0001);self.assertLess(a['factor'],.1)
        self.assertEqual(b['factor'],f32(2*a['factor']));self.assertEqual(c['factor'],1.)
        self.assertGreater(c['representationMismatch'],0);self.assertTrue(out['restored'])
        # Independent real scalar check, not just a round-trip wire test.
        limit=.42*2000*(1.4/(287*293.15))**.5*.5787*.2/1.2
        self.assertAlmostEqual(a['factor'],limit/(.4*(1000/12+1)),places=7)
    def test_reconciled_sequence(self):
        out=inspect_manufactured(*make(version=2));a,b,c=out['steps']
        self.assertTrue(out['resetReconciled']);self.assertFalse(out['forcedResetDefectReproduced'])
        self.assertEqual(c['factor'],1.);self.assertEqual(c['face'],1.)
        self.assertEqual(c['representationMismatch'],0);self.assertGreater(c['reportedChange'],0.)
        self.assertEqual(b['factor'],f32(2*a['factor']))
    def test_reconciled_reject_corrupt_rhs(self):
        with self.assertRaisesRegex(ValueError,'replay mismatch'):inspect_manufactured(*make('rhs',version=2))
    def test_target(self):
        with self.assertRaisesRegex(ValueError,'target identity'):inspect_manufactured(*make('target'))
    def test_input(self):
        with self.assertRaisesRegex(ValueError,'input identity'):inspect_manufactured(*make('input'))
    def test_rhs(self):
        with self.assertRaisesRegex(ValueError,'replay mismatch'):inspect_manufactured(*make('rhs'))
    def test_reset(self):
        with self.assertRaisesRegex(ValueError,'continuity'):inspect_manufactured(*make('reset'))
    def test_restore_flag(self):
        with self.assertRaisesRegex(ValueError,'rollback flag'):inspect_manufactured(*make('rollback'))
    def test_restore_state(self):
        with self.assertRaisesRegex(ValueError,'rollback state'):inspect_manufactured(*make('restored'))
    def test_request(self):
        with self.assertRaisesRegex(ValueError,'request missing'):inspect_manufactured(*make('request'))
    def test_extra(self):
        with self.assertRaisesRegex(ValueError,'trailer'):inspect_manufactured(*make('extra'))
    def test_truncated(self):
        with self.assertRaises(ValueError):inspect_manufactured(*make('truncated'))


if __name__=='__main__':unittest.main()
