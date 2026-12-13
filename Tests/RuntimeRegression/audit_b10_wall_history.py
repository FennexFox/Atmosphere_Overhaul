"""Join pinned Immediate R10 wall histories to actual cell temperatures."""
import argparse
import csv
import json
import math
from pathlib import Path

from audit_b10_general_convergence import file_sha
from audit_b10_r01_transport import CELLS
from audit_b10_r10_content import audit_rows
from inspect_b10_immediate_r01 import inspect
from inspect_b10_wall_ledger import f32, need, rows, verify


# Revision, MVID, DLL SHA-256, wall ledger and stage SHA-256.
PINS = {
    'nominal': ('2c0e452fd40050e13ee9ab5f6c62a1b484151b79', '0278df06-3914-40e4-bf84-27427fcda485',
                '68C8DFBCE289CB47CED5ABFBC1CD11FB29F59ED15D7818E3D1E7A2995AA4FBC6',
                '74de308dcd5150204fc940477ef5f5179adc4abee95fed60ed8741152d85cf61',
                '286016c55563e272ac5e7de0f939444755f92c17eee93262d3577a063f6f87eb'),
    'matched': ('181749f944ad61fb97364852a05aab6ce78badff', '5347b2f9-0c7c-4faf-9356-728ccf39f0a8',
                '0869AFC49C6543CE859102852C07FD4A94CA90B4D3664A9296AF3562BAA2F377',
                'e545d2d13878c71dc1a8f82f11ebda43376af95b02a3bf098c94462ecd965c9d',
                '4c91c1bc7c8ae62a363fbc017001c09b70b07f9942cd47cfa3a97ad60bb841fe'),
    'ordinary': ('491a0f4e465170cb898029b1ed45e2639573515a', '224b8907-7fb4-4a25-ab0f-6d59ef0ae2f3',
                 '2AA416D5B8346DCA5F749E11228F1E37655209969D6980B66EDEBFD102664690',
                 'b7d719dd27bf8f5aea7bd35a4196fad1db1fa19bcce9c4be4b39a75d293b1ae6',
                 'cc1da2cd800df86cfbaa5ca1681502d9970cdaac2c6a08411a270e36b3cd9a19'),
}
STAGES = ('input', 'beforeStorage', 'afterLocalAdiabatic', 'afterAdiabaticCorrection',
          'afterProjection', 'afterWallTransport', 'afterJetTransport', 'afterDuctTransport')


def history(root, arm):
    report = inspect(root, matched=arm != 'ordinary')
    d = root / 'result'
    ledger, stages = d / 'b10-wall-ledger.csv', d / 'b10-source-stages.csv'
    need(report['ductPressurePa'] == (200 if arm == 'nominal' else 4000) and
         (report['revision'], report['assemblyMvid'].lower(), report['assemblySha256'].upper(),
          file_sha(ledger), file_sha(stages)) == PINS[arm], 'R10 build or input mismatch')
    clocks = rows(d / 'b10-accounting-cycles.csv')
    elapsed = [int(r['elapsedTicks']) for r in clocks]
    need(elapsed == [6] * 40 if arm != 'ordinary' else sum(elapsed) == 738, 'elapsed ticks')
    # The final coldest duct cell can differ across pressure seeds.
    cell = report['temperatureStages']['40']['cell']
    need(arm == 'nominal' or cell == 3074, 'high seed cold cell')
    def stream(name):
        with (d/name).open(encoding='utf-8-sig', newline='') as source:
            yield from csv.DictReader(source)
    content = audit_rows(stream)
    need(all(content[k]['absolute'] == 0 for k in ('external_input', 'between_cycles_gap',
             'pending_afterJetTransport', 'pending_afterDuctTransport')), 'unexpected source or carry')
    wall = rows(ledger)
    summary = verify(wall, clocks)
    use = {int(r['cycle']): r for r in rows(d / 'b07b-use.csv') if r['stage'] == 'projection'}
    fields = {(c, s): {} for c in range(1, 41) for s in STAGES}
    with stages.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            if row['region'] == 'ductRoom' and row['stage'] in STAGES:
                c, i = int(row['cycle']), int(row['cell'])
                cells = fields[c, row['stage']]
                need(row['launchTick'] == clocks[c-1]['launchTick'] and i not in cells, 'stage clock or cell')
                cells[i] = f32(float(row['tempC']))
    need(all(v.keys() == CELLS for v in fields.values()), 'room footprint')
    stored = {c: fields[c, 'afterProjection'].copy() for c in range(1, 41)}
    writes = 0
    for row in wall:
        c, i = int(row['cycle']), int(row['cell'])
        if row['kind'] == 'consume':
            den = f32(f32(float(use[c]['dt'])) * f32(float(use[c]['pressureAcceleration'])))
            need(f32(float(row['denominator'])) == den, 'wall denominator')
        if row['kind'] == 'heat' and i in CELLS:
            need(stored[c][i] == f32(float(row['before'])), 'heat write chain')
            stored[c][i] = f32(float(row['after']))
            writes += i == cell
    for c in range(1, 41):
        need(stored[c] == fields[c, 'afterWallTransport'], 'wall endpoint')
        if c > 1:
            need(fields[c-1, 'afterDuctTransport'] == fields[c, 'input'], 'temperature continuity')
    start, end = fields[1, 'input'][cell], fields[40, 'afterDuctTransport'][cell]
    need(start == 21 and end == min(fields[40, 'afterDuctTransport'].values()), 'cold cell endpoints')
    deltas = {b: math.fsum(fields[c, b][cell] - fields[c, a][cell] for c in range(1, 41))
              for a, b in zip(STAGES, STAGES[1:])}
    need(math.fsum(deltas.values()) == end - start, 'cold cell accounting')
    return dict(cell=cell, content=content, elapsedTicks=sum(elapsed), wallRows=len(wall), endpointWrites=writes, finalTempC=end,
                changesC=deltas, absoluteReadbacks={k: summary['totals'][k]['absolute']
                    for k in ('heatReadback', 'volumeReadback', 'consumed', 'discardedVolume')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('matched', type=Path)
    parser.add_argument('ordinary', type=Path)
    parser.add_argument('--nominal', type=Path)
    print(json.dumps({k: history(path, k) for k, path in vars(parser.parse_args()).items() if path},
                     indent=2, allow_nan=False))
