"""Validate runtime atmospheric dispatch/accounting, NOT an independent physics reference."""
import argparse
import json
import math
from pathlib import Path

REASONS = {
    'eligible', 'cell_limit', 'not_interior_roofed_air', 'grille',
    'nozzle_footprint', 'coupled_basis', 'storage_or_sky', 'nonfinite_state',
    'invalid_face', 'crossing_face', 'invalid_diagonal', 'disconnected',
}
REJECTS = {'aggregate_shift_cap', 'aggregate_float_cap', 'constant_shift_cap',
           'combined_shift_cap', 'energy_or_nonfinite', 'signed_residual'}
COUPLED = {'CoupledCoarseSor', 'CoupledCoarseJacobi'}
FALLBACK = {'Sor', 'Jacobi', 'PackedSor', 'AdaptiveSor'}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def finite(x):
    return type(x) in (int, float) and math.isfinite(x)

def integer(x, lower, upper):
    return type(x) is int and lower <= x <= upper

def inspect(data, launch, run, run_id):
    require(data['schema'] == 'ao.runtime-atmospheric.v1' and data['runId'] == run_id
            and data['enabled'] is False and data['error'] is None
            and data['unfinishedSolve'] is False, 'runtime atmospheric envelope')
    require(launch.get('atmosphericCorrection') is True and run.get('atmosphericCorrection') is True
            and not launch.get('frozenPressure') and not run.get('frozenPressure')
            and not launch.get('frozenCoupled') and not run.get('frozenCoupled')
            and launch['solver'] == run['solver'] == 'CoupledCoarse'
            and launch['profile'] == run['profile'] == 'Off'
            and run['status'] == 'completed' and launch['warmup'] == run['warmupCompleted'] == 0,
            'runtime atmospheric request')
    require(data['assemblyMvid'] == run['assemblyMvid'] == launch['assemblyMvid']
            and data['mapId'] == run['mapId'], 'runtime atmospheric identity')
    count = run['measurementCompleted']
    require(integer(count, 1, 500) and count == run['measurementTarget'] == launch['measure'],
            'runtime atmospheric cycle count')
    solves = data['solves']
    require(isinstance(solves, list) and len(solves) == count, 'runtime atmospheric solve count')
    totals = dict(coupledSolves=0, fallbackSolves=0, corrections=0, accepted=0, rejected=0,
                  noEligible=0, disabled=0, limited=0, acceptedCells=0, maxShiftPa=0.)
    exclusions = {}
    for k, s in enumerate(solves, 1):
        require(type(s['solve']) is int and s['solve'] == k and integer(s['sweeps'], 1, 1000),
                'runtime atmospheric solve order/sweeps')
        cs = s['corrections']
        require(isinstance(cs, list), 'runtime correction list')
        if s['path'] in FALLBACK:
            require(not cs, 'correction on fallback path')
            totals['fallbackSolves'] += 1
            continue
        require(s['path'] in COUPLED, 'unknown runtime atmospheric path')
        require(s['path'] == ('CoupledCoarseJacobi' if run['jacobiConfigured'] else 'CoupledCoarseSor')
                and s['sweeps'] == run['pressureIterations'], 'coupled path/sweep mismatch')
        totals['coupledSolves'] += 1
        n = s['sweeps']
        schedule = list(range(8, n+1, 8))
        if not schedule or schedule[-1] != n:
            schedule.append(n)
        require(len(cs) <= 64 and [c['sweep'] for c in cs] == schedule, 'correction schedule')
        for c in cs:
            totals['corrections'] += 1
            require(type(c['sweep']) is int and
                    (c['coupledSkip'] is None or isinstance(c['coupledSkip'], str) and c['coupledSkip']),
                    'coupled skip')
            ds, rs = c['decisions'], c['regions']
            require(isinstance(ds, dict) and all(key in REASONS and integer(v,1,1000000)
                    for key,v in ds.items()) and isinstance(rs, list), 'decision accounting')
            for key, v in ds.items():
                exclusions[key] = exclusions.get(key, 0) + v
            eligible = ds.get('eligible', 0)
            if c['status'] == 'disabled':
                require(not ds and not rs, 'disabled correction wrote evidence')
                totals['disabled'] += 1
                continue
            if c['status'] == 'limit':
                require(not rs, 'partial correction on limit')
                totals['limited'] += 1
                continue
            if c['status'] == 'no_eligible':
                require(eligible == 0 and not rs, 'missing eligible correction')
                totals['noEligible'] += 1
                continue
            require(c['status'] == 'evaluated' and eligible == len(rs) > 0
                    and c['outsidePressureUnchanged'] is True, 'incomplete correction accounting')
            previous = 0
            cells = 0
            for r in rs:
                require(integer(r['enclosure'], previous+1, 1000000)
                        and integer(r['cells'], 1, 4096)
                        and integer(r['aggregates'], 1, r['cells']), 'invalid region summary')
                previous = r['enclosure']
                cells += r['cells']
                if r['status'] == 'Accepted':
                    require(r['reason'] is None and all(finite(r[v]) for v in
                            ('energyChange','signedAfter','maxShiftPa'))
                            and 0 <= r['maxShiftPa'] <= 20000, 'accepted region summary')
                    totals['accepted'] += 1
                    totals['acceptedCells'] += r['cells']
                    totals['maxShiftPa'] = max(totals['maxShiftPa'], r['maxShiftPa'])
                else:
                    require(r['status'] == 'Rejected' and r['reason'] in REJECTS
                            and not any(v in r for v in ('energyChange','signedAfter','maxShiftPa')),
                            'rejected region summary')
                    totals['rejected'] += 1
            require(cells <= 4096, 'correction cell cap')
    # The initial C Default gate demands actual application, not just dispatch.
    # Other scenarios can legitimately exclude every enclosure; report that fact.
    if launch['fixture'] == 'C' and launch.get('scenario', 'Default') == 'Default':
        require(totals['accepted'] > 0 and totals['fallbackSolves'] == 0
                and totals['disabled'] == totals['limited'] == 0, 'C Default did not exercise correction')
    if launch.get('scenario') == 'R09':
        require(totals['fallbackSolves'] == count and totals['corrections'] == 0,
                'R09 inactive fallback changed')
    totals['decisions'] = exclusions
    return totals

def inspect_root(root):
    def read(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    path = root / 'result' / 'runtime-atmospheric.json'
    require(path.stat().st_size <= 16*1024*1024, 'runtime evidence byte cap')
    return inspect(read(path), read(root/'launcher.json'), read(root/'result'/'run.json'), root.name)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(inspect_root(a.root), indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError) as ex:
        p.exit(1, 'FAIL: runtime atmospheric: '+str(ex)+'\n')
