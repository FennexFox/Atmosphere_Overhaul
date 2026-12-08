import unittest
import numpy as np
from audit_base_coupling import (manufactured, validate, sweep_matrices, lagged_map,
                                 implicit_map, adaptive_relaxation, evaluate)


class BaseCouplingTests(unittest.TestCase):
    def setUp(self):
        _, self.A,self.S,self.Y,self.b,self.f0,self.colors,self.omega,self.p = list(manufactured())[3]

    def test_source_order_one_step(self):
        A,S,Y,b,f0,colors,omega,p = self.A,self.S,self.Y,self.b,self.f0,self.colors,self.omega,self.p
        f = f0+Y@S.T@p + .01
        rhs=b-S@f; r=np.concatenate((p,f))
        for method in ('SOR','Jacobi'):
            q=p.copy()
            if method=='Jacobi':
                q=p+(rhs-A@p)/np.diag(A)
            else:
                for color in (0,1):
                    for i in np.flatnonzero(colors==color):
                        q[i]+=omega[i]*(rhs[i]-A[i]@q)/A[i,i]
            newf=f+.2*(f0+Y@S.T@q-f)
            T,c=lagged_map(A,S,Y,b,f0,colors,omega,method,.2)
            np.testing.assert_allclose(T@r+c,np.concatenate((q,newf)),atol=1e-12)

    def test_unique_port_block_and_flow(self):
        A,S,Y,b,f0,colors,omega,p = self.A,self.S,self.Y,self.b,self.f0,self.colors,self.omega,self.p
        B=A+S@Y@S.T; g=b-S@f0; P=np.flatnonzero(S.sum(axis=1))
        self.assertEqual(len(P),2); self.assertEqual(S.shape[1],3)
        for method in ('Jacobi','SOR'):
            T,c=implicit_map(A,S,Y,b,f0,colors,omega,method)
            x=T@np.r_[p,np.ones(len(f0))*100]+c; q=x[:len(p)]
            np.testing.assert_allclose((g-B@q)[P],0,atol=1e-12)
            np.testing.assert_allclose(x[len(p):],f0+Y@S.T@q,atol=1e-12)
            self.assertLessEqual(.5*(q@B@q)-g@q,.5*(p@B@p)-g@p+1e-12)

    def test_fixed_point(self):
        for _,A,S,Y,b,f0,colors,omega,p in manufactured():
            ref=np.linalg.solve(A+S@Y@S.T,b-S@f0); x=np.r_[ref,f0+Y@S.T@ref]
            for method in ('Jacobi','SOR'):
                for T,c in (lagged_map(A,S,Y,b,f0,colors,omega,method,.2),implicit_map(A,S,Y,b,f0,colors,omega,method)):
                    np.testing.assert_allclose(T@x+c,x,atol=1e-10)

    def test_nonfinite_and_bad_colors_rejected(self):
        Y=self.Y.copy();Y[0,0]=np.nan
        with self.assertRaises(ValueError):validate(self.A,self.S,Y,self.b,self.f0,self.colors,self.omega)
        with self.assertRaises(ValueError):validate(self.A,self.S,self.Y,self.b,self.f0,np.zeros_like(self.colors),self.omega)

    def test_impedance_reduction(self):
        a,k=adaptive_relaxation(self.A,self.S,self.Y)
        aa,kk=adaptive_relaxation(self.A,self.S,128*self.Y)
        self.assertLess(aa,a);self.assertAlmostEqual(kk,128*k)

    def test_stiff_stop_and_implicit(self):
        _,*args=list(manufactured())[5]
        report=evaluate(*args,'Jacobi',23)['results']
        self.assertGreater(report['lagged02']['rho'],1)
        self.assertIsNotNone(report['lagged02']['rejectedAt'])
        self.assertLess(report['implicit']['rho'],1)
        self.assertEqual(report['implicit']['completed'],23)
        self.assertEqual(report['implicit']['energyIncreases'],0)

    def test_partial_sweep_mask(self):
        mask=self.S.sum(axis=1)==0
        for method in ('Jacobi','SOR'):
            M,N=sweep_matrices(self.A,self.colors,self.omega,method,mask)
            q=M@self.p+N@self.b
            np.testing.assert_array_equal(q[~mask],self.p[~mask])

if __name__=='__main__':unittest.main()
