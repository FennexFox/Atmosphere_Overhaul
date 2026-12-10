import copy
import unittest
from inspect_b08_fan_controls import compare, SCHEMAS

class FanControls(unittest.TestCase):
    def arms(self):
        a=dict(solver='Legacy',clock=dict(armTick=1,endTick=2101,launchTicks=[6],syncTicks=[7],producerTicks=2100,gasCompletedBeforeTicks=[2],observedLaunchSettings=[[.2]]),tables={n:[{k:{f:0. for f in fields} for k in ids} for _ in range(351)] for n,(_,ids,fields) in SCHEMAS.items()})
        b=copy.deepcopy(a);b['solver']='CoupledCoarse';c=copy.deepcopy(a);c['solver']='RhsOnly';return [a,b,c]
    def test_compare(self):
        a=self.arms();a[2]['tables']['trajectory.csv'][350]['A']['meanGaugePa']=3
        r=compare(a);self.assertEqual(r['comparisons']['Legacy']['trajectory.csv']['A']['meanGaugePa']['maxAbs'],3);self.assertFalse(r['acceptedTransportLedgerComplete'])
    def test_clock(self):
        a=self.arms();a[1]['clock']['endTick']=2102
        with self.assertRaises(ValueError):compare(a)
    def test_initial(self):
        a=self.arms();a[2]['tables']['trajectory.csv'][0]['A']['meanGaugePa']=1
        with self.assertRaises(ValueError):compare(a)
    def test_gas_schedule(self):
        a=self.arms();a[1]['clock']['gasCompletedBeforeTicks']=[]
        self.assertFalse(compare(a)['gasScheduleMatched'])
    def test_order(self):
        with self.assertRaises(ValueError):compare(self.arms()[::-1])

if __name__=='__main__':unittest.main()
