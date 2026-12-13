"""Compare one isolated six-tick R10 arm against its pinned paced control."""
import argparse
import json
import math
from pathlib import Path
import zipfile

from audit_b10_general_convergence import file_sha
from audit_b10_nominal_regional import ARCHIVE_SHA, RUN
from audit_b10_r01_entry import PINS
from audit_b10_r01_transport import accepted_writes
from audit_b10_matched_tracer import audit as tracer_audit
from inspect_b06_r10_candidate import (PHYSICAL_LIMITS, SELECTED, check_native_partition, support)
from inspect_b07b_accounting import inspect as control_accounting, need, rows
from inspect_b07b_pacing import (inspect as paced, observations, require_matched_schedule,
                                 validate_ticks)
from inspect_b10_cycle_fault import obj
from inspect_b10_accounting import port_floor_windows
from inspect_b10_immediate_r01 import inspect as immediate


def control_archive(folder, seed):
    name, digest, run = (('b07b-0005', ARCHIVE_SHA, RUN) if seed == 200 else
                         ('b09-0020', PINS[4000][1], 'native/20261210_080532_111_9ff3181a0a2f4a3ea4f508c0e99607a8'))
    archive, = (p for p in folder.glob(f'AO-phase35-{name}-*.zip') if file_sha(p) == digest)
    return archive, run


def candidate_clock(result):
    run = obj(result/'run.json')
    clock = validate_ticks(rows(result/'b07b-ticks.csv'), rows(result/'b10-accounting-cycles.csv'),
                           run['armTick'], run['endTick'])
    need(run['intervalTicks'] == run['startTick'] == clock['launchTicks'][0] == 6, 'six-tick R10')
    return observations(result, clock, 40, 'R10')


def discarded_windows(samples, seed):
    need(seed in (200, 4000) and len(samples) == 40, 'matched floor coverage')
    discarded = {}
    for cycle, sample in enumerate(samples, 1):
        need(sample['cycle'] == cycle, 'matched floor cycle')
        if seed == 4000:
            need('portFloorMask' not in sample, 'unexpected high-seed floor')
            continue
        windows = port_floor_windows(sample)
        if windows:
            discarded[cycle] = windows
    return discarded


def partitions(result, control):
    for solve in SELECTED:
        a = obj(control/'result'/f'b06-r10-record-{solve:04d}.json')
        support(a, aggregate=True)
        b = obj(result/f'b10-direct-terminal-{solve:04d}.json')
        need(len(b['ductGroups']) == 1 and sorted(b['ductGroups'][0]) == sorted(a['groups'][0]['cells']),
             'direct duct membership')
        # The direct export has aggregate cells but no atmospheric enclosure labels.
        # Reconstruct the expected partition from the control cells and candidate faces.
        expected = dict(a, x=b['x'], z=b['z'], coarseGroups=b['coarseGroups'])
        support(expected, aggregate=True)
        check_native_partition(expected)


def compare_inputs(control, candidate):
    a, b = control['sourceDigests'], candidate['sourceDigests']
    need(a.keys() == b.keys() and len(a) == 480, 'source keys')
    use = [(a1['cycle'], a1['stage'], k) for a1, b1 in
           zip(control['useHistory'], candidate['useHistory'], strict=True)
           for k in a1 if a1[k] != b1[k]]
    return dict(firstSourceDifferences=sorted(k for k in a if k.startswith('1/') and a[k] != b[k]),
                matchingSourceDigests=sum(a[k] == b[k] for k in a),
                matchingAppliedDigests=sum(a[k] == b[k] for k in a if '/appliedInput/' in k),
                useDifferences=use, fullExogenousHistoryMatched=False)


def compare_trajectory(reference, candidate):
    # Require the same starting observations, producer time and collection clock.
    require_matched_schedule([reference, candidate])
    differences = {}
    for name in ('trajectory.csv', 'flows.csv', 'thermo.csv'):
        a, b = reference['observations'][name], candidate['observations'][name]
        for region, fields in a[0]['values'].items():
            for key in fields:
                def value(row):
                    return row['values'][region][key]
                delta = [value(y)-value(x) for x, y in zip(a, b, strict=True)]
                i = max(range(1, len(delta)), key=lambda j: abs(delta[j]))
                differences[f'{region}/{key}'] = dict(cycle=i, delta=delta[i], control=value(a[i]),
                                                       candidate=value(b[i]), finalDelta=delta[-1])
    return differences


def compare_thermal(control, candidate):
    def indexed(arm):
        return {(r['cycle'], r['port'], r['field']): r['acceptedContent'] for r in arm['thermalContent']}
    a, b = indexed(control), indexed(candidate)
    need(a.keys() == b.keys() and len(a) == 160, 'paired thermal coverage')
    result = {}
    for port, field in sorted({(p, f) for _, p, f in a}):
        keys = [(i, port, field) for i in range(1, 41)]
        delta = [b[k]-a[k] for k in keys]
        result[f'{port}/{field}'] = dict(acceptedDelta=math.fsum(delta),
                                         absoluteDelta=math.fsum(map(abs, delta)),
                                         maxAbsDelta=max(map(abs, delta)))
    return result


def physical(clock):
    trajectory = clock['observations']['trajectory.csv']
    flow = clock['observations']['flows.csv']
    values = [v for row in trajectory[1:] for v in row['values'].values()]
    metrics = dict(maxGaugePa=max(abs(v[k]) for v in values for k in ('minGaugePa', 'maxGaugePa')),
                   minTempC=min(v['minTempC'] for v in values), maxTempC=max(v['maxTempC'] for v in values),
                   maxWindMps=max(v['maxWindMps'] for v in values),
                   maxGrilleQ=max(abs(v['standardVolumeFlow']) for row in flow[1:] for v in row['values'].values()))
    flags = [k for k, v in PHYSICAL_LIMITS.items() if (metrics[k] < v if k == 'minTempC' else metrics[k] > v)]
    return dict(afterStart=metrics, afterStartFlags=flags)


def inspect(root, archives, *, bounded=False):
    result = root/'result'
    report = immediate(root, matched=True, bounded=bounded)
    candidate = candidate_clock(result)
    seed = report['ductPressurePa']
    high = seed == 4000
    discarded = {} if bounded else discarded_windows(obj(result/'evidence.json')['samples'], seed)
    archive, run = control_archive(archives, seed)
    with zipfile.ZipFile(archive) as z:
        control = zipfile.Path(z, run + '/')
        clock = paced(control, tracer_control=high, tracer_repeat=high)
        base = control_accounting(control, clock)
        partitions(result, control)
    inputs = compare_inputs(base, report['selected'])
    species = report['selected']['gasWrites']
    need(species.keys() == base['gasWrites'].keys() and
         (species['AO_BlindSmoke']['writeCount'] > 0) == high and
         (result/'b09-tracer.csv').exists() == high, 'tracer scope')
    report.update(discardedWindows=discarded, discardedWindowCount=sum(map(len, discarded.values())),
                  transport=accepted_writes(result, report), tracer=tracer_audit(root) if high else None,
                  controlArchive=archive.name, controlRun=run, inputs=inputs,
                  launchSettingsDifferences=[i for i, (a, b) in enumerate(zip(
                      clock['observedLaunchSettings'], candidate['observedLaunchSettings'], strict=True), 1) if a != b],
                  controlGasWrites=base['gasWrites'], holdMs=candidate['holdMs'],
                  acceptedThermalDifferences=compare_thermal(base, report['selected']),
                  gasCompletedBeforeTicks=candidate['gasCompletedBeforeTicks'],
                  pendingBeforeTicksMatch=clock['pendingDuctGasBeforeTicks'] == candidate['pendingDuctGasBeforeTicks'],
                  controlPhysical=physical(clock), candidatePhysical=physical(candidate),
                  trajectoryDifferences=compare_trajectory(clock, candidate))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--archives', type=Path, default=Path.home()/'Downloads')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--bounded', action='store_true', help='Require the strict nominal 200 Pa BoundedInterior arm')
    args = parser.parse_args()
    result = inspect(args.root, args.archives, bounded=args.bounded)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(result['screens'], result['candidatePhysical'], result['inputs'])
    need(result['screens']['referenceWithinGate'] and result['screens']['regionalWithinGate'], 'numerical gate')
    need(not result['inputs']['firstSourceDifferences'] and not result['inputs']['useDifferences'],
         'unmatched first input or applied settings')
