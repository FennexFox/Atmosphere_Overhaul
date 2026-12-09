"""R13 compatibility evidence; not a conservation or temporal-physics verdict."""
import math
import re


def affine_temporal_request(run, launch):
    expected = dict(operation='run', fixture='C', scenario='R10', solver='RhsOnly',
                    profile='Off', geometryVersion=1, gameVersion='1.7.5028 rev893',
                    warmup=0, measure=40, roomWidth=12, roomHeight=12,
                    corridorLength=9, corridorWidth=1, ductPressurePa=200,
                    lobePressureDifferencePa=200, matrixTrace=False,
                    fanSchedule=None, ventSchedule=None, doorSchedule=None,
                    grillePort=None, grilleSchedule=None, ductSchedule=None,
                    baseSaveSha256='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d')
    flags = ('temporalProbe', 'b05Affine', 'b06R10Affine', 'b06R10Aggregate')
    conflicts = ('b06AggregateOverflow', 'b06Projection', 'b06R10ControlRows', 'b06VentAffine', 'b05Jet',
                 'b05Zero', 'b05Positive', 'b05JetFault', 'b03bLive', 'b04Affine',
                 'dynamicPort', 'guardedPortBlock', 'frozenPressure', 'frozenCoupled',
                 'multiAggregate', 'jacobiSweeps', 'stiffnessDivisor')
    return (all((str(launch.get(k, '')).lower() == v if k == 'baseSaveSha256'
                 else type(launch.get(k)) is type(v) and launch.get(k) == v)
                for k, v in expected.items())
            and all(launch.get(k) is True and run.get(k) is True for k in flags)
            and not any(launch.get(k) or run.get(k) for k in conflicts)
            and run.get('solver') == 'RhsOnly' and run.get('scenario') == 'R10'
            and run.get('profile') == 'Off' and run.get('measurementTarget') == 40
            and run.get('warmupTarget') == 0 and run.get('intervalTicks') == 6
            and run.get('pressureIterations') == 24 and run.get('jacobiConfigured') is False
            and isinstance(run.get('assemblyMvid'), str) and bool(run['assemblyMvid'])
            and str(launch.get('assemblyMvid', '')).lower() == run['assemblyMvid'].lower())


def inspect_temporal(run, launch, observation, fixture):
    errors = []

    def check(ok, message):
        if not ok:
            errors.append(message)

    check(run.get('temporalProbe') is True and launch.get('temporalProbe') is True,
          'temporal probe request/runtime mismatch')
    check(launch.get('scenario') in ('R09', 'R10') and launch.get('fixture') == 'C'
          and launch.get('profile') == 'Off' and (launch.get('solver') in ('Legacy', 'CoupledCoarse')
               or affine_temporal_request(run, launch))
          and launch.get('warmup') == 0 and run.get('intervalTicks') == 6,
          'temporal probe context mismatch')
    check(observation.get('schema') == 'ao.simulation-observation.v1'
          and observation.get('assemblyMvid', '').lower() == run['assemblyMvid'].lower()
          and observation.get('mapId') == run['mapId'], 'observation identity')
    width, height = observation['width'], observation['height']
    target = (fixture['originZ'] + 5) * width + fixture['originX'] + 7
    check(width > 0 and height > 0 and 0 <= target < width * height
          and observation['targetCell'] == target, 'observation fixture port identity')
    check(observation['dropped'] == 0 and observation['errors'] == 0, 'observation lost events')
    events = observation['events']
    check(len(events) <= observation['capacity'] == 4096, 'observation capacity')
    check([e['sequence'] for e in events] == list(range(1, len(events) + 1)), 'observation sequence')
    known = {
        'detection_completed': 'temporal', 'fine_step_completed': 'temporal',
        'fine_publish': 'temporal', 'merge_completed': 'temporal',
        'projection_completed': 'global', 'rebase_completed': 'temporal',
        'synchronized': 'global', 'fine_task_failed': 'temporal',
    }
    by_stage = {s: [] for s in known}
    pending_publish = None
    for e in events:
        stage = e['stage']
        if stage == 'fine_step_completed':
            pending_publish = e['physicalTick']
        elif stage == 'fine_publish':
            check(pending_publish is not None and e['physicalTick'] == pending_publish
                  and e['domainTick'] == pending_publish, 'fine batch publication tick mismatch')
            pending_publish = None
        elif pending_publish is not None:
            check(False, 'missing fine batch publication')
            pending_publish = None
        check(stage in known and known.get(stage) == e['path'], 'observation stage/path')
        if stage not in known:
            continue
        by_stage[stage].append(e)
        check(e['globalFallback'] is False and stage != 'fine_task_failed', 'unsupported fallback or fine task fault')
        check(e['active'] is True and 0 < e['activeCells'] <= width * height
              and e['targetRegion'] in (1, 2, 3)
              and bool(re.fullmatch('[0-9a-f]{16}', e['geometry'])), 'temporal patch/port not actually active')
        check(e['nonfinite'] == 0, 'nonfinite temporal sample')
        if stage in ('fine_publish', 'rebase_completed', 'synchronized'):
            vals = [e[k] for k in ('maxAbsPressureRaw', 'maxWindMps', 'minTempC', 'maxTempC')]
            check(all(type(v) in (int, float) and math.isfinite(v) for v in vals),
                  'missing or nonfinite published snapshot')
        if stage == 'fine_step_completed':
            check(1 <= e['elapsedTicks'] <= 3 and e['sweeps'] > 0
                  and e['domainTick'] == e['physicalTick'], 'fine step timing/budget')
        elif stage in ('merge_completed', 'projection_completed', 'rebase_completed', 'synchronized'):
            check(e['domainTick'] == e['physicalTick'], 'domain/global synchronization tick')
    check(pending_publish is None, 'missing fine batch publication')
    n = run['measurementTarget']
    check(type(n) is int and 2 <= n <= 40, 'temporal measurement budget')
    syncs = by_stage['synchronized']
    check([e['cycle'] for e in syncs] == list(range(1, n + 1)), 'synchronized cycle coverage')
    previous = 0
    previous_tick = None
    fine_steps = by_stage['fine_step_completed']
    check(bool(fine_steps), 'no actual temporal fine step')
    check(any(e['targetRegion'] == 3 for e in by_stage['detection_completed']), 'port never owned by core')
    # A fine worker can run between global cycles; associate by observed sequence,
    # not by wall-clock game tick or an assumed fixed number of substeps.
    for sync in syncs:
        cycle_events = [e for e in events if previous < e['sequence'] <= sync['sequence']]
        stages = [e['stage'] for e in cycle_events]
        required = ['detection_completed', 'merge_completed', 'projection_completed', 'rebase_completed', 'synchronized']
        check(all(stages.count(s) == 1 for s in required), 'global cycle stage coverage')
        if all(s in stages for s in required):
            check([stages.index(s) for s in required] == sorted(stages.index(s) for s in required),
                  'global cycle stage ordering')
            matched = [cycle_events[stages.index(s)] for s in required]
            check(all(e['physicalTick'] == sync['physicalTick'] for e in matched), 'cycle physical tick mismatch')
            check(all(e['geometry'] == sync['geometry'] for e in matched[1:]), 'merge/rebase geometry mismatch')
        # Require contiguous completed fine intervals between synchronized
        # boundaries. First cycle may start at patch creation, with no fine step.
        if previous_tick is not None:
            cursor = previous_tick
            for e in cycle_events:
                if e['stage'] == 'fine_step_completed':
                    check(e['physicalTick'] - e['elapsedTicks'] == cursor, 'fine interval gap/overlap')
                    cursor = e['physicalTick']
                elif e['stage'] == 'merge_completed':
                    check(e['domainTick'] == cursor, 'merge precedes completed fine intervals')
            check(cursor == sync['physicalTick'] and sync['physicalTick'] > previous_tick,
                  'fine intervals do not reach next global synchronization')
        previous_tick = sync['physicalTick']
        previous = sync['sequence']
    check(previous == len(events), 'events after final synchronized cycle')
    return errors
