"""Audit represented affine changes; an RHS epoch is not atmospheric coverage.

This reader checks the selected actual row receipts, not the choke law or
full physical acceptance. Historical records without receipts cannot pass.
"""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

SCHEDULE = (4, 8, 12, 16, 20, 23)
SELECTED = (1, 20, 40)
FIELDS = ('x', 'z', 'beta', 'rhs', 'baseRhs')
ATMOSPHERE, RHS = 1, 2


def need(ok, why):
    if not ok:
        raise ValueError('affine epoch: ' + why)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def f32(value):
    need(type(value) in (int, float) and math.isfinite(value), 'nonfinite or nonnumeric row')
    result = struct.unpack('<f', struct.pack('<f', value))[0]
    need(math.isfinite(result), 'nonfinite binary32 row')
    return 0.0 if result == 0.0 else result


def digest(values):
    # The C# tracker compares numeric finite values, not signed zero bits.
    return hashlib.sha256(struct.pack('<%df' % len(values), *map(f32, values))).hexdigest()


def check_masks(record):
    masks = record.get('epochChangeMask')
    need(isinstance(masks, list) and len(masks) == 6 and
         all(type(m) is int and m in (0, ATMOSPHERE, RHS, ATMOSPHERE | RHS) for m in masks),
         'missing/invalid change masks (legacy archive is not coverage)')
    updates = record['updates']
    need(isinstance(updates, list) and len(updates) == 6, 'update count')
    epoch = 1
    expected = []
    for sweep in range(1, 25):
        expected.append(epoch)
        if sweep in SCHEDULE:
            i = SCHEDULE.index(sweep)
            after = epoch + int(masks[i] != 0)
            need(updates[i] == [sweep, epoch, after], 'epoch renewal at %d' % sweep)
            epoch = after
    need(record['finalEpoch'] == epoch, 'terminal epoch')
    frames = record['frames']
    need([f['sweep'] for f in frames] == list(range(1, 25)) and
         [f['epoch'] for f in frames] == expected, 'window epoch sequence')
    return masks


def check_selected(record):
    masks = check_masks(record)
    audits = record.get('epochAudit')
    need(isinstance(audits, list) and len(audits) == 6 and
         [a['sweep'] for a in audits] == list(SCHEDULE), 'selected receipt coverage')
    w, h = record['width'], record['height']
    need(type(w) is int and type(h) is int and w >= 3 and h >= 3 and w*h <= 262144,
         'grid shape')
    n = w*h
    passive = record.get('arm') in ('R11Sky', 'R11Open', 'R12Zero', 'R10')
    if record.get('arm') in ('R12Inlet', 'R12Outlet', 'R12Jet'):
        need('baseRhs' in record, 'missing separate terminal base RHS')
    arrays = {key: record.get('baseRhs', record['rhs']) if key == 'baseRhs' else record[key]
              for key in FIELDS}
    for key, values in arrays.items():
        need(isinstance(values, list) and len(values) == n, 'terminal row shape ' + key)
    arrays = {key: list(map(f32, values)) for key, values in arrays.items()}
    if passive:
        need(arrays['rhs'] == arrays['baseRhs'], 'passive terminal RHS identity')
    # Start at independently captured terminal full rows. Undo each sparse
    # update, checking complete-array hashes at BOTH boundaries. This detects
    # omissions, duplicates, stale terminal rows and discontinuities even
    # when a coefficient returns to its starting value in a later window.
    counts = []
    for i in reversed(range(6)):
        a = audits[i]
        need(set(a) == {'sweep', *FIELDS}, 'unexpected receipt keys')
        row_counts = {}
        for key in FIELDS:
            item = a[key]
            need(set(item) == {'beforeSha256', 'afterSha256', 'delta'}, 'receipt fields ' + key)
            row = arrays[key]
            need(digest(row) == item['afterSha256'], 'after hash %s/%d' % (key, a['sweep']))
            delta = item['delta']
            need(isinstance(delta, list) and len(delta) <= n, 'delta size ' + key)
            last = -1
            for entry in delta:
                need(isinstance(entry, list) and len(entry) == 3, 'delta row shape')
                cell, before, after = entry
                need(type(cell) is int and last < cell < n, 'unordered/duplicate/out-of-range cell')
                old, new = f32(before), f32(after)
                need(old != new and row[cell] == new, 'delta identity ' + key)
                if key in ('x', 'z', 'beta'):
                    need(old >= 0 and new >= 0, 'negative coefficient')
                row[cell] = old
                last = cell
            need(digest(row) == item['beforeSha256'], 'before hash %s/%d' % (key, a['sweep']))
            row_counts[key] = len(delta)
        if passive:
            need(a['rhs'] == a['baseRhs'] and arrays['rhs'] == arrays['baseRhs'],
                 'passive RHS receipt identity at %d' % a['sweep'])
        observed = ATMOSPHERE * int(any(row_counts[k] for k in ('x', 'z', 'beta')))
        observed |= RHS * int(row_counts['rhs'] != 0)
        need(masks[i] == observed, 'actual rows vs tracker mask at %d' % a['sweep'])
        counts.append(dict(sweep=a['sweep'], mask=observed, changedRows=row_counts))
    return list(reversed(counts))


def check(root, rhs_control=False, require_atmosphere=False):
    root = Path(root)
    launch, run = read(root/'launcher.json'), read(root/'result/run.json')
    need(launch.get('b05Affine') is True and run.get('b05Affine') is True and
         launch.get('solver') == run.get('solver') == 'RhsOnly' and
         launch.get('assemblyMvid') == run.get('assemblyMvid'), 'run identity')
    need(run.get('status') == 'completed' and run.get('reason') == 'target_reached' and
         run.get('measurementCompleted') == run.get('measurementTarget') == 40 and
         launch.get('measure') == 40 and launch.get('warmup') == 0 and
         run.get('warmupCompleted') == 0 and run.get('pressureIterations') == 24 and
         run.get('jacobiConfigured') is False, 'complete bounded 40-cycle SOR window')
    if rhs_control:
        need(launch.get('scenario') == run.get('scenario') == 'R12Inlet' and
             launch.get('b05Positive') is True, 'RHS control scope')
    files = sorted((root/'result').glob('b05-record-*.json'))
    need([p.name for p in files] == ['b05-record-%04d.json' % i for i in range(1, 41)], 'record coverage')
    mask_counts = {str(i): 0 for i in range(4)}
    selected = []
    for i, path in enumerate(files, 1):
        r = read(path)
        need(r.get('schema') == 'ao.b05.record.v1' and r.get('solve') == i and
             r.get('generation') == i and r.get('arm') == launch.get('scenario') and
             r.get('runId') == root.name and r.get('assemblyMvid') == run['assemblyMvid'], 'Record identity')
        for mask in check_masks(r):
            mask_counts[str(mask)] += 1
        if i in SELECTED:
            selected.append(dict(solve=i, transitions=check_selected(r)))
        else:
            need('epochAudit' not in r, 'unselected row receipt')
    witnessed = [t for s in selected for t in s['transitions']]
    atmosphere = sum(bool(t['mask'] & ATMOSPHERE) for t in witnessed)
    rhs_only = sum(t['mask'] == RHS for t in witnessed)
    if rhs_control:
        need(rhs_only > 0 and mask_counts['1'] == mask_counts['3'] == 0 and
             all(t['changedRows']['baseRhs'] == 0 for t in witnessed), 'expected RHS-only control')
    if require_atmosphere:
        need(atmosphere > 0, 'no independently witnessed atmospheric coefficient change')
    return dict(disposition='EPOCH_RECEIPTS_VERIFIED_NOT_CANDIDATE_PASS', records=len(files),
                trackerMaskCounts=mask_counts, selected=selected, witnessedAtmosphere=atmosphere,
                witnessedRhsOnly=rhs_only, actualCoefficientGate='WITNESSED_NOT_FULL_ACCEPTANCE' if atmosphere else 'OPEN')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--rhs-control', action='store_true')
    mode.add_argument('--require-atmosphere', action='store_true')
    a = p.parse_args()
    print(json.dumps(check(a.root, a.rhs_control, a.require_atmosphere), allow_nan=False))
