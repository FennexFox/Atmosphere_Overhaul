"""Independent opt-in native failure-path evidence gate (never a physical PASS)."""
import argparse
import csv
import json
import math
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def read_probe(path):
    values = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        key, value = line.split('=', 1)
        require(key and key not in values, 'duplicate/empty native probe field')
        values[key] = value
    return values


def inspect(root):
    launch = load_json(root / 'launcher.json')
    mode = launch['nativeProbe']
    require(launch['schema'] == 'ao.regression-launch.v1' and launch['operation'] == 'run'
            and launch['solver'] == 'CoupledCoarse' and launch['profile'] == 'Off'
            and launch['matrixTrace'] is True and launch['warmup'] == 0
            and launch.get('jacobiSweeps') is None and launch.get('stiffnessDivisor') is None
            and launch['ductPressurePa'] == launch['lobePressureDifferencePa'] == 200,
            'unsupported native probe request')
    mvid = launch['assemblyMvid'].lower()
    baseline = (root / 'baseline.txt').read_text(encoding='utf-8-sig').strip()
    tick, map_id, width, height = map(int, baseline.split(','))
    require(width > 0 and height > 0 and tick >= 0, 'invalid baseline')
    descriptor = (root / 'fixture-base.txt').read_text(encoding='utf-8-sig').strip()
    fields = descriptor.split(',')
    require(len(fields) == 13 and fields[1] == launch['fixture']
            and ','.join(fields[8:12]) == baseline
            and fields[12].lower() == launch['baseSaveSha256'].lower(), 'fixture descriptor identity')
    for name, expected in [('isolated-ready.txt', mvid), ('autoload-dispatched.txt', mvid),
                           ('autoload-identity-confirmed.txt', baseline),
                           ('background-confirmed.txt', 'true'),
                           ('fixture-replay-confirmed.txt', descriptor)]:
        actual = (root / name).read_text(encoding='utf-8-sig').strip()
        require(actual.lower() == expected.lower(), 'replay handshake: ' + name)
    result = root / 'result'
    if mode == 'WallLeak':
        require(launch['fixture'] == 'B' and fields[0] == 'ao.fixture-base.v4'
                and launch['geometryVersion'] == 4 and launch['scenario'] == 'Default'
                and launch['measure'] == 5 and not launch.get('temporalProbe', False)
                and launch['fanSchedule'] == '0:0' and launch['doorSchedule'] == '0:0,1:1,2:0'
                and launch['ventSchedule'] == '0:0,3:1,4:0'
                and launch['grilleSchedule'] == '0:1' and launch['ductSchedule'] == '0:1',
                'wall-leak request mismatch')
        run = load_json(result / 'run.json')
        check_run(run, launch, map_id)
        require(run['status'] == 'completed' and run['reason'] == 'target_reached'
                and run['measurementCompleted'] == 5, 'wall-leak replay did not complete')
        inspect_wall(result, run, map_id, mvid, width, height, int(fields[6]), int(fields[7]))
        return mode
    require(mode in ('Arm', 'FineFault', 'Export') and launch['fixture'] == 'C'
            and fields[0] == 'ao.fixture-base.v1' and launch['scenario'] == 'R10'
            and launch['measure'] == 10 and launch.get('temporalProbe', False) == (mode != 'Arm'),
            'failure probe request mismatch')
    p = read_probe(result / 'native-probe.txt')
    require(p['schema'] == 'ao.native-probe.v1' and p['mode'] == mode
            and p['assemblyMvid'].lower() == mvid and int(p['mapId']) == map_id,
            'native probe identity')
    for key in ('injected', 'paused', 'ownerCleared', 'runCleared', 'fixtureCleared',
                'tasksCleared', 'diagnosticsOff', 'matrixOff', 'observationOff',
                'temporalProbeOff', 'profilerOff'):
        require(p[key] == '1', 'native probe failed: ' + key)
    measured = int(p['measured'])
    require(int(p['completedDelta']) == measured, 'primary completion count changed')
    io_error = p['error'] in ('IOException', 'UnauthorizedAccessException')
    if mode == 'Arm':
        require(p['reason'] == 'bootstrap_failed' and p['finishCompleted'] == '0'
                and measured == 0 and p['armRejected'] == '1' and io_error
                and (root / 'bootstrap-error.txt').is_file()
                and 'Regression window refused to arm.' in (root / 'bootstrap-error.txt').read_text(encoding='utf-8-sig')
                and not (result / 'run.json').exists(), 'arm did not fail at required progress write')
    elif mode == 'Export':
        require(p['reason'] == 'target_reached' and p['finishCompleted'] == '1'
                and measured == 10 and p['capturesActiveBeforeFinish'] == '1'
                and p['exportWriteAttempt'] == '1' and io_error
                and not (result / 'simulation-observation.json').is_file()
                and not (result / 'run.json').exists(), 'export did not fail at observation write')
    else:
        require(p['reason'] == 'conditions_changed' and p['finishCompleted'] == '0'
                and p['capturesActiveBeforeFinish'] == '1' and p['faultCollected'] == '1'
                and 1 <= measured < 10 and measured == int(p['faultMeasured']),
                'fine fault did not invalidate the native window')
        run = load_json(result / 'run.json')
        check_run(run, launch, map_id)
        require(run['status'] == 'aborted' and run['reason'] == p['reason']
                and run['measurementCompleted'] == measured and run['temporalProbe'] is True,
                'fine fault abort record mismatch')
        obs = load_json(result / 'simulation-observation.json')
        require(obs['schema'] == 'ao.simulation-observation.v1' and obs['assemblyMvid'].lower() == mvid
                and obs['mapId'] == map_id and obs['width'] == width and obs['height'] == height
                and obs['dropped'] == obs['errors'] == 0, 'fine fault observation identity/loss')
        events = obs['events']
        require([e['sequence'] for e in events] == list(range(1, len(events)+1)), 'observation ordering')
        failures = [e for e in events if e['stage'] == 'fine_task_failed']
        require(len(failures) == 1 and events[-1] == failures[0] and failures[0]['path'] == 'temporal',
                'fault missing, duplicated, or followed by new simulation events')
        syncs = [e for e in events if e['stage'] == 'synchronized']
        require([e['cycle'] for e in syncs] == list(range(1, measured+1)), 'synchronization coverage')
        # physicalTick is last published snapshot tick, NOT the injected failure tick.
        require(syncs[-1]['physicalTick'] <= int(p['faultTick']) <= run['endTick'], 'fault tick outside window')
    return mode


def check_run(run, launch, map_id):
    require(run['schema'] == 'ao.regression-window.v1' and run['assemblyMvid'].lower() == launch['assemblyMvid'].lower()
            and run['mapId'] == map_id and run['solver'] == launch['solver'] and run['profile'] == launch['profile']
            and run['scenario'] == launch['scenario'] and run['measurementTarget'] == launch['measure']
            and run['warmupTarget'] == run['warmupCompleted'] == 0, 'run identity mismatch')


def inspect_wall(result, run, map_id, mvid, width, height, ox, oz):
    with (result / 'wall-leak-probe.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    expected = [('initial', 0, 0, 0), ('door', 1, 1, 0), ('door', 2, 0, 0),
                ('vent', 3, 0, 1), ('vent', 4, 0, 0)]
    require([(r['stage'], int(r['completed']), int(r['doorOpen']), int(r['ventOpen'])) for r in rows] == expected,
            'wall-leak transition coverage/order')
    ticks = [int(r['gameTick']) for r in rows]
    require(ticks[0] == run['armTick'] and ticks[-1] < run['endTick']
            and all(a < b for a, b in zip(ticks, ticks[1:])), 'wall-leak timing')
    for r in rows:
        require(int(r['mapId']) == map_id and r['assemblyMvid'].lower() == mvid
                and int(r['tableCount']) > 0, 'wall-leak table missing/identity mismatch')
        for name, x, z in [('door', 2, 5), ('vent', 6, 25)]:
            center = (oz+z)*width+ox+x
            require(0 < center-1 < center+1 < width*height
                    and [int(r[name+s]) for s in ('A','Center','B')] == [center-1, center, center+1],
                    'wall-leak pair coordinate mismatch')
            masks = [float(r[name+s]) for s in ('MaskA','MaskCenter','MaskB')]
            opened = int(r[name+'Open'])
            require(all(math.isfinite(v) and 0 <= v <= 1 for v in masks)
                    and masks[0] > 0 and masks[2] > 0 and (masks[1] > 0) == bool(opened),
                    'wall-leak barrier mask mismatch')
            air, heat = float(r[name+'Air']), float(r[name+'Heat'])
            require(int(r[name+'Pairs']) == 1-opened and math.isfinite(air) and math.isfinite(heat)
                    and ((air == heat == 0) if opened else (air > 0 and heat > 0)),
                    'wall-leak stale/missing pair or conductance: ' + name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    args = p.parse_args()
    try:
        mode = inspect(args.root)
        print(f'PASS: native probe {mode}; expected path evidence only, not physical validation')
        return 0
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, AttributeError, IndexError) as ex:
        print('FAIL: native probe:', ex)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
