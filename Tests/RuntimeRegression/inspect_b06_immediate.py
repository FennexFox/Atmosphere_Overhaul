"""Replay one controlled B06 Immediate Native projection against pinned 0009."""

import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import re
import struct

import numpy as np

from audit_b06_projection import row_math
from audit_b10_changed_epoch import ARCHIVE_SHA, FIXED, RUN, archived_windows, compare
from inspect_affine_epoch import digest, need, read
from inspect_b03b_candidate import (
    affine, check_coarse, check_port_frame, guard_field, neighbours, row, same,
    scaled_residual, verify_update_json,
)
from inspect_b03b_observation import (
    Reader, f32, mismatch, read_header, read_state, read_update, residual, state_equal,
)
from inspect_b06_projection import SAVE, check_skip_ports, check_units, read_witness


PROTOCOL = 'b06-v2-immediate-projection'
STEPS = (6, 6, 6, 6, 6, 3, 3)
REFERENCE_ENDS = (4, 8, 12, 16, 20, 23, 24)
COARSE = (2, 4, 7)
ROWS = {'x': 'X', 'z': 'Z', 'beta': 'beta', 'rhs': 'rhs', 'baseRhs': 'rhs'}
FIXED_HEADER = ('width', 'height', 'sweeps', 'airStamp', 'encStamp', 'resetVersion',
                'h', 'dt', 'toPa', 'k', 'ambient', 'discharge', 'pa', 'fq', 'ports',
                'Y', 'F0', 'mask', 'roof', 'enc', 'holes', 'alpha', 'pn', 'bx', 'bz', 'bs')
ENTRY_SHA = '6d491b8907bed21aa2050bf73bf5ea716890810c4165e84d254d58431df1c315'


def identity(root, launch, run, record, evidence, stop, quarantine):
    need(launch.get('schema') == 'ao.regression-launch.v1'
         and launch.get('operation') == 'run' and launch.get('fixture') == 'C'
         and launch.get('scenario') == 'Default' and launch.get('solver') == 'RhsOnly'
         and launch.get('profile') == 'Off' and launch.get('warmup') == 0
         and launch.get('measure') == launch.get('repeatIndex') == 1
         and launch.get('b06Projection') is True and launch.get('b10Schedule') == 'ImmediateGmres'
         and launch.get('gameVersion', '').startswith('1.7.')
         and launch.get('baseSaveSha256', '').lower() == SAVE, 'Immediate launch identity')
    fields = ('roomWidth', 'roomHeight', 'corridorLength', 'corridorWidth',
              'ductPressurePa', 'lobePressureDifferencePa')
    need([launch.get(k) for k in fields] == [12, 12, 9, 1, 1, 1600], 'projection stimulus')
    need(not any(launch.get(k) for k in (
        'b03bLive', 'b03bObserve', 'b03bCandidate', 'b03bTransport', 'b03bWeightedJacobi',
        'b04Affine', 'b05Affine', 'b10ImmediateFault', 'b10CycleFault', 'matrixTrace',
        'multiAggregate', 'temporalProbe', 'nativeProbe', 'jacobiSweeps', 'stiffnessDivisor',
    )), 'conflicting projection flags')
    mid = launch['assemblyMvid'].lower()
    need(re.fullmatch(r'[0-9a-f]{64}', launch['assemblySha256'].lower()), 'assembly SHA-256')
    need(run.get('schema') == 'ao.regression-window.v1'
         and run.get('assemblyMvid', '').lower() == mid and run.get('b06Projection') is True
         and run.get('status') == 'aborted' and run.get('reason') == 'simulation_failed'
         and run.get('measurementCompleted') == run.get('warmupCompleted') == 0
         and run.get('measurementTarget') == 1 and run.get('pressureIterations') == 24
         and run.get('jacobiConfigured') is False and run.get('solver') == 'RhsOnly'
         and run.get('scenario') == 'Default' and run.get('profile') == 'Off',
         'expected zero-cycle projection termination')
    schemas = ((record, 'ao.b06.immediate.record.v1'), (evidence, 'ao.b06.immediate.windows.v1'),
               (stop, 'ao.b06.immediate.stop.v1'), (quarantine, 'ao.b03b-live-quarantine.v1'))
    for payload, schema in schemas:
        need(payload.get('schema') == schema and payload.get('runId') == root.name
             and payload.get('assemblyMvid', '').lower() == mid, 'evidence identity ' + schema)
    for payload in (record, evidence, stop):
        need(payload.get('protocol') == PROTOCOL and payload.get('solve') == 1
             and payload.get('arm') == 'Default', 'Immediate projection protocol')
    need(evidence.get('generation') == record.get('generation') == 1
         and record.get('ambientPa') == 2000 and record.get('coarse') is True
         and record.get('sweeps') == stop.get('sweeps') == 7, 'projection Record scope')
    need(stop.get('stage') == 'afterAffineRecordBeforeGradient' and stop.get('recorded') is True
         and stop.get('transportAuthorized') is False, 'projection stop')
    need(all(quarantine.get(k) is True for k in (
        'expectedStop', 'hadPrepared', 'hadRecorded', 'noPendingDuctGas',
        'clearedDucts', 'normalSynchronizationSkipped',
    )) and quarantine.get('completedCycle') is False, 'quarantine')


def read_event(reader, header, before, sweep, terminal, archived_inputs):
    position = reader.f.tell()
    need(reader.u8() == 2 and reader.i32() == sweep and reader.flag() is terminal, 'update cadence')
    n = header['n']
    pressure = reader.vec('f', n)
    inputs = [reader.vec('f', n) for _ in range(3)]
    need(all(a.tobytes() == b.tobytes() for a, b in zip(inputs, archived_inputs)),
         'fixed velocity and temperature inputs')
    reader.f.seek(position)
    after, metric = read_update(reader, header, before, {'p': pressure}, sweep, terminal)
    need(metric['representationMismatchBefore'] == metric['representationMismatchAfter'] == 0,
         'choke represented rows')
    return pressure, after, metric


def read_initial_witness(path):
    data = read_witness(path)
    need(data[:4] == struct.pack('<I', 0x42303632), 'Immediate binary magic')
    reader = Reader(data[4:])
    header = read_header(reader, candidate=True)
    count = reader.i32()
    need(count == 3, 'Immediate support count')
    return reader, header, [list(reader.ints(4096)) for _ in range(count)]


def entry_sha(pressure, flow, state):
    checkpoint = hashlib.sha256()
    checkpoint.update(np.asarray(pressure, dtype='<f4').tobytes())
    checkpoint.update(np.asarray(flow, dtype='<f8').tobytes())
    checkpoint.update(struct.pack('<i??', state['stamp'], state['any'], state['active']))
    for field in ('faces', 'holes'):
        checkpoint.update(struct.pack('<i', len(state[field])))
        checkpoint.update(np.asarray(state[field], dtype='<i4').tobytes())
    for field in ('X', 'Z', 'beta', 'rhs', 'mx', 'mz', 'ms'):
        checkpoint.update(np.asarray(state[field], dtype='<f4').tobytes())
    return checkpoint.hexdigest()


def initialization(reader, header, cold_state, cold_pressure, entry, pinned_state, inputs, omega, evidence):
    initial = evidence['initialization']
    need(initial['source'] == '0009-live-reconstruction', '0009 controlled initializer')
    pressure, state, metric = read_event(reader, header, cold_state, 4, False, inputs)
    verify_update_json(initial['update'], cold_state, state, metric)
    flow, _ = check_window(header, cold_state, initial, 1, 4, 1, [], omega, cold_pressure, pressure)
    sha = entry_sha(pressure, flow, state)
    need(pressure.tobytes() == entry['pressureIn'].tobytes() and flow == entry['flowIn']
         and state_equal(state, pinned_state) and sha == initial['bindingSha256'] == ENTRY_SHA
         and initial['changeMask'] == 1 and metric['reset'] is True
         and metric['reportedChange'] > 0 and metric['changed']['X'] > 0,
         'exact 0009 post-Choke entry checkpoint')
    need(initial['flowIn'] == affine(header, cold_pressure) and initial['flowOut'] == flow
         and digest(initial['pressureIn']) == digest(cold_pressure)
         and digest(initial['pressureOut']) == digest(pressure), 'initializer JSON vs binary')
    report = dict(sourceRunId=RUN, sweeps=4, checkpointSha256=sha, choke=metric,
                  maxPressurePa=max(map(abs, pressure)) * header['pa'],
                  flowQ=[f / header['fq'] for f in flow], cacheStamp=state['stamp'],
                  cachedFaces=len(state['faces']), cachedHoles=len(state['holes']))
    return report, state, pressure, flow


def smoother(header, state, omega, pressure):
    # Each NumPy float32 ufunc stores before the next operation. Red and black
    # rows have no same-color neighbors, so each color can update as a batch.
    w, height = header['width'], header['height']
    c = np.arange(header['n'])
    interior = (c % w > 0) & (c % w < w - 1) & (c // w > 0) & (c // w < height - 1)
    active = np.asarray(header['mask']) > 0
    cell = c[interior & active & ~np.isin(c, header['ports'])]
    colors = (cell % w + cell // w) % 2
    x, z, beta, rhs = (np.asarray(state[k]) for k in ('X', 'Z', 'beta', 'rhs'))
    alpha, prior = (np.asarray(header[k]) for k in ('alpha', 'pn'))
    p = np.array(pressure, dtype=np.float32)
    omega = np.asarray(omega, dtype=np.float32)

    def sweep():
        p[interior & ~active] = 0
        for color in (0, 1):
            i = cell[colors == color]
            diagonal = x[i - 1] + x[i] + z[i - w] + z[i] + alpha[i] + beta[i]
            target = (rhs[i] + alpha[i] * prior[i] + p[i - 1] * x[i - 1] + p[i + 1] * x[i]
                      + p[i - w] * z[i - w] + p[i + w] * z[i]) / diagonal
            p[i] += omega[i] * (target - p[i])
    return p, sweep


def check_window(header, state, window, first, last, epoch, groups, omega, corrected, boundary):
    need((window['first'], window['last'], window['epoch']) == (first, last, epoch),
         'window epoch/cadence')
    ports = sorted(header['ports'])
    rows = [row(header, state, c) for c in ports]
    need(window['rows'] == rows and len(window['frames']) == last - first + 1,
         'guarded frames and represented port rows')
    initial_flow, final_flow = affine(header, corrected), affine(header, boundary)
    guard_field(header, corrected, initial_flow)
    guard_field(header, boundary, final_flow)
    same(window['initialResidual'], scaled_residual(header, state, corrected, initial_flow),
         'guarded sweep input residual')
    pressure, repeat_smooth = smoother(header, state, omega, corrected)
    skipped = False
    for sweep, frame in zip(range(first, last + 1), window['frames']):
        need(frame['sweep'] == sweep and frame['residualGuard'] is False, 'passive block witness')
        repeat_smooth()
        need(frame['neighbours'] == [float(pressure[c])
                                     for port in ports for c in neighbours(header, port)],
             'independent guarded sweep neighbours')
        post = check_port_frame(header, state, frame, pressure[ports], rows)
        pressure[ports] = list(map(float, post))
        coarse = bool(groups) and sweep in COARSE
        need(('coarseRows' in frame) == coarse, 'coarse cadence')
        if coarse:
            coarse_rows = frame['coarseRows']
            expected = [(c, g) for g, cells in enumerate(groups) for c in cells]
            need([(v[0], v[1]) for v in coarse_rows] == expected
                 and all(v[2:11] == row(header, state, v[0])[1:] for v in coarse_rows),
                 'current coarse rows')
            need(all(v[11] == pressure[v[0]]
                     and v[13:17] == pressure[neighbours(header, v[0])].tolist()
                     for v in coarse_rows), 'independent coarse input pressure')
            skipped = frame['coarseSkipped']
            need(type(skipped) is bool, 'coarse decision')
            if skipped:
                check_skip_ports(frame, post, header['ports'])
                need(all(a[11] == a[12] == boundary[a[0]] for a in coarse_rows)
                     and all(v == 0 for v in frame['coarseShift'])
                     and frame['coarseFlow'] == frame['flow'], 'coarse skip mutated state')
            else:
                _, values = check_coarse(header, state, dict(
                    rows=coarse_rows, shift=frame['coarseShift'], ports=frame['coarsePorts'],
                    flow=frame['coarseFlow'], energyUpper=frame['coarseEnergyUpper'],
                ), groups, post)
                for c, (_, stored) in values.items():
                    pressure[c] = float(stored)
    need(pressure.tobytes() == boundary.tobytes(), 'independent full guarded pressure')
    same(window['finalResidual'], scaled_residual(header, state, boundary, final_flow),
         'boundary residual')
    return final_flow, skipped


def compare_transition(record, before, after, sweep, epoch):
    i = sweep - 1
    audit = record['epochAudit'][i]
    need(set(audit) == {'sweep', *ROWS} and audit['sweep'] == sweep, 'transition audit cadence')
    changed = {}
    for key, wire in ROWS.items():
        old, new = before[wire], after[wire]
        entry = audit[key]
        delta = [[c, a, b] for c, (a, b) in enumerate(zip(old, new)) if a != b]
        observed = [[c, f32(a), f32(b)] for c, a, b in entry['delta']]
        need(observed == delta and entry['beforeSha256'] == digest(old)
             and entry['afterSha256'] == digest(new), 'actual rows vs epoch audit ' + key)
        changed[key] = len(delta)
    need(audit['baseRhs'] == audit['rhs'], 'passive RHS agreement')
    mask = int(any(changed[k] for k in ('x', 'z', 'beta'))) + 2 * int(changed['rhs'] != 0)
    next_epoch = epoch + int(mask != 0)
    need(record['updates'][i] == [sweep, epoch, next_epoch]
         and record['epochChangeMask'][i] == mask, 'live lease change')
    return dict(sweep=sweep, beforeEpoch=epoch, afterEpoch=next_epoch, mask=mask, changedRows=changed)


def check_record(reader, header, state, pressure, flow, record, epoch):
    n = header['n']
    restored = read_state(reader, n)
    need(state_equal(restored, state), 'terminal probe restoration')
    final = reader.vec('f', n)
    exact, working = reader.vec('d', 2), reader.vec('d', 2)
    recorded = reader.flag()
    frec, prec = reader.vec('d', 2), reader.vec('d', 2)
    need(final.tobytes() == pressure.tobytes() and recorded and exact == working == frec
         and list(prec) == [final[c] for c in header['ports']], 'terminal binary Record')
    same(exact, flow, 'terminal exact flow')
    need(list(exact) == record['exactFlow'] == record['recordedFlow']
         and list(prec) == record['recordedPressure'] and epoch == record['finalEpoch'],
         'terminal Record agreement')
    fields = dict(pressure=final, mask=header['mask'], alpha=header['alpha'], pn=header['pn'])
    fields.update({key: state[wire] for key, wire in ROWS.items() if key != 'baseRhs'})
    need(all(len(record[k]) == n and digest(record[k]) == digest(v) for k, v in fields.items()),
         'terminal full-field Record agreement')
    need('baseRhs' not in record and not record.get('nozzlePumps')
         and reader.u8() == 255 and reader.f.read() == b'', 'passive Record/trailer')
    return residual(header, state, final, exact)


def check_frame_receipt(receipt, frame, epoch, coarse):
    need(receipt['sweep'] == frame['sweep'] and receipt['epoch'] == epoch
         and receipt['coarse'] is coarse and receipt['residualGuard'] is False
         and receipt['blockEnergyUpper'] == frame['energyUpper']
         and frame['maxPa'] <= receipt['maxPa'] <= 2000
         and frame['maxQ'] <= receipt['maxQ'] <= .1, 'guarded frame vs Record receipt')
    if coarse:
        need(receipt.get('coarseUnchanged', False) is frame['coarseSkipped']
             and receipt['coarseEnergyUpper'] == frame['coarseEnergyUpper']
             and receipt['jointRows'] == len(frame['coarseRows']),
             'coarse decision vs Record receipt')


def check_work(evidence, windows, transitions):
    need(evidence['scheduleReferenceSlots'] == list(REFERENCE_ENDS), 'reference slot schedule')
    factors = 0
    for i, (window, steps, reference_end) in enumerate(zip(windows, STEPS, REFERENCE_ENDS)):
        rebuild = i == 0 or transitions[i - 1]['mask'] != 0
        factors += int(rebuild)
        need(window['factorBuilds'] == factors and window['factorEpoch'] == window['epoch']
             and window['referenceEnd'] == reference_end and window['krylovSteps'] == steps,
             'current epoch factor and Krylov work')
    reported = evidence['work']
    expected = dict(krylovSteps=36, factorBuilds=factors, fullProducts=50, gridSolves=43,
                    projectionProducts=86)
    need(all(type(reported[k]) is int and reported[k] == v for k, v in expected.items()),
         'bounded Immediate work counts')
    return dict(reported, sweeps=7, callbacks=6, discardedProbes=1, factorRetirements=factors - 1)


def inspect(root, archive):
    result = root / 'result'
    launch, run = read(root / 'launcher.json'), read(result / 'run.json')
    record = read(result / 'b06-record-0001.json')
    evidence = read(result / 'b06-windows-0001.json')
    stop = read(result / 'b06-stop-0001.json')
    quarantine = read(result / 'b03b-live-quarantine.json')
    identity(root, launch, run, record, evidence, stop, quarantine)
    for label, extension in (('record', 'json'), ('windows', 'json'), ('stop', 'json'), ('choke', 'bin')):
        need([p.name for p in result.glob(f'b06-{label}-*')] == [f'b06-{label}-0001.{extension}'],
             'one projection witness per artifact')
    need(not list(result.glob('b06-queued-*')) and not list(result.glob('b06-rejection-*'))
         and not (result / 'b03b-live-rejection.txt').exists(), 'unexpected transport or rejection')

    choke_inputs = []
    pinned = archived_windows(archive, choke_inputs=choke_inputs)
    reference_header, reference_cold, *frozen_inputs = choke_inputs[0]
    reference_entry = choke_inputs[1][1]
    cold, entry = pinned['windows'][:2]
    reader, header, groups = read_initial_witness(result / 'b06-choke-0001.bin')
    need(header['runId'] == root.name and header['mvid'].lower() == launch['assemblyMvid'].lower(),
         'binary identity')
    need(all(header[k] == reference_header[k] for k in FIXED_HEADER), '0009 fixed inputs and scales')
    need(groups == pinned['groups'] == [g['cells'] for k in ('groups', 'atmosphericGroups')
                                      for g in record[k]], '0009 coarse support')
    check_units(record, header)
    need(all(record[k] == pinned[k] for k in FIXED)
         and record['packedY'] == list(header['Y']) and record['f0'] == list(header['F0']),
         '0009 fixed Record fields')
    cold_state = read_state(reader, header['n'])
    cold_pressure = reader.vec('f', header['n'])
    cold_flow = reader.vec('d', 2)
    need(state_equal(cold_state, reference_cold)
         and cold_pressure.tobytes() == cold['pressureIn'].tobytes()
         and list(cold_flow) == list(cold['flowIn'])
         and mismatch(header, cold_state) == 0, '0009 cold state')
    guard_field(header, cold_pressure, cold_flow)
    initial, state, pressure, flow = initialization(
        reader, header, cold_state, cold_pressure, entry, reference_entry, frozen_inputs,
        record['omega'], evidence)

    windows, updates = evidence['windows'], evidence['updates']
    need(len(windows) == len(record['frames']) == 7
         and all(len(record[k]) == len(updates) == 6 for k in ('updates', 'epochChangeMask', 'epochAudit')),
         'seven windows and six updates')
    epoch = 1
    transitions, reviewed, skips, directs = [], [], [], []
    for sweep, (window, record_frame) in enumerate(zip(windows, record['frames']), start=1):
        need(digest(window['entryPressure']) == digest(pressure)
             and window['entryFlow'] == flow, 'Krylov entry equals accepted pressure and flow')
        corrected, corrected_flow = array('f', window['projectedPressure']), window['projectedFlow']
        need(len(corrected) == header['n'] and len(corrected_flow) == 2, 'Krylov boundary shape')
        guard_field(header, corrected, corrected_flow)
        boundary, after, metric = read_event(reader, header, state, sweep, sweep == 7, frozen_inputs)
        need(metric['reset'] is False, 'controlled Choke cache was reset')
        final_flow, skipped = check_window(header, state, window, sweep, sweep, epoch,
                                           groups, record['omega'], corrected, boundary)
        check_frame_receipt(record_frame, window['frames'][0], epoch, sweep in COARSE)
        if skipped:
            skips.append(sweep)
        directs.append(dict(last=sweep, epoch=epoch, pressureIn=pressure, pressureOut=boundary,
                            x=state['X'], z=state['Z'], beta=state['beta'], rhs=state['rhs']))
        reviewed.append(dict(sweep=sweep, epoch=epoch, change=metric['reportedChange'],
                             factorEpoch=window['factorEpoch'], factorBuilds=window['factorBuilds'],
                             maxPressurePa=max(map(abs, boundary)) * header['pa'],
                             maxFlowQ=max(map(abs, final_flow)) / header['fq']))
        pressure, flow = boundary, final_flow
        if sweep < 7:
            verify_update_json(updates[sweep - 1], state, after, metric)
            transition = compare_transition(record, state, after, sweep, epoch)
            transitions.append(transition)
            epoch, state = transition['afterEpoch'], after
        else:
            verify_update_json(evidence['terminalProbe'], state, after, metric)
            terminal = check_record(reader, header, state, pressure, flow, record, epoch)
    work = check_work(evidence, windows, transitions)
    need(record['initialResidual'] == windows[0]['initialResidual']
         and record['finalResidual'] == windows[-1]['finalResidual'], 'Record residual witnesses')
    row_witness = row_math(record)
    for field in ('rmsPa', 'maxPa'):
        need(math.isclose(row_witness['unscaled'][field], terminal[field],
                          rel_tol=1e-8, abs_tol=1e-10), 'independent unscaled residual agreement')
    references = compare(dict(pinned, windows=directs))
    changed = any(t['mask'] & 1 for t in transitions)
    screens = dict(rms=terminal['rmsPa'] <= .30, maximum=terminal['maxPa'] <= 5.5,
                   terminalProbe=metric['reportedChange'] <= .02, coarse=not skips)
    disposition = ('FAIL_INHERITED_PROJECTION_SCREEN' if not all(screens.values()) else
                   'PASS_CONTROLLED_LIVE_EPOCH_PROJECTION' if changed else
                   'HOLD_NO_REPRESENTED_ATMOSPHERE_CHANGE')
    build = {k: launch[k] for k in ('revision', 'gameVersion', 'assemblyMvid', 'assemblySha256')}
    return dict(disposition=disposition, runId=root.name, archiveSha256=ARCHIVE_SHA,
                build=build, initialization=initial, work=work, transitions=transitions, windows=reviewed,
                recordedFlowQ=[f / header['fq'] for f in record['recordedFlow']],
                reference=references, coarseSweeps=list(COARSE), coarseSkips=skips, terminal=terminal,
                terminalProbe=metric, screens=screens, completedCycles=0, transportAuthorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = inspect(args.root, args.archive)
    rendered = json.dumps(report, indent=2, allow_nan=False)
    if args.output is not None:
        args.output.write_text(rendered + '\n', encoding='utf-8')
        print(report['disposition'])
    else:
        print(rendered)
    return int(report['disposition'] != 'PASS_CONTROLLED_LIVE_EPOCH_PROJECTION')


if __name__ == '__main__':
    raise SystemExit(main())
