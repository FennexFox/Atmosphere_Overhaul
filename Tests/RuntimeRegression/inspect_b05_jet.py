"""R12Jet real-building Legacy control. Not an affine or conservation verdict."""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path


def need(ok, message):
    if not ok:
        raise ValueError('R12Jet: ' + message)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def nums(row, *keys):
    out = [float(row[k]) for k in keys]
    need(all(math.isfinite(x) for x in out), 'nonfinite ' + ','.join(keys))
    return out


def ints(row, *keys):
    return [int(row[k]) for k in keys]


def sequence(text, cast):
    return [cast(x) for x in text.split(';')] if text else []


def verify_rows(windows, sources, ticks, fixture):
    by_cycle = defaultdict(list)
    for row in sources:
        cycle = int(row['cycle'])
        need(cycle > 0 and cycle in ticks, 'unexpected source cycle')
        by_cycle[cycle].append(row)
    need([int(r['cycle']) for r in windows] == sorted(ticks), 'window coverage')
    owner = None
    shape = None
    previous_fuel = None
    positive = 0
    multi = 0
    positive_multi = 0
    source_max = 0
    total_accepted = 0.0
    total_scaled = 0.0
    elapsed = []
    for r in windows:
        cycle, tick, ident, cx, cz, width, height, registered, prepared, count, pumps, game_ticks, substeps, pending, running, flamed = ints(
            r, 'cycle', 'gameTick', 'ownerId', 'centerX', 'centerZ', 'width', 'height', 'registered', 'prepared', 'sources', 'pumps', 'elapsedGameTicks', 'substeps', 'gasQueuePending', 'running', 'flamedOut')
        power, fuel, dt, acceleration = nums(r, 'power', 'fuel', 'dt', 'acceleration')
        need(tick == ticks[cycle] and ident > 0 and (cx, cz) == (fixture['originX'] + 1, fixture['originZ'] + 5), 'building identity/tick')
        need(width >= 3 and height >= 3 and 0 < cx < width-1 and 0 < cz < height-1, 'map dimensions')
        if owner is None:
            owner, shape = ident, (width, height)
        need(owner == ident and shape == (width, height), 'owner/map changed')
        need(math.isclose(power, .001, rel_tol=1e-6) and 0 <= fuel <= 500.0001 and dt > 0 and acceleration > 0, 'power/fuel/scales')
        need(previous_fuel is None or fuel <= previous_fuel + 1e-5, 'unexpected refueling')
        previous_fuel = fuel
        need(running in (0,1) and flamed in (0,1) and 0 <= registered <= 39 and prepared >= 0 and count == pumps and 0 <= count <= 39, 'registration/source shape')
        need(pending == 0, 'main-thread handoff queue not cleared')
        cycle_sources = by_cycle[cycle]
        need([int(s['index']) for s in cycle_sources] == list(range(count)), 'source coverage/order')
        if cycle == 0:
            need(count == prepared == game_ticks == substeps == 0, 'unadvanced seed')
            continue
        need(game_ticks > 0 and (1 if count else 0) <= substeps <= 512, 'actual cadence/substeps')
        elapsed.append(game_ticks)
        source_max = max(source_max, count)
        multi += count > 1
        endpoints = set()
        commands_seen = 0
        accepted_this_cycle = 0.
        for s in cycle_sources:
            st, inlet, outlet, commands, pin_a, pin_b = ints(s,'gameTick','inlet','outlet','commandCount','pinInlet','pinOutlet')
            command_ticks, nominal, requested, rate, head, swept, pin_pa, pin_pb, scaled, accepted, water, speed, dx, dz = nums(s,'commandTicks','nominalVolumes','requestedRate','rate','head','sweptPerPa','pinInletPressure','pinOutletPressure','scaledVolumes','acceptedVolumes','acceptedWater','speed','dirX','dirZ')
            need(st == tick and inlet == cz*width+cx+2 and 0 <= outlet < width*height, 'actual endpoints')
            ox, oz = outlet%width, outlet//width
            need(cx-13 <= ox <= cx-2 and abs(oz-cz) <= 1 and (inlet,outlet) not in endpoints, 'west exhaust footprint/duplicate')
            endpoints.add((inlet,outlet))
            need(commands > 0 and command_ticks > 0 and nominal > 0, 'ordinary registered command not captured')
            commands_seen += commands
            need(pin_a in (0,1) and pin_b in (0,1) and requested >= 0 and 0 <= rate <= requested and head > 0 and swept >= 0, 'pump domain')
            # Pinning and sweptPerPa are observations, not pre-assumed zero values.
            fp=sequence(s['footprint'],int); weights=sequence(s['weights'],float)
            need(len(fp)==len(weights) and len(set(fp))==len(fp) and all(0<=c<width*height for c in fp), 'inlet spread shape')
            if fp:
                need(inlet in fp and all(math.isfinite(v) and v>0 for v in weights) and abs(sum(weights)-1)<=2e-6, 'inlet spread weights')
            need(not pin_a or not fp, 'pinned inlet unexpectedly spread')
            # Reconstruct the pre-scale volume from actual requested rate and denominator.
            # This is not a conservation check or a direct capture of the pre-scale source.
            expected = rate*dt*acceleration
            need(scaled>=0 and accepted>=0 and water>=0 and speed>=0 and math.isclose(scaled,expected,rel_tol=3e-6,abs_tol=1e-8), 'rate-to-volume transfer')
            need(accepted <= scaled + max(1e-7,scaled*1e-4), 'accepted exceeds scaled source')
            need(dx == -1 and dz == 0, 'westward direction')
            path=sequence(s['path'],int)
            need(path and path[0]==outlet and all(0<=c<width*height for c in path) and all(a-b==1 and a//width==b//width for a,b in zip(path,path[1:])), 'actual transport path')
            need(accepted==0 or len(path)>=2, 'accepted volume without path')
            total_scaled += scaled
            total_accepted += accepted
            accepted_this_cycle += accepted
        need(commands_seen <= prepared, 'source commands exceed prepared commands')
        positive += accepted_this_cycle > 0
        positive_multi += count > 1 and accepted_this_cycle > 0
    # A real low-power transport control must actually exercise multiple pumps
    # and accepted volume. Do not turn lack of registration into a PASS.
    need(positive_multi > 0 and total_accepted > 0, 'no positive multi-source real Jet observation')
    return dict(disposition='REAL_JET_CONTROL_COLLECTED_NOT_CANDIDATE_PASS', cycles=len(elapsed), positiveCycles=positive,
                multiSourceCycles=multi, positiveMultiSourceCycles=positive_multi, maxSources=source_max, totalScaledVolumes=total_scaled,
                totalAcceptedVolumes=total_accepted, elapsedGameTicks=elapsed)


def verify(directory, run, fixture, ticks):
    candidate = run.get('b05Jet',False) is True
    need(run['solver']==('RhsOnly' if candidate else 'Legacy') and run['scenario']=='R12Jet' and run['profile']=='Off' and run.get('b05Affine',False) is candidate
         and run['pressureIterations']==24 and not run['jacobiConfigured'] and run['intervalTicks']==6
         and run['status']=='completed' and run['measurementCompleted']==run['measurementTarget']==40
         and run['warmupTarget']==run['warmupCompleted']==0 and set(ticks)==set(range(41)),
         'control dispatch contract')
    need(all(ticks[i]>ticks[i-1] for i in range(1,41)),'non-increasing Jet completion ticks')
    out=verify_rows(rows(directory/'jet-window.csv'),rows(directory/'jet-control.csv'),ticks,fixture)
    if candidate:
        from inspect_b05_candidate import check
        out['affine']=check(directory.parent,'R12Jet')
        out['disposition']='REAL_JET_TRIAL_COLLECTED_NOT_QUALITY_PASS'
    return out


if __name__ == '__main__':
    root=Path(sys.argv[1]); directory=root/'result'
    read=lambda name:json.loads((directory/name).read_text(encoding='utf-8-sig'))
    run=read('run.json');fixture=read('fixture.json')
    ticks={int(r['cycle']):int(r['gameTick']) for r in rows(directory/'scenario.csv')}
    print(json.dumps(verify(directory,run,fixture,ticks),allow_nan=False))
