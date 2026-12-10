"""B07b historical R10 cadence screen, not matched physical acceptance."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile

REGIONS = {'ductRoom': 35, 'A': 144, 'B': 144, 'corridor': 9}
PORTS = {'inside', 'outside'}
FIXTURE = '66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
GAME = '1.7.5028 rev893'
HEAD = 'da48490f48fa894080851cb531a7148abea25205'
TARGET_TICKS = (120, 240, 260)
BASE_ARMS = {'legacy': ('Legacy', 'Summary'), 'coarse': ('CoupledCoarse', 'Summary'),
             'affine': ('RhsOnly', 'Summary'), 'affine-detail': ('RhsOnly', 'Detailed')}
TRIAL_ARMS = {'affine-detail': ('RhsOnly', 'Detailed')}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(z, name):
    return json.loads(z.read(name).decode('utf-8-sig'))


def verify(z):
    names = z.namelist()
    need(len(names) == len(set(names)), 'duplicate ZIP member')
    manifest = read_json(z, 'manifest.json')
    listed = [e['name'] for e in manifest]
    need(len(listed) == len(set(listed)) and set(names) == set(listed) | {'manifest.json'}
         and 'manifest.json' not in listed, 'manifest coverage')
    need(z.testzip() is None, 'archive CRC')
    for entry in manifest:
        data = z.read(entry['name'])
        need(len(data) == entry['bytes'] and digest(data) == entry['sha256'],
             'manifest mismatch: ' + entry['name'])
    return len(manifest)


def table(z, name, keys, fields, ticks=None):
    reader = csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig')))
    key_field = keys[0] if keys else None
    expected = {'cycle', 'gameTick'} | ({key_field} if key_field else set()) | set(fields)
    need(reader.fieldnames is not None and expected <= set(reader.fieldnames)
         and len(reader.fieldnames) == len(set(reader.fieldnames)), 'CSV schema: ' + name)
    rows = {}
    for row in reader:
        need(None not in row and all(v is not None for v in row.values()), 'CSV row: ' + name)
        c, t = int(row['cycle']), int(row['gameTick'])
        key = row[key_field] if key_field else 'scenario'
        need(0 <= c <= 40 and (key in keys[1] if keys else True), 'unexpected row: ' + name)
        need((c, key) not in rows, 'duplicate row: ' + name)
        if keys is None: need(row.get('scenario')=='R10','scenario row identity')
        values = {f: float(row[f]) for f in fields}
        need(all(math.isfinite(v) for v in values.values()), 'nonfinite: ' + name)
        rows[c, key] = dict(gameTick=t, **values)
    ids = keys[1] if keys else {'scenario'}
    need(set(rows) == {(c, k) for c in range(41) for k in ids}, 'missing rows: ' + name)
    observed = [rows[c, next(iter(ids))]['gameTick'] for c in range(41)]
    need(all(rows[c, k]['gameTick'] == observed[c] for c in range(41) for k in ids), 'cycle tick mismatch: ' + name)
    need(all(a < b for a, b in zip(observed, observed[1:])), 'non-increasing ticks: ' + name)
    if ticks is not None:
        need(observed == ticks, 'cross-table tick mismatch: ' + name)
    return rows, observed


def brackets(ticks, target):
    need(ticks and ticks[0] <= target <= ticks[-1], 'target outside observed window')
    return max(i for i, t in enumerate(ticks) if t <= target), min(i for i, t in enumerate(ticks) if t >= target)


def load_run(z, arm, assembly):
    rid, = arm['runIds']
    need('/' not in rid and '\\' not in rid, 'invalid run id')
    prefix = 'runs/' + rid + '/'
    launch = read_json(z, prefix + 'launcher.json')
    run = read_json(z, prefix + 'result/run.json')
    fixture = read_json(z, prefix + 'result/fixture.json')
    for k, v in {'gameVersion': GAME, 'revision': HEAD, 'fixture': 'C', 'scenario': 'R10',
                 'solver': arm['solver'], 'profile': 'Off', 'warmup': 0, 'measure': 40,
                 'roomWidth': 12, 'roomHeight': 12, 'corridorLength': 9, 'corridorWidth': 1,
                 'ductPressurePa': 200, 'lobePressureDifferencePa': 200,
                 'geometryVersion': 1, 'b07Timing': arm['mode']}.items():
        need(launch.get(k) == v, 'launcher mismatch: ' + k)
    need(launch['baseSaveSha256'].lower() == FIXTURE and
         launch['assemblyMvid'].lower() == run['assemblyMvid'].lower() == assembly['MVID'].lower() and
         launch['assemblySha256'].lower() == assembly['SHA256'].lower(), 'fixture/DLL mismatch')
    need(all(launch.get(k) is None for k in ('fanSchedule', 'ventSchedule', 'doorSchedule', 'grilleSchedule', 'ductSchedule')),
         'unexpected schedule')
    for k, v in {'status': 'completed', 'reason': 'target_reached', 'scenario': 'R10', 'solver': arm['solver'],
                 'profile': 'Off', 'armTick': 1, 'startTick': 6, 'warmupTarget': 0, 'warmupCompleted': 0,
                 'measurementTarget': 40, 'measurementCompleted': 40, 'pressureIterations': 24,
                 'jacobiConfigured': False, 'temporalProbe': False, 'intervalTicks': 6}.items():
        need(run.get(k) == v, 'run mismatch: ' + k)
    for k in ('b05Affine', 'b06R10Affine', 'b06R10Aggregate'):
        need(bool(run.get(k)) == (arm['solver'] == 'RhsOnly') and
             bool(launch.get(k)) == (arm['solver'] == 'RhsOnly'), 'affine selector mismatch: ' + k)
    need(fixture['scenario'] == 'R10' and fixture['seedTempC'] == 21 and
         fixture['roomGaugePa'] == fixture['lobePressureDifferencePa'] == 200 and
         [fixture[k] for k in ('ductRoomCells', 'aCells', 'bCells', 'corridorCells')] == list(REGIONS.values()), 'fixture geometry')
    p, ticks = table(z, prefix + 'result/trajectory.csv', ('region', REGIONS),
                     ('cells', 'meanGaugePa', 'minGaugePa', 'maxGaugePa', 'minTempC', 'maxTempC', 'maxWindMps'))
    t, _ = table(z, prefix + 'result/thermo.csv', ('region', REGIONS),
                 ('cells', 'ambientPa', 'meanTempC', 'idealDryMassProxyKg'), ticks)
    f, _ = table(z, prefix + 'result/flows.csv', ('port', PORTS), ('x', 'z', 'standardVolumeFlow'), ticks)
    s, _ = table(z, prefix + 'result/scenario.csv', None,
                 ('roomSealed', 'roomCells', 'openGrilles', 'skyPorts', 'activeSkyPorts', 'skyStandardFlow', 'ductNodes', 'ductComponents'), ticks)
    need(ticks[0] == run['armTick'] and ticks[-1] == run['endTick'] and
         run['endTick'] - run['startTick'] == arm['measuredTicks'], 'window identity')
    for c in range(41):
        for k, count in REGIONS.items():
            need(p[c, k]['cells'] == t[c, k]['cells'] == count, 'region count')
        need(s[c, 'scenario'] == s[0, 'scenario'] | {'gameTick': ticks[c]}, 'scenario topology changed')
    def sample(c):
        return dict(cycle=c, gameTick=ticks[c], elapsedFromArm=ticks[c]-run['armTick'],
                    regions={k: {**p[c, k], **t[c, k],
                                 'proxyDeltaKg': t[c, k]['idealDryMassProxyKg']-t[0, k]['idealDryMassProxyKg']}
                             for k in REGIONS}, ports={k: f[c, k] for k in sorted(PORTS)})
    return dict(runId=rid, solver=arm['solver'], mode=arm['mode'], assembly=assembly,
                physical=arm['physical'], measuredTicks=arm['measuredTicks'], sampleTicks=ticks,
                initial=sample(0), initialScenario=s[0,'scenario'], cycle40=sample(40), fixture=fixture,
                targets={str(target): dict(exact=ticks[lo] == ticks[hi],
                                           before=sample(lo), after=sample(hi))
                         for target in TARGET_TICKS for lo, hi in [brackets(ticks, target)]})


def inspect_archive(path, expected):
    with zipfile.ZipFile(path) as z:
        count = verify(z)
        result = read_json(z, 'result.json')
        need(result['head'] == HEAD and result['failure'] is None and result['buildDeployPass'] and
             result['managedPass'] and result['pythonPass'], 'invalid historical result')
        arms = result['arms']
        need(len(arms) == len(expected) and {a['label'] for a in arms} == set(expected), 'arm coverage')
        runs = {}
        for arm in arms:
            need((arm['solver'], arm['mode']) == expected[arm['label']] and arm['exitCode'] == 0 and
                 arm['timing'] == 'PASS' and arm['cycles'] == 40 and
                 arm['numerical'] == ('PASS' if arm['solver'] == 'RhsOnly' else 'CONTROL_COLLECTED'), 'arm failure')
            runs[arm['label']] = load_run(z, arm, result['assembly'])
        return dict(name=path.name, sha256=digest(path.read_bytes()), manifestEntries=count), runs


def inspect(baseline, candidate):
    b, controls = inspect_archive(baseline, BASE_ARMS)
    c, trial = inspect_archive(candidate, TRIAL_ARMS)
    runs = {**controls, 'affine-optimized': trial['affine-detail']}
    first = runs['legacy']
    need(all(r['initial'] == first['initial'] and r['initialScenario']==first['initialScenario'] and r['fixture'] == first['fixture'] for r in runs.values()),
         'initial recorded states differ')
    common = sorted(set.intersection(*(set(r['sampleTicks']) for r in runs.values())))
    return dict(schema='ao.b07.r10-historical-cadence.v1',
                disposition='HISTORICAL_SCREEN_ONLY_MATCHED_GATE_OPEN', inputs=[b, c],
                targetGameTicks=list(TARGET_TICKS), commonSampleTicks=common,
                limitations=['Targets are exploratory historical sample brackets, not exact-time states unless exact is true.',
                             'Sample ticks describe observed synchronized snapshots, not exact solve dispatch/transport intervals.',
                             'Equal sample tick does not imply equal solve counts or source history.',
                             'Different assemblies and unpaired asynchronous runs; no causal comparison.',
                             'Dry mass proxy is not measured mass; flow rows are instantaneous, not integrated transport.'], runs=runs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(inspect(args.baseline, args.candidate), indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
