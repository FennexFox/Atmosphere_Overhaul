import copy
import unittest
import numpy as np
from inspect_atmospheric_correction import verify_region


def sample():
    rows=[[0.0]*20 for _ in range(2)]
    for k,r in enumerate(rows):
        r[0]=6+k; r[1]=r[2]=1.;r[3]=.125;r[13]=1.125
        r[14]=1;r[15]=k+1;r[16]=2;r[17]=1
    rows[0][10]=rows[1][9]=1.
    rows[0][6]=1.;rows[1][6]=-.5
    A=np.array([[1.125,-1.],[-1.,1.125]])
    b=np.array([1.,-.5])
    x=np.zeros(2)
    for _ in range(24):
        x[0]=(b[0]+x[1])/1.125
        x[1]=(b[1]+x[0])/1.125
    p1=x.astype(np.float32).astype(float)
    c=float((b-A@p1).sum()/.25)
    p2=(p1+c).astype(np.float32).astype(float)
    f=[[0,1,0,0],[1,0,0,0]]
    region=dict(enclosure=1,status='Accepted',reason=None,rowsBefore=rows,
                physicalFaces=f,ventFaces=f,pressureAfter=p2.tolist(),
                aggregateShifts=x.tolist(),constantShift=c,
                energyChange=float(-p2@b+.5*p2@A@p2),
                signedAfter=float((b-A@p2).sum()),maxShiftPa=float(max(abs(p2))*12))
    return region,dict(ports=[12],groups=[dict(cells=[12])],paPerUnit=12),dict(width=5,height=5),dict(toSolver=1/12)


class Cases(unittest.TestCase):
    def check_bad(self,mutate):
        args=sample();mutate(*args)
        with self.assertRaises((ValueError,KeyError,TypeError)):
            verify_region(*args)
    def test_nominal(self):
        report=verify_region(*sample())
        self.assertLess(report['energyChange'],0)
        self.assertLess(abs(report['signedAfter']),1e-6)
    def test_duplicate(self):
        self.check_bad(lambda r,*_:r['rowsBefore'][1].__setitem__(0,6))
    def test_pressure(self):
        self.check_bad(lambda r,*_:r['pressureAfter'].__setitem__(0,4.))
    def test_bad_shift(self):
        self.check_bad(lambda r,*_:r['aggregateShifts'].__setitem__(0,3.))
    def test_constant(self):
        self.check_bad(lambda r,*_:r.__setitem__('constantShift',1.))
    def test_reject(self):
        self.check_bad(lambda r,*_:r.__setitem__('status','Rejected'))
    def test_energy(self):
        self.check_bad(lambda r,*_:r.__setitem__('energyChange',10.))
    def test_signed(self):
        self.check_bad(lambda r,*_:r.__setitem__('signedAfter',1.))
    def test_cap(self):
        self.check_bad(lambda r,s,*_:s.__setitem__('paPerUnit',1e7))
    def test_port(self):
        self.check_bad(lambda r,s,*_:s.__setitem__('ports',[7]))
    def test_group(self):
        self.check_bad(lambda r,s,*_:s.__setitem__('groups',[dict(cells=[7])]))
    def test_physical_crossing(self):
        self.check_bad(lambda r,*_:r['physicalFaces'][0].__setitem__(0,1.))
    def test_vent_crossing(self):
        self.check_bad(lambda r,*_:r.__setitem__('ventFaces',[[1,1,0,0],[1,0,0,0]]))
    def test_nonfinite(self):
        self.check_bad(lambda r,*_:r['rowsBefore'][0].__setitem__(7,float('nan')))


if __name__=='__main__':
    unittest.main()
