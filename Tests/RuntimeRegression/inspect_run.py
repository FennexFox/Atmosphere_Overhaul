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


def inspect(run, evidence, *, allow_inactive=False, allow_no_coarse=False,
            projected_audit=None, frozen_post_smooth=False):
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
    if profile == 'Off' and (mode == 'Legacy' or allow_inactive):
        check(evidence['schema'] == 'ao.legacy-regression.v1', 'legacy evidence schema mismatch')
        check(run['warmupTarget'] == 0, 'legacy numerical warm-up must be zero')
        check(evidence['mapId'] == run['mapId'], 'map mismatch')
        check(evidence['startGameTick'] == run['startTick'] and evidence['exportGameTick'] == run['endTick'], 'tick mismatch')
        samples = evidence['samples']
        check(type(evidence['completedSolves']) is int and evidence['completedSolves'] == n == len(samples), 'legacy solve count mismatch')
        check([s['cycle'] for s in samples] == list(range(1, n + 1)), 'legacy cycle order mismatch')
        ticks = [s['gameTick'] for s in samples]
        check(bool(ticks) and ticks[0] >= run['startTick'] and ticks[-1] == run['endTick']
              and all(a < b for a,b in zip(ticks, ticks[1:])), 'legacy solve tick mismatch')
        for s in samples:
            path, sweeps = s['path'], s['sweeps']
            check(path in ('Sor', 'PackedSor', 'AdaptiveSor', 'Jacobi'), 'unexpected legacy dispatch')
            lower = max(1, evidence['minAdaptiveSweeps'])
            upper = max(lower, evidence['maxAdaptiveSweeps'])
            check(type(sweeps) is int and (lower <= sweeps <= upper if path == 'AdaptiveSor'
                  else sweeps == run['pressureIterations']), 'unexpected legacy sweep count')
        warnings.append('Legacy trajectory only: no comparable coupled residual or exact-flow-gap diagnostic.')
    elif profile == 'Off':
        check(mode in ('RhsOnly', 'CoupledCoarse'), 'unknown numerical mode')
        check(evidence['mapId'] == run['mapId'], 'map mismatch')
        check(evidence['startGameTick'] == run['startTick'] and evidence['exportGameTick'] == run['endTick'], 'tick mismatch')
        check(evidence['enabled'] is False, 'diagnostics not stopped')
        check(evidence['summary']['completedCoupledSolves'] == n, 'coupled solve count differs from cycle count')
        e, w = validate_coupled(evidence, fixed_sweeps=run['pressureIterations'], expected_mode=mode,
                                require_accepted=mode == 'CoupledCoarse' and not allow_no_coarse,
                                projected_audit=projected_audit, frozen_post_smooth=frozen_post_smooth)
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
    if run.get('scenario', 'Default') != launch.get('scenario', 'Default'):
        errors.append('launcher scenario mismatch')
    if run.get('b06VentAffine') != launch.get('b06VentAffine'):
        errors.append('launcher B06 vent affine request mismatch')
    if run.get('b05Affine', False) != launch.get('b05Affine', False):
        errors.append('launcher B05 affine request mismatch')
    if run.get('b06R10Affine', False) != launch.get('b06R10Affine', False):
        errors.append('launcher B06 R10 affine request mismatch')
    if run.get('b06R10Aggregate', False) != launch.get('b06R10Aggregate', False):
        errors.append('launcher B06 R10 aggregate request mismatch')
    if run.get('b06R10Aggregate', False) and not run.get('b06R10Affine', False):
        errors.append('R10 aggregate outside affine request')
    if run.get('b05Zero', False) != launch.get('b05Zero', False):
        errors.append('launcher B05 zero request mismatch')
    if run.get('b05Jet', False) != launch.get('b05Jet', False):
        errors.append('launcher B05 real Jet request mismatch')
    if run.get('b05Positive', False) != launch.get('b05Positive', False):
        errors.append('launcher B05 positive request mismatch')
    if run['assemblyMvid'].lower() != launch['assemblyMvid'].lower():
        errors.append('launcher MVID mismatch')
    return errors


def inspect_fixture(directory, run, expected, *, duct_pressure=None, lobe_difference=None, launch=None, evidence=None):
    fixture = read_json(directory / 'fixture.json')
    errors = []
    if fixture['schema'] != 'ao.regression-fixture.v1' or fixture['fixture'] != expected:
        errors.append('fixture identity mismatch')
    scenario = fixture.get('scenario', 'Default')
    if scenario != run.get('scenario', 'Default') or (launch is not None and scenario != launch.get('scenario', 'Default')):
        errors.append('fixture scenario mismatch')
    if scenario != 'Default' and expected != 'C':
        errors.append('advanced scenario requires C')
    version = fixture.get('geometryVersion', 1)
    partitioned = version in (3, 4) and expected == 'B'
    dynamic = version == 4 and expected == 'B'
    regions = {'ductRoom': fixture['ductRoomCells']}
    if expected in ('B2', 'B', 'C'):
        regions['A'] = fixture['aCells']
    if expected in ('B', 'C'):
        regions['B'] = fixture['bCells']
    if expected == 'C':
        regions['corridor'] = fixture['corridorCells']
    if partitioned:
        regions['bathroom'] = fixture['bathroomCells']
    sizes = tuple(fixture[k] for k in ('aCells', 'bCells', 'corridorCells'))
    fixed_sizes = {'A': (0, 0, 0), 'B2': (35, 0, 0), 'B': (35, 15 if partitioned else 35, 0)}
    if (regions['ductRoom'] != 35 or any(type(x) is not int or x <= 0 for x in regions.values())
            or any(type(x) is not int or x < 0 for x in sizes)
            or (expected in fixed_sizes and sizes != fixed_sizes[expected])):
        errors.append('invalid fixture region sizes')
    origin = (fixture['originX'], fixture['originZ'])
    if any(type(x) is not int or x < 0 for x in origin):
        errors.append('invalid fixture origin')
    fan = (version == 2 and expected in ('B2', 'B')) or partitioned
    if type(version) is not int or version not in (1, 2, 3, 4) or (version in (2, 3, 4) and not fan):
        errors.append('unsupported fixture geometry version')
    if launch is not None and launch.get('geometryVersion', 1) != version:
        errors.append('launcher geometry version mismatch')
    if fan and (fixture.get('fanX'), fixture.get('fanZ'), fixture.get('fanDirX'), fixture.get('fanDirZ'), fixture.get('powerPolicy')) != (origin[0]+15, origin[1]+5, 1, 0, 'ideal_at_launch'):
        errors.append('fixture fan metadata mismatch')
    if partitioned and (fixture.get('bathroomCells'), fixture.get('ventX'), fixture.get('ventZ'), fixture.get('ventDirX'), fixture.get('ventDirZ'), fixture.get('ventOpenSpeedMps')) != (15, origin[0]+6, origin[1]+25, 1, 0, 10):
        errors.append('fixture interior vent metadata mismatch')
    if dynamic and tuple(fixture.get(k) for k in ('doorX','doorZ','splitX','splitZ')) != (origin[0]+2,origin[1]+5,origin[0]+13,origin[1]+10):
        errors.append('fixture dynamic topology metadata mismatch')
    ports = {'inside': (origin[0] + 7, origin[1] + 5),
             'outside': (origin[0] + (16 if fan else 14), origin[1] + 5)}
    if expected in ('B2', 'B'):
        ports['insideA'] = (origin[0] + 7, origin[1] + 15)
    if expected == 'B':
        ports['insideB'] = (origin[0] + 7, origin[1] + 25)
    if launch is not None:
        if expected != launch['fixture'] or fixture['fixture'] != launch['fixture']:
            errors.append('launcher fixture mismatch')
        expected_sizes = ((launch['roomWidth'] * launch['roomHeight'],) * 2
                          + (launch['corridorLength'] * launch['corridorWidth'],)
                          if expected == 'C' else fixed_sizes[expected])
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
    pressures = {'ductRoom':room, 'A':difference / 2, 'B':-difference / 2, 'bathroom':-difference / 2, 'corridor':0}
    if any(type(fixture[k]) not in (int, float) or not math.isfinite(fixture[k]) or fixture[k] != v
           for k, v in (('aGaugePa', pressures['A']), ('bGaugePa', pressures['B']), ('corridorGaugePa',0), ('outsideGaugePa',0))):
        errors.append('fixture initial pressure metadata mismatch')
    if run['profile'] != 'Off':
        if fan: errors.append('fan fixture requires numerical window')
        if scenario != 'Default':
            if scenario != 'R09': errors.append('advanced numerical scenario requires Profile Off')
            else:
                from inspect_advanced import verify_scenario_rows
                errors.extend(verify_scenario_rows(directory, scenario, {0:run['armTick'], run['measurementTarget']:run['endTick']}))
        return errors
    n = run['measurementTarget']
    ticks = {}
    for name, labels, label_key, numeric in (
        ('trajectory.csv', set(regions), 'region', ('meanGaugePa','minGaugePa','maxGaugePa','minTempC','maxTempC','maxWindMps')),
        ('flows.csv', set(ports), 'port', ('standardVolumeFlow',))):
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
    if launch is not None and launch.get('matrixTrace'):
        from inspect_matrix_trace import validate_envelope
        validate_envelope(read_json(directory / 'matrix-trace.json'), run=run)
    if fan:
        errors.extend(inspect_fan(directory, n, ticks, launch))
    if partitioned:
        errors.extend(inspect_vent(directory, n, ticks, launch, seed_pressure=pressures['B']))
        if launch is not None and launch.get('matrixTrace'):
            from inspect_matrix_trace import verify_vent_records
            errors.extend(verify_vent_records(read_json(directory / 'matrix-trace.json'), fixture, vent_commands(launch['ventSchedule'], n)))
    if dynamic:
        errors.extend(inspect_topology(directory, n, ticks, launch, fixture, ports))
    if scenario != 'Default':
        from inspect_advanced import verify_advanced
        errors.extend(verify_advanced(directory, run, fixture, regions, ticks, evidence))
    if run['solver'] == 'Legacy' or scenario == 'R09':
        if evidence is None:
            evidence = read_json(directory / 'evidence.json')
        if any(ticks.get(s['cycle']) != s['gameTick'] for s in evidence['samples']):
            errors.append('legacy solve/trajectory tick mismatch')
    return errors


def vent_commands(value, n):
    entries = []
    for entry in value.split(','):
        at, state = entry.split(':')
        if not at.isascii() or not at.isdecimal() or state not in ('0','1'):
            raise ValueError('invalid vent entry')
        entries.append((int(at), int(state)))
    if not entries or entries[0][0] != 0 or any(not 0 <= k < n for k,_ in entries) or any(a[0] >= b[0] for a,b in zip(entries,entries[1:])):
        raise ValueError('invalid vent schedule')
    # Cycle zero is seeded in the initial commanded topology.
    return {k: next(v for at,v in reversed(entries) if at <= max(0,k-1)) for k in range(n+1)}


def inspect_vent(directory, n, ticks, launch, seed_pressure=None):
    errors = []
    commands = None
    if launch is not None:
        try:
            commands = vent_commands(launch['ventSchedule'], n)
            if launch.get('b10ElapsedVent'):
                from audit_b10_elapsed_vent import parse_service
                from audit_b10_frame_clock import audit, parse_cycles
                clock = audit(directory.parent, elapsed=True)
                if n != 40 or clock['identity']['solver'] != 'Legacy' or launch['ventSchedule'] != '0:0,10:1,30:0':
                    raise ValueError('unexpected elapsed Legacy control')
                with (directory / 'b10-clock-cycles.csv').open(encoding='utf-8-sig', newline='') as stream:
                    cycles = parse_cycles(stream, end_tick=ticks[n], bounded=False)
                if any(ticks[c.ordinal] != c.sync_tick for c in cycles):
                    raise ValueError('elapsed control synchronization mismatch')
                with (directory / 'b10-vent-service.csv').open(encoding='utf-8-sig', newline='') as stream:
                    opened, closed = parse_service(stream, cycles)
                commands = {k: int(opened.cycle <= k < closed.cycle) for k in range(n+1)}
        except (KeyError, AttributeError, ValueError, TypeError):
            errors.append('invalid launcher vent schedule')
    seen = []
    with (directory / 'vent.csv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            k,tick,command,actual,port,bath,aggregates = (int(row[key]) for key in
                ('cycle','gameTick','commandOpen','actualOpen','portCells','bathroomCells','aggregateCount'))
            seen.append(k)
            if ticks.get(k) != tick: errors.append('vent trajectory tick mismatch')
            if command not in (0,1) or actual != command or (commands is not None and command != commands.get(k)):
                errors.append('vent command mismatch')
            if (port,bath,aggregates) != ((31,31,3) if command == 1 else (15,15,2)):
                errors.append('vent topology mismatch')
            speed,p,wind = (float(row[key]) for key in ('speedLimitMps','ventGaugePa','ventWindMps'))
            if (not all(math.isfinite(v) for v in (speed,p,wind)) or speed != 10*command or wind < 0
                    or (command == 0 and (p != 0 or wind != 0)) or abs(p) > 20000 or wind > 50):
                errors.append('invalid vent air/speed state')
            if k == 0 and command == 1 and seed_pressure is not None and abs(p-seed_pressure) > .1:
                errors.append('initial vent pressure mismatch')
    if seen != list(range(n+1)): errors.append('vent trajectory cycle order/count mismatch')
    return errors


def topology_commands(launch, n):
    if launch is None:
        raise ValueError('dynamic topology requires independent launcher manifest')
    commands = [vent_commands(launch[key], n) for key in ('doorSchedule','grilleSchedule','ductSchedule')]
    if [c[0] for c in commands] != [0,1,1] or launch['grillePort'] not in ('insideA','outside'):
        raise ValueError('invalid topology initial state or target')
    return commands


def valid_duct_partition(values, connected):
    a,o,b,c = values
    return min(values) >= 0 and a == o and b == c and ((a == b) == bool(connected))


def inspect_topology(directory, n, ticks, launch, fixture, ports):
    errors = []
    try:
        door, grille, duct = topology_commands(launch, n)
    except (KeyError, ValueError, TypeError, AttributeError):
        return ['invalid launcher dynamic topology schedule']
    target = launch['grillePort']
    seen = []
    with (directory / 'topology.csv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            k,tick,d,sealed,cells,g,connected,nodes,components = (int(row[key]) for key in (
                'cycle','gameTick','doorOpen','roomSealed','roomCells','grilleOpen','ductConnected','ductNodes','ductComponents'))
            seen.append(k)
            if ticks.get(k) != tick or (d,g,connected) != (door.get(k),grille.get(k),duct.get(k)) or row['grillePort'] != target:
                errors.append('dynamic topology command/tick mismatch')
            if sealed != 1-d or (cells <= 35 if d else cells != 35): errors.append('door connectivity mismatch')
            ids = [int(row[label+'Component']) for label in ('inside','outside','insideA','insideB')]
            if (nodes,components) != (41+connected,2-connected) or not valid_duct_partition(ids,connected):
                errors.append('duct partition mismatch')
    if seen != list(range(n+1)): errors.append('dynamic topology cycle order/count mismatch')
    with (directory / 'flows.csv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            k = int(row['cycle'])
            if row['port'] == target and grille.get(k) == 0 and abs(float(row['standardVolumeFlow'])) > 1e-9:
                errors.append('closed grille has nonzero flow')
    if launch.get('matrixTrace'):
        trace = read_json(directory / 'matrix-trace.json')
        seen = set()
        for rec in trace['corrections']:
            k = rec['solve']; seen.add(k)
            lookup = {(p['x'],p['z']): p for p in rec['ports']}
            if len(rec['ports']) != 4 or set(lookup) != set(ports.values()) or k not in door:
                errors.append('matrix topology ports/solve mismatch'); continue
            ip,op,ap,bp = [lookup[ports[label]] for label in ('inside','outside','insideA','insideB')]
            if (bool(ip['airOpen']) != bool(door[k]) or (ip['group'] < 0) != bool(door[k])
                    or (ip['airComponent'] == op['airComponent']) != bool(door[k])):
                errors.append('matrix door membership mismatch')
            if (rec['ductNodes'],rec['ductComponents']) != (41+duct[k],2-duct[k]) or not valid_duct_partition(
                    [p['ductComponent'] for p in (ip,op,ap,bp)],duct[k]):
                errors.append('matrix duct partition mismatch')
            for label,coords in ports.items():
                expected = int(label != target or grille[k])
                p = lookup[coords]
                if p['opening'] != expected or p['open'] != bool(expected): errors.append('matrix grille opening mismatch')
                if not expected:
                    i = rec['ports'].index(p)
                    if abs(rec['F0'][i]) > 1e-9 or any(abs(v)>1e-9 for v in rec['Y'][i]) or any(abs(r[i])>1e-9 for r in rec['Y']):
                        errors.append('closed grille has nonzero response')
        if seen != set(range(1,min(n,trace['maxSolves'])+1)):
            errors.append('matrix dynamic topology solve coverage mismatch')
    return errors


def inspect_fan(directory, n, ticks, launch):
    errors = []
    commands = None
    if launch is not None:
        try:
            entries = [tuple(map(int, x.split(':'))) for x in launch['fanSchedule'].split(',')]
            if not entries or entries[0][0] != 0 or any(not 0 <= k < n or not 0 <= v <= 100 for k,v in entries) or any(a[0] >= b[0] for a,b in zip(entries, entries[1:])):
                raise ValueError('invalid schedule')
            commands = {k: next(v for at,v in reversed(entries) if at <= k-1) for k in range(1,n+1)}
            commands[0] = 0
        except (ValueError, KeyError, AttributeError, TypeError, IndexError, StopIteration):
            errors.append('invalid launcher fan schedule')
    seen = []
    previous_spin = 0.0
    with (directory / 'fan.csv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            k, tick, command = (int(row[key]) for key in ('cycle','gameTick','commandPercent'))
            seen.append(k)
            if tick != ticks.get(k): errors.append('fan trajectory tick mismatch')
            if not 0 <= command <= 100 or (commands is not None and command != commands.get(k)):
                errors.append('fan command mismatch')
            speed, spin, head, flow, chain, watts = (float(row[key]) for key in ('sampledSpeed','spinFraction','fanHeadPa','fanFlowM3s','chainStandardFlow','fanWatts'))
            if not all(math.isfinite(v) for v in (speed,spin,head,flow,chain,watts)):
                errors.append('nonfinite fan state')
            if not 0 <= spin <= 1 or not 0 <= speed <= 1 or abs(speed - command/100) > 1e-6 or head < 0 or watts < 0:
                errors.append('invalid fan sampled state')
            if k == 0 and any(v != 0 for v in (command,speed,spin,head,flow,chain,watts)):
                errors.append('nonzero initial fan seed')
            if k > 0 and not min(previous_spin,speed)-1e-6 <= spin <= max(previous_spin,speed)+1e-6:
                errors.append('fan spin response inconsistent with command')
            previous_spin = spin
    if seen != list(range(n+1)): errors.append('fan trajectory cycle order/count mismatch')
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--expect-fixture', choices=('A','B2','B','C'), help='require generated fixture metadata and numerical trajectories')
    p.add_argument('--expect-duct-pressure-pa', type=int, help='require the launcher duct-room gauge pressure')
    p.add_argument('--expect-lobe-pressure-difference-pa', type=int, help='require the launcher A-B pressure difference')
    p.add_argument('--expect-launcher', type=Path, help='independent measurement launcher manifest')
    p.add_argument('--expect-mvid', help='require MVID from the local build/deployment manifest')
    p.add_argument('--allow-inactive', action='store_true', help='R09: require legacy dispatch despite experimental switch')
    p.add_argument('--allow-no-coarse', action='store_true', help='documented no-eligible-region case')
    a = p.parse_args()
    if (a.expect_duct_pressure_pa is not None or a.expect_lobe_pressure_difference_pa is not None) and not (a.expect_fixture or a.expect_launcher):
        p.error('expected pressure parameters require --expect-fixture or --expect-launcher')
    try:
        run = read_json(a.directory / 'run.json')
        evidence = read_json(a.directory / 'evidence.json')
        launch = read_json(a.expect_launcher) if a.expect_launcher else None
        scenario = launch.get('scenario', 'Default') if launch is not None else run.get('scenario', 'Default')
        # A raw refined-basis residual may exceed the historical empirical
        # limit ONLY when every correction is independently audited and the
        # original launcher is bound to this result directory.
        projected_audit = None
        audit_errors = []
        if run.get('multiAggregate', False) or (launch is not None and launch.get('multiAggregate', False)):
            try:
                if (launch is None or a.expect_launcher.resolve() !=
                        (a.directory.parent / 'launcher.json').resolve()
                        or a.directory.resolve() != (a.directory.parent / 'result').resolve()):
                    raise ValueError('Multi-aggregate requires original run-root launcher/result')
                from inspect_multi_regression import inspect_root as inspect_multi
                report, projected_audit = inspect_multi(a.directory.parent, with_audit=True)
                print('Multi-aggregate:', json.dumps(report, allow_nan=False))
            except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError, ImportError, RuntimeError) as ex:
                projected_audit = None
                audit_errors.append('Multi-aggregate: ' + str(ex))
        from frozen_schedule import post_smooth
        post = launch is not None and post_smooth(launch)
        if post and not (launch.get('frozenCoupled') is True and launch.get('atmosphericCorrection') is True
                         and run.get('frozenCoupled') is True and run.get('atmosphericCorrection') is True):
            audit_errors.append('Invalid frozen post-smoothing request')
        errors, warnings = inspect(run, evidence, allow_inactive=a.allow_inactive or scenario == 'R09',
                                  allow_no_coarse=a.allow_no_coarse or scenario in ('R11Open','R12Inlet','R12Outlet','R12Zero'),
                                  projected_audit=projected_audit, frozen_post_smooth=post)
        errors.extend(audit_errors)
        if run.get('temporalProbe', False) or (launch is not None and launch.get('temporalProbe', False)):
            if launch is None:
                errors.append('Temporal probe requires independent launcher request')
            else:
                from inspect_temporal import inspect_temporal
                errors.extend(inspect_temporal(run, launch, read_json(a.directory / 'simulation-observation.json'),
                                               read_json(a.directory / 'fixture.json')))
        if run.get('frozenPressure', False) or (launch is not None and launch.get('frozenPressure', False)):
            if launch is None or not launch.get('frozenPressure') or not run.get('frozenPressure'):
                errors.append('Frozen pressure requires matching independent launcher request')
            else:
                from inspect_frozen_pressure import inspect_root
                try:
                    if a.expect_launcher.resolve().parent != a.directory.resolve().parent:
                        raise ValueError('Frozen capture requires original run-root launcher')
                    print('Frozen pressure reference:', json.dumps(inspect_root(a.directory.parent), allow_nan=False))
                except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError, ImportError, RuntimeError) as ex:
                    errors.append('Frozen pressure reference: ' + str(ex))
        if run.get('frozenCoupled', False) or (launch is not None and launch.get('frozenCoupled', False)):
            if launch is None or launch.get('frozenCoupled') is not True or run.get('frozenCoupled') is not True:
                errors.append('Frozen coupled requires matching independent launcher request')
            else:
                from inspect_frozen_coupled import inspect_root as inspect_coupled_root
                try:
                    if a.expect_launcher.resolve().parent != a.directory.resolve().parent:
                        raise ValueError('Frozen coupled requires original run-root launcher')
                    print('Frozen coupled reference:', json.dumps(inspect_coupled_root(a.directory.parent), allow_nan=False))
                except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError, ImportError, RuntimeError) as ex:
                    errors.append('Frozen coupled reference: ' + str(ex))
        if launch is not None:
            errors.extend(inspect_request(run, launch))
            if run.get('atmosphericCorrection', False) or launch.get('atmosphericCorrection', False):
                try:
                    if a.expect_launcher.resolve().parent != a.directory.resolve().parent:
                        raise ValueError('Atmospheric correction requires original run-root launcher')
                    if run.get('frozenCoupled', False) or launch.get('frozenCoupled', False):
                        from inspect_atmospheric_correction import inspect_root as inspect_atmospheric_root
                    else:
                        from inspect_runtime_atmospheric import inspect_root as inspect_atmospheric_root
                    print('Atmospheric correction:', json.dumps(inspect_atmospheric_root(a.directory.parent), allow_nan=False))
                    if post:
                        from audit_schedule_native import replay_native
                        root = a.directory.parent
                        count = replay_native(read_json(root/'result'/'frozen-pressure.json'), False,
                                              read_json(root/'result'/'frozen-coupled.json'))
                        print('Post-smoothing native cells replayed:', count)
                except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError, ImportError, RuntimeError) as ex:
                    errors.append('Atmospheric correction: ' + str(ex))
            elif (a.directory / 'runtime-atmospheric.json').exists():
                errors.append('Unexpected runtime atmospheric evidence without request')
            if run.get('ventTransition', False) or launch.get('ventTransition', False):
                try:
                    from inspect_vent_transition import inspect_root as inspect_vent_root
                    if a.expect_launcher.resolve().parent != a.directory.resolve().parent:
                        raise ValueError('Vent transition requires original run-root launcher')
                    print('Vent transition:', json.dumps(inspect_vent_root(a.directory.parent), allow_nan=False))
                except (OSError, ValueError, KeyError, TypeError, ArithmeticError, IndexError, ImportError, RuntimeError) as ex:
                    errors.append('Vent transition: ' + str(ex))
            elif (a.directory / 'vent-transition.json').exists():
                errors.append('Unexpected vent transition evidence without request')
            if launch.get('matrixTrace'):
                from inspect_matrix_trace import inspect as inspect_matrix
                inspect_matrix(read_json(a.directory / 'matrix-trace.json'),
                               launch['solver'], launch['assemblyMvid'], launch['measure'], run=run)
                trace = read_json(a.directory / 'matrix-trace.json')
                if launch.get('cBaseSweep') is True:
                    from audit_c_base_coupling import validate_native_step
                    print('C base sweep:', json.dumps(validate_native_step(trace, launch), allow_nan=False))
                elif 'baseSweep' in trace:
                    errors.append('Unexpected C base sweep without request')
            elif launch.get('cBaseSweep'):
                errors.append('C base sweep requires matrix trace')
            if launch.get('guardedPortBlock') is True:
                from inspect_guarded_port import inspect_root as inspect_guarded
                if a.expect_launcher.resolve() != (a.directory.parent / 'launcher.json').resolve():
                    errors.append('Guarded port proof requires original run-root launcher')
                else:
                    print('Guarded port block:', json.dumps(inspect_guarded(a.directory.parent), allow_nan=False))
            elif (a.directory / 'guarded-port-block.json').exists():
                errors.append('Unexpected guarded port proof without request')
            if launch.get('jacobiSweeps') is not None and not launch.get('guardedPortBlock'):
                from inspect_special import inspect_jacobi
                errors.extend(inspect_jacobi(run, launch, read_json(a.directory / 'matrix-trace.json'), evidence))
            if launch.get('stiffnessDivisor') is not None and not launch.get('guardedPortBlock'):
                from inspect_stiffness import inspect_stiffness
                extra, peak = inspect_stiffness(launch, read_json(a.directory / 'matrix-trace.json'))
                errors.extend(extra)
                if peak is not None:
                    print(f'Stiffness probe: max Y_ii/d = {peak:.9g}; scalar boundary = 9')
                    if peak <= 9:
                        warnings.append('Calibration only: stiffness boundary not exceeded.')
        else:
            warnings.append('No independent launcher request supplied.')
            if (a.directory / 'guarded-port-block.json').exists():
                errors.append('Guarded port proof requires original launcher')
        expected_fixture = a.expect_fixture or (launch['fixture'] if launch is not None else None)
        if (run['solver'] == 'Legacy' or scenario == 'R09') and run['profile'] == 'Off' and not expected_fixture:
            errors.append('legacy numerical run requires fixture validation')
        if expected_fixture:
            errors.extend(inspect_fixture(a.directory, run, expected_fixture,
                duct_pressure=a.expect_duct_pressure_pa, lobe_difference=a.expect_lobe_pressure_difference_pa, launch=launch, evidence=evidence))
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
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, AttributeError, IndexError) as ex:
        print('FAIL: incomplete or malformed run:', ex)
        return 1


if __name__ == '__main__':
    sys.exit(main())
