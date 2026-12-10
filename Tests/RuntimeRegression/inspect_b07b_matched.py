"""Replay exact B07b pacing evidence and describe matched observations, not conservation."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import tempfile
import zipfile
from inspect_b07b_pacing import inspect, compare, need

LABELS = ('legacy', 'coarse', 'affine')
SOLVERS = {'legacy':'Legacy','coarse':'CoupledCoarse','affine':'RhsOnly'}
REGIONS = ('A', 'B', 'corridor', 'ductRoom')
METRICS = {'trajectory.csv': ('meanGaugePa', 'minGaugePa', 'maxGaugePa', 'minTempC', 'maxTempC', 'maxWindMps'),
           'thermo.csv': ('meanTempC', 'idealDryMassProxyKg'),
           'flows.csv': ('standardVolumeFlow',)}


def delta_series(candidate, reference, table, group, field):
    a, b = candidate['observations'][table], reference['observations'][table]
    need(len(a) == len(b) == 41, 'comparison sample count')
    out = []
    for i, (x, y) in enumerate(zip(a, b)):
        need(x['cycle'] == y['cycle'] == i and x['gameTick'] == y['gameTick'], 'comparison sample identity')
        v, w = x['values'][group][field], y['values'][group][field]
        need(math.isfinite(v) and math.isfinite(w), 'nonfinite comparison')
        d = v-w
        need(math.isfinite(d), 'nonfinite difference')
        out.append(dict(cycle=i, gameTick=x['gameTick'], affine=v, reference=w, delta=d))
    return dict(maxAbs=max(abs(r['delta']) for r in out), peak=max(out, key=lambda r: abs(r['delta'])),
                rms=math.sqrt(sum(r['delta']**2 for r in out)/len(out)), final=out[-1], samples=out)


def describe(arms):
    c = compare([arms[k] for k in LABELS])
    need(c['clockMatched'] and c['observedLaunchSettingsMatch'], 'unmatched clocks/settings')
    comparisons = {}
    for reference in ('legacy', 'coarse'):
        comparisons[reference] = {}
        for table, fields in METRICS.items():
            groups = REGIONS if table != 'flows.csv' else ('inside', 'outside')
            comparisons[reference][table] = {g: {f: delta_series(arms['affine'], arms[reference], table, g, f)
                                                for f in fields} for g in groups}
    return dict(disposition='MATCHED_OBSERVATIONS_COLLECTED_ACCOUNTING_OPEN', clock=c,
                observationsPerArm=41, comparisons=comparisons,
                referenceRoles={'legacy': 'uncoupled regions A/B/corridor only',
                                'coarse': 'ductRoom and grille descriptive control, not independent ground truth'},
                limitations=['same-tick callback visibility uncontrolled', 'full applied exogenous history not captured',
                             'instantaneous flow not integrated accepted transport', 'dry mass proxy is not conservation',
                             'descriptive differences, no new acceptance thresholds or gate changes'])


def require_arm_identity(label, rid, seen, launcher, run, assembly):
    need(isinstance(rid,str) and bool(rid) and rid not in seen,'duplicate/missing arm run ID')
    need(launcher['solver']==run['solver']==SOLVERS[label], 'arm solver identity '+label)
    need(launcher['assemblyMvid'].lower()==run['assemblyMvid'].lower()==assembly['MVID'].lower(), 'loaded assembly identity '+label)
    seen.add(rid)


def verify_archive(path, expected_sha):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    need(actual == expected_sha.lower(), 'evidence archive SHA256 mismatch')
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as tmp:
        names = z.namelist()
        need(len(names) == len(set(names)) and z.testzip() is None, 'archive names/CRC')
        manifest = json.loads(z.read('manifest.json'))
        need(len(manifest) == len(names)-1 and {e['name'] for e in manifest} == set(names)-{'manifest.json'}, 'manifest coverage')
        for e in manifest:
            b = z.read(e['name'])
            need(len(b) == e['bytes'] and hashlib.sha256(b).hexdigest() == e['sha256'], 'manifest digest '+e['name'])
        result = json.loads(z.read('result.json'))
        need(result['failure'] is None and result['harnessAttempts'] == result['nativeRunRoots'] == 3
             and result['managedPass'] and result['pythonPass'] and result['buildDeployPass']
             and not result['commitCreated'], 'pilot result')
        need([a['label'] for a in result['arms']] == list(LABELS), 'arm order')
        arms = {}; seen = set()
        for a in result['arms']:
            label = a['label']; need(a['pacing']=='PASS' and a['cycles']==40 and a['producerTicks']==240 and len(a['runIds'])==1, 'arm result')
            rid = a['runIds'][0]; prefix = 'runs/'+rid+'/'
            # Only copy named input files to fixed output paths; no archive extraction.
            root = Path(tmp)/label; (root/'result').mkdir(parents=True)
            for name in ('launcher.json', 'result/run.json', 'result/b07b-ticks.csv', 'result/b07b-cycles.csv',
                         'result/trajectory.csv', 'result/thermo.csv', 'result/flows.csv', 'result/scenario.csv'):
                (root/name).write_bytes(z.read(prefix+name))
            need(prefix+'bootstrap-error.txt' not in names, 'bootstrap failure')
            launcher=json.loads((root/'launcher.json').read_text(encoding='utf-8-sig'))
            need(launcher['assemblySha256'].lower()==result['assembly']['SHA256'].lower()
                 and launcher['assemblyMvid'].lower()==result['assembly']['MVID'].lower(), 'assembly identity')
            run=json.loads((root/'result/run.json').read_text(encoding='utf-8-sig'))
            require_arm_identity(label,rid,seen,launcher,run,result['assembly'])
            need(launcher['baseSaveSha256'].lower()=='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d', 'fixture identity')
            arms[label] = inspect(root)
            need(arms[label] == json.loads(z.read(label+'-pacing.json')), 'stored pacing differs from raw evidence')
        need(result['arms'][-1]['numerical']=='PASS' and result['arms'][-1]['physical']=='PASS_WITHIN_SCREEN', 'candidate result')
        numerical=json.loads(z.read('affine-numerical.json'))
        need(numerical['referenceWithinGate'] and numerical['regionalWithinGate'] and numerical['physicalWithinScreen'], 'candidate reported gates')
        out = describe(arms)
        need(out['clock']==json.loads(z.read('paced-comparison.json')), 'stored schedule comparison mismatch')
        out.update(archiveSha256=actual, manifestEntries=len(manifest), assembly=result['assembly'],
                   reportedNumericalGate='PASS', reportedPhysicalScreen='PASS_WITHIN_SCREEN', nativeRunsReplayed=3)
        return out


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path); parser.add_argument('--sha256',required=True); parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    args.output.write_text(json.dumps(verify_archive(args.archive,args.sha256),indent=2,allow_nan=False)+'\n',encoding='utf-8')
