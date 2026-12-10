"""Malformed observation controls for the bounded standalone readers."""
import unittest
from review_observation_checks import samples, window, port_cells

class ObservationIntegrity(unittest.TestCase):
    def fixture(self):
        return [dict(cycle=c,gameTick=c+1,region=r,value=0) for c in range(3) for r in ('A','B')]

    def test_exact_coverage(self):
        rows=self.fixture(); self.assertEqual(samples(rows,2,'region',('A','B'),('value',)),[1,2,3])
        for bad in (rows[:-1],rows+[rows[-1]],rows[:-1]+[dict(rows[-1],region='C')]):
            with self.assertRaisesRegex(ValueError,'observation coverage'):samples(bad,2,'region',('A','B'),('value',))

    def test_nonfinite_last_observation(self):
        for value in (float('nan'),float('inf'),float('-inf')):
            rows=self.fixture();rows[-1]['value']=value
            with self.assertRaisesRegex(ValueError,'nonfinite observation'):samples(rows,2,'region',('A','B'),('value',))

    def test_clock(self):
        rows=self.fixture();rows[-1]['gameTick']+=1
        with self.assertRaisesRegex(ValueError,'tick mismatch'):samples(rows,2,'region',('A','B'),('value',))
        run=dict(armTick=1,startTick=2,endTick=3);window([1,2,3],run)
        for ticks in ([101,102,103],[0,2,3],[1,1,3],[1,2,4]):
            with self.assertRaisesRegex(ValueError,'boundaries/order'):window(ticks,run)

    def test_port_identity(self):
        ports={'inside':2346,'outside':2355};row=dict(port='inside',x=96,z=9);port_cells([row],ports)
        for bad in (dict(row,x=346,z=8),dict(row,port='outside')):
            with self.assertRaisesRegex(ValueError,'label/cell'):port_cells([bad],ports)

if __name__=='__main__':unittest.main()
