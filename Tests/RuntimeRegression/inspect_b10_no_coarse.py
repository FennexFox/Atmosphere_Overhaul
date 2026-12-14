"""Actual passive open-port ordinary witness. No physical approval or new solver gate."""
import argparse
import csv
from itertools import accumulate
import json
import math
from pathlib import Path
import re
from uuid import UUID

import numpy as np

from inspect_b04_candidate import vector
from inspect_b07b_accounting import need, rows
from inspect_b10_cycle_fault import BASE_SHA, read
from inspect_b10_interior_vent import BOUNDED_SCHEDULE, BOUNDED_WORK, WORK, sample_work, mic_timing_evidence

SCENARIO = 'R10OpenPassive'
SELECTED = (1, 20, 40)
PORTS = {2578: 'inside', 2585: 'outside'}
ACCOUNTING = 'SelectedOrdinaryV1'


def no_floor(receipt):
    need(not any(k in receipt for k in ('portFloorMask', 'b10PortFloor', 'discardPortStoreFloorTrial')),
         'bounded passive floor or retention')


def verify_bounded_sample(sample, cycle, by_cycle):
    no_floor(sample)
    components = sample.get('components')
    need(type(sample.get('cycle')) is int and type(sample.get('generation')) is int
         and isinstance(components, list) and all(type(value) is int for value in components),
         'bounded passive cycle, generation and components')
    sample_work(sample, cycle, bounded=True, port_rows=len(PORTS), expected_components=(0, 0))
    need(sample['boundedWork'] <= 112_000_000 and 0 < sample['boundedNonzeros'] <= 1_048_576 + 250**2,
         'bounded passive direct factor work')
    need(max(sample[k] for k in ('rawQ', 'storedQ', 'frameMaxQ')) <= 20,
         'bounded passive scratch flow')
    ports = sample.get('ports')
    need(isinstance(ports, list) and [p.get('cell') for p in ports] == list(PORTS),
         'bounded passive observed ports')
    for port in ports:
        synced_q = by_cycle[cycle, port['cell']][1]
        need(all(type(port.get(k)) in (int, float) and port[k] == synced_q for k in ('exactQ', 'recordedQ'))
             and abs(synced_q) <= 6
             and all(type(port.get(k)) in (int, float) and math.isfinite(port[k]) and abs(port[k]) <= 2000
                     for k in ('initialPa', 'terminalPa')), 'bounded passive Record and synchronized state')


def verify(scenario, flows, samples, immediate=False, *, bounded=False):
    need(not (immediate and bounded), 'ambiguous open passive schedule')
    need(len(scenario) == 41 and len(samples) == 40 and len(flows) == 82, 'cycle coverage')
    by_cycle = {}
    for r in flows:
        c = int(r['cycle'])
        cell = int(r['z']) * 250 + int(r['x'])
        need(c in range(41) and cell in PORTS and r['port'] == PORTS[cell], 'flow identity')
        key = (c, cell)
        q = float(r['standardVolumeFlow'])
        need(key not in by_cycle and math.isfinite(q), 'flow uniqueness/finite')
        by_cycle[key] = (int(r['gameTick']), q)
    need(set(by_cycle) == {(c, p) for c in range(41) for p in PORTS}, 'flow coverage')
    max_q = 0.
    no_joint = 0
    for c, r in enumerate(scenario):
        tick = int(r['gameTick'])
        need(int(r['cycle']) == c and r['scenario'] == SCENARIO and int(r['roomSealed']) == 0
             and int(r['roomCells']) > 35 and int(r['openGrilles']) == 2 and int(r['skyPorts']) == 0
             and int(r['activeSkyPorts']) == 0 and float(r['skyStandardFlow']) == 0
             and int(r['ductNodes']) == 8 and int(r['ductComponents']) == 1, 'actual open passive topology')
        q = [by_cycle[c, p][1] for p in PORTS]
        need(all(by_cycle[c,p][0] == tick for p in PORTS), 'flow tick')
        need(math.isclose(q[0], -q[1], rel_tol=1e-10, abs_tol=1e-10), 'closed duct paired flow')
        max_q = max(max_q, abs(q[0]), abs(q[1]))
        d, g, n, i = (int(r[k]) for k in ('ductGroups','jointGroups','corrections','initialCoarse'))
        if c == 0:
            need((d,g,n,i) == (-1,-1,-1,-1) and q == [0,0], 'initial witness')
            continue
        s = samples[c-1]
        need((s.get('numericalSchedule') == 'ImmediateGmres') == immediate, 'immediate sample identity')
        need((s.get('numericalSchedule') == BOUNDED_SCHEDULE) == bounded, 'bounded sample identity')
        if immediate:
            need(g == 0 and "portFloorMask" not in s and
                 all(type(s.get(k)) is int and s[k] >= 0 for k in
                     ('factorBuilds','krylovSteps','fullProducts','gridSolves','projectionProducts')) and
                 s['projectionProducts'] == 0 and
                 1 <= s['factorBuilds'] <= 7 and s['krylovSteps'] <= 36, 'immediate work receipt')
        need(s['cycle'] == c and s['gameTick'] == tick and s['path'] == 'CoupledRhsSor' and s['sweeps'] == (7 if immediate else 24),
             'ordinary synchronized dispatch')
        need(d == 0 and g >= 0 and n == (3 if g else 0) and i == 0, 'actual coarse cadence')
        if bounded:
            need(g == 0, 'bounded open passive requires no coarse groups')
            verify_bounded_sample(s, c, by_cycle)
        no_joint += g == 0
    need(max_q > 0, 'no nonzero active flow observed')
    return {'cycles':40, 'noDuctCoarseCycles':40, 'noJointCoarseCycles':no_joint,
            'maxAbsStandardFlow':max_q}, by_cycle


def admitted_seed(duct, lobe):
    return (duct, lobe) in ((200, 200), (20, 20))


def join_record_flows(records, by_cycle):
    seen = set()
    for row in records:
        key = int(row['cycle']), int(row['cell'])
        need(key in by_cycle and key not in seen and key[0] > 0 and
             float(row['standardFlow']) == by_cycle[key][1], 'Record / synchronized grille flow')
        seen.add(key)
    need(seen == {key for key in by_cycle if key[0] > 0}, 'Record coverage')


def validate_bounded_identity(root, launch, run, evidence, fixture, *, matched=False, scenario=None):
    if scenario is None:
        scenario = 'R10' if matched else SCENARIO
    for label, receipt in (('launcher', launch), ('run', run)):
        no_floor(receipt)
        need(receipt.get('b10Schedule') == BOUNDED_SCHEDULE
             and receipt.get('b07bAccounting') == ACCOUNTING
             and receipt.get('b10MatchedR10', False) is matched
             and not any(receipt.get(k) for k in (
                 'b06Projection', 'b06R10ControlRows', 'b06VentAffine', 'b10ImmediateFault',
                 'b10StagedNoCoarse', 'b10MicTimingOnly', 'b10MicIntervalGate',
                 'b10FrameClock', 'b10Delivery', 'completedMist', 'speedProbe', 'temporalProbe')),
             f'bounded passive {label} scope')
    need(launch.get('schema') == 'ao.regression-launch.v1' and launch.get('operation') == 'run'
         and launch.get('geometryVersion') == 1 and launch.get('gameVersion') == '1.7.5028 rev893'
         and launch.get('loadMethod') == 'ExplicitGameDataSaveLoader'
         and launch.get('runInBackground') is True and launch.get('repeatIndex') == 1
         and (launch.get('roomWidth'), launch.get('roomHeight'), launch.get('corridorLength'),
              launch.get('corridorWidth')) == (12, 12, 9, 1)
         and not any(launch.get(k) for k in (
             'ventSchedule', 'doorSchedule', 'grillePort', 'grilleSchedule', 'ductSchedule', 'fanSchedule')),
         'bounded passive C-v1 launch geometry')
    digest, revision = launch.get('assemblySha256'), launch.get('revision')
    loaded = UUID(launch['assemblyMvid'])
    need(loaded.int != 0 and loaded == UUID(run['assemblyMvid']) == UUID(read(root/'isolated-ready.txt').strip())
         and isinstance(digest, str) and re.fullmatch(r'[0-9a-fA-F]{64}', digest)
         and isinstance(revision, str) and re.fullmatch(r'[0-9a-f]{40}', revision),
         'bounded passive loaded assembly identity')
    need(run.get('schema') == 'ao.regression-window.v1'
         and type(run.get('mapId')) is int and type(run.get('endTick')) is int
         and run.get('armTick') == 1 and run.get('startTick') == run.get('intervalTicks') == 6
         and evidence.get('mapId') == run['mapId'] and evidence.get('startGameTick') == run['startTick']
         and evidence.get('exportGameTick') == run['endTick'], 'bounded passive ordinary clocks')
    need(fixture.get('schema') == 'ao.regression-fixture.v1' and fixture.get('fixture') == 'C'
         and fixture.get('scenario') == scenario and fixture.get('geometryVersion', 1) == 1
         and (fixture.get('originX'), fixture.get('originZ')) == (71, 5)
         and (fixture.get('ductRoomCells'), fixture.get('aCells'), fixture.get('bCells'),
              fixture.get('corridorCells')) == (35, 144, 144, 9)
         and fixture.get('roomGaugePa') == launch['ductPressurePa']
         and fixture.get('lobePressureDifferencePa') == launch['lobePressureDifferencePa'],
         'bounded passive prepared fixture receipt')
    return dict(revision=revision, assemblySha256=digest.lower(), assemblyMvid=str(loaded),
                baseSaveSha256=launch['baseSaveSha256'].lower())


def verify_bounded_admissions(result, elapsed):
    launches = list(accumulate(elapsed))
    need(len(launches) == 40 and launches[0] == 6 and all(e > 0 and e % 6 == 0 for e in elapsed),
         'bounded passive ordinary launch cadence')
    with (result/'b10-production-topology.csv').open(encoding='utf-8-sig', newline='') as stream:
        observed = list(csv.reader(stream))
    expected = [[str(tick), stage, 'AffineCandidate', 'PassiveCandidate']
                for tick in launches for stage in ('registry', 'graph')]
    need(observed == expected, 'bounded passive registry and graph admissions')


def verify_bounded_terminal(a, sample, *, expect_coarse=False):
    no_floor(a)
    groups = a.get('coarseGroups')
    need(a.get('generation') == sample['generation'] and a.get('portCells') == list(PORTS)
         and a.get('counts') == [2] and a.get('starts') == a.get('offsets') == [0]
         and a.get('order') == [0, 1] and isinstance(groups, list) and bool(groups) is expect_coarse
         and not any(k in a for k in ('baseRhs', 'nozzlePumps', 'protocol', 'windowWitness', 'numericalSchedule')),
         'bounded passive terminal source and packed identity')
    pa, fq = a.get('paPerUnit'), a.get('fPerQ')
    need(all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in (pa, fq))
         and len(a['exactFlow']) == len(PORTS), 'bounded passive terminal scales')
    for field in ('pn', 'pressure'):
        values = a.get(field)
        need(vector(values, 250**2) and np.array_equal(values, np.asarray(values, dtype=np.float32)),
             f'bounded passive terminal {field} binary32 expansion')
    packed, intercept = a.get('packedY'), a.get('f0')
    need(isinstance(packed, list) and len(packed) == 4
         and isinstance(intercept, list) and len(intercept) == 2
         and all(type(v) in (int, float) and math.isfinite(v) for v in (*packed, *intercept)),
         'bounded passive packed response')
    for index, port in enumerate(sample['ports']):
        cell, flow = port['cell'], a['exactFlow'][index]
        affine = sum((coefficient * a['pressure'][p]
                      for p, coefficient in zip(PORTS, packed[2*index:2*index+2], strict=True)), intercept[index])
        need(math.isclose(affine, flow, rel_tol=1e-12, abs_tol=1e-12)
             and port['initialPa'] == a['pn'][cell] * pa and port['terminalPa'] == a['pressure'][cell] * pa
             and port['exactQ'] == port['recordedQ'] == flow / fq,
             'bounded passive terminal matching Record and pressure')


def inspect(root, *, bounded=False):
    result = root / 'result'
    def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
    launch, run, evidence = load(root/'launcher.json'), load(result/'run.json'), load(result/'evidence.json')
    accounting = launch.get('b07bAccounting') == ACCOUNTING
    need(launch.get('b07bAccounting') == run.get('b07bAccounting') and
         ((accounting and launch.get('b10Schedule') == BOUNDED_SCHEDULE) if bounded
          else (not accounting or launch.get('b10Schedule') == 'ImmediateGmres')), 'accounting scope')
    need(launch['fixture']=='C' and launch['scenario']==run['scenario']==SCENARIO
         and launch['solver']==run['solver']=='RhsOnly' and launch['profile']==run['profile']=='Off'
         and launch['baseSaveSha256'].lower()==BASE_SHA.lower()
         and admitted_seed(launch['ductPressurePa'], launch['lobePressureDifferencePa'])
         and launch['b10CycleFault']=='OrdinaryDirect' and not launch['matrixTrace']
         and not launch.get('b07bPacing') and (accounting or not launch.get('b07bAccounting')) and not launch.get('b05Affine')
         and run['b10DirectAffine'] is True and not run.get('b05Affine') and not run.get('temporalProbe')
         and run['status']=='completed' and run['reason']=='target_reached'
         and run['measurementCompleted']==run['measurementTarget']==launch['measure']==40
         and run['warmupTarget']==run['warmupCompleted']==launch['warmup']==0
         and run['pressureIterations']==24 and not run['jacobiConfigured']
         and evidence['schema']=='ao.b10.independent-dispatch.v1' and evidence['completedSolves']==40,
         'ordinary protocol')
    nominal = dict(l.split('=',1) for l in (result/'b10-ordinary-nominal.txt').read_text(encoding='utf-8-sig').splitlines())
    need(nominal=={'schema':'ao.b10.ordinary-nominal.v1','collections':'40','pendingGas':'False',
                   'localConsumed':'True','gasConsumed':'True','failure':'False'}, 'ordinary queue/drain completion')
    scenario, flows = rows(result/'scenario.csv'), rows(result/'flows.csv')
    immediate = launch.get('b10Schedule') == 'ImmediateGmres'
    need(launch.get('b10Schedule') == run.get('b10Schedule') and
         (launch.get('b10Schedule') == BOUNDED_SCHEDULE) == bounded and
         (not immediate or launch['ductPressurePa'] == 20 or (accounting and not launch.get('b10ImmediateFault'))), 'schedule identity')
    report, by_cycle = verify(scenario, flows, evidence['samples'], immediate, bounded=bounded)
    if bounded:
        report['identity'] = validate_bounded_identity(root, launch, run, evidence, load(result/'fixture.json'))
        need(not (result/'b10-ordinary-fault.txt').exists() and not any(result.glob('b10-port-block-rejected-*.csv')),
             'bounded open passive unexpected containment')
        need({file.name for file in result.glob('b10-direct-terminal-*.json')} ==
             {f'b10-direct-terminal-{c:04d}.json' for c in SELECTED}, 'bounded open passive terminal coverage')
        clocks = [int(row['gameTick']) for row in scenario]
        need(clocks[0] == run['armTick'] and clocks[-1] == run['endTick']
             and all(a < b for a, b in zip(clocks, clocks[1:])), 'bounded scenario clocks')
        report['numericalSchedule'] = BOUNDED_SCHEDULE
        report['work'] = {k:sum(s[k] for s in evidence['samples']) for k in (*WORK, *BOUNDED_WORK)}
        report['peakBoundedRows'] = max(s['boundedRows'] for s in evidence['samples'])
    if immediate:
        report['numericalSchedule'] = 'ImmediateGmres'
        report['work'] = {k:sum(s[k] for s in evidence['samples']) for k in
                          ('factorBuilds','krylovSteps','fullProducts','gridSolves','projectionProducts','sweeps')}
    if accounting:
        from inspect_b10_accounting import inspect as selected
        report['selected'] = selected(root, evidence, run)
        join_record_flows(rows(result/'b10-record-flow.csv'), by_cycle)
        if bounded:
            elapsed = report['selected']['elapsedTicks']
            verify_bounded_admissions(result, elapsed)
            timing = mic_timing_evidence(evidence['samples'], {'registeredTicks': list(accumulate(elapsed))},
                                         run, required=True, terminal_cycles=SELECTED)
            for row, measured in zip(rows(result/'b10-accounting-cycles.csv'), timing['perCycle'], strict=True):
                need(all(int(row[k]) == measured[k] for k in ('cycle', 'launchTick', 'syncTick'))
                     and int(row['elapsedTicks']) == measured['sourceElapsedTicks']
                     and float(row['dt']) == measured['solverDt'], 'open passive selected clock and solver receipt')
            report['timing'] = timing['allSynchronized']
            report['observedTps'] = timing['observedTps']
    refs=[]
    from audit_b04d_reference import reference
    from inspect_b05_candidate import REFERENCE_KEYS, REFERENCE_LIMITS
    for c in SELECTED:
        a=load(result/f'b10-direct-terminal-{c:04d}.json')
        need(a['schema']=='ao.b10.direct-terminal.v1' and a['solve']==c and a['width']==a['height']==250
             and set(a['portCells'])==set(PORTS) and len(a['portCells'])==2 and a['open']==[1,1]
             and len(a['ductGroups'])==0 and len(a['coarseGroups'])==int(scenario[c]['jointGroups'])
             and not a.get('nozzlePumps') and a['exactFlow']==a['recordedFlow'] and a['fPerQ']>0,
             'terminal actual reference identity')
        if bounded:
            verify_bounded_terminal(a, evidence['samples'][c-1])
        for g,cell in enumerate(a['portCells']):
            need(math.isclose(a['recordedFlow'][g]/a['fPerQ'],by_cycle[c,cell][1],rel_tol=1e-12,abs_tol=1e-12),
                 'terminal Record / actual grille flow')
        v=reference(a,a,a['width'],a['height'])
        v['solve']=c
        v['withinExistingOpenReferenceScreen']=all(math.isfinite(v[k]) and v[k]<=lim for k,lim in zip(REFERENCE_KEYS,REFERENCE_LIMITS['R11Open']))
        refs.append(v)
    tr=rows(result/'trajectory.csv')
    need(len(tr)==164 and {(int(r['cycle']),r['region']) for r in tr}=={(i,reg) for i in range(41) for reg in ('ductRoom','A','B','corridor')}, 'trajectory coverage')
    for r in tr:
        need(all(math.isfinite(float(r[k])) for k in ('minGaugePa','maxGaugePa','minTempC','maxTempC','maxWindMps')), 'finite trajectory')
        if bounded:
            need(int(r['gameTick']) == clocks[int(r['cycle'])], 'bounded open passive trajectory clock')
    report.update(ductPressurePa=launch['ductPressurePa'], lobePressureDifferencePa=launch['lobePressureDifferencePa'],
                  references=refs,referenceScreen='existing B05 R11Open (diagnostic for new geometry)',
                  maxAbsGaugePa=max(max(abs(float(r['minGaugePa'])),abs(float(r['maxGaugePa']))) for r in tr),
                  maxWindMps=max(float(r['maxWindMps']) for r in tr), minTempC=min(float(r['minTempC']) for r in tr),
                  maxTempC=max(float(r['maxTempC']) for r in tr), physicalDisposition='HOLD')
    report['qualification']='PASS_BOUNDED_NO_COARSE' if report['noJointCoarseCycles']==40 and all(v['withinExistingOpenReferenceScreen'] for v in refs) else 'HOLD_NO_COARSE_OR_REFERENCE'
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--bounded', action='store_true', help='Require BoundedInterior with selected ordinary accounting')
    args=p.parse_args();report=inspect(args.root, bounded=args.bounded)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(report['qualification'])
