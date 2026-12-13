"""Trace the unported sealed bathroom on powered B v4. Never credit an incomplete cycle."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from audit_b10_jet_mixing import f32
from inspect_b06_vent_candidate import projected, LONG_SELECTED, SAVE
from inspect_b10_immediate_r08 import bathroom_balance
from inspect_b10_immediate_vent import BATH, SELECTED, need, obj, rows


def inspect(root, *, bounded=False, split=False, fanlong=False):
    result = root / 'result'
    run = obj(result/'run.json')
    cfg = obj(root/'launcher.json')
    n = run['measurementCompleted']
    ramp = cfg['fanSchedule'] == '0:0,8:10,16:50,24:100,32:0'
    schedule = 'BoundedInterior' if bounded else 'ImmediateGmres'
    if fanlong:
        need(bounded and not split and n == 350 and cfg['fanSchedule'] == '0:0,50:10,100:50,150:100,250:0'
             and cfg['baseSaveSha256'].lower() == SAVE and cfg['doorSchedule'] == '0:0'
             and cfg['ductSchedule'] == cfg['grilleSchedule'] == '0:1'
             and cfg['b10MapOwner'] == run['b10MapOwner'] == 'StagedFan', 'bounded FanLong')
    if bounded:
        need(run.get('b10Schedule') == schedule and run['status'] == 'completed' and n == (350 if fanlong else 40)
             and not ramp and run['pressureIterations'] == 24, 'completed bounded powered run')
    if split:
        need(bounded and cfg['fanSchedule'] == '0:0' and cfg['ductSchedule'] == '0:1,10:0,30:1'
             and cfg['grilleSchedule'] == '0:1' and cfg['doorSchedule'] == '0:0', 'bounded R08')
    need(cfg['b10Schedule'] == schedule and (fanlong or split or cfg['fanSchedule'] == '0:100' or (ramp and n == 40)) and
         cfg['ventSchedule'] == '0:0' and cfg['fixture'] == 'B' and (fanlong or n in (18, 40)), 'powered run')
    trajectory = [r for r in rows(result/'trajectory.csv') if r['region'] == 'bathroom']
    need([int(r['cycle']) for r in trajectory] == list(range(n+1)), 'bathroom coverage')
    balances = {}
    snapshots = {}
    selected = LONG_SELECTED if fanlong else (1, 8, 9, 16, 17, 24, 25, 32, 33, 40) if ramp else SELECTED
    for i in selected:
        if i > n:
            continue
        a = obj(result/f'b10-direct-terminal-{i:04d}.json')
        if bounded:
            need(a['numericalSchedule'] == schedule, 'bounded bathroom schedule')
        groups = [set(g) for g in a['coarseGroups']]
        need(groups.count(BATH) == 1 and a['solve'] == i, 'bathroom support')
        residual = projected(a, [sorted(BATH)])[0]
        balance = bathroom_balance(a, residual, group_index=groups.index(BATH))
        snapshots[i] = a
        mean = math.fsum(a['pressure'][c] for c in BATH) * a['paPerUnit'] / len(BATH)
        need(abs(mean - float(trajectory[i]['meanGaugePa'])) < .0001, 'synchronized gauge')
        balances[i] = balance
    report = dict(selected=balances, warningCycles=[int(r['cycle']) for r in trajectory
                  if max(abs(float(r[k])) for k in ('minGaugePa', 'maxGaugePa')) > 500])
    stages = result/'b10-source-stages.csv'
    if not stages.exists():
        need(cfg['doorSchedule'] == '0:0,10:1,30:0', 'missing thermal observer')
        return report

    cycles = rows(result/'b10-powered-cycles.csv')
    need(len(cycles) == n, 'source clocks')
    samples = defaultdict(dict)
    for r in rows(stages):
        key = int(r['cycle']), int(r['cell'])
        need(key[1] in BATH and r['region'] == 'bathroom' and r['stage'] not in samples[key],
             'source identity')
        samples[key][r['stage']] = r
    stages = ['afterOddity', 'afterThermal', 'afterWallSource', 'rhs', 'afterProjection']
    need(set(samples) == {(i, c) for i in range(1, n+1+(run['status'] == 'aborted')) for c in BATH},
         'source coverage')
    if run['status'] == 'aborted':
        need(all(list(samples[n+1, c]) == stages[:-1] for c in BATH), 'partial projection')
    # Compare only like timesteps. The warm probe switches after cycle one.
    # Unsampled stores use the corresponding selected sealed stencil.
    by_dt = {}
    for i, a in snapshots.items():
        dt = float(cycles[i-1]['dt'])
        stencil = {c: (a['alpha'][c], a['x'][c-1], a['x'][c], a['z'][c-250], a['z'][c])
                   for c in BATH}
        need(dt in (.2, .4) and abs(a['paPerUnit'] * dt - 2.4) < 1e-5 and
             all(abs(v[0] - 1.2 / dt**2 / 100000) < 1e-9 for v in stencil.values()),
             'sampled bathroom time scaling')
        need(by_dt.setdefault(dt, (stencil, a['paPerUnit'])) == (stencil, a['paPerUnit']), 'changed sampled bathroom stencil')
    totals = defaultdict(float)
    last_temp = dict.fromkeys(BATH, 21.)
    between, projection = [], []
    for i, clock in enumerate(cycles, 1):
        need(int(clock['cycle']) == i and clock['syncTick'] == trajectory[i]['gameTick']
             and clock['pendingDuctGasAfterSync'] == '0', 'source sync')
        stencil, pa_per_unit = by_dt[float(clock['dt'])]
        scale = pa_per_unit / (len(BATH)*stencil[min(BATH)][0])
        terms = defaultdict(float)
        for c in sorted(BATH):
            block = samples[i, c]
            need(list(block) == stages and all(r['launchTick'] == clock['launchTick']
                 and float(r['mask']) == 1 for r in block.values()), 'stage identity')
            before, heat, wall, rhs, after = block.values()
            if fanlong:
                between.append((f32(before['tempC']) - last_temp[c]) / len(BATH))
                projection.append((f32(after['tempC']) - f32(rhs['tempC'])) / len(BATH))
                need(f32(before['tempC']) == f32(rhs['tempC']), 'pre-projection temperature')
                last_temp[c] = f32(after['tempC'])
            d, e, w = [f32(r['divergence']) for r in (before, heat, wall)]
            pending = f32(before['pendingThermal'])
            need(f32(d+f32(pending/f32(2*f32(clock['dt'])))) == e and
                 f32(heat['pendingThermal']) == 0 and f32(heat['thermalStep']) == pending,
                 'applied thermal source')
            outflow, value = f32(rhs['aux1']), f32(rhs['aux0'])
            need(f32(rhs['divergence']) == w and f32(rhs['aux2']) == 1 and
                 f32(w-outflow) == value, 'represented RHS')
            if i in snapshots:
                need(value == snapshots[i]['rhs'][c], 'selected RHS')
            for label, v in [('beforeThermal', d), ('thermal', e-d), ('wall', w-e),
                             ('velocity', -outflow), ('rhs', value)]:
                terms[label] += v * scale
            alpha, *faces = stencil[c]
            diagonal = (math.fsum([alpha, *faces]) - f32(math.fsum(faces) + alpha)) / (len(BATH)*alpha)
            terms['estimatedDiagonal'] += diagonal*f32(after['gaugePa'])
            terms['stored'] += (f32(after['gaugePa']) - f32(rhs['gaugePa'])) / len(BATH)
        need(abs(terms['stored'] - (float(trajectory[i]['meanGaugePa']) -
             float(trajectory[i-1]['meanGaugePa']))) < .0001, 'pressure continuity')
        if i in balances:
            need(abs(terms['estimatedDiagonal']-balances[i]['diagonalPa']) < 1e-6, 'diagonal cross-check')
        terms['unassigned'] = terms['stored'] - terms['rhs'] - terms['estimatedDiagonal']
        if report['warningCycles'][:1] == [i]:
            report['firstCrossing'] = dict(cycle=i, beforePa=float(trajectory[i-1]['meanGaugePa']),
                                           afterPa=float(trajectory[i]['meanGaugePa']), changePa=dict(terms))
        for label, v in terms.items():
            totals[label] += v
    if fanlong:
        report['temperature'] = dict(betweenC=math.fsum(between), projectionC=math.fsum(projection),
                                     finalMeanC=math.fsum(last_temp.values()) / len(BATH))
    report.update(completed=n, totalsPa=dict(totals), elapsedTicks=sum(int(c['elapsedTicks']) for c in cycles))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--bounded', action='store_true')
    parser.add_argument('--split', action='store_true')
    parser.add_argument('--fanlong', action='store_true')
    args = parser.parse_args()
    print(json.dumps(inspect(args.root, bounded=args.bounded, split=args.split, fanlong=args.fanlong), indent=2, allow_nan=False))
