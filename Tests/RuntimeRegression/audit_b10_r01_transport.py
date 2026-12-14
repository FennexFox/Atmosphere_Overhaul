"""Reconstruct B10-0055 thermal proposals and accepted duct-room changes offline."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from audit_b10_r01_temperature_gap import CELL_VOLUME, PSTD, f32
from inspect_b10_immediate_r01 import inspect, need, rows


CELLS = {250 * z + x for z in range(8, 13) for x in range(74, 81)}
BEFORE, AFTER = 'afterJetTransport', 'afterDuctTransport'


def room_stages(result, launches):
    stages = {(c, s): {} for c in launches for s in (BEFORE, AFTER)}
    with (result / 'b10-source-stages.csv').open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            if row['region'] != 'ductRoom' or row['stage'] not in (BEFORE, AFTER):
                continue
            c, cell = int(row['cycle']), int(row['cell'])
            need(c in launches and int(row['launchTick']) == launches[c], 'duct stage clock')
            stage = stages[c, row['stage']]
            need(cell not in stage and cell in CELLS and row['mask'] == '1', 'duct stage cell')
            values = {k: f32(row[k]) for k in ('gaugePa', 'tempC', 'vapor')}
            need(all(math.isfinite(v) for v in values.values()), 'duct stage values')
            stage[cell] = values
    need(all(stage.keys() == CELLS for stage in stages.values()), 'duct stage coverage')
    return stages


def inside(before, after, ambient, field, source, pressure):
    need(before[2578][field] == source, 'inside source')
    need(all(before[i]['gaugePa'] == after[i]['gaugePa'] for i in before), 'pressure changed in spread')
    absolute = {i: max(1000., f32(ambient + row['gaugePa'])) for i, row in before.items()}
    need(absolute[2578] == pressure, 'inside queue pressure')
    weights = {i: CELL_VOLUME * p / PSTD for i, p in absolute.items()}
    mean = math.fsum(w * before[i][field] for i, w in weights.items()) / math.fsum(weights.values())
    accepted = math.fsum(w * (after[i][field] - before[i][field]) for i, w in weights.items())
    return mean, accepted


def verify_write(row, queue, before, after, ambient):
    flow, dt, pressure = (float(queue[k]) for k in ('standardFlow', 'dt', 'portAbsPa'))
    source, out, proposed, accepted = (float(row[k]) for k in
                                       ('sourceValue', 'outContent', 'proposedContent', 'acceptedContent'))
    need(row['eligible'] == '1' and flow != 0 and (flow < 0 or out == 0), 'active port direction')
    volume = abs(flow) * dt
    interior = row['port'] == '0'
    if interior:
        field = {'temperature': 'tempC', 'moisture': 'vapor'}[row['field']]
        mean, readback = inside(before, after, ambient, field, source, pressure)
        need(readback == accepted, 'inside accepted content')
    else:
        # No exterior stage cells were exported. Test the local-mean and single-cell hypotheses.
        mean = source
    target = out / volume if flow < 0 else mean
    expected = volume * (target - (mean if flow < 0 else source))
    need(math.isclose(expected, proposed, rel_tol=1e-13, abs_tol=1e-13), 'thermal proposal')
    if not interior:
        amount = CELL_VOLUME * pressure / PSTD
        readback = amount * (f32(source + min(1., volume / amount) * (target - source)) - source)
        if volume <= amount or flow > 0:
            need(accepted == readback, 'exterior local write')
    return abs(expected - proposed), accepted - readback


def audit(root, *, bounded=False):
    report = inspect(root, bounded=bounded)
    if bounded:
        need(report['screens']['referenceWithinGate'] and report['screens']['regionalWithinGate'],
             'bounded R01 selected numerical screen')
    else:
        need(report['revision'] == '491a0f4e465170cb898029b1ed45e2639573515a'
             and report['assemblyMvid'].lower() == '224b8907-7fb4-4a25-ab0f-6d59ef0ae2f3'
             and report['assemblySha256'].upper() == '2AA416D5B8346DCA5F749E11228F1E37655209969D6980B66EDEBFD102664690',
             'B10-0055 build')
    result = root / 'result'
    selected = report['selected']
    need(selected['gasSpecies'] == ['AO_BlindSmoke', 'AO_RotStink']
         and all(w['writeCount'] == 0 for w in selected['gasWrites'].values()), 'species baseline')
    return accepted_writes(result, report)


def accepted_writes(result, report):
    selected = report['selected']
    stages = room_stages(result, {s['cycle']: s['launchTick'] for s in report['series']})
    ambient = {int(r['cycle']): f32(r['ambientPa']) for r in rows(result / 'b07b-use.csv')
               if r['stage'] == 'projection'}
    queue = {(int(r['cycle']), r['port']): r for r in rows(result / 'b07b-queue.csv')
             if r['stage'] == 'enqueue'}
    need(all((r['port'], r['cell']) in (('0', '2578'), ('1', '2585'))
             for r in rows(result / 'b10-record-flow.csv')), 'port mapping')
    errors, residuals = [], []
    sums = defaultdict(list)
    for row in rows(result / 'b07b-thermal.csv'):
        c, g = int(row['cycle']), row['port']
        error, residual = verify_write(row, queue[c, g], stages[c, BEFORE], stages[c, AFTER], ambient[c])
        errors.append(error)
        sums[g + '/' + row['field']].append(float(row['acceptedContent']))
        if residual:
            residuals.append(dict(cycle=c, port=g, field=row['field'], beyondLocalEstimate=residual,
                                  proposed=float(row['proposedContent']), accepted=float(row['acceptedContent'])))
    return dict(seedPa=report['ductPressurePa'], proposals=len(errors), maxProposalError=max(errors),
                acceptedTotals={k: math.fsum(v) for k, v in sums.items()}, exteriorResiduals=residuals,
                gasWrites=selected['gasWrites'], physicalDisposition='HOLD')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roots', nargs='+', type=Path)
    parser.add_argument('--bounded', action='store_true', help='Require unmatched BoundedInterior evidence')
    args = parser.parse_args()
    print(json.dumps([audit(root, bounded=args.bounded) for root in args.roots], indent=2, allow_nan=False))
