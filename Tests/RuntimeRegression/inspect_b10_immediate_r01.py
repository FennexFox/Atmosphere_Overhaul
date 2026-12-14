"""Inspect one 40-cycle R01 Immediate or bounded direct run."""
import argparse
import csv
import hashlib
from itertools import accumulate
import json
import math
from pathlib import Path

from audit_b10_r01_temperature_gap import f32
from inspect_advanced import verify_scenario_rows
from inspect_b06_r10_candidate import (AUX_SHA256, REGIONS, SAVE, SELECTED, check_observations,
                                       quality, regional_math)
from inspect_b10_accounting import inspect as accounting, need, rows
from inspect_b10_cycle_fault import obj, read
from inspect_b10_interior_vent import (BOUNDED_SCHEDULE, BOUNDED_WORK, WORK as INTERIOR_WORK,
                                      key_values, mic_timing_evidence)
from inspect_b10_no_coarse import (PORTS, join_record_flows, no_floor, validate_bounded_identity,
                                  verify_bounded_admissions, verify_bounded_sample, verify_bounded_terminal)

# Detached seed Pa/Q, working Q and Record Q. Working pressure remains 2000 Pa.
LIMITS = {600: (2000, 200, 20, 6), 1600: (2000, 200, 20, 20), 4000: (4500, 400, 40, 40)}
WORK = ('factorBuilds', 'krylovSteps', 'fullProducts', 'gridSolves', 'projectionProducts', 'sweeps')
DETACHED_WORK = ('seedFactorBuilds', 'seedKrylovSteps', 'seedFullProducts', 'seedGridSolves', 'seedProjectionProducts')


def seed_receipts(lines, seed, *, bounded=False):
    pa, q, scratch, record = LIMITS[seed]
    label = 'BoundedDetached' if bounded else 'ImmediateDetached'
    corrections = 0 if bounded else 3
    first = 'firstWorking' if bounded else 'firstGMRES'
    result = []
    for c, row in enumerate(csv.reader(lines), 1):
        need(len(row) == 11 and row[:3] == [str(c), label, '0'], 'detached seed identity')
        raw_pa, raw_q, first_pa, first_q, *policy = map(float, row[3:])
        need(policy == [2000, scratch, record, corrections], 'working/Record policy or coarse cadence')
        raw_limits = (pa, q) if c == 1 else (2000, scratch)
        need(0 <= raw_pa <= raw_limits[0] and 0 <= raw_q <= raw_limits[1]
             and 0 <= first_pa <= 2000 and 0 <= first_q <= scratch,
             'detached or first stored correction envelope')
        result.append(dict(rawMaxPa=raw_pa, rawMaxQ=raw_q, **{first+'MaxPa': first_pa, first+'MaxQ': first_q}))
    need(len(result) == 40, 'seed coverage')
    return result


def signed_queue(result, series):
    # Use the enqueue clock at its recorded precision. A passive duct retains flow history.
    entries = [r for r in rows(result/'b07b-queue.csv') if r['stage'] == 'enqueue' and r['port'] == '0']
    need(len(entries) == len(series) == 40, 'inside queue coverage')
    for s, r in zip(series, entries):
        q, dt = float(r['standardFlow']), float(r['dt'])
        need(int(r['cycle']) == s['cycle'] and int(r['launchTick']) == s['launchTick']
             and q == s['inside']['recordedQ'] and math.isfinite(dt) and dt > 0, 'inside queue join')
        s['insideQueuedVolume'] = q * dt
    opposing = [s for s in series if s['deltaPa'] * s['insideQueuedVolume'] < 0]
    return dict(opposingCycles=[s['cycle'] for s in opposing],
                opposingAbsoluteVolume=math.fsum(abs(s['insideQueuedVolume']) for s in opposing),
                absoluteVolume=math.fsum(abs(s['insideQueuedVolume']) for s in series),
                signedVolume=math.fsum(s['insideQueuedVolume'] for s in series))


def decay(series):
    signed = [s['deltaPa'] for s in series]
    values = list(map(abs, signed))
    initial = series[0]['initialDeltaPa']
    negative = [d for d in signed if d < 0]
    for s, v in zip(series, values):
        s['absOverInitial'] = v/initial if initial > 0 else 'NOT_DEFINED'
        s['absOverFirst'] = v/values[0] if values[0] else 'NOT_DEFINED'
    return dict(initialPa=initial, firstPa=signed[0], lastPa=signed[-1], maxAbsPa=max(values),
                maxAdjacentIncreasePa=max([0.] + [b-a for a, b in zip(values, values[1:])]),
                maxReboundPa=max([0.] + [v-min(values[:i]) for i, v in enumerate(values) if i]),
                negativeCount=len(negative), negativeMinPa=min(negative, default=None),
                negativeMaxPa=max(negative, default=None),
                signReversals=sum(a*b < 0 for a, b in zip(signed, signed[1:])),
                lastFiveMaxAbsPa=max(values[-5:]),
                tailOverFirst=max(values[-5:])/values[0] if values[0] else 'NOT_DEFINED')


def verify_bounded_r01_sample(sample, flow, receipt, clock, seed):
    c = int(clock['cycle'])
    no_floor(sample)
    need(type(sample.get('cycle')) is int and type(sample.get('generation')) is int
         and sample.get('cycle') == sample.get('generation') == c
         and sample.get('numericalSchedule') == BOUNDED_SCHEDULE and sample.get('path') == 'CoupledRhsSor'
         and sample.get('components') == [0, 0] and all(type(v) is int for v in sample['components'])
         and not any(k in sample for k in ('krylovSteps', 'fullProducts', 'gridSolves', 'projectionProducts'))
         and all(type(sample.get(k)) is int and sample[k] >= 0
                 for k in (*INTERIOR_WORK, *BOUNDED_WORK, 'epoch', 'micRows', 'coarseSkips', 'gc0')),
         'bounded R01 cycle, component and work identity')
    need(sample['sweeps'] == 24 and sample['windows'] == 7 and sample['callbacks'] == 6
         and sample['coarseCorrections'] == sample['coarseSkips'] == 0
         and 1 <= sample['factorBuilds'] == sample['boundedBuilds'] == sample['epoch'] <= 7
         and 496 <= sample['boundedRows'] <= 248**2
         and sample['boundedRows'] - len(PORTS) <= sample['boundedNonzeros'] <= 1_048_576 + 250**2
         and sample['boundedWork'] <= 112_000_000 and sample['triangularVisits'] > 0 and sample['liftVisits'] > 0
         and all(sample[k] == 0 for k in ('micRows', 'micSteps', 'micCapped', 'micReuses')),
         'bounded R01 seven-window direct factor work')
    entry = ('HighInitialCoarse' if seed == 4000 else 'InitialCoarse') if c == 1 else 'WorkingOnly'
    need(sample.get('seedPolicy') == entry, 'bounded R01 detached entry scope')
    pa, q, scratch, _ = LIMITS[seed]
    fields = (('rawPa', 'rawMaxPa', pa if c == 1 else 2000),
              ('rawQ', 'rawMaxQ', q if c == 1 else scratch),
              ('storedPa', 'firstWorkingMaxPa', 2000), ('storedQ', 'firstWorkingMaxQ', scratch))
    need(all(type(sample.get(k)) in (int, float) and 0 <= sample[k] == receipt[r] <= limit for k, r, limit in fields)
         and all(type(sample.get(k)) in (int, float) and 0 <= sample[k] <= limit
                 for k, limit in (('frameMaxPa', 2000), ('frameMaxQ', scratch))),
         'bounded R01 raw, detached and working envelope')
    if c == 1:
        need(sample['rawQ'] > scratch and all(type(sample.get(k)) is int and sample[k] > 0 for k in DETACHED_WORK)
             and sample['seedFactorBuilds'] == 1 and sample['seedKrylovSteps'] == 6,
             'bounded R01 one detached six-step projection')
    else:
        need(not any(k in sample for k in DETACHED_WORK), 'bounded R01 repeated detached projection')
    need(all(type(sample.get(k)) in (int, float) and math.isfinite(sample[k]) and sample[k] >= 0
             for k in ('solveMs', 'solveToSyncMs')), 'bounded R01 solve timings')
    ports = sample['ports']
    need([p['cell'] for p in ports] == list(PORTS)
         and all(type(p.get(k)) in (int, float) for p in ports for k in ('initialPa', 'terminalPa', 'exactQ', 'recordedQ'))
         and all(flow[c, port['cell']][0] == int(clock['syncTick']) == sample['gameTick'] for port in ports),
         'bounded R01 Record port order and accounting clock')


def terminal(sample, flow, receipt, clock, seed, *, bounded=False):
    c = sample['cycle']
    entry_pa, _, _, record_q = (2000, 20, 20, 6) if seed == 200 else LIMITS[seed]
    if bounded:
        if seed == 200:
            verify_bounded_sample(sample, c, flow)
        else:
            verify_bounded_r01_sample(sample, flow, receipt, clock, seed)
    else:
        need(sample['numericalSchedule'] == 'ImmediateGmres' and sample['sweeps'] == 7
             and all(type(sample[k]) is int and sample[k] >= 0 for k in (*WORK, 'epoch', 'coarseSkips'))
             and 1 <= sample['factorBuilds'] <= 7 and sample['krylovSteps'] <= 36
             and sample['coarseSkips'] <= 3, 'Immediate work receipt')
    ports = {p['cell']: p for p in sample['ports']}
    need(len(sample['ports']) == 2 and ports.keys() == PORTS.keys(), 'terminal cells')
    out = dict(cycle=c, gameTick=sample['gameTick'], dt=float(clock['dt']), elapsedTicks=int(clock['elapsedTicks']),
               launchTick=int(clock['launchTick']), epoch=sample['epoch'], coarseSkips=sample['coarseSkips'], **receipt)
    for cell, name in PORTS.items():
        p = ports[cell]
        tick, sync_q = flow[c, cell]
        need(all(math.isfinite(p[k]) for k in ('initialPa', 'terminalPa', 'exactQ', 'recordedQ'))
             and abs(p['initialPa']) <= entry_pa and abs(p['terminalPa']) <= 2000
             and abs(p['recordedQ']) <= record_q, 'port limits')
        need(tick == sample['gameTick'] and p['exactQ'] == p['recordedQ'] == sync_q,
             'terminal exact / Record / synchronized flow')
        out[name] = dict(p, synchronizedQ=sync_q, mismatchQ=p['recordedQ']-p['exactQ'])
    out['initialDeltaPa'] = out['inside']['initialPa']-out['outside']['initialPa']
    out['deltaPa'] = out['inside']['terminalPa']-out['outside']['terminalPa']
    out['deltaTimesInsideQ'] = out['deltaPa']*out['inside']['exactQ']
    return out


def verify_r01_support(direct, sample):
    groups = direct['coarseGroups']
    need(len(groups) == 13 and all(isinstance(g, list) and g and all(type(cell) is int for cell in g)
                                   for g in groups), 'bounded R01 represented coarse group shape')
    measured = {tuple(sorted(g)) for g in groups}
    known = {tuple(sorted(REGIONS[name])) for name in ('ductRoom', 'A', 'B')} | {(c,) for c in REGIONS['corridor']}
    aux = measured - known
    need(len(measured) == 13 and known <= measured and len(aux) == 1, 'bounded R01 regional support')
    auxiliary, = aux
    represented = set(PORTS).union(*groups)
    need(len(direct['ductGroups']) == 1 and sorted(direct['ductGroups'][0]) == sorted(REGIONS['ductRoom'])
         and len(auxiliary) == 163
         and hashlib.sha256(','.join(map(str, auxiliary)).encode()).hexdigest() == AUX_SHA256
         and len(represented) == 496 and all(direct['mask'][c] == 1 for c in represented)
         and len(represented) <= sample['boundedRows'], 'bounded R01 exact duct and auxiliary support')


def reference_sample(result, sample, *, bounded_sample=None, detached=False):
    from audit_b04d_reference import reference
    c = sample['cycle']
    a = obj(result/f'b10-direct-terminal-{c:04d}.json')
    need(a['schema'] == 'ao.b10.direct-terminal.v1' and a['solve'] == c and a['width'] == a['height'] == 250
         and len(a['portCells']) == 2 and set(a['portCells']) == set(PORTS) and a['open'] == [1, 1]
         and not a.get('nozzlePumps') and a['exactFlow'] == a['recordedFlow'] and a['fPerQ'] > 0
         and a['paPerUnit'] == 12, 'selected R10 terminal identity')
    if bounded_sample is not None:
        verify_bounded_terminal(a, bounded_sample, expect_coarse=True)
        if detached:
            verify_r01_support(a, bounded_sample)
    for g, cell in enumerate(a['portCells']):
        p = sample[PORTS[cell]]
        need(a['recordedFlow'][g]/a['fPerQ'] == p['recordedQ']
             and a['pressure'][cell]*a['paPerUnit'] == p['terminalPa']
             and a['pn'][cell]*a['paPerUnit'] == p['initialPa'], 'selected terminal receipt join')
    need(a['order'] == [0, 1] and a['counts'] == [2] and a['portCells'][0] == 2578,
         'passive pair response order')
    history = a['f0'][0]/a['fPerQ']
    pressure = math.fsum(a['packedY'][j]*a['pressure'][cell]
                         for j, cell in enumerate(a['portCells']))/a['fPerQ']
    need(math.isclose(history + pressure, sample['inside']['recordedQ'], rel_tol=1e-12, abs_tol=1e-12),
         'selected signed passive response')
    return dict(solve=c, historyQ=history, pressureQ=pressure, terminal=dict(reference=reference(a, a, 250, 250)), regional=regional_math(a))


def port_history(series, seed):
    # C-v1 R10 only. Mirror float stores in CompressibleSetupPass and pressure storage.
    factor = f32(2 * f32(1.2))
    to_solver = f32(f32(.2) / factor)
    to_pa = f32(factor / f32(.2))
    previous = {'inside': seed, 'outside': 0}
    for step in series:
        need(step['dt'] == .2, 'R01 nominal step')
        for side in previous:
            port = step[side]
            need(port['initialPa'] == f32(previous[side] * to_solver) * to_pa,
                 f"port re-entry {step['cycle']} {side}")
            previous[side] = f32(port['terminalPa'])


def regional_history(tr, state, seed):
    initial = {'ductRoom': (35, seed), 'A': (144, 100), 'B': (144, -100), 'corridor': (9, 0)}
    for row in tr:
        if int(row['cycle']) == 0:
            n, pa = initial[row['region']]
            need(int(row['cells']) == n and
                 all(float(row[k]) == pa for k in ('minGaugePa', 'meanGaugePa', 'maxGaugePa')) and
                 float(row['minTempC']) == float(row['maxTempC']) == 21 and
                 float(row['maxWindMps']) == 0, 'initial region')
    # Stage identities and coverage have already been checked by accounting().
    values = {(int(r['cycle']), r['region'], r['stage']):
              tuple(float(r[k]) for k in ('gaugePaSum', 'tempCSum', 'moistureSum')) for r in state}
    for region, (n, pa) in initial.items():
        need(values[1, region, 'beforeSources'][:2] == (n * pa, n * 21), 'initial source input')
        for c in range(1, 40):
            need(values[c, region, 'afterDuct'] == values[c+1, region, 'beforeSources'],
                 f'regional re-entry {c} {region}')


def cell_history(inputs, outputs, seed):
    for pa, temp, vapor, pending in inputs[1].values():
        need(pa == seed and temp == 21 and pending == 0 and vapor >= 0, 'initial duct cell')
    for c in range(1, 40):
        need(outputs[c] == inputs[c+1], f'duct cell re-entry {c}')


def temperature_stages(result, clocks, seed):
    # Track the same cell across stages, rather than subtracting unrelated minima.
    stages = ('input', 'beforeStorage', 'afterLocalAdiabatic', 'afterAdiabaticCorrection',
              'afterProjection', 'afterWallTransport', 'afterJetTransport', 'afterDuctTransport')
    by_cycle = {c: {stage: {} for stage in stages} for c in range(1,41)}
    inputs = {c: {} for c in by_cycle}
    outputs = {c: {} for c in by_cycle}
    with (result/'b10-source-stages.csv').open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream):
            if row['region'] != 'ductRoom' or row['stage'] not in stages:
                continue
            c, cell, value = int(row['cycle']), int(row['cell']), float(row['tempC'])
            table = by_cycle[c][row['stage']]
            need(cell not in table and math.isfinite(value) and
                 int(row['launchTick']) == int(clocks[c-1]['launchTick']), 'temperature receipt')
            table[cell] = value
            if row['stage'] in ('input', 'afterDuctTransport'):
                fields = tuple(float(row[k]) for k in ('gaugePa', 'tempC', 'vapor', 'pendingThermal'))
                need(all(map(math.isfinite, fields)), 'nonfinite cell state')
                boundary = inputs if row['stage'] == 'input' else outputs
                boundary[c][cell] = fields
    cells = by_cycle[1]['input'].keys()
    need(len(cells)==35 and 2578 in cells and 2585 not in cells and
         all(t.keys()==cells for cycle in by_cycle.values() for t in cycle.values()), 'temperature membership')
    cell_history(inputs, outputs, seed)
    out = {}
    for c in (1,40):
        cell = min(cells, key=by_cycle[c]['afterDuctTransport'].get)
        out[str(c)] = dict(cell=cell, values={stage: by_cycle[c][stage][cell] for stage in stages})
    final = out['40']['cell']
    out['finalCellChanges'] = {b: math.fsum(v[b][final]-v[a][final] for v in by_cycle.values())
                               for a,b in zip(stages,stages[1:])}
    out['betweenCycles'] = math.fsum(by_cycle[c]['input'][final]-by_cycle[c-1]['afterDuctTransport'][final]
                                    for c in range(2,41))
    return out


def bounded_matched_evidence(root, launch, run, trace, *, matched=True):
    result = root/'result'
    need(not any(row.get(k) for row in (launch, run) for k in (
        'b10PauseCollector', 'b10ElapsedVent', 'b10FrameSpeed', 'b09TracerControl', 'b09TracerRepeat',
        'b09R01RecordEnvelope', 'b09R01HighSeedTracer', 'b08R01Transport')), 'bounded R10 conflicting arm')
    need(not (root/'bootstrap-error.txt').exists() and not any((result/file).exists() for file in (
        'failure.txt', 'b10-ordinary-fault.txt', 'b09-tracer.csv'))
         and not any(result.glob('b10-port-block-rejected-*.csv')), 'bounded R10 unexpected failure or rejection')
    need({file.name for file in result.glob('b10-direct-terminal-*.json')} ==
         {f'b10-direct-terminal-{i:04d}.json' for i in SELECTED}, 'bounded R10 terminal coverage')
    return validate_bounded_identity(root, launch, run, trace, obj(result/'fixture.json'), matched=matched, scenario='R10')


def bounded_timing(result, trace, run, elapsed, clocks, *, matched):
    need(not matched or elapsed == [6]*40, 'bounded matched R10 represented time')
    verify_bounded_admissions(result, elapsed)
    timing = mic_timing_evidence(trace['samples'], {'registeredTicks': list(accumulate(elapsed))}, run,
                                 required=True, terminal_cycles=SELECTED)
    for row, measured in zip(clocks, timing['perCycle'], strict=True):
        need(all(int(row[key]) == measured[key] for key in ('cycle', 'launchTick', 'syncTick'))
             and int(row['elapsedTicks']) == measured['sourceElapsedTicks']
             and float(row['dt']) == measured['solverDt'], 'bounded R10 accounting clock and solver receipt')
    return timing['allSynchronized']


def inspect(root, *, matched=False, bounded=False):
    result = root/'result'
    launch, run, trace = obj(root/'launcher.json'), obj(result/'run.json'), obj(result/'evidence.json')
    seed = launch['ductPressurePa']
    seeds_allowed = ((200,) if bounded else (200, 4000)) if matched else LIMITS
    need(all(x.get('b10MatchedR10', False) is matched for x in (launch, run))
         and seed in seeds_allowed, 'R10 scope')
    schedule = BOUNDED_SCHEDULE if bounded else 'ImmediateGmres'
    need(launch['fixture'] == 'C' and launch['lobePressureDifferencePa'] == 200
         and launch['baseSaveSha256'].lower() == SAVE and launch['b10CycleFault'] == 'OrdinaryDirect'
         and launch['assemblyMvid'].lower() == run['assemblyMvid'].lower() and not launch['matrixTrace']
         and not launch.get('b10ImmediateFault') and not launch.get('b07bPacing')
         and all(x['scenario'] == 'R10' and x['solver'] == 'RhsOnly' and x['profile'] == 'Off'
                 and x['b10Schedule'] == schedule and x['b07bAccounting'] == 'SelectedOrdinaryV1'
                 and not x.get('b05Affine') for x in (launch, run)),
         'R01 bounded request' if bounded else 'R01 Immediate request')
    identity = bounded_matched_evidence(root, launch, run, trace, matched=matched) if bounded else None
    need(run['b10DirectAffine'] is True and not run.get('temporalProbe') and not run['jacobiConfigured']
         and run['pressureIterations'] == 24 and run['status'] == 'completed' and run['reason'] == 'target_reached'
         and run['measurementTarget'] == run['measurementCompleted'] == launch['measure'] == 40
         and run['warmupTarget'] == run['warmupCompleted'] == launch['warmup'] == 0
         and trace['schema'] == 'ao.b10.independent-dispatch.v1' and trace['completedSolves'] == 40, 'completion')
    drain_file = result/'b10-ordinary-nominal.txt'
    drain = key_values(drain_file) if bounded else dict(line.split('=', 1) for line in read(drain_file).splitlines())
    need(drain ==
         dict(schema='ao.b10.ordinary-nominal.v1', collections='40', pendingGas='False',
              localConsumed='True', gasConsumed='True', failure='False'), 'queue/drain completion')
    selected = accounting(root, trace, run)
    clocks = rows(result/'b10-accounting-cycles.csv')
    timing = bounded_timing(result, trace, run, selected['elapsedTicks'], clocks, matched=matched) if bounded else None
    if seed == 200:
        need(not (result/'b10-r01-seeds.csv').exists(), 'nominal detached seed')
        seeds = [{} for _ in clocks]
    else:
        seeds = seed_receipts(read(result/'b10-r01-seeds.csv').splitlines(), seed, bounded=bounded)
    tr, flows = rows(result/'trajectory.csv'), rows(result/'flows.csv')
    check_observations(tr, flows)
    initial_tick = next(int(r['gameTick']) for r in tr if r['cycle'] == '0')
    need(initial_tick <= run['startTick'], 'initial observation after launch')
    if bounded:
        need(initial_tick == run['armTick'], 'bounded R10 arm observation clock')
    ticks = {0: initial_tick, **{s['cycle']: s['gameTick'] for s in trace['samples']}}
    need(not verify_scenario_rows(result, 'R10', ticks), 'synchronized R10 topology')
    need(len(tr) == 164 and {(int(r['cycle']), r['region']) for r in tr} ==
         {(c, reg) for c in range(41) for reg in REGIONS}
         and all(int(r['gameTick']) == ticks[int(r['cycle'])] for r in tr+flows), 'trajectory coverage')
    flow = {(int(r['cycle']), int(r['z'])*250+int(r['x'])):
            (int(r['gameTick']), float(r['standardVolumeFlow'])) for r in flows}
    need(len(flow) == len(flows) == 82 and all(flow[0, p][1] == 0 for p in PORTS), 'grille coverage')
    join_record_flows(rows(result/'b10-record-flow.csv'), flow)
    series = [terminal(s, flow, r, k, seed, bounded=bounded)
              for s, r, k in zip(trace['samples'], seeds, clocks, strict=True)]
    port_history(series, seed)
    regional_history(tr, rows(result/'b07b-state.csv'), seed)
    thermal = temperature_stages(result, clocks, seed)
    refs = [reference_sample(result, series[c-1], bounded_sample=trace['samples'][c-1] if bounded else None,
                             detached=bounded and not matched)
            for c in SELECTED]
    metrics = dict(maxGaugePa=max(abs(float(t[k])) for t in tr for k in ('minGaugePa', 'maxGaugePa')),
                   maxWindMps=max(float(t['maxWindMps']) for t in tr), minTempC=min(float(t['minTempC']) for t in tr),
                   maxTempC=max(float(t['maxTempC']) for t in tr), maxGrilleQ=max(abs(q) for _, q in flow.values()))
    room = sorted((r for r in tr if r['region'] == 'ductRoom'), key=lambda r: int(r['cycle']))
    work_fields = (*INTERIOR_WORK, *BOUNDED_WORK) if bounded else WORK
    report = dict(ductPressurePa=seed, assemblyMvid=run['assemblyMvid'], assemblySha256=launch['assemblySha256'],
                  revision=launch['revision'], work={k: sum(s[k] for s in trace['samples']) for k in work_fields},
                  decay=decay(series), signedQueue=signed_queue(result, series),
                  temperatureStages=thermal, series=series, synchronizedRoom=room, references=refs, metrics=metrics,
                  screens=quality(refs, metrics), selected=selected, physicalDisposition='HOLD')
    if bounded:
        report.update(numericalSchedule=schedule, identity=identity, timing=timing,
                      timingScope=('MATCHED_PRE_TICK_WITH_SELECTED_REFERENCE_EXPORTS' if matched
                                   else 'ORDINARY_UNMATCHED_WITH_SELECTED_REFERENCE_EXPORTS'))
        if not matched:
            report['detachedWork'] = {k: trace['samples'][0][k] for k in DETACHED_WORK}
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--bounded', action='store_true', help='Require the unmatched 24-sweep BoundedInterior arm')
    args = parser.parse_args()
    report = inspect(args.root, bounded=args.bounded)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(report['screens'], report['decay'])
    need(report['screens']['referenceWithinGate'] and report['screens']['regionalWithinGate'],
         'selected numerical screen')
