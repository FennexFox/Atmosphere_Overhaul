"""E1b independent restricted coupled reference; no whole-map or transport verdict."""
import argparse
import json
import math
import sys
from pathlib import Path

from inspect_frozen_pressure import COLUMNS, expected_geometry, inspect_root as inspect_isolated_root, load, require

def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)

def _array(value, shape):
    import numpy as np
    # Reject bool, strings and null rather than allowing NumPy coercion.
    def check(x):
        return all(check(v) for v in x) if isinstance(x, list) else _finite(x)
    require(isinstance(value, list) and check(value), 'nonfinite/malformed array')
    a = np.asarray(value, dtype=np.float64)
    require(a.shape == shape, 'array shape mismatch')
    return a

def _same32(a, b):
    import numpy as np
    return np.array_equal(a.astype(np.float32).view(np.uint32), b.astype(np.float32).view(np.uint32))

def _close(a, b, label, atol=1e-12, rtol=1e-10):
    import numpy as np
    require(np.allclose(a, b, rtol=rtol, atol=atol), label)

def _rows(rows, ids, width, height):
    import numpy as np
    n = len(ids)
    require(len(rows) == n and all(isinstance(row,list) and len(row)==len(COLUMNS) for row in rows),
            'row count/shape')
    require([row[0] for row in rows] == ids and all(type(row[0]) is int for row in rows), 'row membership/order')
    a = _array(rows, (n, len(COLUMNS)))
    for col in (14,15,16,17):
        require(all(type(row[col]) is int and row[col]>0 for row in rows), 'partition identity/count')
    for col in list(range(1,14))+[18,19]:
        require(np.array_equal(a[:,col], a[:,col].astype(np.float32).astype(np.float64)), 'float32 row roundtrip')
    require(all(0 < i % width < width-1 and 0 < i//width < height-1 for i in ids), 'noninterior support')
    require(np.all(a[:,1]>0) and np.all(a[:,2]>.5) and np.all(a[:,3]>0)
            and np.all(a[:,3]==a[0,3]) and np.all(a[:,4]==0), 'mask/roof/alpha/beta')
    require(np.all(a[:,14]==a[0,14]) and np.all(a[:,16]==n), 'incomplete enclosure')
    for g in np.unique(a[:,15]):
        m = a[a[:,15]==g]
        require(np.all(m[:,17]==len(m)), 'incomplete aggregate')
    return a

def _operator(a, ids, width, physical):
    import numpy as np
    n=len(ids); slot={c:i for i,c in enumerate(ids)}
    phys=_array(physical,(n,4))
    require(np.all(phys>=0) and np.all(a[:,9:13]>=0), 'negative face')
    A=np.diag(a[:,3]+a[:,4]); edges=[set() for _ in ids]
    for k,c in enumerate(ids):
        d=np.float32(0)
        for j,nb in enumerate((c-1,c+1,c-width,c+width)):
            w=a[k,9+j]
            d=np.float32(d+np.float32(w))
            if phys[k,j]:
                require(nb in slot and phys[slot[nb],j^1]==phys[k,j], 'crossing/asymmetric physical face')
            if w:
                require(nb in slot and a[slot[nb],9+(j^1)]==w,'crossing/asymmetric effective face')
                edges[k].add(slot[nb]); A[k,slot[nb]]-=w
            A[k,k]+=w
        d=np.float32(np.float32(d+np.float32(a[k,3]))+np.float32(a[k,4]))
        require(d==a[k,13],'float diagonal mismatch')
    seen={0}; queue=[0]
    while queue:
        for k in edges[queue.pop()]-seen:
            seen.add(k);queue.append(k)
    require(len(seen)==n and np.array_equal(A,A.T),'disconnected/asymmetric support')
    return A,a[:,6]+a[:,3]*a[:,5]

def _reference(B,g,p,to_solver):
    import numpy as np
    ref=np.linalg.solve(B,g); residual=g-B@p; err=p-ref
    q=np.abs(g)+np.abs(B)@np.abs(ref)
    q=np.maximum(q,1e-12*max(1.,float(q.max())))
    backward=float(np.max(np.abs(g-B@ref)/q))
    require(backward<=1e-12 and math.isfinite(backward),'reference backward error')
    return {'backwardError':backward,'signed':float(residual.sum()),
            'rms':float(np.sqrt(np.mean(residual**2))),
            'maxAbs':float(np.max(np.abs(residual))),
            'pressureErrorRmsPa':float(np.sqrt(np.mean(err**2))/to_solver),
            'energyError':float(.5*err@B@err)}

def inspect(data, iso, launch, run, fixture, run_id):
    import numpy as np
    require(data['schema']=='ao.frozen-pressure-coupled-restricted.v1' and data['runId']==run_id,
            'capture schema/run ID')
    require(launch.get('frozenCoupled') is True and run.get('frozenCoupled') is True
            and launch.get('frozenPressure') is True and run.get('frozenPressure') is True
            and launch['solver']==run['solver']=='CoupledCoarse'
            and [launch[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth')]==[12,12,9,1],
            'unsupported coupled request')
    require(data['enabled'] is False and data['error'] is None, 'capture error: '+str(data.get('error')))
    for k in ('assemblyMvid','mapId','width','height','startTick','exportTick','path','sweeps'):
        require(data[k]==iso[k], 'isolated/coupled identity mismatch: '+k)
    require(data['assemblyMvid'].lower()==run['assemblyMvid'].lower()==launch['assemblyMvid'].lower()
            and data['mapId']==run['mapId'] and data['startTick']==run['startTick']
            and data['exportTick']==run['endTick'] and run['status']=='completed'
            and run['measurementCompleted']==run['measurementTarget']==1
            and data['path']=='CoupledCoarseSor' and type(data['sweeps']) is int
            and data['sweeps']==run['pressureIterations'] and 1<=data['sweeps']<=64, 'run/dispatch/measurement mismatch')
    w,h=data['width'],data['height']; ox,oz=fixture['originX'],fixture['originZ']
    groups,expected_ports=expected_geometry(launch,fixture,w,h)
    I=sorted(c for group in groups.values() for c in group)
    D=sorted((oz+z)*w+ox+x for z in range(3,8) for x in range(3,10))
    require(len(I)==297 and len(D)==fixture['ductRoomCells']==35 and not set(I)&set(D), 'fixture support')
    ports=iso['ports']; require(sorted(ports)==expected_ports and len(ports)==2,'port identity')
    inside=[k for k,c in enumerate(ports) if c in D]; outside=[k for k,c in enumerate(ports) if c not in D]
    require(len(inside)==len(outside)==1 and not set(ports)&set(I),'port support')
    slot={c:k for k,c in enumerate(D)}
    S=np.zeros((len(D),len(ports)))
    for j,c in enumerate(ports):
        if c in slot: S[slot[c],j]+=1.
    from frozen_schedule import bind_request, snapshot_schedule, terminal_projection
    post = bind_request(data, launch)
    require(bind_request(iso, launch) == post, 'isolated/coupled schedule mismatch')
    terminal = terminal_projection(data)
    schedule = snapshot_schedule(data['sweeps'], post, terminal)
    snapshots=data['snapshots']
    require(isinstance(snapshots,list) and len(snapshots)<=18 and [(s['stage'],s['sweep']) for s in snapshots]==schedule,
            'missing/extra/reordered correction snapshots')
    fixed=[i for i in range(len(COLUMNS)) if i!=7]
    state=[]; reports=[]; baseline=None
    for i,s in enumerate(snapshots):
        ir=_rows(s['isolated'],I,w,h); dr=_rows(s['duct'],D,w,h)
        require(ir[0,14]!=dr[0,14] and not set(ir[:,15])&set(dr[:,15]), 'overlapping native partitions')
        require(s['ports']==ports,'changed port order/membership')
        Y=_array(s['Y'],(2,2)); F0=_array(s['F0'],(2,))
        _close(Y,Y.T,'duct response not symmetric')
        scale=max(1.,float(np.max(np.abs(Y))))
        require(np.linalg.eigvalsh((Y+Y.T)/2).min()>=-1e-12*scale,'duct response not PSD')
        P=_array(s['portPressure'],(2,)); F=_array(s['exactFlow'],(2,))
        working=_array(s['workingFlow'],(2,)); recorded=_array(s['recordedFlow'],(2,))
        recorded_p=_array(s['recordedPressure'],(2,))
        require(type(s['recorded']) is bool,'invalid recorded state')
        require(np.array_equal(P,P.astype(np.float32).astype(np.float64)),'port pressure not float32')
        require(_same32(P[inside],dr[[slot[ports[j]] for j in inside],7]),'internal port pressure/row mismatch')
        _close(F,F0+Y@P,'native exact affine-flow mismatch',atol=1e-12,rtol=0)
        for key in ('paPerUnit','fPerQ'):
            require(_finite(s[key]) and s[key]>0,'invalid flow scale')
        _close(s['paPerUnit']*iso['toSolver'],1.,'Pa/projection scale mismatch',atol=2e-7,rtol=0)
        if baseline is None:
            baseline=(ir[:,fixed].copy(),dr[:,fixed].copy(),Y.copy(),F0.copy(),s['paPerUnit'],s['fPerQ'])
            require(np.array_equal(ir,np.asarray(iso['before'])),'initial isolated snapshot mismatch')
            require(_same32(dr[:,7],dr[:,5]),'duct initial pressure/pn mismatch')
            require(_same32(dr[:,5],(dr[:,8].astype(np.float32)*np.float32(iso['toSolver']))),'duct stored conversion')
            AI,bi=_operator(ir,I,w,iso['physicalFaces'])
            AD,bd=_operator(dr,D,w,data['ductPhysicalFaces'])
            B=AD+S@Y@S.T
            np.linalg.cholesky(AI); np.linalg.cholesky(B)
        else:
            require(np.array_equal(ir[:,fixed],baseline[0]) and np.array_equal(dr[:,fixed],baseline[1])
                    and np.array_equal(Y,baseline[2]) and np.array_equal(F0,baseline[3])
                    and s['paPerUnit']==baseline[4] and s['fPerQ']==baseline[5], 'frozen operator changed')
        # Outside grille is observed at each stage, not solved. Its pressure
        # contributes to the conditional RHS; do not discard cross-port Y.
        external=P.copy(); external[inside]=0.
        g=bd-S@(F0+Y@external)
        pp=dr[:,7]; rr=g-B@pp
        if s['stage']=='before':
            basis=s['groups']
            require(isinstance(basis,list) and len(basis)==1 and type(basis[0]['component']) is int
                    and basis[0]['component']>0 and all(type(c) is int for c in basis[0]['cells'])
                    and sorted(basis[0]['cells'])==D, 'actual native coupled basis not complete duct room')
            Z=np.ones((len(D),1)); C=Z.T@B@Z
            _close(_array(s['coarseMatrix'],(1,1)),C,'native coarse matrix vs independent Galerkin')
            _close(_array(s['projectedResidual'],(1,)),Z.T@rr,'native projected residual vs independent residual')
        if s['stage']=='after':
            prev,pi,pd,pg,pr,pport,pwork=state[-1]
            require(prev['stage']=='before' and prev['sweep']==s['sweep'],'correction pairing')
            require(_same32(pi[:,7],ir[:,7]),'duct correction changed isolated pressure')
            require(_same32(pport[outside],P[outside]) and np.array_equal(pg,g),'outside port changed during correction')
            require(prev['recorded']==s['recorded'] and prev['recordedFlow']==s['recordedFlow']
                    and prev['recordedPressure']==s['recordedPressure'],'coarse correction changed transport recording')
            status=s['status']
            require(status in ('Accepted','AlreadyConverged'),'unexpected coarse outcome: '+str(status))
            _close(s['residualBefore'],abs(float(pr.sum())),'native correction before norm')
            _close(s['residualAfter'],abs(float(rr.sum())),'native correction after norm')
            delta=pp-pd[:,7]
            energy=float(-delta@pr+.5*delta@B@delta)
            tol=64*np.finfo(np.float64).eps*max(1.,abs(float(delta@pr)),abs(float(delta@B@delta)))
            require(energy<=tol,'material duct correction energy ascent')
            if status=='Accepted':
                relax=s['relaxation']
                require(_finite(relax) and 0<relax<=1 and _finite(s['maxShiftPa'])
                        and 0<=s['maxShiftPa']<=20000.00001,'invalid coarse shift/relaxation')
                shift=float(pr.sum()/B.sum())*relax
                _close(s['maxShiftPa'],abs(shift)*s['paPerUnit'],'native shift magnitude mismatch')
                # Native norm and independent full-row sum can differ by roundoff.
                # Compare to the actual native coarse numerator/denominator for
                # the exact one-group float application.
                native_shift=prev['projectedResidual'][0]/prev['coarseMatrix'][0][0]*relax
                require(_same32(pp,(pd[:,7]+native_shift).astype(np.float32)), 'native float group update mismatch')
                require(s['residualAfter']<s['residualBefore'],'accepted non-improving correction')
                _close(working,F,'accepted flow refresh mismatch',atol=1e-12,rtol=0)
            else:
                require(_same32(pp,pd[:,7]) and np.array_equal(working,pwork)
                        and s['residualBefore']<=1e-10,'already-converged state changed')
            reports.append({'sweep':s['sweep'],'status':status,'ductEnergyChange':energy,
                            'ductProjectedBefore':float(pr.sum()),'ductProjectedAfter':float(rr.sum()),
                            'isolatedUnchanged':True,'externalPortUnchanged':True,
                            'conditionalBefore':_reference(B,pg,pd[:,7],iso['toSolver']),
                            'conditionalAfter':_reference(B,g,pp,iso['toSolver'])})
        if s['stage']=='terminal':
            prev,pi,pd,pg,pr,pport,pwork=state[-1]
            require(prev['stage']=='postSmooth' and _same32(pport[outside],P[outside])
                    and np.array_equal(pg,g), 'terminal external boundary changed')
            require(prev['recorded']==s['recorded'] and prev['recordedFlow']==s['recordedFlow']
                    and prev['recordedPressure']==s['recordedPressure']
                    and np.array_equal(working,pwork), 'terminal changed committed flow before final refresh')
            from terminal_projection_reference import verify_terminal
            terminal_report = verify_terminal(prev,s)
        if s['stage']=='final':
            require(np.array_equal(ir,np.asarray(iso['after'])),'final isolated snapshot mismatch')
            require(s['recorded'] is True,'missing final recording')
            _close(recorded,F,'final recorded affine-flow mismatch',atol=1e-12,rtol=0)
            _close(working,F,'final working affine-flow mismatch',atol=1e-12,rtol=0)
            _close(recorded_p,P,'final recorded pressure mismatch',atol=1e-6,rtol=0)
            # Final refresh may change working flow but not pressure.
            prev,pi,pd,pg,pr,pport,pwork=state[-1]
            require(_same32(pi[:,7],ir[:,7]) and _same32(pd[:,7],pp) and _same32(pport,P),
                    'final flow refresh changed pressure')
        state.append((s,ir,dr,g,rr,P,working))
    result={'isolatedCells':len(I),'ductCells':len(D),'outsidePorts':len(outside),'snapshots':len(snapshots),
            'ductCondition2':float(np.linalg.cond(B)), 'corrections':reports,
            'initialConditional':_reference(B,state[0][3],state[0][2][:,7],iso['toSolver']),
            'finalConditional':_reference(B,state[-1][3],state[-1][2][:,7],iso['toSolver']),
            'initialOutsidePortPressure':float(state[0][5][outside[0]]),
            'finalOutsidePortPressure':float(state[-1][5][outside[0]])}
    if terminal: result['terminalProjection'] = terminal_report
    json.dumps(result,allow_nan=False)
    return result

def inspect_root(root):
    # Includes prepared replay hash and the full original isolated validator.
    inspect_isolated_root(root)
    launch=load(root/'launcher.json'); run=load(root/'result'/'run.json')
    fixture=load(root/'result'/'fixture.json'); iso=load(root/'result'/'frozen-pressure.json')
    data=load(root/'result'/'frozen-coupled.json')
    result = inspect(data,iso,launch,run,fixture,root.name)
    from frozen_schedule import post_smooth
    if post_smooth(launch):
        # Unlike the old schedule, the last correction residual is not the
        # final residual. Compare the final diagnostic to the independently
        # reconstructed conditional equation at the final pressure instead.
        evidence = load(root/'result'/'evidence.json')
        require(len(evidence['samples']) == 1, 'post-smoothing requires one final diagnostic')
        sample = evidence['samples'][0]
        group = data['snapshots'][1]['groups'][0]
        residuals = sample['finalGroupResiduals']
        require(len(residuals) == 1 and residuals[0]['component'] == group['component']
                and residuals[0]['cells'] == len(group['cells']), 'post-smoothing final group identity')
        _close(residuals[0]['signedSum'], result['finalConditional']['signed'],
               'post-smoothing final projected/cell sum', atol=1e-8, rtol=1e-9)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('root',type=Path); a=p.parse_args()
    try:
        print(json.dumps(inspect_root(a.root),indent=2,allow_nan=False))
        print('PASS: restricted coupled frozen reference and correction checks; not a full-map solve or transport verdict')
        return 0
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,ImportError,RuntimeError) as ex:
        print('FAIL: frozen coupled:',ex,file=sys.stderr); return 1

if __name__=='__main__':
    sys.exit(main())
