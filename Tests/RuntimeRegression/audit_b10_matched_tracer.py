"""Check the single seeded B10 matched high-pressure bridge against B09 transfer laws."""
import argparse
import json
from pathlib import Path

from inspect_b07b_accounting import need, rows
from inspect_b09_tracer_control import SPECIES, close, enqueue_by_port, validate, validate_followup
from inspect_b10_accounting import inspect as accounting
from inspect_b10_cycle_fault import BASE_SHA, obj


def grouped(data):
    cycles = {i: [] for i in range(1, 41)}
    for row in data:
        c = int(row['cycle'])
        need(c in cycles and int(row['launchTick']) == c * 6, 'matched tracer clock')
        cycles[c].append(row)
    return cycles


def operands(records, queue, tracer):
    # The matched C-v1 layout in B09-0020 has one key, eight equal nodes and no chains.
    # B10 exports individual amounts at the drain and their sum at enqueue.
    entries = enqueue_by_port(queue)
    need(set(entries) == {0, 1} and all(float(q['nodeAmountSum']) == 4 for q in entries.values()),
         'matched node total')
    need([(r['index'], float(r['a'])) for r in tracer if r['stage'] == 'key'] == [('0', 0)]
         and not any(r['stage'] == 'chain' for r in tracer)
         and all((float(r['c']), float(r['d'])) == (0, -1)
                 for r in tracer if r['stage'] == 'nodeBefore'), 'matched key mapping')
    by_port = {int(r['port']): r for r in records}
    need(len(records) == 2 and set(by_port) == {0, 1} and
         float(by_port[0]['fPerQ']) == float(by_port[1]['fPerQ']) > 0, 'matched record ports')
    record = dict(portCells=[int(by_port[i]['cell']) for i in range(2)],
                  recordedFlow=[float(by_port[i]['recordedFlow']) for i in range(2)],
                  fPerQ=float(by_port[0]['fPerQ']))
    queued = dict(grilleQ=[float(entries[i]['standardFlow']) for i in range(2)],
                  nodeAmount=[.5] * 8, chainQ=[], skyQ=[])
    return record, queued


def transfers(tracer, queue, gas, records):
    need(sum(r['stage'] == 'seed' for r in tracer) == 1, 'exactly one tracer seed')
    tables = [grouped(data) for data in (tracer, queue, gas, records)]
    grid_change = [0., 0.]
    for c in range(1, 41):
        t, q, g, r = [table[c] for table in tables]
        record, queued = operands(r, q, t)
        if c == 1:
            first = validate(t, q, g, record, queued, 6, high_seed_tracer=True)
            ports = [(first['donorAfter'], first['takeCarry'], 0),
                     (first['receiverAfter'], 0, first['giveCarry'])]
            nodes = first['nodeConcentrationAfter']
            taken, given, count = first['taken'], first['given'], 2
            continue
        f = validate_followup(t, q, g, record, queued, c, c * 6)
        for i, p in enumerate(f['portBefore']):
            grid_change[i] += p[4] - ports[i][0]
            need(close(p[5], ports[i][1]) and close(p[6], ports[i][2]), 'carry continuity')
        for prev, now, amount in zip(nodes, f['nodeBefore'], f['amountRefs']):
            need(amount[0] == 1 and close(amount[1], .5) and close(now, prev * amount[1] / amount[2]),
                 'node rescale continuity')
        nodes, ports = f['nodeAfter'], f['portAfter']
        taken += sum(f['taken'])
        given += sum(f['given'])
        count += f['writeCount']
    return dict(species=SPECIES, seedCount=1, cycles=40, first=first, taken=taken, given=given,
                writes=count, finalGrid=[p[0] for p in ports], betweenDrainGridChange=grid_change,
                fullConservation=False)


def audit(root):
    d = root / 'result'
    launch, run = obj(root / 'launcher.json'), obj(d / 'run.json')
    need(launch['fixture'] == 'C' and launch['baseSaveSha256'].upper() == BASE_SHA
         and launch['ductPressurePa'] == 4000 and launch['lobePressureDifferencePa'] == 200
         and launch['b10CycleFault'] == 'OrdinaryDirect' and run['status'] == 'completed'
         and all(a.get('b10MatchedR10') is True and a['scenario'] == 'R10'
                 and a['b10Schedule'] == 'ImmediateGmres' for a in (launch, run)), 'matched high arm')
    selected = accounting(root, obj(d / 'evidence.json'), run)
    need(selected['elapsedTicks'] == [6] * 40 and selected['gasSpecies'] == [SPECIES, 'AO_RotStink'],
         'matched clock and species')
    proof = transfers(*(rows(d / name) for name in
                        ('b09-tracer.csv', 'b07b-queue.csv', 'b07b-gas.csv', 'b10-record-flow.csv')))
    smoke = selected['gasWrites'][SPECIES]
    need((smoke['take'], smoke['give'], smoke['writeCount']) ==
         (proof['taken'], proof['given'], proof['writes']), 'selected smoke totals')
    return proof


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    print(json.dumps(audit(parser.parse_args().root), indent=2, allow_nan=False))
