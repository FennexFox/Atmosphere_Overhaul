"""Read-only comparison of bounded pressure-correction traces, not a physical pass gate."""
import argparse
import json
import math
from pathlib import Path


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def vector(value, n):
    return isinstance(value, list) and len(value) == n and all(finite(x) for x in value)


def matrix(value, n):
    return isinstance(value, list) and len(value) == n and all(vector(row, n) for row in value)


def norm(v):
    return math.sqrt(sum(x*x for x in v))


def near(a, b):
    return math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-10)


def project(y, memberships, n):
    out = [[0.0] * n for _ in range(n)]
    for i, a in enumerate(memberships):
        for j, b in enumerate(memberships):
            if a >= 0 and b >= 0:
                out[a][b] += y[i][j]
    return out


def check_state(state, n, m, y=None, f0=None):
    for key in ('portPressureUnits', 'exactFlow', 'workingFlow', 'recordedFlow', 'recordedPressureUnits'):
        if not vector(state[key], n):
            raise ValueError('invalid state vector: ' + key)
    if type(state['recorded']) is not bool:
        raise ValueError('invalid recorded flag')
    if m:
        for key in ('projectedResidual', 'groupMeanPressureUnits'):
            if not vector(state[key], m):
                raise ValueError('invalid projected state: ' + key)
    if y is not None:
        for i in range(n):
            terms = [y[i][j] * state['portPressureUnits'][j] for j in range(n)]
            expected = f0[i] + sum(terms)
            if not math.isclose(expected, state['exactFlow'][i], rel_tol=1e-8, abs_tol=1e-10 + 1e-12*(abs(f0[i])+sum(map(abs,terms)))):
                raise ValueError('exact flow does not match frozen Y/F0')


def metrics(record):
    ports, groups, y = record['ports'], record['groups'], record['Y']
    n, m = len(ports), len(groups)
    if not 0 < n <= 64 or not matrix(y, n) or not vector(record['F0'], n):
        raise ValueError('invalid port matrix')
    if not all(finite(record[k]) and record[k] > 0 for k in ('paPerUnit', 'fPerQ', 'ambientPa', 'dt')):
        raise ValueError('invalid unit scaling')
    membership = [p['group'] for p in ports]
    if any(type(i) is not int or not -1 <= i < m for i in membership):
        raise ValueError('invalid coarse membership')
    if m:
        a, d, c = (record[k] for k in ('ZtAZ', 'ZtSYSZ', 'C'))
        if not all(matrix(x, m) for x in (a,d,c)):
            raise ValueError('invalid coarse matrix')
        expected = project(y, membership, m)
        for i in range(m):
            for j in range(m):
                if not near(d[i][j], expected[i][j]) or not near(c[i][j], a[i][j] + d[i][j]):
                    raise ValueError('coarse matrix split mismatch')
    before, after = record['before'], record['after']
    for state in (before, after):
        check_state(state, n, m, y, record['F0'])
    max_flow = lambda s: max(abs(x) for x in s['exactFlow']) / record['fPerQ']
    p0, p1 = max_flow(before), max_flow(after)
    result = dict(solve=record['solve'], sweep=record['sweep'], kind=record['kind'],
                  before_flow=p0, after_flow=p1, flow_gain=p1/p0 if p0 else None,
                  residual_before=norm(before['projectedResidual']) if m else None,
                  residual_after=norm(after['projectedResidual']) if m else None,
                  port_stiffness=max((y[i][i]/p['portDiagonal'] for i,p in enumerate(ports)
                                      if finite(p['portDiagonal']) and p['portDiagonal']>0), default=None),
                  enclosure_ratios=[], enclosure_spectral_radius=None, aggregate_residual=None)
    if record['kind'] == 'legacy_enclosure':
        enclosures = record['legacyEnclosures']
        ids = [e['id'] for e in enclosures]
        if len(set(ids)) != len(ids) or any(e <= 0 for e in ids):
            raise ValueError('invalid legacy enclosure IDs')
        em = [ids.index(p['enclosure']) if p['enclosure'] in ids else -1 for p in ports]
        if any(p['enclosure'] > 0 and g < 0 for p,g in zip(ports,em)):
            raise ValueError('missing legacy enclosure')
        de = project(y, em, len(ids))
        weights = [e['weight'] for e in enclosures]
        if not vector(record['portAggregateShiftUnits'], n) or not vector(record['stageRecordedFlow'], n):
            raise ValueError('invalid legacy stage vectors')
        for i, e in enumerate(enclosures):
            if not all(finite(e[k]) for k in ('weight', 'residual', 'shiftUnits')):
                raise ValueError('invalid legacy enclosure scalar')
            if e['weight'] > 0:
                # The native shift is cast to float32, hence looser tolerance.
                if not math.isclose(e['shiftUnits'],e['residual']/e['weight'],rel_tol=2e-7,abs_tol=1e-9):
                    raise ValueError('legacy shift differs from residual/weight')
                result['enclosure_ratios'].append((e['id'], de[i][i]/e['weight']))
        # Map each projected coarse group to exactly one Legacy enclosure.
        # Only report the aggregate-stage norm when every group is represented.
        memberships = [{p['enclosure'] for p in ports if p['group'] == g} for g in range(m)]
        if memberships and all(len(ids_) == 1 and next(iter(ids_)) in ids for ids_ in memberships):
            mapped = [next(iter(ids_)) for ids_ in memberships]
            if len(set(mapped)) == m:
                result['aggregate_residual'] = norm([enclosures[ids.index(i)]['residual'] for i in mapped])
        # Idealized enclosure-only error propagation with outside ports fixed,
        # no aggregate update or local sweep. NOT the full Legacy iteration.
        if ids and all(w > 0 for w in weights):
            try:
                import numpy as np
                result['enclosure_spectral_radius'] = float(max(abs(np.linalg.eigvals(np.asarray(de)/np.asarray(weights)[:,None]))))
            except ImportError:
                pass
    return result


def validate_envelope(data, expected_mvid=None, run=None):
    if data['schema'] != 'ao.coarse-matrix-trace.v1' or data['errors'] != 0:
        raise ValueError('trace schema/error: ' + str(data.get('lastError')))
    if expected_mvid and data['assemblyMvid'].lower() != expected_mvid.lower():
        raise ValueError('MVID mismatch')
    if run is not None:
        if data['assemblyMvid'].lower() != run['assemblyMvid'].lower():
            raise ValueError('trace/run MVID mismatch')
        if any(data[k] != run[v] for k, v in (('mapId', 'mapId'), ('startTick', 'startTick'), ('exportTick', 'endTick'))):
            raise ValueError('trace measurement window mismatch')


def inspect(data, expected_mode=None, expected_mvid=None, expected_solves=None, *, run=None):
    validate_envelope(data, expected_mvid, run)
    solves, records = data['solveEnds'], data['corrections']
    if not 0 < len(solves) == data['solvesStarted'] <= data['maxSolves'] or not 0 < len(records) <= data['maxCorrections']:
        raise ValueError('empty, incomplete or out-of-range trace')
    if expected_solves is not None and len(solves) != min(expected_solves, data['maxSolves']):
        raise ValueError('unexpected captured solve count')
    allowed = {'Legacy': {'Sor','PackedSor','AdaptiveSor','Jacobi'},
               'CoupledCoarse': {'CoupledCoarseSor','CoupledCoarseJacobi'}}
    if expected_mode and any(s['path'] not in allowed[expected_mode] for s in solves):
        raise ValueError('unexpected solver dispatch')
    if [s['solve'] for s in solves] != list(range(1,len(solves)+1)):
        raise ValueError('invalid solve order')
    # Fixed coupled paths attempt a correction after every eight sweeps and
    # the final partial group. Only the declared global capture cap may truncate.
    if all(s['path'] in allowed['CoupledCoarse'] for s in solves):
        expected = [(s['solve'], i) for s in solves for i in range(1, s['sweeps'] + 1)
                    if i % 8 == 0 or i == s['sweeps']]
        if [(r['solve'], r['sweep']) for r in records] != expected[:data['maxCorrections']]:
            raise ValueError('incomplete coupled correction schedule')
        if any(r['kind'] != 'coupled_coarse' for r in records):
            raise ValueError('unexpected coupled correction kind')
    last = (0,0)
    results = []
    for r in records:
        key = r['solve'],r['sweep']
        if key <= last or not 1 <= key[0] <= len(solves) or not 1 <= key[1] <= solves[key[0]-1]['sweeps']:
            raise ValueError('invalid correction order')
        last = key
        if expected_mode == 'Legacy' and not r['kind'].startswith('legacy_') or expected_mode == 'CoupledCoarse' and r['kind'] != 'coupled_coarse':
            raise ValueError('unexpected correction kind')
        results.append(metrics(r))
    for s in solves:
        if 'final' in s:
            check_state(s['final'],len(s['final']['exactFlow']),0)
    return results


def verify_vent_records(data, fixture, commands):
    """Cross-check actual per-correction topology against the independent request."""
    errors = []
    expected = (fixture['originX']+7, fixture['originZ']+25)
    seen = set()
    for record in data['corrections']:
        solve = record['solve']
        seen.add(solve)
        ports = [p for p in record['ports'] if (p['x'],p['z']) == expected]
        cells = 31 if commands[solve] else 15
        if (len(ports) != 1 or ports[0]['airCells'] != cells or ports[0]['enclosureCells'] != cells
                or ports[0]['airOpen'] or ports[0]['group'] < 0):
            errors.append('matrix trace vent topology mismatch at solve '+str(solve))
    if seen != set(range(1,min(len(commands)-1,data['maxSolves'])+1)):
        errors.append('matrix trace vent solve coverage mismatch')
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace',type=Path)
    p.add_argument('--expect-mode',choices=('Legacy','CoupledCoarse'))
    p.add_argument('--expect-mvid')
    p.add_argument('--expect-solves',type=int)
    a=p.parse_args()
    try:
        data=json.loads(a.trace.read_text(encoding='utf-8-sig'))
        rows=inspect(data,a.expect_mode,a.expect_mvid,a.expect_solves)
        print(f"Matrix trace: {len(data['solveEnds'])} solves, {len(rows)} corrections; MVID {data['assemblyMvid']}")
        print('Paths:', ', '.join(sorted({s['path'] for s in data['solveEnds']})))
        for key in ('flow_gain','port_stiffness','enclosure_spectral_radius'):
            selected=[r for r in rows if r[key] is not None]
            if selected:
                r=max(selected,key=lambda r:r[key]); print(f"Peak {key}: {r[key]:.7g} (solve {r['solve']}, sweep {r['sweep']})")
        # Ignore roundoff-sized changes; this is evidence, not a requirement
        # that a given Legacy run must diverge.
        comparable = [r for r in rows if r['residual_before'] is not None]
        amplified = [r for r in comparable if r['residual_after'] > max(1e-6, r['residual_before'] * 1.001)]
        print(f"Projected residual amplification above noise floor: {len(amplified)}/{len(comparable)} corrections")
        legacy = [r for r in rows if r['aggregate_residual'] is not None]
        if legacy:
            stage = [r for r in legacy if r['residual_after'] > max(1e-6,r['aggregate_residual']*1.001)]
            print(f"Legacy enclosure-stage residual amplification above noise floor: {len(stage)}/{len(legacy)} corrections")
        peak=max(rows,key=lambda r:r['after_flow'])
        print(f"Peak post-correction exact standard flow: {peak['after_flow']:.7g} m^3/s (solve {peak['solve']}, sweep {peak['sweep']}; before {peak['before_flow']:.7g})")
        comparable=[r for r in rows if r['residual_after'] is not None]
        if comparable:
            peak=max(comparable,key=lambda r:r['residual_after'])
            print(f"Peak post-correction projected residual L2: {peak['residual_after']:.7g} (before {peak['residual_before']:.7g})")
        gaps=[max((abs(a-b) for a,b in zip(s['final']['exactFlow'],s['final']['recordedFlow'])),default=0)
              for s in data['solveEnds'] if 'final' in s and s['final']['recorded']]
        if gaps: print(f"Max final exact/recorded flow gap: {max(gaps):.7g} solver units")
        if not any(r['enclosure_spectral_radius'] is not None for r in rows) and any(r['kind']=='legacy_enclosure' for r in rows):
            print('WARN: enclosure-only spectral radius unavailable (NumPy or positive enclosure weights required).')
        print('PASS: matrix trace consistency only; not a stability or physical accuracy verdict.')
        return 0
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError) as ex:
        print('FAIL: matrix trace:',ex)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
