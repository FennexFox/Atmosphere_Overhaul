import copy
import unittest
import numpy as np
from inspect_multi_aggregate import verify_record


class MultiAggregateTests(unittest.TestCase):
    def record(self):
        # 3 interior cells; 2 weak connections, two duplicate ports on
        # the last cell and a fixed outside port.
        cells=[7,8,9]
        B=np.array([[.26,-.01,0],[-.01,.27,-.01],[0,-.01,.26]])
        y=np.array([[.2,-.1,-.1],[-.1,.2,-.1],[-.1,-.1,.2]])
        S=np.array([[0,0,0],[0,0,0],[1,1,0]])
        rhs=np.array([-1.,0,1.])
        p=np.array([-3.,0,3.])
        f0=np.array([.1,-.1,0])
        f=lambda x:f0+y@np.array([x[2],x[2],1.])
        C=B+S@y@S.T
        residual=lambda x:rhs-B@x-S@f(x)
        q=(p+np.linalg.solve(C,residual(p))).astype(np.float32).astype(float)
        def rows(x):
            return [[c,.25,0,0,float(rhs[i]),float(x[i]),.01 if i else 0,.01 if i<2 else 0,0,0,
                     float(x[i-1]) if i else 0,float(x[i+1]) if i<2 else 0,0,0] for i,c in enumerate(cells)]
        def state(x):
            return dict(portPressureUnits=[x[2],x[2],1.],exactFlow=f(x).tolist(),
                        projectedResidual=residual(x).tolist())
        return dict(groups=[dict(component=1,aggregate=i+1,basisIndex=i,cellIds=[c],cells=1,anchorCell=c)
                            for i,c in enumerate(cells)],
                    ports=[dict(x=3,z=1,group=2,airComponent=1,aggregate=3),
                           dict(x=3,z=1,group=2,airComponent=1,aggregate=3),
                           dict(x=1,z=2,group=-1,airComponent=2,aggregate=4)],
                    Y=y.tolist(),F0=f0.tolist(),C=C.tolist(),basisRowsBefore=rows(p),
                    basisRowsAfter=rows(q),before=state(p),after=state(q),
                    coarseOutcome={'status':'Accepted'},paPerUnit=12)

    def test_nominal(self):
        self.assertLess(verify_record(self.record(),6,5)['energyChange'],0)

    def test_overlap(self):
        r=self.record();r['groups'][1]['cellIds']=[7];r['groups'][1]['anchorCell']=7
        with self.assertRaises(ValueError):verify_record(r,6,5)

    def test_bad_matrix(self):
        r=self.record();r['C'][0][0]+=1
        with self.assertRaises(ValueError):verify_record(r,6,5)

    def test_port_mapping(self):
        r=self.record();r['ports'][0]['group']=1
        with self.assertRaises(ValueError):verify_record(r,6,5)

    def test_changed_coefficient(self):
        r=self.record();r['basisRowsAfter'][0][1]+=.25
        with self.assertRaises(ValueError):verify_record(r,6,5)

    def test_changed_fixed_port(self):
        r=self.record();r['after']['portPressureUnits'][2]=2
        with self.assertRaises(ValueError):verify_record(r,6,5)

    def test_reject_wrote(self):
        r=self.record();r['coarseOutcome']['status']='Rejected'
        with self.assertRaises(ValueError):verify_record(r,6,5)

    def test_reject_rollback(self):
        r=self.record();r['coarseOutcome']['status']='Rejected'
        r['basisRowsAfter']=copy.deepcopy(r['basisRowsBefore']);r['after']=copy.deepcopy(r['before'])
        self.assertEqual(verify_record(r,6,5)['energyChange'],0)

    def test_energy_ascent(self):
        r=self.record()
        # Swap endpoints: same operator, opposite trajectory, energy rises.
        r['basisRowsAfter'],r['basisRowsBefore']=r['basisRowsBefore'],r['basisRowsAfter']
        r['after'],r['before']=r['before'],r['after']
        with self.assertRaisesRegex(ValueError,'energy ascent'):verify_record(r,6,5)

    def test_bad_neighbor(self):
        r=self.record();r['basisRowsBefore'][0][11]=99
        with self.assertRaises(ValueError):verify_record(r,6,5)


if __name__=='__main__':unittest.main()
