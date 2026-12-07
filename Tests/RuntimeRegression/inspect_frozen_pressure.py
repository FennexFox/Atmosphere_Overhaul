"""Independent reference for one isolated native atmospheric enclosure, not a full map."""
import argparse
import json
import math
from pathlib import Path
import sys

COLUMNS = ('cell', 'mask', 'roof', 'alpha', 'beta', 'pn', 'rhs', 'p', 'storedPa',
           'left', 'right', 'down', 'up', 'diag32', 'enclosure', 'aggregate',
           'enclosureCount', 'aggregateCount', 'externalDivergence', 'tempC')
MAX_BYTES = 16 * 1024 * 1024
MAX_CELLS = 4096
PATHS = {'Legacy': {'Sor', 'PackedSor', 'Jacobi'},
         'RhsOnly': {'CoupledRhsSor', 'CoupledRhsJacobi'},
         'CoupledCoarse': {'CoupledCoarseSor', 'CoupledCoarseJacobi'}}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    require(path.stat().st_size <= MAX_BYTES, 'capture byte cap exceeded')
    return json.loads(path.read_text(encoding='utf-8-sig'))


def integer(value):
    return type(value) is int


def expected_geometry(launch, fixture, width, height):
    require(fixture['schema'] == 'ao.regression-fixture.v1' and fixture['fixture'] == 'C'
            and fixture.get('scenario', 'Default') == 'Default', 'fixture schema/identity')
    w, h, l, c = (launch[k] for k in ('roomWidth', 'roomHeight', 'corridorLength', 'corridorWidth'))
    ox, oz = fixture['originX'], fixture['originZ']
    require(all(integer(x) for x in (w,h,l,c,ox,oz)) and 3 <= w <= 30 and 3 <= h <= 30
            and 1 <= l <= 30 and 1 <= c <= h-2 and ox >= 0 and oz >= 0, 'fixture geometry')
    groups = {}
    for name, x, z, nx, nz in [('A',3,13,w,h), ('B',3+w+l,13,w,h),
                                ('corridor',3+w,13+(h-c)//2,l,c)]:
        require(x+ox > 0 and z+oz > 0 and x+ox+nx < width and z+oz+nz < height, 'fixture outside interior')
        groups[name] = [(oz+j)*width+ox+i for j in range(z,z+nz) for i in range(x,x+nx)]
    require([fixture[k] for k in ('aCells','bCells','corridorCells')] == [w*h,w*h,l*c], 'fixture counts')
    return groups, sorted([(oz+5)*width+ox+7,(oz+5)*width+ox+14])


def inspect(data, launch, run, fixture, run_id):
    import numpy as np
    require(data['schema'] == 'ao.frozen-pressure-isolated.v1' and data['runId'] == run_id,
            'capture schema/run identity')
    require(launch['schema'] == 'ao.regression-launch.v1' and launch['operation'] == 'run'
            and launch['fixture'] == 'C' and launch['scenario'] == 'Default'
            and launch['profile'] == 'Off' and launch['warmup'] == 0 and launch['measure'] == 1
            and launch.get('frozenPressure') is True and not launch.get('matrixTrace')
            and not launch.get('temporalProbe') and launch.get('nativeProbe','None') == 'None'
            and not launch.get('jacobiSweeps') and not launch.get('stiffnessDivisor'), 'unsupported launcher request')
    require(run['schema'] == 'ao.regression-window.v1' and run['status'] == 'completed'
            and run['reason'] == 'target_reached' and run['solver'] == launch['solver']
            and run.get('frozenPressure') is True and run['profile'] == 'Off' and run['scenario'] == 'Default'
            and run['warmupTarget'] == run['warmupCompleted'] == 0
            and run['measurementTarget'] == run['measurementCompleted'] == 1, 'run not matching completed request')
    require(data['assemblyMvid'].lower() == run['assemblyMvid'].lower() == launch['assemblyMvid'].lower()
            and data['mapId'] == run['mapId'] and data['startTick'] == run['startTick']
            and data['exportTick'] == run['endTick'], 'capture build/map/tick identity')
    require(data['enabled'] is False and data['error'] is None and data['solves'] == 1,
            'capture not complete: ' + str(data.get('error')))
    require(data['path'] in PATHS[launch['solver']] and data['sweeps'] == run['pressureIterations'], 'dispatch/sweeps')
    from frozen_schedule import bind_request
    bind_request(data, launch)
    width, height = data['width'], data['height']
    require(integer(width) and integer(height) and width >= 3 and height >= 3, 'map dimensions')
    require(data['columns'] == list(COLUMNS), 'column schema')
    for k in ('dt','acceleration','h','toSolver','ambientPa','referencePa'):
        require(type(data[k]) in (int,float) and math.isfinite(data[k]) and data[k] > 0, 'invalid ' + k)
    # All map identity fields in the prepared replay confirmation are independently checked in inspect_root.
    groups, ports = expected_geometry(launch, fixture, width, height)
    ids = sorted(i for cells in groups.values() for i in cells)
    require(0 < len(ids) <= MAX_CELLS and len(set(ids)) == len(ids), 'support size/duplicates')
    require(isinstance(data['ports'],list) and all(integer(x) for x in data['ports'])
            and sorted(data['ports']) == ports and not set(ids).intersection(ports), 'port membership')
    slot = {i:k for k,i in enumerate(ids)}
    physical = data['physicalFaces']
    require(isinstance(physical,list) and len(physical)==len(ids)
            and all(isinstance(r,list) and len(r)==4 and all(type(v) in (int,float) and math.isfinite(v) and v>=0 for v in r) for r in physical), 'physical face rows')
    for k,i in enumerate(ids):
        for d,j in enumerate((i-1,i+1,i-width,i+width)):
            if physical[k][d] != 0:
                require(j in slot and physical[slot[j]][d^1]==physical[k][d], 'crossing/asymmetric physical face')
    def decode(rows):
        require(isinstance(rows,list) and len(rows) == len(ids), 'row count')
        require(all(isinstance(r,list) and len(r) == len(COLUMNS) and
                    all(type(x) in (int,float) and math.isfinite(x) for x in r) for r in rows), 'malformed/nonfinite row')
        require([r[0] for r in rows] == ids and all(integer(r[0]) for r in rows), 'noncanonical/incorrect cell indices')
        for k in (14,15,16,17):
            require(all(integer(r[k]) and r[k]>0 for r in rows), 'invalid partition identity/count')
        x = np.array(rows,dtype=np.float64)
        require(np.all(x[:,1]>0) and np.all(x[:,2]>.5) and np.all(x[:,3]>0)
                and np.all(x[:,3]==x[0,3]) and np.all(x[:,4]==0), 'unsupported mask/roof/storage/sky')
        require(np.all(x[:,14]==x[0,14]) and np.all(x[:,16]==len(ids)), 'incomplete native enclosure')
        for agg in np.unique(x[:,15]):
            members = x[x[:,15]==agg]
            require(np.all(members[:,17]==len(members)), 'incomplete native aggregate')
        # All values originate from float32 except integer identifiers.
        for k in list(range(1,14))+[18,19]:
            require(np.all(x[:,k].astype(np.float32).astype(np.float64)==x[:,k]), 'not round-trip float32: '+COLUMNS[k])
        return x
    before, after = decode(data['before']), decode(data['after'])
    fixed = [k for k in range(len(COLUMNS)) if k != 7]
    require(np.array_equal(before[:,fixed],after[:,fixed]), 'operator/input changed between snapshots; no frozen reference')
    require(np.array_equal(before[:,7],before[:,5]), 'initial iterate differs from native pn')
    require(np.all(before[:,5] == (before[:,8].astype(np.float32)*np.float32(data['toSolver'])).astype(np.float64)),
            'stored gauge to solver conversion mismatch')
    require(np.all(before[:,9:13]>=0), 'negative face weight')
    # Assemble the real-valued mathematical operator from raw face/storage weights.
    # diag32 is a separately checked reconstruction of the managed float expression,
    # not a claim of bit-identical packed/Burst arithmetic.
    A = np.diag(before[:,3]+before[:,4]); adjacency = [set() for _ in ids]
    for k,i in enumerate(ids):
        diag = np.float32(0)
        for col,nb in zip(range(9,13),(i-1,i+1,i-width,i+width)):
            weight = before[k,col]; diag = np.float32(diag+np.float32(weight))
            A[k,k] += weight
            if weight:
                require(nb in slot, 'crossing face')
                j=slot[nb]; A[k,j] -= weight; adjacency[k].add(j)
        diag=np.float32(np.float32(diag+np.float32(before[k,3]))+np.float32(before[k,4]))
        require(diag == before[k,13], 'native float diagonal reconstruction mismatch')
    require(np.array_equal(A,A.T), 'asymmetric face operator')
    seen={0}; pending=[0]
    while pending:
        for j in adjacency[pending.pop()]-seen:
            seen.add(j); pending.append(j)
    require(len(seen)==len(ids), 'disconnected support')
    b = before[:,6]+before[:,3]*before[:,5]
    # SPD follows from symmetric nonnegative faces and strictly positive storage.
    # Cholesky additionally checks the actual assembled numeric matrix.
    np.linalg.cholesky(A)
    ref = np.linalg.solve(A,b)
    def residual(p): return b-A@p
    rr = residual(ref)
    q = np.abs(b)+np.abs(A)@np.abs(ref)
    q = np.maximum(q,1e-12*max(1.,float(q.max())))
    backward=float(np.max(np.abs(rr)/q))
    require(math.isfinite(backward) and backward <= 1e-12,'reference backward error')
    def metrics(p):
        r=residual(p); err=p-ref; signed=float(r.sum())
        scale=np.abs(b)+np.abs(A)@np.abs(p)
        scale=np.maximum(scale,1e-12*max(1.,float(scale.max())))
        return {'rms':float(np.sqrt(np.mean(r*r))), 'maxAbs':float(np.max(np.abs(r))),
                'signed':signed, 'normalizedSigned':abs(signed)/float(scale.sum()),
                'pressureErrorRmsPa':float(np.sqrt(np.mean(err*err))/data['toSolver']),
                'energyError':float(.5*err@A@err),
                'regionalSigned':{name:float(sum(r[slot[i]] for i in cells)) for name,cells in groups.items()},
                'aggregateSigned':{str(int(g)):float(r[before[:,15]==g].sum()) for g in np.unique(before[:,15])}}
    result={'cells':len(ids),'aggregates':len(np.unique(before[:,15])), 'referenceBackwardError':backward,
            'condition2':float(np.linalg.cond(A)), 'before':metrics(before[:,7]),'after':metrics(after[:,7]),
            'referenceMeanGaugePa':float(np.mean(ref)/data['toSolver'])}
    # No improvement threshold yet: these are baseline observations, not an A candidate gate.
    json.dumps(result,allow_nan=False)
    return result


def inspect_root(root):
    launch=load(root/'launcher.json'); run=load(root/'result'/'run.json')
    fixture=load(root/'result'/'fixture.json'); data=load(root/'result'/'frozen-pressure.json')
    descriptor=(root/'fixture-replay-confirmed.txt').read_text(encoding='utf-8-sig').strip().split(',')
    require(len(descriptor)==13 and descriptor[0]=='ao.fixture-base.v1' and descriptor[1]=='C'
            and descriptor[12].lower()==launch['baseSaveSha256'].lower(), 'prepared replay hash identity')
    require([int(v) for v in descriptor[2:8]]==[launch[k] for k in ('roomWidth','roomHeight','corridorLength','corridorWidth')]+[fixture['originX'],fixture['originZ']]
            and [int(v) for v in descriptor[9:12]]==[data['mapId'],data['width'],data['height']], 'prepared replay geometry/map identity')
    return inspect(data,launch,run,fixture,root.name)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('root',type=Path); args=p.parse_args()
    try:
        print(json.dumps(inspect_root(args.root),indent=2,allow_nan=False))
        print('PASS: isolated native frozen reference only; not a full-map or physics verdict')
        return 0
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,ImportError,RuntimeError) as ex:
        print('FAIL: frozen pressure:',ex,file=sys.stderr); return 1


if __name__=='__main__':
    sys.exit(main())
