"""B07b Legacy Jet loaded-rate witness; descriptive, never a new physics gate."""
import csv
import math
from collections import defaultdict


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def rate_law(requested, head, swept, ambient, unit, inlet, outlet):
    vals = (requested, head, swept, ambient, unit, inlet, outlet)
    need(all(math.isfinite(v) for v in vals) and requested >= 0 and head > 0
         and swept > 0 and ambient > 0 and unit > 0, 'invalid law inputs')
    return min(max(0., min(requested, requested - requested / head * (outlet - inlet))),
               swept * max(0., ambient + inlet * unit))


def schedule():
    yield 'entry', 0
    for sweep in range(1, 25):
        yield 'sweep', sweep
        if sweep % 8 == 0:
            yield 'coarse', sweep
    yield 'terminal', 24


def inspect_rows(rows, controls, cycles=40, pumps=36):
    stages = list(schedule())
    need(len(rows) == cycles * pumps * len(stages), 'rate witness row count')
    expected = {(int(r['cycle']), int(r['index'])): r for r in controls}
    need(len(expected) == len(controls) == cycles * pumps, 'control row coverage')
    pos = 0
    results = []
    for cycle in range(1, cycles + 1):
        summaries = []
        entry_identity = None
        for stage, sweep in stages:
            actual, law, defects, heads = [], [], [], []
            for j in range(pumps):
                r = rows[pos]; pos += 1
                need((int(r['cycle']), r['stage'], int(r['sweep']), int(r['index'])) ==
                     (cycle, stage, sweep, j), 'rate witness order')
                need(r['path'] in ('PackedSor', 'Sor'), 'unexpected legacy solver path')
                c = expected[cycle, j]
                need((r['inlet'], r['outlet']) == (c['inlet'], c['outlet']), 'pump identity')
                q, h, s, a, u, pi, po, rate = (float(r[k]) for k in
                    ('requested', 'head', 'sweptPerPa', 'ambientPa', 'paPerUnit', 'loadedInlet', 'loadedOutlet', 'rate'))
                identity=(r['path'],a,u)
                if entry_identity is None: entry_identity=identity
                need(identity==entry_identity, 'inconsistent solver path/pressure scales within cycle')
                need(math.isfinite(rate) and 0 <= rate <= q, 'rate domain')
                for k, v in (('requestedRate', q), ('head', h), ('sweptPerPa', s)):
                    need(v == float(c[k]), 'pump coefficient identity: ' + k)
                if stage == 'terminal':
                    need(rate == float(c['rate']), 'terminal vs transport rate mismatch')
                target = rate_law(q,h,s,a,u,pi,po)
                actual.append(rate); law.append(target); defects.append(abs(rate-target)); heads.append((po-pi)/h)
            summaries.append(dict(stage=stage,sweep=sweep,positiveRates=sum(v>0 for v in actual),
                                  positiveLawRates=sum(v>0 for v in law),totalRate=sum(actual),
                                  totalLawRate=sum(law),maxRateDefect=max(defects),
                                  minHeadRatio=min(heads),maxHeadRatio=max(heads)))
        results.append(dict(cycle=cycle,stages=summaries))
    return dict(disposition='LEGACY_RATE_WITNESS_COLLECTED_PHYSICAL_HOLD',rows=len(rows),cycles=results,
                zeroTerminalCycles=[r['cycle'] for r in results if r['stages'][-1]['positiveRates']==0],
                zeroWithPositiveLawCycles=[r['cycle'] for r in results if r['stages'][-1]['positiveRates']==0 and r['stages'][-1]['positiveLawRates']>0])


def collect(root):
    d=root/'result'
    return inspect_rows(read_rows(d/'b07b-legacy-rate.csv'),read_rows(d/'jet-control.csv'))
