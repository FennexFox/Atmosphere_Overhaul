import unittest

import numpy as np

from audit_c_base_coupling import (checked_system, compare_system, conditional_from_native,
    implicit_matrix, lagged_matrix, manufactured, matrix_metrics, sweep_matrices, validate_native_step)


def evidence(method='Sor'):
    # Three active cells in one line. The red halo is not a port but is read
    # by the black target after its red update. Use independently constructed
    # float32 stores, not the replay helper, to build this test fixture.
    w=20; ids=[105,106,107]; p=np.array([2.,0.,4.],dtype=np.float32)
    pn=p.copy(); Y=np.array([[.25,-.25],[-.25,.25]]); F0=[0.,0.]; f=Y@p[:2].astype(float)
    rhs=np.array([-.5,.5,0.],dtype=np.float32); om=np.float32(1.5 if method=='Sor' else 1.)
    def rows(q):
        out=[]
        for i,c in enumerate(ids):
            l,r=(int(i>0),int(i<2)); vals=[float(q[i-1]) if l else 0.,float(q[i+1]) if r else 0.,0.,0.]
            out.append([c,1.,1.,0.,float(pn[i]),0.,float(rhs[i]),float(q[i]),float(om),l,r,0.,0.,float(1+l+r)]+vals)
        return out
    q=p.copy()
    def update(i,src):
        left=src[i-1] if i else np.float32(0.)
        right=src[i+1] if i<2 else np.float32(0.)
        gs=np.float32((rhs[i]+pn[i]+left+right)/np.float32(1+int(i>0)+int(i<2)))
        return np.float32(src[i]+om*np.float32(gs-src[i])) if method=='Sor' else gs
    if method=='Sor':
        for i in (0,2,1): q[i]=update(i,q)
    else:
        for i in range(3): q[i]=update(i,p)
    def frame(k,q,flow):
        rs=rows(q); exact=Y@q[:2].astype(float)
        return dict(sweep=k,method=method,ports=ids[:2],Y=Y.tolist(),F0=F0,paPerUnit=12.,fPerQ=.1,
                    flowRelaxation=.2,workingFlow=flow.tolist(),exactFlow=exact.tolist(),recorded=False,
                    recordedFlow=[0.,0.],recordedPressure=[0.,0.],rows=rs[:2],halo=rs[2:])
    before=frame(0,p,f); after=frame(1,q,f+.2*(Y@q[:2].astype(float)-f))
    launch=dict(cBaseSweep=True,matrixTrace=True,fixture='C',scenario='Default',solver='CoupledCoarse',profile='Off',
                measure=1,warmup=0,ductPressurePa=200,lobePressureDifferencePa=200,roomWidth=12,roomHeight=12,
                corridorLength=9,corridorWidth=1,assemblyMvid='abc',fanSchedule=None,ventSchedule=None,doorSchedule=None,grilleSchedule=None,ductSchedule=None)
    if method=='Jacobi': launch['jacobiSweeps']=23
    correction=dict(stiffnessDivisor=1,skyPorts=0,nozzleCount=0,ductComponents=1,fans=[dict(command=0,spin=0)],
                    ports=[dict(x=c%w,z=c//w,open=True,floor=True) for c in ids[:2]],Y=Y.tolist(),F0=F0,paPerUnit=12.,fPerQ=.1)
    trace=dict(schema='ao.coarse-matrix-trace.v1',assemblyMvid='abc',errors=0,solvesStarted=1,width=w,height=w,
               solveEnds=[dict(path='CoupledCoarse'+method,sweeps=23 if method=='Jacobi' else 24)],corrections=[correction],
               baseSweep=dict(schema='ao.c.base-sweep.v1',before=before,after=after))
    return trace,launch


class CBaseTests(unittest.TestCase):
    def test_sor_includes_red_halo(self):
        trace,launch=evidence(); r=validate_native_step(trace,launch)
        self.assertEqual(r['replayedCells'],3)
        self.assertEqual(r['targetCells'],2)
        self.assertFalse(r['wholeMapStationaryMapEstablished'])

    def test_jacobi_replay(self):
        trace,launch=evidence('Jacobi'); r=validate_native_step(trace,launch)
        self.assertEqual(r['replayedCells'],2)

    def test_missing_halo_rejected(self):
        t,l=evidence(); t['baseSweep']['before']['halo']=[]
        with self.assertRaisesRegex(ValueError,'halo'): validate_native_step(t,l)

    def test_pressure_tamper_rejected(self):
        t,l=evidence(); t['baseSweep']['after']['rows'][0][7]+=.125
        with self.assertRaises(ValueError): validate_native_step(t,l)

    def test_relaxed_flow_and_transport_tamper_rejected(self):
        t,l=evidence(); t['baseSweep']['after']['workingFlow'][0]+=.1
        with self.assertRaisesRegex(ValueError,'relaxed flow'): validate_native_step(t,l)
        t,l=evidence(); t['baseSweep']['after']['recordedFlow'][0]=1.
        with self.assertRaisesRegex(ValueError,'recorded state'): validate_native_step(t,l)

    def test_stiffness_and_operator_tamper_rejected(self):
        t,l=evidence(); l['stiffnessDivisor']=128
        with self.assertRaisesRegex(ValueError,'request'): validate_native_step(t,l)
        t,l=evidence(); t['baseSweep']['after']['Y'][0][0]+=.1
        with self.assertRaisesRegex(ValueError,'fixed input'): validate_native_step(t,l)

    def test_stationary_matrices_vs_sequential_real_arithmetic(self):
        A=np.array([[2.,-1.],[-1.,3.]]); d=A.diagonal(); colors=np.array([0,1]); omega=np.array([1.2,1.6]); p=np.array([3.,-2.]); b=np.array([1.,2.])
        S=np.eye(2); Y=np.array([[.4,-.4],[-.4,.4]]); f=np.array([.8,-.3]); F0=np.array([.1,-.1]); lam=.2
        for method in ('Jacobi','Sor'):
            M,N=sweep_matrices(A,d,colors,omega,method); q=p.copy(); g=b-S@f
            if method=='Jacobi': q=(g-(A-np.diag(d))@p)/d
            else:
                for i in (0,1): q[i]+=omega[i]*(g[i]-A[i]@q)/d[i]
            flow=f+lam*(F0+Y@S.T@q-f)
            T=lagged_matrix(M,N,S,Y,lam); constant=np.r_[N@b,lam*(F0+Y@S.T@N@b)]
            np.testing.assert_allclose(T@np.r_[p,f]+constant,np.r_[q,flow],rtol=0,atol=1e-14)

    def test_unique_cell_block_and_singular_guard(self):
        A=np.array([[2.,-1.],[-1.,2.]]); S=np.array([[1.,1.,0.],[0.,0.,1.]])
        Y=np.array([[1.,-.3,-.7],[-.3,.8,-.5],[-.7,-.5,1.2]])
        T,B,ports=implicit_matrix(A,S,Y,np.array([0,1]),np.ones(2),'Sor')
        self.assertEqual(ports.tolist(),[0,1]); np.testing.assert_allclose(T,0.,atol=1e-14)
        with self.assertRaisesRegex(ValueError,'non-SPD'):
            implicit_matrix(np.ones((2,2)),S,np.zeros((3,3)),np.array([0,1]),np.ones(2),'Jacobi')

    def test_stiff_manufactured_no_coarse(self):
        cases=manufactured(); self.assertEqual(len(cases),12)
        self.assertTrue(all(x['implicit']['stable'] and x['implicitSampleEnergyNonincrease'] and x['coarseInvocations']==0 for x in cases))
        stiff=[x for x in cases if x['case']=='stiffCrossPort']
        self.assertTrue(all(not x['lagged']['0.2']['stable'] for x in stiff))
        self.assertTrue(all('23' in x['implicit']['powerNorm2'] for x in cases))

    def test_scaled_power_norm_not_just_spectral_radius(self):
        T=np.array([[.5,10.],[0.,.5]])
        r=matrix_metrics(T,np.ones(2)); self.assertTrue(r['stable']); self.assertGreater(r['peakSampledNorm2'],1.)
        r2=matrix_metrics(T,np.array([.01,1.])); self.assertAlmostEqual(r['rho'],r2['rho']); self.assertLess(r2['peakSampledNorm2'],r['peakSampledNorm2'])

    def test_conditional_from_native_is_not_global(self):
        t,l=evidence(); r=conditional_from_native(t,l)
        self.assertFalse(r['nativeGlobalSpectrumEstablished']); self.assertTrue(r['conditional']['stationaryConditionalOnly'])


if __name__=='__main__': unittest.main()
