"""Read-only R01 control evidence: observed stages, never candidate admission."""
import io
import json
import math
import zipfile
from pathlib import Path
from inspect_matrix_trace import inspect, check_state

SAVE = '66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
DLL = 'd4967738172920eca5ac199fde6097f5ce9bf9768aff8a7f172226083b7c9cd9'
MVID = '442012ce-1594-41da-aa40-c9eabe054225'


def need(ok, why):
    if not ok:
        raise ValueError(why)


def state_row(state, scale, solve, sweep, stage):
    q = [abs(x) / scale['fPerQ'] for x in state['exactFlow']]
    rq = [abs(x) / scale['fPerQ'] for x in state['recordedFlow']]
    p = [abs(x) * scale['paPerUnit'] for x in state['portPressureUnits']]
    need(bool(q) and all(math.isfinite(x) for x in q + rq + p), 'nonfinite state')
    return dict(solve=solve, sweep=sweep, stage=stage, maxExactQ=max(q),
                maxRecordedQ=max(rq), maxPortPa=max(p), recorded=state['recorded'])


def stages(trace, solver, run):
    inspect(trace, solver, run['assemblyMvid'], 40, run=run)
    need(len(trace['solveEnds']) == 40 and len(trace['corrections']) == 120, 'trace coverage')
    rows = []
    by_solve = {}
    for record in trace['corrections']:
        s, w = record['solve'], record['sweep']
        need(record['nozzleCount'] == 0 and len(record['ports']) == 2, 'passive R01 ports')
        need(w in (8, 16, 24), 'correction sweep')
        by_solve.setdefault(s, []).append(record)
        for stage in ('before', 'after'):
            rows.append(state_row(record[stage], record, s, w, stage))
    finals = []
    for end in trace['solveEnds']:
        s = end['solve']
        group = by_solve[s]
        need([r['sweep'] for r in group] == [8, 16, 24] and end['sweeps'] == 24, 'SOR24 schedule')
        scale = group[-1]
        need(all(r['fPerQ'] == scale['fPerQ'] and r['paPerUnit'] == scale['paPerUnit'] for r in group), 'within-solve scale change')
        final = end['final']
        check_state(final, len(scale['ports']), 0)
        need(final['recorded'], 'terminal record missing')
        finals.append(state_row(final, scale, s, 24, 'terminal'))
    return dict(firstPreCorrection=rows[0], observedScratchPeak=max(rows, key=lambda r:r['maxExactQ']),
                observedTerminalPeak=max(finals, key=lambda r:r['maxExactQ']),
                observedRecordedPeak=max(finals, key=lambda r:r['maxRecordedQ']),
                scratchObservationsAbove20=sum(r['maxExactQ'] > 20 for r in rows),
                terminalObservationsAbove6=sum(r['maxExactQ'] > 6 for r in finals),
                correctionObservations=rows, terminalObservations=finals,
                candidateAdmission='NOT_EVALUATED', fullPressureEnvelopeEvaluated=False)


def archive_traces(z, depth=0):
    need(depth <= 3, 'nested archive depth')
    need(z.testzip() is None, 'archive CRC')
    names = z.namelist()
    need(len(set(names)) == len(names), 'duplicate archive names')
    for n in names:
        if n.endswith('/result/matrix-trace.json') or n == 'result/matrix-trace.json':
            prefix = n[:-len('result/matrix-trace.json')]
            launcher = prefix + 'launcher.json'
            run = prefix + 'result/run.json'
            need(launcher in names and run in names, 'missing trace identity: ' + n)
            fixture=prefix+'result/fixture.json'
            yield (*[json.loads(z.read(k).decode('utf-8-sig')) for k in (launcher, run, n)],
                   json.loads(z.read(fixture).decode('utf-8-sig')) if fixture in names else None)
        elif n.lower().endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(z.read(n))) as inner:
                yield from archive_traces(inner, depth+1)


def require_seed_identity(launch, fixture):
    need(isinstance(fixture,dict) and fixture.get('schema')=='ao.regression-fixture.v1'
         and fixture.get('fixture')=='C' and type(fixture.get('roomGaugePa')) is int
         and fixture['roomGaugePa']==launch['ductPressurePa']
         and type(fixture.get('lobePressureDifferencePa')) is int
         and fixture['lobePressureDifferencePa']==launch['lobePressureDifferencePa'],
         'R01 runtime fixture seed identity')


def review(path):
    arms = {}
    with zipfile.ZipFile(path) as z:
        for l, r, trace, fixture in archive_traces(z):
            if l.get('fixture') != 'C' or l.get('ductPressurePa') not in (600,1600):
                continue
            seed, solver = l['ductPressurePa'], l['solver']
            need(solver in ('Legacy','CoupledCoarse'), 'solver')
            expected = dict(operation='run', fixture='C', scenario='R10', geometryVersion=1, measure=40,
                            warmup=0, profile='Off', lobePressureDifferencePa=200, matrixTrace=True,
                            gameVersion='1.7.5028 rev893')
            need(all(l.get(k)==v for k,v in expected.items()), 'R01 launcher contract')
            need(l['baseSaveSha256'].lower()==SAVE and l['assemblyMvid'].lower()==MVID and l['assemblySha256'].lower()==DLL, 'R01 historical identity')
            need(r['status']=='completed' and r['measurementCompleted']==40 and r['pressureIterations']==24 and r['assemblyMvid'].lower()==MVID, 'R01 completion')
            require_seed_identity(l,fixture)
            key = str(seed)+'-'+solver
            need(key not in arms, 'duplicate '+key)
            arms[key] = stages(trace,solver,r)
    need(set(arms)=={str(p)+'-'+s for p in (600,1600) for s in ('Legacy','CoupledCoarse')}, 'missing R01 control')
    return dict(disposition='HISTORICAL_CONTROL_SCREEN_ONLY', arms=arms, pressureCapPa=2000, scratchCapQ=20, recordCapQ=6, original4000='OUTSIDE_CURRENT_CAP_NOT_WAIVED')
