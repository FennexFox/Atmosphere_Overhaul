import unittest
import numpy as np
from audit_guarded_port_block import guarded_sweep

class GuardedPortBlock(unittest.TestCase):
    def run_case(self,method='Sor',limit=100.,Y=None):
        A=np.array([[2.,-1.],[-1.,2.]])
        S=np.eye(2); Y=np.array([[128.,-128.],[-128.,128.]]) if Y is None else Y
        p=np.array([1.,-1.]); f=Y@p
        old=p.copy(); oldf=f.copy()
        q,g,status=guarded_sweep(A,S,Y,np.zeros(2),np.zeros(2),np.array([0,1]),np.ones(2),method,p,f,pa_per_unit=1,f_per_q=1,max_pa=limit,max_q=1000)
        np.testing.assert_array_equal(p,old); np.testing.assert_array_equal(f,oldf)
        return q,g,status
    def test_stiff_sor(self):
        q,g,s=self.run_case(); self.assertEqual(s,'accepted'); np.testing.assert_allclose(q,[0,0],atol=1e-12)
    def test_stiff_jacobi(self):
        q,g,s=self.run_case('Jacobi'); self.assertEqual(s,'accepted'); np.testing.assert_allclose(g,[0,0],atol=1e-12)
    def test_initial_limit(self):
        q,g,s=self.run_case(limit=.5); self.assertEqual(s,'initial bounds'); np.testing.assert_array_equal(q,[1,-1])
    def test_unsupported(self):
        q,g,s=self.run_case(Y=np.array([[1.,2.],[0.,1.]])); self.assertEqual(s,'unsupported system'); np.testing.assert_array_equal(q,[1,-1])

    def test_jacobi_preserves_small_direct_target(self):
        # A residual-form update loses these representable binary32 targets.
        for target in (2.**-54, -2.**-54):
            with self.subTest(target=target):
                p=np.array([1.])
                flow=np.zeros(0)
                q,g,status=guarded_sweep(
                    np.eye(1),np.zeros((1,0)),np.zeros((0,0)),
                    np.array([target]),np.zeros(0),
                    np.array([0]),np.ones(1),'Jacobi',p,flow,
                    pa_per_unit=1,f_per_q=1,max_pa=100,max_q=100
                )
                self.assertEqual(status,'accepted')
                np.testing.assert_array_equal(q,[target])
                np.testing.assert_array_equal(p,[1.])
                self.assertEqual(g.size,0)

    def test_jacobi_nonport_updates_are_simultaneous(self):
        # Nonport rows read the old pressures, including the old port.
        # The implicit port block then sees the updated nonport pressures.
        A=np.array([[4.,-1.,-1.],[-1.,2.,0.],[-1.,0.,2.]])
        S=np.array([[0.],[0.],[1.]])
        Y=np.array([[1.]])
        p=np.array([1.,2.,4.])
        flow=np.array([4.])
        q,g,status=guarded_sweep(
            A,S,Y,np.zeros(3),np.zeros(1),
            np.array([0,1,1]),np.ones(3),'Jacobi',p,flow,
            pa_per_unit=1,f_per_q=1,max_pa=100,max_q=100
        )
        self.assertEqual(status,'accepted')
        np.testing.assert_array_equal(q,[1.5,.5,.5])
        np.testing.assert_array_equal(g,[.5])
        np.testing.assert_array_equal(p,[1.,2.,4.])
        np.testing.assert_array_equal(flow,[4.])
