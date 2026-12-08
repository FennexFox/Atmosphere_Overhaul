"""Phase 3.5-C: source-linked first sweep and small frozen conditional maps.

The measured native step includes halo dependencies; spectra hold that halo
fixed. Neither a conditional spectrum nor a manufactured result certifies a
full-map, dynamic, coarse-composed or transport iteration.
"""
import argparse
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys

import numpy as np

from audit_roundoff_history import f32
from audit_sor_arithmetic import add, round32
from inspect_frozen_pressure import load, require

# cell, mask, alpha, beta, pn, rhs, effective rhs, p, omega, L/R/D/U,
# float32 diagonal, old neighbour pressures L/R/D/U.
N_COLS = 18
RELAXATIONS = (.2, .1, .05, .02, .01)
POWERS = (1, 2, 4, 8, 16, 23, 24)


def neighbours(c, width):
    return (c - 1, c + 1, c - width, c + width)


def color(c, width):
    return (c % width + c // width) & 1


def finite_array(values, shape):
    from inspect_frozen_coupled import _array
    return _array(values, shape)


def checked_rows(frame, width, height):
    targets, halo = frame['rows'], frame['halo']
    require(isinstance(targets, list) and isinstance(halo, list) and
            0 < len(targets) <= 98 and len(targets) + len(halo) <= 256, 'C base sweep support bounds')
    groups = []
    for rows in (targets, halo):
        require(all(isinstance(r, list) and len(r) == N_COLS and type(r[0]) is int for r in rows), 'bad C row shape')
        ids = [r[0] for r in rows]
        require(ids == sorted(set(ids)), 'C row order/duplicates')
        for r in rows:
            c = r[0]
            require(0 < c % width < width - 1 and 0 < c // width < height - 1, 'C row outside interior')
            for x in r[1:]:
                f32(x)
            require(r[2] >= 0 and r[3] >= 0 and all(v >= 0 for v in r[9:13]) and
                    0 < r[8] < 2, 'invalid C row coefficients')
            require(add(*map(f32, r[9:13]), f32(r[2]), f32(r[3])) == f32(r[13]), 'C row diagonal mismatch')
        groups.append({r[0]: r for r in rows})
    t, h = groups
    require(not t.keys() & h.keys() and all(r[1] > 0 and r[13] > 0 for r in targets), 'invalid C target/halo membership')
    allrows = t | h
    expected_halo = {j for c,r in t.items() for j,w in zip(neighbours(c,width),r[9:13]) if w and j not in t}
    require(expected_halo == set(h), 'missing/extra C sweep halo')
    for c,r in allrows.items():
        for k,j in enumerate(neighbours(c,width)):
            if j in allrows:
                require(r[14+k] == allrows[j][7], 'C neighbour pressure mismatch')
                require(r[9+k] == allrows[j][9+(k^1)], 'C asymmetric face')
    return t,h


def row_update(r, neighbour_values, sor):
    if r[1] <= 0 or r[13] <= 0:
        return F(0)
    a,pn,rhs,p,om = map(f32, (r[2],r[4],r[6],r[7],r[8]))
    w = list(map(f32,r[9:13]))
    gs = round32(add(rhs,round32(a*pn),*(round32(x*y) for x,y in zip(w,neighbour_values)))/f32(r[13]))
    return add(p,round32(om*round32(gs-p))) if sor else gs


def replay_sweep(target, halo, width, method):
    """Recompute target and first-colour halo with their actual old neighbours."""
    require(method in ('Sor','Jacobi'), 'unsupported sweep method')
    rows = target | halo
    if method == 'Jacobi':
        return {c: row_update(r,list(map(f32,r[14:18])),False) for c,r in target.items()}
    red = {c:row_update(r,list(map(f32,r[14:18])),True) for c,r in rows.items() if color(c,width)==0}
    q = {c:red[c] for c in target if c in red}
    for c,r in target.items():
        if c in q: continue
        ns = [red[j] if w else F(0) for j,w in zip(neighbours(c,width),r[9:13])]
        q[c] = row_update(r,ns,True)
    # Halo colour 1 would require a second updated halo; do not claim it.
    return q | {c:red[c] for c in halo if c in red}


def validate_native_step(trace, launch):
    """Strict launcher gate for an unchanged nominal native sweep."""
    require(launch.get('cBaseSweep') is True and launch.get('matrixTrace') is True and
            launch.get('fixture') == 'C' and launch.get('scenario') == 'Default' and
            launch.get('solver') == 'CoupledCoarse' and launch.get('profile') == 'Off' and
            launch.get('measure') == 1 and launch.get('warmup') == 0 and
            launch.get('ductPressurePa') == launch.get('lobePressureDifferencePa') == 200 and
            [launch[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth')] == [12,12,9,1] and
            all(not launch.get(k) for k in ('stiffnessDivisor','frozenPressure','frozenCoupled','atmosphericCorrection',
                                            'multiAggregate','ventTransition','temporalProbe','e4Timing')) and
            launch.get('nativeProbe','None') == 'None' and not launch.get('frozenPostSmooth') and not launch.get('frozenTerminalProjection') and
            all(launch.get(k) in (None, v) for k,v in dict(fanSchedule='0:0',ventSchedule='0:0',doorSchedule='0:0',
                                                       grilleSchedule='0:1',ductSchedule='0:1').items()), 'unsupported C base sweep request')
    require(trace['schema']=='ao.coarse-matrix-trace.v1' and trace['errors']==0 and trace['solvesStarted']==1 and
            trace['assemblyMvid'].lower()==launch['assemblyMvid'].lower(), 'C trace identity/error')
    width,height = trace['width'],trace['height']
    require(type(width) is int and type(height) is int and width>=13 and height>=13, 'C map shape')
    require('jacobiSweeps' not in launch or launch['jacobiSweeps']==23, 'C Jacobi override must be 23')
    expected_sweeps = launch.get('jacobiSweeps',24)
    method = 'Jacobi' if expected_sweeps == 23 else 'Sor'
    require(expected_sweeps in (23,24) and len(trace['solveEnds'])==1 and
            trace['solveEnds'][0]['path']=='CoupledCoarse'+method and trace['solveEnds'][0]['sweeps']==expected_sweeps,
            'C native dispatch/sweep budget mismatch')
    d = trace['baseSweep']; before,after = d['before'],d['after']
    require(d['schema']=='ao.c.base-sweep.v1' and before['sweep']==0 and after['sweep']==1 and
            before['method']==after['method']==method, 'missing or reordered C sweep frames')
    for k in ('ports','Y','F0','paPerUnit','fPerQ','flowRelaxation','recorded','recordedFlow','recordedPressure'):
        require(before[k]==after[k], 'C sweep modified fixed input/recorded state: '+k)
    ports = before['ports']; Y=finite_array(before['Y'],(2,2)); F0=finite_array(before['F0'],(2,))
    require(len(ports)==2 and len(set(ports))==2 and all(type(c) is int for c in ports), 'C port identity')
    # Cross-bind port identity and response to independent existing matrix trace.
    first=trace['corrections'][0]
    require(first['stiffnessDivisor']==1 and first['skyPorts']==first['nozzleCount']==0 and first['ductComponents']==1 and
            all(f['command']==f['spin']==0 for f in first['fans']) and
            all(p['open'] and p['floor'] for p in first['ports']) and
            ports==[p['z']*width+p['x'] for p in first['ports']] and
            before['Y']==first['Y'] and before['F0']==first['F0'] and
            before['paPerUnit']==first['paPerUnit'] and before['fPerQ']==first['fPerQ'], 'C first sweep/coarse operator mismatch')
    require(np.allclose(Y,Y.T,rtol=0,atol=1e-12) and np.linalg.eigvalsh((Y+Y.T)/2).min()>=-1e-12 and
            np.max(np.abs(F0))<=1e-12 and before['flowRelaxation']==.2 and
            all(type(before[k]) in (int,float) and math.isfinite(before[k]) and before[k]>0 for k in ('paPerUnit','fPerQ')),
            'C passive response/scales')
    t,h=checked_rows(before,width,height); ta,ha=checked_rows(after,width,height)
    require(t.keys()==ta.keys() and h.keys()==ha.keys() and all(c in t for c in ports), 'C changed support')
    for c in t:
        require(any(abs(c%width-j%width)<=3 and abs(c//width-j//width)<=3 for j in ports), 'C target outside declared patch')
    allrows=t|h; nextrows=ta|ha
    for c,r in allrows.items():
        require(r[:7]==nextrows[c][:7] and r[8:14]==nextrows[c][8:14], 'C sweep operator changed')
        if method=='Jacobi': require(r[8]==1, 'C Jacobi omega')
    lag=finite_array(before['workingFlow'],(2,)); exact0=finite_array(before['exactFlow'],(2,))
    exact1=finite_array(after['exactFlow'],(2,)); lag1=finite_array(after['workingFlow'],(2,))
    for frame,rows,exact in ((before,t,exact0),(after,ta,exact1)):
        require(frame['recorded'] is False, 'C premature transport recording')
        finite_array(frame['recordedFlow'],(2,)); finite_array(frame['recordedPressure'],(2,))
        require(np.allclose(exact,F0+Y@np.array([rows[c][7] for c in ports]),rtol=1e-12,atol=1e-12), 'C affine flow mismatch')
    require(np.array_equal(lag,exact0), 'C first working flow is not initial exact flow')
    require(np.array_equal(lag1,lag+.2*(exact1-lag)), 'C relaxed flow update mismatch')
    sums={}
    for c,f in zip(ports,lag): sums[c]=sums.get(c,0.)+float(f)
    for c,r in allrows.items():
        expected = float(np.float32(r[5]-sums[c])) if c in sums else r[5]
        require(r[6]==expected,'C effective RHS mismatch')
    result=replay_sweep(t,h,width,method)
    bad=[c for c,p in result.items() if p!=f32(nextrows[c][7])]
    require(not bad,'C binary32 sweep mismatch at cells '+str(bad[:8]))
    return dict(method=method, targetCells=len(t), haloCells=len(h), replayedCells=len(result),
                binary32Mismatches=0, affineAndRelaxedFlow=True, transportRecordingUnchanged=True,
                wholeMapStationaryMapEstablished=False, stiffnessEscalation=False)


def checked_system(A,S,Y,b,F0,colors,omega,diag=None):
    A,S,Y,b,F0,colors,omega=map(np.asarray,(A,S,Y,b,F0,colors,omega))
    n=len(b); m=len(F0)
    require(0<n<=256 and 0<=m<=64 and A.shape==(n,n) and S.shape==(n,m) and Y.shape==(m,m) and
            colors.shape==omega.shape==(n,) and b.shape==(n,) and F0.shape==(m,), 'invalid conditional system shape')
    require(all(np.all(np.isfinite(x)) for x in (A,S,Y,b,F0,colors,omega)), 'nonfinite conditional system')
    require(np.allclose(A,A.T,atol=1e-12,rtol=0) and np.allclose(Y,Y.T,atol=1e-12,rtol=0), 'asymmetric system')
    off=A-np.diag(np.diag(A))
    require(np.all(off<=0) and np.all(np.diag(A)>np.sum(np.abs(off),axis=1)), 'atmospheric rows must have positive storage/boundary diagonal')
    require(np.all((S==0)|(S==1)) and np.all(S.sum(axis=0)<=1) and np.all((colors==0)|(colors==1)) and
            np.all((omega>0)&(omega<2)), 'invalid incidence/colors/omega')
    if m: require(np.linalg.eigvalsh(Y).min()>=-1e-12*max(1.,np.linalg.norm(Y,2)), 'non-PSD duct response')
    try: np.linalg.cholesky(A)
    except np.linalg.LinAlgError as ex: raise ValueError('non-SPD atmosphere') from ex
    d=np.diag(A) if diag is None else np.asarray(diag,dtype=float)
    require(d.shape==(n,) and np.all(np.isfinite(d)) and np.all(d>0), 'invalid sweep diagonal')
    # Native stored diagonal and mathematical face sum can differ by roundoff.
    # This A_sweep models the exact-real map of the float32 coefficients, not
    # the sequence of rounded stores (which is checked independently above).
    As=A+np.diag(d-np.diag(A))
    require(np.all(np.abs(d-np.diag(A))<=2e-6*np.maximum(1.,np.diag(A))), 'material diagonal discrepancy')
    return A,S,Y,b,F0,colors,omega,As,d


def sweep_matrices(As,d,colors,omega,method):
    """p' = M p + N (b - S f), fixed f throughout the complete sweep."""
    n=len(d); eye=np.eye(n)
    if method=='Jacobi':
        N=np.diag(1/d); return eye-N@As,N
    require(method=='Sor','unsupported conditional method')
    blocks=[]
    for k in (0,1):
        ii=np.flatnonzero(colors==k); sub=As[np.ix_(ii,ii)]
        require(np.allclose(sub,np.diag(np.diag(sub)),rtol=0,atol=1e-12),'same-colour atmospheric edges')
        blocks.append(np.diag(np.where(colors==k,omega/d,0.)))
    N0,N1=blocks; P0=eye-N0@As; P1=eye-N1@As
    return P1@P0,P1@N0+N1


def lagged_matrix(M,N,S,Y,lam):
    require(0<lam<=1,'bad flow relaxation')
    K=N@S; L=Y@S.T
    return np.block([[M,-K],[lam*L@M,(1-lam)*np.eye(Y.shape[0])-lam*L@K]])


def implicit_matrix(A,S,Y,colors,omega,method):
    """Offline exact unique-cell port block, after non-port smoothing.

    No pressure/flow writes. Reject a singular/ill-conditioned block rather
    than using a pseudo-inverse. This is not a proposed native guard yet.
    """
    B=A+S@Y@S.T; n=len(A); eye=np.eye(n); d=np.diag(B)
    require(np.all(d>0),'nonpositive coupled diagonal')
    try: np.linalg.cholesky(B)
    except np.linalg.LinAlgError as ex: raise ValueError('non-SPD coupled matrix') from ex
    ports=np.flatnonzero(np.any(S!=0,axis=1)); non=np.ones(n,dtype=bool); non[ports]=False
    T=eye.copy()
    if method=='Jacobi':
        T=eye-np.diag(np.where(non,1/d,0.))@B
    else:
        require(method=='Sor','unsupported implicit method')
        for k in (0,1):
            ids=np.flatnonzero(non&(colors==k)); sub=B[np.ix_(ids,ids)]
            require(np.allclose(sub,np.diag(np.diag(sub)),rtol=0,atol=1e-12),'same-colour nonport coupling')
            T=(eye-np.diag(np.where(non&(colors==k),omega/d,0.))@B)@T
    if len(ports):
        block=B[np.ix_(ports,ports)]
        require(np.linalg.cond(block)<=1e10,'ill-conditioned implicit port block')
        U=eye[:,ports]; T=(eye-U@np.linalg.solve(block,B[ports,:]))@T
    return T,B,ports


def matrix_metrics(T,scales):
    scales=np.asarray(scales,dtype=float)
    require(scales.shape==(len(T),) and np.all(np.isfinite(scales)) and np.all(scales>0),'invalid norm scales')
    scaled=scales[:,None]*T/scales[None,:]
    rho=float(np.max(np.abs(np.linalg.eigvals(scaled))))
    P=np.eye(len(T)); norms={}
    for k in range(1,max(POWERS)+1):
        P=P@scaled
        if k in POWERS: norms[str(k)]=float(np.linalg.norm(P,2))
    require(math.isfinite(rho) and all(math.isfinite(v) for v in norms.values()),'nonfinite spectral diagnostic')
    return dict(rho=rho,stable=rho<1.,powerNorm2=norms,peakSampledNorm2=max(norms.values()))


def compare_system(A,S,Y,b,F0,colors,omega,method,pa_per_unit,f_per_q,diag=None):
    A,S,Y,b,F0,colors,omega,As,d=checked_system(A,S,Y,b,F0,colors,omega,diag)
    M,N=sweep_matrices(As,d,colors,omega,method)
    T,B,ports=implicit_matrix(A,S,Y,colors,omega,method)
    pscale=np.full(len(b),pa_per_unit); scales=np.r_[pscale,np.full(len(F0),1/f_per_q)]
    lag={str(l):matrix_metrics(lagged_matrix(M,N,S,Y,l),scales) for l in RELAXATIONS}
    stable=[(l,v) for l,v in lag.items() if v['stable']]
    implicit=matrix_metrics(T,pscale)
    # Compare a deterministic nonzero error in the mathematical coupled energy.
    # This is NOT a worst-case or a native float32 energy guarantee.
    ref=np.linalg.solve(B,b-S@F0); e=np.sin(np.arange(len(b))+.5)/pa_per_unit
    def energy(x): return float(.5*x@B@x)
    energies=[energy(e)]; z=e.copy()
    for _ in range(24):
        z=T@z; energies.append(energy(z))
    require(np.isfinite(energies).all(),'nonfinite implicit manufactured energy')
    return dict(method=method,cells=len(b),grilles=len(F0),distinctPortCells=len(ports),
                mathematicalReferenceBackwardError=float(np.linalg.norm(B@ref-(b-S@F0),np.inf)),
                maxYOverPortDiagonal=float(max((Y[j,j]/d[i] for j in range(len(F0)) for i in np.flatnonzero(S[:,j])),default=0)),
                lagged=lag,bestStableTestedRelaxation=min(stable,key=lambda x:x[1]['rho'])[0] if stable else None,
                implicit=implicit,implicitSampleEnergyRatio23=energies[23]/energies[0],
                implicitSampleEnergyRatio24=energies[24]/energies[0],
                implicitSampleEnergyNonincrease=all(y<=x+1e-13*max(1.,x) for x,y in zip(energies,energies[1:])),
                normScales={'pressurePaPerUnit':pa_per_unit,'flowQPerUnit':1/f_per_q},
                coarseInvocations=0,stationaryConditionalOnly=True)


def conditional_from_native(trace,launch):
    validation=validate_native_step(trace,launch)
    frame=trace['baseSweep']['before']; width=trace['width']
    t,h=checked_rows(frame,width,trace['height']); ids=list(t); slot={c:i for i,c in enumerate(ids)}
    A=np.zeros((len(ids),len(ids))); b=np.zeros(len(ids)); d=[]; omega=[]
    for c,r in t.items():
        i=slot[c]; A[i,i]=r[2]+r[3]+sum(r[9:13]); b[i]=r[5]+r[2]*r[4]; d.append(r[13]); omega.append(r[8])
        for k,(j,w) in enumerate(zip(neighbours(c,width),r[9:13])):
            if j in slot: A[i,slot[j]]-=w
            else: b[i]+=w*r[14+k] # fixed observed external halo
    ports=frame['ports']; S=np.zeros((len(ids),len(ports)))
    for j,c in enumerate(ports): S[slot[c],j]=1
    report=compare_system(A,S,np.array(frame['Y']),b,np.array(frame['F0']),np.array([color(c,width) for c in ids]),
                          np.array(omega),frame['method'],frame['paPerUnit'],frame['fPerQ'],np.array(d))
    return dict(validation=validation,conditional=report,nativeGlobalSpectrumEstablished=False)


def manufactured():
    # All cases deliberately bypass every coarse basis. Six-cell grid, positive
    # storage, weighted atmospheric edges, exact passive response. Stiffness
    # here is synthetic only; no authorization to increase native impedance.
    n=6; colors=np.array([0,1,0,1,0,1]); A=np.diag(np.array([.04,.08,.06,.05,.07,.03]))
    for i,j,w in ((0,1,1.),(1,2,.6),(3,4,.9),(4,5,1.2),(0,3,.7),(1,4,1.1),(2,5,.8)):
        A[i,i]+=w; A[j,j]+=w; A[i,j]-=w; A[j,i]-=w
    out=[]
    cases=[('single', [1], [[.4]],0.),('commonMode',[0,5],[[.7,-.7],[-.7,.7]],0.),
           ('duplicate',[0,0,5],[[1.,-.3,-.7],[-.3,.8,-.5],[-.7,-.5,1.2]],0.),
           ('skyBoundary',[0,5],[[1.,-.4],[-.4,.8]],.5),
           ('stiffCrossPort',[0,2,5],[[60.,-40.,-20.],[-40.,70.,-30.],[-20.,-30.,50.]],0.),
           ('noPorts',[],[],0.)]
    for name,ports,y,sky in cases:
        S=np.zeros((n,len(ports)))
        for k,c in enumerate(ports): S[c,k]=1
        a=A.copy(); a[5,5]+=sky
        Y=np.array(y,dtype=float).reshape((len(ports),len(ports))); b=np.arange(n)*.01; f0=np.zeros(len(ports))
        for method in ('Jacobi','Sor'):
            result=compare_system(a,S,Y,b,f0,colors,np.array([1.2,1.4,1.1,1.5,1.3,1.2]),method,12.,.1)
            out.append(dict(case=name,**result))
    return out


def previous_conditional(root):
    """Re-use validated E1b/08i snapshot, with external port held fixed.

    Duct-room omegaMap was not captured: only Jacobi and illustrative fixed
    1.5 SOR are computed, not a native replay or full-system stability claim.
    """
    from inspect_frozen_coupled import inspect_root,_operator
    inspect_root(root)
    data=load(root/'result'/'frozen-coupled.json')
    frame=data['snapshots'][0]; rows=np.array(frame['duct'],dtype=float); ids=[int(r[0]) for r in rows]; width=data['width']
    A,b=_operator(rows,ids,width,data['ductPhysicalFaces']); ports=frame['ports']; S=np.zeros((len(ids),len(ports))); outside=np.array(frame['portPressure'],dtype=float)
    for j,c in enumerate(ports):
        if c in ids: S[ids.index(c),j]=1; outside[j]=0
    Y=np.array(frame['Y']); F0=np.array(frame['F0'])+Y@outside
    return dict(runId=data['runId'],outsidePortHeld=True,actualDuctOmegaCaptured=False,
                nativeOneStepEstablished=False,reports=[compare_system(A,S,Y,b,F0,np.array([color(c,width) for c in ids]),
                np.full(len(ids),1.5),method,frame['paPerUnit'],frame['fPerQ'],rows[:,13]) for method in ('Jacobi','Sor')])


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--native',type=Path,nargs='*',default=[])
    p.add_argument('--previous',type=Path,nargs='*',default=[]); p.add_argument('--manufactured',action='store_true')
    a=p.parse_args()
    try:
        out={'schema':'ao.c.base-coupling-audit.v1','productionAlgorithmSelected':False,'r14cAuthorized':False}
        if a.manufactured: out['manufactured']=manufactured()
        if a.previous: out['priorConditional']=[previous_conditional(x) for x in a.previous]
        if a.native:
            from inspect_matrix_trace import inspect
            out['native']=[]
            for root in a.native:
                launch=load(root/'launcher.json'); run=load(root/'result'/'run.json'); trace=load(root/'result'/'matrix-trace.json')
                require(run['status']=='completed' and run['measurementCompleted']==1,'incomplete C run')
                inspect(trace,launch['solver'],launch['assemblyMvid'],launch['measure'],run=run)
                out['native'].append(dict(runId=root.name,**conditional_from_native(trace,launch)))
        require(any(k in out for k in ('manufactured','priorConditional','native')),'no audit inputs')
        print(json.dumps(out,indent=2,allow_nan=False)); return 0
    except (OSError,ValueError,TypeError,KeyError,ArithmeticError,IndexError,np.linalg.LinAlgError) as ex:
        print('FAIL: C base coupling:',ex,file=sys.stderr); return 1


if __name__=='__main__': sys.exit(main())
