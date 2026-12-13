"""Audit the bounded coupled-interior B06 projection and optional Native transport.

Authenticate the 0009 initializer, replay the candidate-driven Choke callbacks,
reconstruct the rounded exterior and coupled stores, and solve the represented
operator independently at each boundary. The historical mode stops at Record.
"""

import argparse
from array import array
from bisect import bisect_left
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess

import numpy as np

from audit_b06_projection import row_math
from audit_b10_changed_epoch import ARCHIVE_SHA, FIXED, RUN, archived_windows, compare, component_header
from inspect_affine_epoch import digest, need, read
from inspect_b03b_candidate import affine, guard_field, neighbours, numbers, row, same, verify_update_json
from inspect_b03b_observation import Reader, f32, mismatch, read_header, read_state, state_equal
from inspect_b06_immediate import FIXED_HEADER, REFERENCE_ENDS, ROWS, check_record, initialization, read_event
from inspect_b06_projection import SAVE, check_units, read_witness


SCHEMA = 'ao.b06.bounded'
PROTOCOL = 'b06-v3-bounded-projection'
MAGIC = 0x42303633
SCHEDULE = 'BoundedInterior'
WORK = ('boundedBuilds', 'boundedNonzeros', 'boundedWork', 'micSteps', 'micCapped', 'micReuses')
ARCHIVED_SHIFT_SWEEPS = (8, 16, 24)
PASS_PROJECTION = 'PASS_CONTROLLED_BOUNDED_LIVE_EPOCH_PROJECTION'
PASS_TRANSPORT = 'PASS_CONTROLLED_BOUNDED_LIVE_EPOCH_TRANSPORT'


def identity(root, launch, run, record, evidence, stop, quarantine, *, transport=False):
    need(all(p.get('b10EpochTransport', False) is transport for p in (launch, run)),
         'bounded epoch transport requires matching launcher/run markers and explicit inspection mode')
    need(launch.get('schema') == 'ao.regression-launch.v1' and launch.get('operation') == 'run'
         and launch.get('fixture') == 'C' and launch.get('scenario') == 'Default'
         and launch.get('solver') == 'RhsOnly' and launch.get('profile') == 'Off'
         and launch.get('warmup') == 0 and launch.get('measure') == launch.get('repeatIndex') == 1
         and launch.get('b06Projection') is True and launch.get('b10Schedule') == SCHEDULE
         and launch.get('gameVersion', '').startswith('1.7.')
         and launch.get('baseSaveSha256', '').lower() == SAVE, 'bounded projection launch identity')
    fields = ('roomWidth', 'roomHeight', 'corridorLength', 'corridorWidth',
              'ductPressurePa', 'lobePressureDifferencePa')
    need([launch.get(k) for k in fields] == [12, 12, 9, 1, 1, 1600], 'bounded projection stimulus')
    need(not any(launch.get(k) for k in (
        'b03bLive', 'b03bObserve', 'b03bCandidate', 'b03bTransport', 'b03bWeightedJacobi',
        'b04Affine', 'b05Affine', 'b10ImmediateFault', 'b10CycleFault', 'matrixTrace',
        'multiAggregate', 'temporalProbe', 'nativeProbe', 'jacobiSweeps', 'stiffnessDivisor',
        'b10MicIntervalGate', 'b10MicTimingOnly',
    )), 'conflicting projection flags')
    mid = launch['assemblyMvid'].lower()
    need(re.fullmatch(r'[0-9a-f]{64}', launch['assemblySha256'].lower()), 'assembly SHA-256')
    need(run.get('schema') == 'ao.regression-window.v1' and run.get('assemblyMvid', '').lower() == mid
         and run.get('b06Projection') is True and run.get('b10Schedule') == SCHEDULE
         and run.get('warmupCompleted') == 0
         and run.get('measurementTarget') == 1 and run.get('pressureIterations') == 24
         and run.get('jacobiConfigured') is False and run.get('solver') == 'RhsOnly'
         and run.get('scenario') == 'Default' and run.get('profile') == 'Off', 'bounded projection run identity')
    if transport:
        need(stop is quarantine is None and all(p.get('b03bTransport', False) is False for p in (launch, run))
             and launch.get('loadMethod') == 'ExplicitGameDataSaveLoader' and launch.get('geometryVersion') == 1
             and run.get('status') == 'completed' and run.get('reason') == 'target_reached'
             and type(run.get('measurementCompleted')) is int and run['measurementCompleted'] == 1
             and run.get('warmupTarget') == 0, 'one-cycle bounded epoch transport termination')
    else:
        need(run.get('status') == 'aborted' and run.get('reason') == 'simulation_failed'
             and run.get('measurementCompleted') == 0, 'zero-cycle bounded projection termination')
    artifacts = ((record, 'record'), (evidence, 'windows'))
    if not transport:
        artifacts += ((stop, 'stop'),)
    for payload, suffix in artifacts:
        need(payload.get('schema') == f'{SCHEMA}.{suffix}.v1' and payload.get('protocol') == PROTOCOL
             and payload.get('solve') == 1 and payload.get('arm') == 'Default', 'bounded protocol ' + suffix)
    receipts = [p for p, _ in artifacts]
    if not transport:
        need(quarantine.get('schema') == 'ao.b03b-live-quarantine.v1', 'quarantine schema')
        receipts.append(quarantine)
    need(all(p.get('runId') == root.name and p.get('assemblyMvid', '').lower() == mid
             for p in receipts), 'bounded projection evidence identity')
    need(evidence.get('generation') == record.get('generation') == 1
         and record.get('ambientPa') == 2000 and record.get('pressureLimitPa') == 2000
         and record.get('flowLimitQ') == .1 and record.get('coarse') is False
         and record.get('sweeps') == 24, 'bounded Record scope and retained support')
    if transport:
        return
    need(stop.get('stage') == 'afterAffineRecordBeforeGradient' and stop.get('recorded') is True
         and stop.get('transportAuthorized') is False and stop.get('sweeps') == 24, 'bounded projection stop')
    need(all(quarantine.get(k) is True for k in (
        'expectedStop', 'hadPrepared', 'hadRecorded', 'noPendingDuctGas', 'clearedDucts',
        'normalSynchronizationSkipped',
    )) and quarantine.get('completedCycle') is False, 'quarantine')


def binary_initial(path):
    data = read_witness(path)
    need(data[:4] == struct.pack('<I', MAGIC), 'bounded binary magic')
    reader = Reader(data[4:])
    header = read_header(reader, candidate=True)
    need(reader.i32() == 3, 'bounded support count')
    return reader, header, [list(reader.ints(4096)) for _ in range(3)]


def transition(record, before, after, index, sweep, epoch):
    audit = record['epochAudit'][index]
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
    mask = int(any(changed[k] for k in ('x', 'z', 'beta'))) + 2*int(changed['rhs'] != 0)
    after_epoch = epoch + int(mask != 0)
    need(record['updates'][index] == [sweep, epoch, after_epoch]
         and record['epochChangeMask'][index] == mask, 'bounded live lease change')
    return dict(sweep=sweep, beforeEpoch=epoch, afterEpoch=after_epoch, mask=mask, changedRows=changed)


class WindowRows:
    """Independent representation and stored arithmetic for one frozen lease."""

    def __init__(self, header, state, groups, omega):
        self.header, self.state = header, state
        self.ports = sorted(header['ports'])
        self.groups = groups
        w, height = header['width'], header['height']
        all_cells = np.arange(header['n'])
        inner = (all_cells % w > 0) & (all_cells % w < w-1) & (all_cells // w > 0) & (all_cells // w < height-1)
        self.active = inner & (np.asarray(header['mask']) > 0)
        self.active_cells = all_cells[self.active]
        self.port_rows = np.searchsorted(self.active_cells, header['ports'])
        self.x, self.z, self.beta, self.rhs = (np.asarray(state[key], dtype=np.float32)
                                                for key in ('X', 'Z', 'beta', 'rhs'))
        self.alpha = np.asarray(header['alpha'], dtype=np.float32)
        self.pn = np.asarray(header['pn'], dtype=np.float32)
        self.omega = np.asarray(omega, dtype=np.float32)
        self.y = tuple(map(Fraction, header['Y']))
        self.f0 = tuple(map(Fraction, header['F0']))
        self.skew = self.y[1] != self.y[2]
        initial = self.active & (self.beta == 0)
        initial[self.ports] = True
        candidates = all_cells[self.active & ~initial]
        x, z = self.x, self.z
        c = self.active_cells
        self.diagonal = (x[c-1] + x[c] + z[c-w] + z[c] + self.alpha[c] + self.beta[c]).astype(float)
        diag = (x[candidates-1] + x[candidates] + z[candidates-w] + z[candidates]
                + self.alpha[candidates] + self.beta[candidates]).astype(float)
        cross = sum(np.where(initial[candidates+step], weight.astype(float), 0.0)
                    for step, weight in ((-1, x[candidates-1]), (1, x[candidates]),
                                         (-w, z[candidates-w]), (w, z[candidates])))
        coupled = initial.copy()
        coupled[candidates[cross*2 > diag]] = True
        need(all(coupled[c] for group in groups for c in group), 'original enclosure rows covered by coupled support')
        exterior = all_cells[self.active & ~coupled]
        color = (exterior % w + exterior // w) % 2
        self.exterior = [exterior[color == k] for k in range(2)]
        coupled[self.ports] = False
        self.cells = all_cells[coupled].tolist() + self.ports
        self.specs = {c: row(header, state, c) for c in self.cells}
        self.near = {c: neighbours(header, c) for c in self.cells}
        self.port_map = {cell: i for i, cell in enumerate(header['ports'])}

    def guard(self, pressure):
        need(np.isfinite(pressure).all() and not np.any(pressure[~self.active]), 'finite field and fixed rows')
        pa = pressure.astype(float) * self.header['pa']
        max_pa = float(np.max(np.abs(pa)))
        need(max_pa <= 2000 and np.min(pa[self.active]) + self.header['ambient'] >= 1000,
             'bounded represented pressure envelope')
        q = affine(self.header, pressure.tolist())
        peak_q = max(map(abs, q)) / self.header['fq']
        need(math.isfinite(peak_q) and peak_q <= .1, 'bounded working flow envelope')
        return max_pa, peak_q, q

    def smooth(self, p, color):
        w = self.header['width']
        c = self.exterior[color]
        x, z = self.x, self.z
        diag = x[c-1] + x[c] + z[c-w] + z[c] + self.alpha[c] + self.beta[c]
        value = (self.rhs[c] + self.alpha[c]*self.pn[c] + p[c-1]*x[c-1] + p[c+1]*x[c]
                 + p[c-w]*z[c-w] + p[c+w]*z[c]) / diag
        p[c] += self.omega[c]*(value-p[c])

    def scaled_residual(self, p, flow):
        c, w = self.active_cells, self.header['width']
        r = self.rhs[c].astype(float) + self.alpha[c].astype(float)*self.pn[c] - self.diagonal*p[c]
        r[self.port_rows] -= flow
        for step, face in ((-1, self.x[c-1]), (1, self.x[c]), (-w, self.z[c-w]), (w, self.z[c])):
            r += face.astype(float)*p[c+step]
        scaled = r/self.diagonal*self.header['pa']
        return [len(c), float(np.sqrt(np.mean(scaled*scaled))), float(np.max(np.abs(scaled)))]

    def exact_equation(self, c, p):
        _, diagonal, rhs, alpha, pn, _, *faces = map(Fraction, self.specs[c])
        value = diagonal*p[c] - rhs - alpha*pn
        for k, n in enumerate(self.near[c]):
            value -= faces[k]*p[n]
        g = self.port_map.get(c)
        if g is not None:
            value += self.f0[g]
            for h, port in enumerate(self.header['ports']):
                value += self.y[2*g+h]*p[port]
        return value

    def energy(self, old, new):
        writes = [c for c in self.cells if old[c] != new[c]]
        affected = set(self.ports) | set(writes) | {n for c in writes for n in self.near[c]}
        middle = {c: (Fraction(float(old[c])) + Fraction(float(new[c])))/2 for c in affected}
        return sum((Fraction(float(new[c])) - Fraction(float(old[c])))*self.exact_equation(c, middle)
                   for c in writes)

    def raw_residual(self, p):
        residual = scale = 0.
        for c in self.cells:
            _, d, rhs, alpha, pn, _, *faces = self.specs[c]
            storage, diag = alpha*pn, d*float(p[c])
            value, magnitude = rhs + storage - diag, abs(rhs) + abs(storage) + abs(diag)
            for k, n in enumerate(self.near[c]):
                term = faces[k]*float(p[n])
                value += term
                magnitude += abs(term)
            g = self.port_map.get(c)
            if g is not None:
                value -= float(self.f0[g])
                magnitude += abs(float(self.f0[g]))
                for h, port in enumerate(self.header['ports']):
                    term = float(self.y[2*g+h])*float(p[port])
                    value -= term
                    magnitude += abs(term)
            residual = max(residual, abs(value))
            scale = max(scale, magnitude)
        return residual, scale

    def projections(self, p):
        affected = {c for group in self.groups for c in group} | set(self.ports)
        affected |= {n for c in affected for n in self.near[c]}
        field = {c: Fraction(float(p[c])) for c in affected}
        return [float(-sum(self.exact_equation(c, field) for c in group)) for group in self.groups]

    def check_coordinate(self, old, after):
        p = old.copy()
        for c in self.cells:
            affected = {c, *self.near[c], *self.ports}
            field = {i: float(p[i]) for i in affected}
            _, diag, rhs, alpha, pn, _, *faces = self.specs[c]
            r = rhs + alpha*pn - diag*field[c]
            for face, n in zip(faces, self.near[c]):
                r += face*field[n]
            g = self.port_map.get(c)
            if g is not None:
                r -= float(self.f0[g])
                for h, port in enumerate(self.header['ports']):
                    r -= float(self.y[2*g+h])*field[port]
                diag += float(self.y[2*g+g])
            p[c] = f32(field[c] + r/diag)
            need(p[c] == after[c], 'coordinate store replay')
            if g is not None:
                self.guard(p)

    def check_window(self, window, record_frames, first, last, epoch, pressure, boundary):
        need((window['first'], window['last'], window['epoch']) == (first, last, epoch), 'bounded window cadence')
        need(window['cells'] == self.cells and len(window['frames']) == len(record_frames) == last-first+1,
             'bounded coupled rows and pressure witness count')
        p = np.array(pressure, dtype=np.float32)
        flow = self.guard(p)[2]
        same(window['initialResidual'], self.scaled_residual(p, flow), 'bounded entry residual')
        guards = []
        for sweep, frame, receipt in zip(range(first, last+1), window['frames'], record_frames):
            need(frame['sweep'] == receipt['sweep'] == sweep and receipt['epoch'] == epoch
                 and frame['residualGuard'] is receipt['residualGuard'] is self.skew
                 and receipt['coarse'] is False and 'coarseRows' not in frame and 'coarseShift' not in frame,
                 'bounded stored guard identity')
            self.smooth(p, 0)
            pa0, q0, _ = self.guard(p)
            self.smooth(p, 1)
            pa1, q1, _ = self.guard(p)
            old = p.copy()
            before = array('f', numbers(frame['before']))
            accepted = array('f', numbers(frame['after']))
            need(len(before) == len(accepted) == len(self.cells) and before.tobytes() == old[self.cells].tobytes(),
                 'bounded rounded interior input and output')
            p[self.cells] = accepted
            pa2, q2, flow = self.guard(p)
            same(numbers(frame['flow']), flow, 'bounded accepted affine flow')
            need(max(pa0, pa1, pa2)*(1-1e-12) <= frame['maxPa'] <= receipt['maxPa'] <= 2000
                 and max(q0, q1, q2)*(1-1e-12) <= frame['maxQ'] <= receipt['maxQ'] <= .1,
                 'bounded pressure/flow envelope')
            need(type(frame.get('coordinate')) is bool, 'coordinate receipt')
            if frame['coordinate']:
                need(not self.skew, 'coordinate path on skew response')
                self.check_coordinate(old, p)
            if self.skew:
                r0, s0 = self.raw_residual(old)
                r1, s1 = self.raw_residual(p)
                limit = max(.5*r0, (8/16777216)*max(s0, s1))
                same([frame['residualBefore'], frame['residualAfter'], frame['residualLimit']], [r0, r1, limit],
                     'bounded raw stored residual witness')
                need(r1 <= limit and frame['residualAfter'] <= frame['residualLimit']
                     and frame['residualAfter'] == receipt['blockResidualAfter']
                     and frame['residualLimit'] == receipt['blockResidualLimit'], 'bounded raw stored contraction')
                guards.append(dict(sweep=sweep, coordinate=False, residualAfter=r1, residualLimit=limit))
            else:
                upper = frame['energyUpper']
                exact = self.energy(old, p)
                need(math.isfinite(upper) and exact <= Fraction(upper) <= 0 and upper == receipt['blockEnergyUpper'],
                     'bounded exact stored energy')
                guards.append(dict(sweep=sweep, coordinate=frame['coordinate'],
                                   exactStoredEnergy=float(exact), energyUpper=upper))
        need(p.tobytes() == boundary.tobytes(), 'bounded window pressure equals actual callback store')
        same(window['finalResidual'], self.scaled_residual(p, flow), 'bounded final residual')
        return window['frames'][-1]['flow'], guards, self.projections(p) if last in ARCHIVED_SHIFT_SWEEPS else None


def direct_bounds(cells, width):
    grid = cells[:-2]
    n = len(grid)
    bandwidth = max((index - bisect_left(grid, c-width, hi=index) for index, c in enumerate(grid)), default=0)
    fill = (n-bandwidth)*bandwidth + bandwidth*(bandwidth-1)//2
    work = (n-bandwidth)*bandwidth*(bandwidth+1)//2 + (bandwidth-1)*bandwidth*(bandwidth+1)//6
    fits = n > 0 and fill+2*n <= 1_048_576 and work+2*(2*fill+n) <= 16_000_000
    return fits, fill, work


def check_work(evidence, windows, width):
    need(evidence['scheduleReferenceSlots'] == list(REFERENCE_ENDS), 'bounded reference slots')
    factor_builds = 0
    totals = dict.fromkeys(WORK, 0)
    methods = set()
    for index, window in enumerate(windows):
        changed = window['epoch'] != factor_builds
        factor_builds += int(changed)
        rows = len(window['cells'])
        sweeps = window['last']-window['first']+1
        method = window['method']
        methods.add(method)
        need(window['factorEpoch'] == window['epoch'] == factor_builds == window['factorBuilds']
             and method in ('direct', 'mic') and all(type(window.get(k)) is int and window[k] >= 0 for k in WORK),
             'bounded factor lease and work receipt')
        fits, fill_bound, work_bound = direct_bounds(window['cells'], width)
        if index == 0:
            need((method == 'direct') is fits, 'bounded method selection before work')
        if method == 'direct':
            need(fits and window['boundedBuilds'] == factor_builds
                 and rows-2 <= window['boundedNonzeros'] <= rows-2+fill_bound
                 and (window['boundedWork'] <= work_bound if changed else window['boundedWork'] == 0)
                 and not any(window[k] for k in ('micSteps', 'micCapped', 'micReuses')), 'direct factor work')
        else:
            need(not any(window[k] for k in ('boundedBuilds', 'boundedNonzeros', 'boundedWork'))
                 and window['micSteps'] <= 64*sweeps and window['micCapped'] + window['micReuses'] <= sweeps,
                 'MIC window work')
        totals['boundedNonzeros'] = max(totals['boundedNonzeros'], window['boundedNonzeros'])
        for key in ('boundedWork', 'micSteps', 'micCapped', 'micReuses'):
            totals[key] += window[key]
        totals['boundedBuilds'] = window['boundedBuilds']
    need(len(methods) == 1, 'bounded method changed after solve start')
    method = next(iter(methods))
    mic_rows = max(len(w['cells']) for w in windows) if method == 'mic' else 0
    expected = dict(totals, factorBuilds=factor_builds, micRows=mic_rows,
                    windows=7, callbacks=6, sweeps=24, coarseCorrections=0)
    reported = evidence['work']
    need(all(type(reported.get(k)) is int and reported[k] == v for k, v in expected.items()), 'bounded total work counts')
    return dict(reported, method=method, discardedProbes=1, factorRetirements=factor_builds-1)


def append_choke(wire, pressure, after, change):
    wire.extend(pressure.tobytes())
    wire.extend(struct.pack('<f', change))
    for key in ('X', 'Z', 'beta', 'rhs', 'mx', 'mz', 'ms'):
        wire.extend(after[key].tobytes())


def termination_receipts(root, *, transport):
    result = root / 'result'
    for label, extension in (('record', 'json'), ('windows', 'json'), ('choke', 'bin')):
        need([p.name for p in result.glob(f'b06-{label}-*')] == [f'b06-{label}-0001.{extension}'],
             'one bounded witness per artifact')
    need(not any(result.glob('b06-rejection-*')) and not (result / 'b03b-live-rejection.txt').exists(),
         'unexpected projection rejection')
    stops = [p.name for p in result.glob('b06-stop-*')]
    if transport:
        need(not stops and not any(result.glob('b03b-live-stop*'))
             and not any(result.glob('b03b-live-quarantine*')) and not any(result.glob('b03b-*rejection*'))
             and not (result / 'failure.txt').exists() and not (root / 'bootstrap-error.txt').exists(),
             'unexpected stop, quarantine or failure in epoch transport')
        return None, None
    need(stops == ['b06-stop-0001.json'] and not any(result.glob('b06-queued-*'))
         and not any(result.glob('b03b-transport-*')),
         'historical projection requires one stop and no transport')
    return read(result / stops[0]), read(result / 'b03b-live-quarantine.json')


def inspect(root, archive, engine=None, *, transport=False):
    need(not transport or bool(engine) and len(engine) == 2, 'compiled Choke oracle --engine required for transport')
    result = root / 'result'
    launch, run = read(root / 'launcher.json'), read(result / 'run.json')
    stop, quarantine = termination_receipts(root, transport=transport)
    record, evidence = [read(result / f'b06-{label}-0001.json') for label in ('record', 'windows')]
    identity(root, launch, run, record, evidence, stop, quarantine, transport=transport)

    choke_inputs = []
    pinned = archived_windows(archive, choke_inputs=choke_inputs)
    reference_header, reference_cold, *frozen_inputs = choke_inputs[0]
    reference_entry = choke_inputs[1][1]
    cold, entry = pinned['windows'][:2]
    reader, header, groups = binary_initial(result / 'b06-choke-0001.bin')
    need(header['runId'] == root.name and header['mvid'].lower() == launch['assemblyMvid'].lower(), 'binary identity')
    need(all(header[k] == reference_header[k] for k in FIXED_HEADER), '0009 fixed inputs and scales')
    need(groups == pinned['groups'] == [g['cells'] for key in ('groups', 'atmosphericGroups') for g in record[key]],
         '0009 original enclosure support')
    check_units(record, header)
    need(all(record[k] == pinned[k] for k in FIXED)
         and record['packedY'] == list(header['Y']) and record['f0'] == list(header['F0']), '0009 fixed Record fields')
    cold_state = read_state(reader, header['n'])
    cold_pressure = reader.vec('f', header['n'])
    cold_flow = reader.vec('d', 2)
    need(state_equal(cold_state, reference_cold) and cold_pressure.tobytes() == cold['pressureIn'].tobytes()
         and list(cold_flow) == list(cold['flowIn']) and mismatch(header, cold_state) == 0, '0009 cold state')
    guard_field(header, cold_pressure, cold_flow)
    initial, state, pressure, flow = initialization(reader, header, cold_state, cold_pressure, entry,
                                                    reference_entry, frozen_inputs, record['omega'], evidence)
    wire = component_header(choke_inputs) if engine else None
    if wire is not None:
        append_choke(wire, pressure, state, initial['choke']['reportedChange'])

    windows, updates = evidence['windows'], evidence['updates']
    need(len(windows) == 7 and len(record['frames']) == 24
         and all(len(record[k]) == len(updates) == 6 for k in ('updates', 'epochChangeMask', 'epochAudit')),
         'seven windows, 24 sweeps and six updates')
    epoch, first = 1, 1
    transitions, reviewed, directs = [], [], []
    for index, (window, last) in enumerate(zip(windows, REFERENCE_ENDS)):
        boundary, after, metric = read_event(reader, header, state, last, last == 24, frozen_inputs)
        need(metric['reset'] is False, 'controlled Choke cache reset')
        rows = WindowRows(header, state, groups, record['omega'])
        new_flow, guards, group_projections = rows.check_window(window, record['frames'][first-1:last],
                                                               first, last, epoch, pressure, boundary)
        directs.append(dict(last=last, epoch=epoch, pressureIn=pressure, pressureOut=boundary,
                            x=state['X'], z=state['Z'], beta=state['beta'], rhs=state['rhs']))
        reviewed.append(dict(first=first, last=last, epoch=epoch, method=window['method'], coupledRows=len(rows.cells),
                             projectedGroupResidual=group_projections, guards=guards, exactFlow=[*new_flow],
                             factorBuilds=window['factorBuilds']))
        if wire is not None:
            append_choke(wire, boundary, after, metric['reportedChange'])
        if last < 24:
            verify_update_json(updates[index], state, after, metric)
            change = transition(record, state, after, index, last, epoch)
            transitions.append(change)
            epoch, state = change['afterEpoch'], after
        else:
            verify_update_json(evidence['terminalProbe'], state, after, metric)
            terminal = check_record(reader, header, state, boundary, new_flow, record, epoch)
        pressure, flow, first = boundary, new_flow, last+1
    work = check_work(evidence, windows, header['width'])
    need(record['initialResidual'] == windows[0]['initialResidual']
         and record['finalResidual'] == windows[-1]['finalResidual'], 'bounded Record residual witnesses')
    row_witness = row_math(record)
    for field in ('rmsPa', 'maxPa'):
        need(math.isclose(row_witness['unscaled'][field], terminal[field], rel_tol=1e-8, abs_tol=1e-10),
             'independent unscaled residual agreement')
    if engine:
        dll = Path(__file__).parents[1]/'B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll'
        need(hashlib.sha256(engine[0].read_bytes()).hexdigest() == launch['assemblySha256'].lower(),
             'compiled Choke oracle build identity')
        subprocess.run(['dotnet', str(dll), '--choke-oracle-resumed', *engine], input=wire, check=True)
    references = compare(dict(pinned, windows=directs))
    changed = any(t['mask'] & 1 for t in transitions)
    screens = dict(rms=terminal['rmsPa'] <= .30, maximum=terminal['maxPa'] <= 5.5,
                   terminalProbe=metric['reportedChange'] <= .02, storedCoupledGuards=True)
    passed = PASS_TRANSPORT if transport else PASS_PROJECTION
    disposition = ('FAIL_INHERITED_NUMERICAL_SCREEN' if not all(screens.values()) else
                   passed if changed else 'HOLD_NO_REPRESENTED_ATMOSPHERE_CHANGE')
    report = dict(disposition=disposition, runId=root.name, archiveRunId=RUN, archiveSha256=ARCHIVE_SHA,
                  build={k: launch[k] for k in ('revision', 'gameVersion', 'assemblyMvid', 'assemblySha256')},
                  initialization=initial, work=work, transitions=transitions, windows=reviewed,
                  reference=references, terminal=terminal, terminalProbe=metric, screens=screens,
                  recordedFlowQ=[f/header['fq'] for f in record['recordedFlow']],
                  originalCoarseShiftWitness='NOT_RUN', compiledChokeOracle='PASS' if engine else 'NOT_RUN',
                  completedCycles=1 if transport else 0, transportAuthorized=transport)
    if transport:
        from inspect_b10_epoch_transport import inspect_transport
        report['transport'] = inspect_transport(root, record)
        need(report['transport'].get('transportCompatible') is True, 'epoch transport compatibility receipt')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--engine', type=Path, nargs=2, metavar=('AO_DLL', 'GAME_DIR'))
    parser.add_argument('--transport', action='store_true', help='Require the authenticated one-cycle epoch transport arm')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.transport and not args.engine:
        parser.error('--transport requires --engine AO_DLL GAME_DIR for compiled Choke replay')
    report = inspect(args.root, args.archive, args.engine, transport=args.transport)
    rendered = json.dumps(report, indent=2, allow_nan=False)
    if args.output is None:
        print(rendered)
    else:
        args.output.write_text(rendered + '\n', encoding='utf-8')
        print(report['disposition'])
    return int(report['disposition'] != (PASS_TRANSPORT if args.transport else PASS_PROJECTION))


if __name__ == '__main__':
    raise SystemExit(main())
