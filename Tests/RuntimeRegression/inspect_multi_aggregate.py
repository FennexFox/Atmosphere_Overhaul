"""Audit actual rounded coupled corrections on the restricted B vent fixture.

Not a full-map reference or a performance measurement. Historical traces remain
unchanged. Independently reconstruct the selected stencil, projection and
energy change from both captured pressure fields and the native affine duct map.
"""
import argparse
import json
import math
from pathlib import Path


def require(ok, why):
    if not ok:
        raise ValueError(why)


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def near(a, b):
    return finite(a) and finite(b) and math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-10)


def verify_record(rec, width, height):
    import numpy as np
    groups = rec['groups']
    require(0 < len(groups) <= 128, 'basis count')
    cells, group_of, component_groups = [], {}, {}
    for i, g in enumerate(groups):
        ids = g['cellIds']
        require(g['basisIndex'] == i and type(g['aggregate']) is int and g['aggregate'] >= 0
                and type(g['component']) is int and g['component'] > 0
                and len(ids) == g['cells'] > 0 and ids[0] == g['anchorCell'], 'basis identity')
        component_groups.setdefault(g['component'], []).append(g['aggregate'])
        for c in ids:
            require(type(c) is int and 0 < c % width < width-1 and 0 < c//width < height-1
                    and c not in group_of, 'basis cell overlap/bounds')
            cells.append(c)
            group_of[c] = i
    for aggs in component_groups.values():
        require(aggs == [0] or (len(aggs) >= 2 and min(aggs) > 0
                and aggs == sorted(set(aggs))), 'component partition IDs')
    require(len(cells) <= 4096, 'cell cap')
    ids = {c:i for i,c in enumerate(cells)}
    n, m = len(cells), len(groups)
    rows = [rec['basisRowsBefore'], rec['basisRowsAfter']]
    for r in rows:
        require(len(r) == n and all(len(x)==14 and all(finite(y) for y in x) for x in r)
                and [x[0] for x in r] == cells, 'row identity/finite')
    a, t = (np.asarray(r, dtype=np.float64) for r in rows)
    require(np.array_equal(a[:,[0,1,2,3,4,6,7,8,9]], t[:,[0,1,2,3,4,6,7,8,9]]),
            'operator changed during correction')
    require(np.all(a[:,1:3]>=0) and np.all(a[:,6:10]>=0), 'negative coefficient')
    p, q = a[:,5], t[:,5]
    require(np.array_equal(p,p.astype(np.float32).astype(float))
            and np.array_equal(q,q.astype(np.float32).astype(float)), 'not native float32')
    delta = q-p
    # Assemble the projected atmosphere matrix directly, and the full
    # residual/action without an N-by-N dense matrix.
    ca = np.zeros((m,m))
    r0 = a[:,4] + a[:,1]*(a[:,3]-p) - a[:,2]*p
    r1 = a[:,4] + a[:,1]*(a[:,3]-q) - a[:,2]*q
    bd = (a[:,1]+a[:,2])*delta
    for i,c in enumerate(cells):
        g = group_of[c]
        ca[g,g] += a[i,1]+a[i,2]
        for d,nb in enumerate((c-1,c+1,c-width,c+width)):
            w = a[i,6+d]
            if w == 0:
                continue
            j = ids.get(nb)
            if j is not None:
                require(w == a[j,6+(d^1)] and a[i,10+d] == p[j]
                        and t[i,10+d] == q[j], 'inconsistent shared face')
                h = group_of[nb]
                if h != g:
                    ca[g,g] += w
                    ca[g,h] -= w
                bd[i] += w*(delta[i]-delta[j])
            else:
                require(a[i,10+d] == t[i,10+d], 'moving fixed boundary')
                ca[g,g] += w
                bd[i] += w*delta[i]
            r0[i] += w*(a[i,10+d]-p[i])
            r1[i] += w*(t[i,10+d]-q[i])
    ports = rec['ports']
    y = np.asarray(rec['Y'], dtype=float)
    f0 = np.asarray(rec['F0'], dtype=float)
    require(y.shape == (len(ports),len(ports)) and f0.shape == (len(ports),)
            and np.all(np.isfinite(y)) and np.all(np.isfinite(f0))
            and np.allclose(y,y.T,atol=1e-10,rtol=1e-8), 'duct matrix')
    S = np.zeros((n,len(ports)))
    for k,port in enumerate(ports):
        c = port['z']*width+port['x']
        g = group_of.get(c,-1)
        require(port['group']==g, 'port membership')
        if g>=0:
            require(groups[g]['component']==port['airComponent']
                    and (groups[g]['aggregate']==0 or groups[g]['aggregate']==port['aggregate']),
                    'port basis identity')
            S[ids[c],k]=1
            require(rec['before']['portPressureUnits'][k]==p[ids[c]]
                    and rec['after']['portPressureUnits'][k]==q[ids[c]], 'port row pressure')
        else:
            require(rec['before']['portPressureUnits'][k]==rec['after']['portPressureUnits'][k],
                    'outside port changed')
    f = []
    for stage in ('before','after'):
        actual=f0+y@np.asarray(rec[stage]['portPressureUnits'])
        require(np.allclose(actual,rec[stage]['exactFlow'],rtol=1e-8,atol=1e-10), 'affine flow')
        f.append(actual)
    r0 -= S@f[0]
    r1 -= S@f[1]
    bd += S@(y@(S.T@delta))
    Z = np.zeros((n,m))
    Z[np.arange(n),[group_of[c] for c in cells]]=1
    C=ca+(Z.T@S)@y@(S.T@Z)
    require(np.allclose(C,rec['C'],rtol=1e-8,atol=1e-10), 'independent coarse matrix')
    np.linalg.cholesky(C)
    for r, stage in ((r0,'before'),(r1,'after')):
        require(np.allclose(Z.T@r,rec[stage]['projectedResidual'],rtol=1e-8,atol=1e-10),
                'independent projected residual')
    lin = math.fsum(float(x)*float(y_) for x,y_ in zip(delta,r0))
    quad = math.fsum(float(x)*float(y_) for x,y_ in zip(delta,bd))
    energy = -lin+.5*quad
    tol=64*np.finfo(float).eps*max(1.,abs(lin),abs(quad))
    status=rec['coarseOutcome']['status']
    require(status in ('Accepted','Rejected','AlreadyConverged'), 'unexpected coarse outcome')
    if status=='Accepted':
        require(energy <= tol, 'actual rounded energy ascent')
        require(np.linalg.norm(Z.T@r1)<np.linalg.norm(Z.T@r0)+1e-10,
                'projected residual increased')
    else:
        require(np.array_equal(p,q), 'rejected/converged correction wrote pressure')
    return dict(groups=m, cells=n, energyChange=energy, energyTolerance=tol, status=status,
                maxShiftPa=float(np.max(np.abs(delta))*rec['paPerUnit']))


def inspect_root(root, *, with_audit=False):
    from audit_multi_roundoff import audit_record
    def read(p):
        return json.loads(p.read_text(encoding='utf-8-sig'))
    launch=read(root/'launcher.json')
    run=read(root/'result'/'run.json')
    path=root/'result'/'matrix-trace.json'
    require(path.stat().st_size<=16*1024*1024,'trace byte cap')
    data=read(path)
    f=read(root/'result'/'fixture.json')
    require(launch.get('multiAggregate') is True and run.get('multiAggregate') is True
            and launch.get('ventTransition') is True and launch.get('matrixTrace') is True
            and launch.get('atmosphericCorrection') is True and run.get('atmosphericCorrection') is True
            and launch['solver']==run['solver']=='CoupledCoarse'
            and launch['fixture']=='B' and launch['scenario']=='Default'
            and launch['ventSchedule']=='0:0,10:1,30:0' and run['status']=='completed'
            and launch['measure']==run['measurementCompleted']==run['measurementTarget']==40
            and launch['profile']==run['profile']=='Off'
            and launch['warmup']==run['warmupTarget']==run['warmupCompleted']==0
            and run['pressureIterations']==24 and run['jacobiConfigured'] is False
            and run.get('ventTransition') is True
            and launch.get('fanSchedule')=='0:100'
            and launch.get('doorSchedule')=='0:0'
            and launch.get('grilleSchedule')==launch.get('ductSchedule')=='0:1'
            and launch.get('grillePort')=='insideA'
            and launch.get('geometryVersion')==4
            and not any(launch.get(k) for k in ('frozenPressure','frozenCoupled','temporalProbe',
                                               'jacobiSweeps','stiffnessDivisor','nativeProbe')),
            'multi-aggregate request')
    from inspect_matrix_trace import inspect
    inspect(data,'CoupledCoarse',launch['assemblyMvid'],40,run=run)
    w,h=data['width'],data['height']
    require(f['fixture']=='B' and f['geometryVersion']==4,'fixture geometry')
    ox,oz=f['originX'],f['originZ']
    bath={ (oz+z)*w+ox+x for x in range(3,6) for z in range(23,28) }
    room={ (oz+z)*w+ox+x for x in range(7,10) for z in range(23,28) }
    vent=(oz+25)*w+ox+6
    expected=[(i,s) for i in range(1,41) for s in (8,16,24)]
    records=data['corrections']
    require([(r['solve'],r['sweep']) for r in records]==expected,'full correction schedule')
    other = {frozenset((oz+z)*w+ox+x for x in range(3,10) for z in range(first,first+5))
             for first in (3,13)}
    results=[]
    audit={}
    for rec in records:
        groups=rec['groups']; k=rec['solve']
        target=next(p for p in rec['ports'] if p['z']*w+p['x']==(oz+25)*w+ox+7)
        gs=[g for g in groups if g['component']==target['airComponent']]
        actual={frozenset(g['cellIds']) for g in gs}
        opened=11<=k<=30
        want={frozenset(bath),frozenset(room),frozenset({vent})} if opened else {frozenset(room)}
        require(actual==want and len(groups)==(5 if opened else 3),
                'B vent partition/other component coverage')
        require(rec['nozzleCount']==0 and
                {frozenset(g['cellIds']) for g in groups if g not in gs}==other,
                'B other component membership/nozzle scope')
        try:
            result=verify_record(rec,w,h)
            proof=audit_record(rec,w)
        except ValueError as exc:
            raise ValueError(f"solve {k} sweep {rec['sweep']}: {exc}") from exc
        audit[(k,rec['sweep'])]=proof
        results.append(result)
    require(any(r['status']=='Accepted' for r in results[30:90]),'no accepted open-state correction')
    accepted=[v for v in audit.values() if v['status']=='Accepted']
    report={'corrections':len(results),'openRefinedCorrections':60,
            'accepted':sum(r['status']=='Accepted' for r in results),
            'rejected':sum(r['status']=='Rejected' for r in results),
            'maxEnergyChange':max(r['energyChange'] for r in results),
            'maxShiftPa':max(r['maxShiftPa'] for r in results),
            'fullStepRoundedCells':sum(v['roundedCells'] for v in accepted),
            'uniformStorageCorrections':sum(bool(v.get('uniformCells')) for v in accepted),
            'uniformStorageCells':sum(v.get('uniformCells',0) for v in accepted),
            'rawAboveLegacyLimit':sum(v['normAfter']>1e-6 for v in accepted),
            'maxRawProjectedResidual':max(v['normAfter'] for v in accepted),
            'maxComponentProjectedResidual':max(v['componentNorm'] for v in accepted),
            'maxStorageRoundoffBound':max(v['bound'] for v in accepted)}
    return (report,audit) if with_audit else report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(inspect_root(a.root),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,RuntimeError) as ex:
        p.exit(1,'FAIL: multi-aggregate: '+str(ex)+'\n')
