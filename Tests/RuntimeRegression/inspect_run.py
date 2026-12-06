"""Inspect a completed single-map AO regression window; not a physical pass gate."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'CoupledPressure'))
from check_diagnostics import validate as validate_coupled

PATHS = {'Legacy': {'sor', 'packedSor', 'adaptiveSor', 'jacobi'},
         'RhsOnly': {'coupledRhsSor', 'coupledRhsJacobi'},
         'CoupledCoarse': {'coupledCoarseSor', 'coupledCoarseJacobi'}}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def inspect(run, evidence, *, allow_inactive=False, allow_no_coarse=False):
    errors, warnings = [], []

    def check(condition, message):
        if not condition:
            errors.append(message)

    check(run['schema'] == 'ao.regression-window.v1', 'unsupported run schema')
    check(run['status'] == 'completed' and run['reason'] == 'target_reached', 'window did not complete')
    check(run['warmupCompleted'] == run['warmupTarget'] >= 0, 'warm-up count mismatch')
    n = run['measurementTarget']
    check(type(n) is int and n > 0 and run['measurementCompleted'] == n, 'measurement count mismatch')
    check(run['armTick'] <= run['startTick'] <= run['endTick'], 'invalid tick boundaries')
    check(run['intervalTicks'] > 0 and run['pressureIterations'] > 0, 'invalid settings')
    mode, profile = run['solver'], run['profile']
    check(mode in PATHS, 'unknown requested solver')
    if profile == 'Off':
        check(mode in ('RhsOnly', 'CoupledCoarse'), 'numerical window needs experimental mode')
        check(evidence['mapId'] == run['mapId'], 'map mismatch')
        check(evidence['startGameTick'] == run['startTick'] and evidence['exportGameTick'] == run['endTick'], 'tick mismatch')
        check(evidence['enabled'] is False, 'diagnostics not stopped')
        check(evidence['summary']['completedCoupledSolves'] == n, 'coupled solve count differs from cycle count')
        e, w = validate_coupled(evidence, fixed_sweeps=run['pressureIterations'], expected_mode=mode,
                                require_accepted=mode == 'CoupledCoarse' and not allow_no_coarse)
        errors.extend(e); warnings.extend(w)
    elif profile in ('Summary', 'Detailed'):
        check(evidence['schema'] == 'ao.native-profile.v1' and evidence['mode'] == profile, 'profile schema/mode mismatch')
        ctx, solver = evidence['context'], evidence['solver']
        check(ctx['mapId'] == run['mapId'], 'map mismatch')
        check(ctx['capturedAtGameTick'] == run['startTick'] and ctx['exportedAtGameTick'] == run['endTick'], 'tick mismatch')
        check(ctx['pressureIterations'] == run['pressureIterations'] and ctx['simulationIntervalGameTicks'] == run['intervalTicks'], 'settings mismatch')
        check(ctx['compressibleActive'] and not ctx['temporalPatchesActive'] and not ctx['globalSubcyclingActive'], 'unsupported context')
        check(not evidence['residualDiagnostic']['enabledAtReset'], 'legacy residual diagnostic enabled')
        paths = solver['pathCounts']
        check(solver['compressibleSolveCount'] == n and sum(paths.values()) == n, 'profile solve count mismatch')
        allowed = PATHS.get(mode, set())
        if allow_inactive and mode != 'Legacy':
            # R09 is a pure legacy dispatch control, not a mixed active/inactive run.
            allowed = PATHS['Legacy']
        check(all(type(v) is int and v >= 0 and (v == 0 or k in allowed) for k, v in paths.items()), 'unexpected solver dispatch')
        if mode != 'Legacy' and not allow_inactive:
            check(solver['meanSweeps'] == run['pressureIterations'] == solver['maximumSweeps'] == solver['lastSweeps'], 'unexpected sweep count')
        outcomes = solver['coupledCoarseOutcomes']
        check(outcomes['error'] == 0, 'coarse errors')
        if mode == 'CoupledCoarse' and not allow_inactive:
            iterations = run['pressureIterations']
            check(sum(outcomes.values()) == n * ((iterations + 7) // 8), 'coarse invocation count mismatch')
            if not allow_no_coarse:
                check(outcomes['accepted'] > 0, 'no accepted coarse correction')
        else:
            check(sum(outcomes.values()) == 0, 'unexpected coarse outcomes')
        events = {v['name']: v for v in evidence['events']}
        for name in ('localSimulationStep', 'solveCompressible'):
            event = events[name]
            check(event['invocations'] == n, name + ': invocation count mismatch')
            for key in ('inclusiveMean', 'median', 'p95', 'p99'):
                value = event['timingMs'][key]
                check(type(value) in (float, int) and math.isfinite(value) and value >= 0, name + ': invalid ' + key)
        warnings.append('Timing window only: compare matched repeated runs; physical response not validated.')
    else:
        errors.append('unknown profiling mode')
    return errors, warnings


def inspect_request(run, launch):
    """Bind self-consistent evidence to the independently recorded launcher request."""
    errors = []
    if launch['schema'] != 'ao.regression-launch.v1' or launch['operation'] != 'run':
        errors.append('invalid measurement launcher manifest')
    for result_key, request_key in (('solver', 'solver'), ('profile', 'profile'),
                                    ('warmupTarget', 'warmup'), ('measurementTarget', 'measure')):
        if type(run[result_key]) is not type(launch[request_key]) or run[result_key] != launch[request_key]:
            errors.append('launcher request mismatch: ' + request_key)
    if run['assemblyMvid'].lower() != launch['assemblyMvid'].lower():
        errors.append('launcher MVID mismatch')
    return errors


def inspect_fixture(directory, run, expected, *, duct_pressure=None, lobe_difference=None, launch=None):
    fixture = read_json(directory / 'fixture.json')
    errors = []
    if fixture['schema'] != 'ao.regression-fixture.v1' or fixture['fixture'] != expected:
        errors.append('fixture identity mismatch')
    regions = {'ductRoom': fixture['ductRoomCells']}
    if expected == 'C':
        regions.update(A=fixture['aCells'], B=fixture['bCells'], corridor=fixture['corridorCells'])
    if regions['ductRoom'] != 35 or any(type(x) is not int or x <= 0 for x in regions.values()):
        errors.append('invalid fixture region sizes')
    origin = (fixture['originX'], fixture['originZ'])
    if any(type(x) is not int or x < 0 for x in origin):
        errors.append('invalid fixture origin')
    ports = {'inside': (origin[0] + 7, origin[1] + 5),
             'outside': (origin[0] + 14, origin[1] + 5)}
    if launch is not None:
        if expected != launch['fixture'] or fixture['fixture'] != launch['fixture']:
            errors.append('launcher fixture mismatch')
        expected_sizes = ((launch['roomWidth'] * launch['roomHeight'],) * 2
                          + (launch['corridorLength'] * launch['corridorWidth'],)
                          if expected == 'C' else (0, 0, 0))
        if tuple(fixture[k] for k in ('aCells', 'bCells', 'corridorCells')) != expected_sizes:
            errors.append('launcher fixture geometry mismatch')
        if fixture['roomGaugePa'] != launch['ductPressurePa'] or fixture['lobePressureDifferencePa'] != launch['lobePressureDifferencePa']:
            errors.append('launcher fixture pressure mismatch')
    room = fixture['roomGaugePa']
    difference = fixture['lobePressureDifferencePa']
    if type(room) is not int or not 1 <= room <= 4000 or type(difference) is not int or not 1 <= difference <= 4000:
        errors.append('invalid initial pressure parameters')
    if duct_pressure is not None and room != duct_pressure:
        errors.append('requested duct pressure mismatch')
    if lobe_difference is not None and difference != lobe_difference:
        errors.append('requested lobe pressure difference mismatch')
    pressures = {'ductRoom':room, 'A':difference / 2, 'B':-difference / 2, 'corridor':0}
    if any(type(fixture[k]) not in (int, float) or not math.isfinite(fixture[k]) or fixture[k] != v
           for k, v in (('aGaugePa', pressures['A']), ('bGaugePa', pressures['B']), ('corridorGaugePa',0), ('outsideGaugePa',0))):
        errors.append('fixture initial pressure metadata mismatch')
    if run['profile'] != 'Off':
        return errors
    n = run['measurementTarget']
    ticks = {}
    for name, labels, label_key, numeric in (
        ('trajectory.csv', set(regions), 'region', ('meanGaugePa','minGaugePa','maxGaugePa','minTempC','maxTempC','maxWindMps')),
        ('flows.csv', {'inside','outside'}, 'port', ('standardVolumeFlow',))):
        seen = set()
        with (directory / name).open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                cycle, label = int(row['cycle']), row[label_key]
                key = cycle, label
                if key in seen or not 0 <= cycle <= n or label not in labels:
                    errors.append(name + ': duplicate/unexpected row')
                seen.add(key)
                tick = int(row['gameTick'])
                if cycle in ticks and ticks[cycle] != tick:
                    errors.append(name + ': inconsistent cycle tick')
                ticks[cycle] = tick
                if name == 'flows.csv' and label in ports and (int(row['x']), int(row['z'])) != ports[label]:
                    errors.append('grille coordinates mismatch')
                if not all(math.isfinite(float(row[k])) for k in numeric):
                    errors.append(name + ': nonfinite value')
                if name == 'trajectory.csv' and label in regions:
                    if int(row['cells']) != regions[label]: errors.append('region size mismatch')
                    if not float(row['minGaugePa']) <= float(row['meanGaugePa']) <= float(row['maxGaugePa']): errors.append('region pressure extrema mismatch')
                    if float(row['minTempC']) > float(row['maxTempC']) or float(row['maxWindMps']) < 0: errors.append('invalid temperature/wind')
                    if cycle == 0:
                        expected_pressure = pressures[label]
                        if any(abs(float(row[k]) - expected_pressure) > .1 for k in ('meanGaugePa','minGaugePa','maxGaugePa')):
                            errors.append('initial pressure mismatch')
        if seen != {(i, label) for i in range(n+1) for label in labels}:
            errors.append(name + ': missing or extra cycle/region rows')
    if set(ticks) == set(range(n + 1)):
        if (ticks[0] != run['armTick'] or ticks[n] != run['endTick']
                or ticks[1] < run['startTick']
                or any(ticks[i] <= ticks[i - 1] for i in range(1, n + 1))):
            errors.append('invalid trajectory tick boundaries/order')
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--expect-fixture', choices=('A','C'), help='require generated fixture metadata and numerical trajectories')
    p.add_argument('--expect-duct-pressure-pa', type=int, help='require the launcher duct-room gauge pressure')
    p.add_argument('--expect-lobe-pressure-difference-pa', type=int, help='require the launcher A-B pressure difference')
    p.add_argument('--expect-launcher', type=Path, help='independent measurement launcher manifest')
    p.add_argument('--expect-mvid', help='require MVID from the local build/deployment manifest')
    p.add_argument('--allow-inactive', action='store_true', help='R09 profile only: require legacy dispatch despite experimental switch')
    p.add_argument('--allow-no-coarse', action='store_true', help='documented no-eligible-region case')
    a = p.parse_args()
    if (a.expect_duct_pressure_pa is not None or a.expect_lobe_pressure_difference_pa is not None) and not (a.expect_fixture or a.expect_launcher):
        p.error('expected pressure parameters require --expect-fixture or --expect-launcher')
    try:
        run = read_json(a.directory / 'run.json')
        evidence = read_json(a.directory / 'evidence.json')
        errors, warnings = inspect(run, evidence, allow_inactive=a.allow_inactive, allow_no_coarse=a.allow_no_coarse)
        launch = read_json(a.expect_launcher) if a.expect_launcher else None
        if launch is not None:
            errors.extend(inspect_request(run, launch))
        else:
            warnings.append('No independent launcher request supplied.')
        expected_fixture = a.expect_fixture or (launch['fixture'] if launch is not None else None)
        if expected_fixture:
            errors.extend(inspect_fixture(a.directory, run, expected_fixture,
                duct_pressure=a.expect_duct_pressure_pa, lobe_difference=a.expect_lobe_pressure_difference_pa, launch=launch))
        if a.expect_mvid and run['assemblyMvid'].lower() != a.expect_mvid.lower():
            errors.append('loaded assembly MVID mismatch')
        if not a.expect_mvid:
            warnings.append('No independently expected assembly MVID supplied.')
        print(f"{run['solver']} / {run['profile']}: {run['measurementCompleted']} cycles; MVID {run['assemblyMvid']}")
        if run['status'] != 'completed':
            print('Abort reason:', run['reason'])
            detail = a.directory / 'failure.txt'
            if detail.is_file():
                print(detail.read_text(encoding='utf-8-sig'))
        if run['profile'] != 'Off':
            for event in evidence['events']:
                if event['name'] in ('localSimulationStep', 'solveCompressible'):
                    t = event['timingMs']
                    print(f"{event['name']}: mean={t['inclusiveMean']:.6g} ms median={t['median']:.6g} ms p95={t['p95']:.6g} ms p99={t['p99']:.6g} ms")
        for message in warnings: print('WARN:', message)
        for message in errors: print('FAIL:', message)
        print('FAIL' if errors else 'PASS: evidence consistency only')
        return int(bool(errors))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, AttributeError) as ex:
        print('FAIL: incomplete or malformed run:', ex)
        return 1


if __name__ == '__main__':
    sys.exit(main())
