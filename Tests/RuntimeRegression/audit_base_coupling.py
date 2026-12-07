"""Phase 3.5-C stationary no-coarse model, not a native or transport gate.

Source: LocalAtmosphereEngine.CoupledDucts.cs (RefreshCoupledDuctRhs,
RefreshCoupledDuctFlows, RunCoupledCompressibleIterations) and the managed
CompressibleSweepPass/CompressibleSorPass in LocalAtmosphereEngine.cs.
Real arithmetic: Float32 stores, native diagonal rounding, nozzles/choke and
coarse corrections are NOT modeled. External ports may be held conditional.
"""
import argparse
import json
from pathlib import Path
import numpy as np


def need(condition, message):
    if not condition:
        raise ValueError(message)


def validate(A, S, Y, b, f0, colors, omega):
    n, k = len(b), len(f0)
    need(0 < n <= 512 and 0 < k <= 64, 'bounded dimensions')
    need(A.shape == (n,n) and S.shape == (n,k) and Y.shape == (k,k)
         and colors.shape == omega.shape == (n,), 'shape mismatch')
    need(all(np.isfinite(x).all() for x in (A,S,Y,b,f0,colors,omega)), 'nonfinite input')
    need(np.array_equal(A,A.T) and np.array_equal(Y,Y.T), 'asymmetric operator')
    off = A - np.diag(np.diag(A))
    storage = A.sum(axis=1)
    need(np.all(off <= 0) and np.all(storage > 0), 'unsupported atmospheric stencil')
    need(np.all((S == 0) | (S == 1)) and np.all(S.sum(axis=0) <= 1)
         and np.any(S), 'invalid port incidence')
    need(np.linalg.eigvalsh(Y).min() >= -1e-12 * max(1.,np.linalg.norm(Y,2)), 'non-PSD response')
    need(np.all((colors == 0) | (colors == 1)) and np.all(off[colors[:,None] == colors] == 0), 'invalid red-black partition')
    need(np.all((omega > 0) & (omega < 2)), 'invalid omega')
    np.linalg.cholesky(A + S@Y@S.T)
    return storage


def sweep_matrices(A, colors, omega, method, mask=None):
    """p' = M p + N rhs; unselected rows stay fixed."""
    n = A.shape[0]; I = np.eye(n); D = np.diag(A)
    if mask is None: mask = np.ones(n,dtype=bool)
    if method == 'Jacobi':
        N = np.diag(mask / D)
        return I-N@A, N
    need(method == 'SOR', 'unsupported sweep')
    M, N = I, np.zeros_like(A)
    for c in (0,1):
        R = np.diag((mask & (colors == c))*omega/D)
        K = I-R@A
        M, N = K@M, K@N+R
    return M,N


def lagged_map(A,S,Y,b,f0,colors,omega,method,relax):
    need(0 < relax <= 1, 'invalid lag relaxation')
    M,N = sweep_matrices(A,colors,omega,method)
    H = Y@S.T; U = -N@S; v = N@b; k = len(f0)
    T = np.block([[M,U],[relax*H@M,(1-relax)*np.eye(k)+relax*H@U]])
    c = np.concatenate((v, relax*(f0+H@v)))
    return T,c


def adaptive_relaxation(A,S,Y):
    """Conservative static impedance estimate, not a dynamic-map proof."""
    # A >= diag(row sum) for a symmetric nonnegative-face Laplacian.
    # Bound eigenvalues of Y^1/2 S^T A^-1 S Y^1/2 by trace of upper bound.
    K = (S.T / A.sum(axis=1))@S
    bound = max(0.,float(np.trace(Y@K)))
    return min(.2,1/(1+bound)),bound


def implicit_map(A,S,Y,b,f0,colors,omega,method):
    """Atmospheric nonport sweep followed by one exact unique-port block.

    B=A+SYS^T, g=b-SF0. The block is indexed by CELL, including multiple
    grilles sharing one cell. The final flow is exact, never lagged.
    """
    B = A+S@Y@S.T; g = b-S@f0; P = np.flatnonzero(S.sum(axis=1))
    M,N = sweep_matrices(A,colors,omega,method,S.sum(axis=1)==0)
    # Q embeds B_PP^-1, built by solving (not inverting the full operator).
    block = B[np.ix_(P,P)]; np.linalg.cholesky(block)
    Q = np.zeros_like(B); Q[np.ix_(P,P)] = np.linalg.solve(block,np.eye(len(P)))
    C = np.eye(len(b))-Q@B
    Mp = C@M; vp = C@N@g+Q@g
    H = Y@S.T; k = len(f0)
    T = np.block([[Mp,np.zeros((len(b),k))],[H@Mp,np.zeros((k,k))]])
    return T,np.concatenate((vp,f0+H@vp))


def spectral(T,scales,steps=(1,2,4,8,16,23,24)):
    need(np.all(np.isfinite(scales)) and np.all(scales>0), 'invalid state scales')
    W = (scales[:,None]*T)/scales[None,:]
    rho = float(np.max(np.abs(np.linalg.eigvals(T))))
    return dict(rho=rho,finitePower2Norm={str(j):float(np.linalg.norm(np.linalg.matrix_power(W,j),2)) for j in steps})


def evaluate(A,S,Y,b,f0,colors,omega,p,method,budget,pa_per_unit=1.,f_per_q=1.):
    validate(A,S,Y,b,f0,colors,omega)
    need(0 < budget <= 64 and p.shape==b.shape and np.isfinite(p).all(), 'invalid start/budget')
    B=A+S@Y@S.T; g=b-S@f0
    ref=np.linalg.solve(B,g); fr=f0+Y@S.T@ref; fs=f0+Y@S.T@p
    need(np.linalg.norm(B@ref-g,np.inf)<=1e-10*max(1.,np.linalg.norm(g,np.inf)), 'reference residual')
    energy=lambda x:float(.5*(x-ref)@B@(x-ref))
    E0=energy(p); start=np.concatenate((p,fs)); target=np.concatenate((ref,fr))
    scales=np.array([pa_per_unit]*len(p)+[1/f_per_q]*len(fs))
    # Dimensionless error norm: one characteristic pressure and flow scale each.
    normalized=np.array([1/max(1.,np.max(abs(p)),np.max(abs(ref)))]*len(p)+
                        [1/max(1.,np.max(abs(fs)),np.max(abs(fr)))]*len(fs))
    lam,bound=adaptive_relaxation(A,S,Y)
    methods={'lagged02':lagged_map(A,S,Y,b,f0,colors,omega,method,.2),
             'adaptive':lagged_map(A,S,Y,b,f0,colors,omega,method,lam),
             'implicit':implicit_map(A,S,Y,b,f0,colors,omega,method)}
    out={}
    for name,(T,c) in methods.items():
        need(np.allclose(T@target+c,target,atol=1e-9,rtol=1e-9), 'map fixed point mismatch')
        state=start.copy(); es=[]; peakp=0.; peakf=0.; increases=0; prev=E0
        # Offline only: track rejected severe states, never emulate transport commit.
        # Limits are relative to initial/reference envelope, not native safety limits.
        pcap=100*max(1.,np.max(abs(p)),np.max(abs(ref)))
        fcap=100*max(1.,np.max(abs(fs)),np.max(abs(fr)))
        stop=None
        for j in range(1,budget+1):
            trial=T@state+c
            if not np.isfinite(trial).all() or np.max(abs(trial[:len(p)]))>pcap or np.max(abs(trial[len(p):]))>fcap:
                stop=j; break
            state=trial; E=energy(state[:len(p)]); es.append(E)
            increases+=E>prev+1e-12*max(1.,E0);prev=E
            peakp=max(peakp,float(np.max(abs(state[:len(p)]))))
            peakf=max(peakf,float(np.max(abs(state[len(p):]))))
        pp=state[:len(p)]; exact=f0+Y@S.T@pp
        out[name]=dict(**spectral(T,scales),normalizedPower2Norm=spectral(T,normalized)['finitePower2Norm'],
            completed=len(es),rejectedAt=stop,energyRatio=energy(pp)/E0 if E0 else None,
            energyIncreases=int(increases),maxPressurePa=peakp*pa_per_unit,maxWorkingFlowQ=peakf/f_per_q,
            finalPressureRmsErrorPa=float(np.sqrt(np.mean((pp-ref)**2))*pa_per_unit),
            finalResidualRms=float(np.sqrt(np.mean((g-B@pp)**2))),
            finalWorkingFlowMismatchQ=float(np.max(abs(exact-state[len(p):]))/f_per_q))
    return dict(method=method,budget=budget,ports=S.shape[1],uniquePortCells=int(np.count_nonzero(S.sum(axis=1))),
                initialEnergy=E0,adaptiveLambda=lam,impedanceBound=bound,results=out)


def manufactured():
    """Fixed cases, no eligible coarse basis assumed. No live impedance escalation."""
    for name,n,ports,storage,sky,strength in [
        ('single-reservoir',4,[0],.03,.0,.1),
        ('two-ports-null',6,[0,5],.003,0.,.1),
        ('adjacent-ports',6,[2,3],.003,0.,.1),
        ('duplicate-cell',6,[0,0,5],.003,0.,.1),
        ('sky-storage',6,[0,5],.003,.8,.1),
        ('stiff-128x',6,[0,5],.003,0.,12.8),
        ('stiff-duplicate',6,[1,1,4],.003,0.,12.8),
        ('heterogeneous-storage',8,[0,3,7],.0003,.2,1.6)]:
        A=np.diag(np.linspace(storage,storage*2,n)); A[-1,-1]+=sky
        for i in range(n-1):
            w=.2+.8*((i%3)+1)/3
            A[i,i]+=w; A[i+1,i+1]+=w; A[i,i+1]-=w; A[i+1,i]-=w
        k=len(ports); S=np.zeros((n,k)); S[ports,range(k)]=1
        Y=strength*(np.eye(k)-np.ones((k,k))/k) if k>1 else np.array([[strength]])
        f0=np.linspace(-.01,.01,k) if k>1 else np.array([.01])
        p=np.linspace(2,-1,n); b=A.sum(axis=1)*p
        yield name,A,S,Y,b,f0,np.arange(n)%2,np.linspace(1.1,1.8,n),p


def conditional_from_capture(path):
    """Real 35-cell A/S/Y/F0; outside pressure fixed at INITIAL value.

    Caller must run existing frozen validators on the original run. The capture
    does not contain the other 163-cell support or actual duct-room omega.
    This is NOT the full native iteration or a one-step comparison.
    """
    from inspect_frozen_coupled import _operator,_rows
    from inspect_frozen_pressure import load
    data=load(path); snap=data['snapshots'][0]; ids=[r[0] for r in snap['duct']]; w,h=data['width'],data['height']
    need(data['error'] is None and not data['enabled'] and len(ids)==35 and snap['stage']=='initial','capture domain')
    rows=_rows(snap['duct'],ids,w,h); A,b=_operator(rows,ids,w,data['ductPhysicalFaces'])
    S=np.zeros((len(ids),len(snap['ports']))); ext=np.array(snap['portPressure'],dtype=float)
    for j,c in enumerate(snap['ports']):
        if c in ids: S[ids.index(c),j]=1; ext[j]=0.
    Y=np.array(snap['Y'],dtype=float); f0=np.array(snap['F0'],dtype=float)+Y@ext
    p=rows[:,7]; colors=np.array([(c%w+c//w)%2 for c in ids]); omega=np.full(len(ids),1.5)
    need(np.allclose(f0+Y@S.T@p,snap['exactFlow'],atol=1e-12,rtol=1e-12),'initial affine flow mismatch')
    return A,S,Y,b,f0,colors,omega,p,snap['paPerUnit'],snap['fPerQ']


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('captures',nargs='*',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); cases=[]
    for name,*data in manufactured():
        for method,budget in [('Jacobi',23),('SOR',24)]:
            cases.append(dict(case=name,scope='manufactured',**evaluate(*data,method,budget)))
    for path in args.captures:
        *data,pa,fq=conditional_from_capture(path)
        for method,budget in [('Jacobi',23),('SOR',24)]:
            cases.append(dict(case=path.parent.parent.name,scope='conditional-native-input; SOR omega assumed 1.5',**evaluate(*data,method,budget,pa,fq)))
    args.output.write_text(json.dumps(dict(schema='ao.phase35c.stationary-study.v1',nativeOneStepVerified=False,transportVerified=False,cases=cases),indent=2,allow_nan=False)+'\n',encoding='utf-8')


if __name__=='__main__':main()
