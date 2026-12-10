"""SelectedOrdinaryV1 wall producer/consumer evidence; not a conservation gate."""
import argparse
import json
import math
import struct
from collections import defaultdict
from pathlib import Path

from inspect_b07b_accounting import need, numbers, rows
from inspect_b10_accounting import inspect as inspect_selected


def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def verify(records, clocks):
    """Replay represented binary32 writes, then join delayed volume by cell."""
    need(bool(clocks), 'missing wall clocks')
    by_cycle = defaultdict(list)
    last_cycle = 0
    for r in records:
        c = int(r['cycle'])
        need(1 <= c <= len(clocks) and int(r['launchTick']) == int(clocks[c-1]['launchTick']), 'wall clock')
        need(c >= last_cycle, 'wall row order')
        last_cycle = c
        by_cycle[c].append(r)
    need(list(by_cycle) == list(range(1, len(clocks)+1)), 'wall cycle coverage/order')
    previous = None
    summaries = []
    for c, clock in enumerate(clocks, 1):
        need(int(clock['cycle']) == c, 'wall clock ordinal')
        consumed, produced = {}, {}
        paired = defaultdict(dict)
        events = defaultdict(list)
        stage, count = 'consume', 0
        for r in by_cycle[c]:
            kind = r['kind']
            pair, cell = int(r['pair']), int(r['cell'])
            p, before, after, pending, denom, mask = (
                f32(v) for v in numbers(r, ('proposal', 'before', 'after', 'pending', 'denominator', 'mask')).values())
            if kind in ('consumeEnd', 'produceEnd'):
                need(kind == stage+'End' and pair == count and cell == -1, 'wall boundary/count')
                need(before == after == pending == denom == mask == 0, 'wall marker payload')
                need(p == (0 if stage == 'consume' else int(clock['elapsedTicks'])), 'wall elapsed')
                stage, count = ('produce' if stage == 'consume' else 'done'), 0
                continue
            need(0 <= cell < 62500, 'wall cell')
            count += 1
            if stage == 'consume':
                need(kind == 'consume' and pair == -1 and cell not in consumed and pending != 0, 'wall consume identity')
                enabled = denom > 0 and mask > 0
                want = f32(f32(pending/denom)/mask) if enabled else 0.0
                need(p == want and after == f32(before+p), 'wall divergence write')
                consumed[cell] = pending
                represented = (after-before)*denom*mask if enabled else 0.0
                events['consumed'].append(pending)
                events['divergenceRepresentedVolume'].append(represented)
                events['divergenceRoundoffVolume'].append(pending-represented if enabled else 0.0)
                events['discardedVolume'].append(pending if not enabled else 0.0)
                continue
            need(stage == 'produce' and kind in ('heat', 'volume', 'vapor', 'oxygen') and pair >= 0, 'wall producer stage')
            need(pending == denom == mask == 0, 'wall producer payload')
            key = (kind, pair)
            need(cell not in paired[key], 'duplicate wall pair endpoint')
            paired[key][cell] = p
            if kind != 'oxygen':
                need(after == f32(before+p), 'wall stored write')
            if kind == 'volume':
                need(before == produced.get(cell, 0.0), 'wall pending write chain')
                produced[cell] = after
            events[kind+'Proposed'].append(p)
            events[kind+'Readback'].append(after-before)
            events[kind+'Unapplied'].append(p-(after-before))
        need(stage == 'done', 'missing wall boundary')
        for (kind, pair), endpoints in paired.items():
            if kind == 'oxygen':
                volume = paired.get(('volume', pair), {})
                need(len(endpoints) == 1 and set(endpoints) <= set(volume), 'wall oxygen endpoint')
                continue
            need(len(endpoints) == 2 and math.fsum(endpoints.values()) == 0.0, 'wall paired proposal')
            if kind in ('vapor', 'volume'):
                other = paired.get(('volume' if kind == 'vapor' else 'vapor', pair), {})
                need(set(endpoints) == set(other), 'wall air/vapor endpoint identity')
        if previous is not None:
            need(consumed == previous, 'wall delayed volume handoff')
        previous = {cell: value for cell, value in produced.items() if value != 0}
        summaries.append(dict(cycle=c, consumedCells=len(consumed), pendingCells=len(previous),
            initialInheritedPending=(dict(consumed) if c == 1 else None),
            quantities={k: {'signed': math.fsum(v), 'absolute': math.fsum(map(abs,v))} for k,v in events.items()}))
    totals = defaultdict(list)
    for summary in summaries:
        for k, v in summary['quantities'].items():
            totals[k].append(v)
    return {'disposition':'WALL_SELECTED_READBACK_COLLECTED_PHYSICAL_HOLD', 'cycles':len(clocks),
        'totals':{k:{part:math.fsum(x[part] for x in values) for part in ('signed','absolute')}
                  for k,values in totals.items()},
        'rows':len(records), 'cycleSummaries':summaries, 'lastPendingByCell':previous,
        'limitations':['volume is delayed AO standard-volume proxy, not direct physical mass',
            'heat and vapor are native scalar increments, not joules or kg',
            'oxygen is one-sided quantized readback, not a species conservation ledger',
            'represented divergence increment is not pressure-side accepted wall mass flux',
            'complete exogenous history, thermal expansion, full transport ledger and source-law validity remain open']}


def inspect(root):
    result = root/'result'
    def load(name):
        return json.loads((result/name).read_text(encoding='utf-8-sig'))
    run, trace = load('run.json'), load('evidence.json')
    need(run.get('b07bAccounting') == 'SelectedOrdinaryV1' and run.get('status') == 'completed'
         and run.get('scenario') == 'R10' and run.get('solver') == 'RhsOnly'
         and run.get('pressureIterations') == 24 and run.get('b10DirectAffine') is True
         and all(s.get('sweeps') == 24 for s in trace['samples']), 'wall selected protocol')
    selected = inspect_selected(root, trace, run)
    wall_rows = rows(result/'b10-wall-ledger.csv')
    projection = {int(r['cycle']): r for r in rows(result/'b07b-use.csv') if r['stage'] == 'projection'}
    for row in wall_rows:
        if row['kind'] != 'consume':
            continue
        use = projection[int(row['cycle'])]
        denominator = f32(f32(float(use['dt'])) * f32(float(use['pressureAcceleration'])))
        need(f32(float(row['denominator'])) == denominator, 'wall projection denominator')
    wall = verify(wall_rows, rows(result/'b10-accounting-cycles.csv'))
    return {'selected':selected, 'wall':wall}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    report = inspect(args.root)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(report['wall']['disposition'], report['wall']['rows'], 'rows')
