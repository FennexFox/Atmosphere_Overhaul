"""Replay the archived R14-C closed enclosures and four ports with a fixed exterior.

The historical receipts don't contain full-grid inputs. The 86 represented
rows are a detached factor challenge at the native measured stiffness.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.sparse.linalg import spsolve

from audit_b10_general_convergence import assemble, file_sha
from audit_b10_interior import DLL, check_frames, max_abs, run_managed
from inspect_guarded_port import R14_PA, R14_Q, R14_SAVE, need, read, inspect_root, verify_frames
from inspect_matrix_trace import inspect as inspect_trace
from inspect_stiffness import inspect_stiffness


INTEGRATED = {
    1: ('20261207_172232_465_d3462d51bc554baa8098bf13f0cdae63',
        'cf7c131c1219ba5767a8c12968187210ee78b4202af4a44b8550b85d0015ec5b'),
    128: ('20261207_172316_338_aad74dd297ba4e0abe57dc7267d3b22c',
          'de7ae2e333b249cc6e9805978674c729ac6f9af895854703780971a2cb5f8b3e'),
}
INTEGRATED_BUILD = ('cb084483-ff5c-4654-8872-383197e5af1d',
                    'c80f4742f842fe5ff603c492630256fe483af6c35d4cc45a5261eb5755bd9b0e')
REJECTED = {
    '20261207_165501_564_d53beb5140bc45f2917cf62ec48c8622':
        '504d077fcf3bf3bbadddafa2d221a0453d2b7c365f16c5fbd5fc325fc3b108ea',
    '20261207_170330_613_0d309b7bb32d40b1abe0f8baf5c70786':
        '1c2a5f7581045882f19030de865ff54285ea3b3b0a8d9d90cee31e2c669ef5cc',
}
COUPLED_128 = '20261206_154256_047_899ef66234464ec88989518dc73b85b7'
COUPLED_TRACE_SHA = 'd7527276a18b19c1f26f966159ca08cfdb35ac291f542b5e1312b22fa5f63d8d'
PORTS = [2346, 2355, 4846, 7346]
OUTSIDE = 2355
SLICE_SWEEP = 8
TERMINAL_Q = .05


def receipt(root, divisor, file, digest):
    launch = read(root / 'launcher.json')
    run = read(root / 'result/run.json')
    path = root / 'result' / file
    need(file_sha(path) == digest, f'{root.name}: receipt hash')
    need(launch['fixture'] == 'B' and launch['geometryVersion'] == 4 and
         launch['baseSaveSha256'].lower() == R14_SAVE and launch['stiffnessDivisor'] == divisor and
         launch['ductPressurePa'] == launch['lobePressureDifferencePa'] == 1 and
         launch['jacobiSweeps'] == 23 and launch['assemblyMvid'] == run['assemblyMvid'],
         f'{root.name}: launch identity')
    return launch, run, read(path)


def historical_failures(runs):
    failures = []
    for name, digest in REJECTED.items():
        launch, run, proof = receipt(runs / name, 1, 'guarded-port-block.json', digest)
        need(run['status'] == 'aborted' and run['reason'] == 'simulation_failed' and
             run['measurementCompleted'] == 0 and proof['status'] == 'rejected' and
             proof['runId'] == name and proof['assemblyMvid'] == launch['assemblyMvid'] and
             'R14-C final pressure/flow envelope' in proof['failureReason'] and
             proof['restored'] and not any(proof[k] for k in ('injected', 'commitStarted', 'recorded')),
             f'{name}: rejected no-coarse control')
        scratch = proof.get('rejectedScratch')
        metrics = None if scratch is None else verify_frames(
            dict(scratch, width=proof['width'], height=proof['height']), 23, r14=True, rejected_scratch=True)
        failures.append(dict(runId=name, divisor=1, sha256=digest, reason=proof['failureReason'], scratch=metrics))

    launch, run, trace = receipt(runs / COUPLED_128, 128, 'matrix-trace.json', COUPLED_TRACE_SHA)
    frames = inspect_trace(trace, 'CoupledCoarse', launch['assemblyMvid'], 1, run=run)
    errors, stiffness = inspect_stiffness(launch, trace)
    peak = max(f['before_flow'] for f in frames)
    need(not errors and peak > R14_Q, 'historical stiff CoupledCoarse failure')
    failures.append(dict(runId=COUPLED_128, divisor=128, sha256=COUPLED_TRACE_SHA,
                         stiffness=stiffness, sampledBeforeCorrectionPeakQ=peak))
    return failures


def frozen_slice(proof):
    w, h = proof['width'], proof['height']
    need(proof['ports'] == proof['cells'] == PORTS and proof['F0'] == [0] * 4, 'R14 port identity')
    frame = proof['frames'][SLICE_SWEEP - 1]
    rows = frame['coarse']['rows']
    groups = [[r[0] for r in rows if r[1] == group] for group in range(3)]
    closed = {r[0] for r in rows}
    need(len(rows) == len(closed) == 85 and closed.intersection(PORTS) == set(PORTS) - {OUTSIDE},
         'R14 enclosure support')
    row_values = {r[0]: r[2:12] for r in rows}
    outside = PORTS.index(OUTSIDE)
    outside_pressure = frame['after'][outside]
    outside_boundary = frame['neighbours'][4 * outside:4 * (outside + 1)]
    need(proof['rows'][outside][0] == OUTSIDE and len(outside_boundary) == 4, 'exterior witnesses')
    row_values[OUTSIDE] = [*proof['rows'][outside][1:], outside_pressure]
    fields = {key: np.zeros(w * h, np.float32) for key in
              ('mask', 'x', 'z', 'alpha', 'beta', 'pn', 'rhs', 'pressure')}
    faces = ({}, {})
    diagonals = []
    boundary_rounding = 0.
    for cell, (_, rhs, alpha, pn, beta, *rest) in row_values.items():
        west, east, north, south, p = rest
        adj = (cell - 1, cell + 1, cell - w, cell + w)
        for axis, indices, distances in zip(faces, ((cell-1, cell), (cell-w, cell)),
                                             ((west, east), (north, south)), strict=True):
            for index, coeff in zip(indices, distances, strict=True):
                need(index not in axis or axis[index] == coeff, 'shared R14 face mismatch')
                axis[index] = coeff
        if cell == OUTSIDE:
            need(not closed.intersection(adj), 'outside boundary overlaps an active enclosure')
            exact_rhs = rhs + sum(f * n for f, n in zip((west, east, north, south), outside_boundary, strict=True))
            rhs = np.float32(exact_rhs)
            boundary_rounding = abs(float(rhs) - exact_rhs)
        else:
            need(beta == 0 and all(f == 0 or c in closed for c, f in
                 zip(adj, (west, east, north, south), strict=True)), 'enclosure boundary is not closed')
        for key, val in zip(('mask', 'rhs', 'alpha', 'pn', 'beta', 'pressure'),
                            (1., rhs, alpha, pn, beta, p), strict=True):
            fields[key][cell] = val
        diagonals.append((cell, row_values[cell][0]))
    for key, axis in zip(('x', 'z'), faces, strict=True):
        for index, coeff in axis.items():
            fields[key][index] = coeff
    row = dict(width=w, height=h, **{key: v.tolist() for key, v in fields.items()},
               portCells=PORTS, open=[1] * 4, counts=[4], starts=[0], offsets=[0], order=list(range(4)),
               packedY=np.asarray(proof['Y']).ravel().tolist(), f0=proof['F0'], coarseGroups=groups,
               paPerUnit=proof['paPerUnit'], fPerQ=proof['fPerQ'])
    return row, diagonals, boundary_rounding, max_abs(outside_boundary)


def compare(dll, proof):
    row, diagonals, boundary_rounding, boundary_peak = frozen_slice(proof)
    cells, lookup, grid, op, b, ports, y, f = assemble(row)
    d = grid.diagonal()
    need(len(cells) == 86 and all(d[lookup[c]] == v for c, v in diagonals), 'represented R14 diagonal')
    pa, fq = row['paPerUnit'], row['fPerQ']
    direct = spsolve(op, b)
    seed = np.asarray(row['pressure'], dtype=float)[cells]

    def scaled_residual(p):
        return (b - op @ p) * pa / d

    def flow(p):
        return f + y @ p[ports]

    reference_residual = max_abs(scaled_residual(direct))
    need(reference_residual < 1e-8, 'direct subproblem residual')
    need(max(max_abs(seed), boundary_peak) * pa <= R14_PA and max_abs(flow(seed)) / fq <= R14_Q,
         'captured R14 slice exceeds historical working envelope')
    request = {key: row[key] for key in ('width', 'height', 'mask', 'x', 'z', 'alpha', 'beta', 'pn', 'rhs',
                                         'paPerUnit', 'fPerQ', 'coarseGroups')}
    request.update(interior=True, start=row['pressure'], omega=[1.] * len(row['pressure']),
                   ports=PORTS, components=[0] * 4, response=y.tolist(), offset=f.tolist(),
                   flowLimitQ=R14_Q, recordLimitQ=TERMINAL_Q, pressureLimitPa=R14_PA)
    result = run_managed(dll, 'R14-C enclosure slice', request)
    info = dict(activeRows=len(cells), nativeSweep=SLICE_SWEEP, exteriorRhsRounding=boundary_rounding,
                directResidualMaxPa=reference_residual, directFlowMaxQ=max_abs(flow(direct)) / fq)
    if 'rejection' in result:
        return dict(info, managedRejection=result['rejection'], passedSlice=False)
    frames = check_frames('R14-C enclosure slice', result, R14_Q, bool(np.any(y != y.T)))
    work = result['work']
    need(work['sweeps'] == len(frames) and work['interiorRows'] + work['ports'] == len(cells) and
         work['ports'] == len(PORTS) and work['factorNonzeros'] > 0 and work['factorWork'] > 0,
         'detached slice work receipt')
    field = np.asarray(result['pressure'], dtype=np.float32)
    need(field.shape == lookup.shape and np.isfinite(field).all() and not np.any(field[lookup < 0]),
         'stored slice pressure or fixed row')
    p = field[cells].astype(float)
    need(np.allclose(flow(p), result['flow'], atol=1e-12, rtol=1e-12), 'stored slice affine flow')
    initial_residual = float(np.sqrt(np.mean(scaled_residual(seed)**2)))
    final_residual = float(np.sqrt(np.mean(scaled_residual(p)**2)))
    seed_pa = max(max_abs(seed), boundary_peak) * pa
    peak_pa = max(seed_pa, max(r['maxPa'] for r in frames))
    peak_q = max(max_abs(flow(seed)) / fq, max(r['maxQ'] for r in frames))
    terminal_q = max_abs(flow(p)) / fq
    matches = int(np.count_nonzero(p == direct.astype(np.float32)))
    # All active rows are part of the implicit block for this captured subset.
    passed = (matches == len(cells) and peak_pa <= R14_PA and peak_q <= R14_Q and
              terminal_q <= TERMINAL_Q and final_residual <= initial_residual)
    return dict(info, roundedReferenceMatches=matches, maxPressureErrorPa=max_abs(p - direct) * pa,
                maxFlowErrorQ=max_abs(flow(p) - flow(direct)) / fq, initialResidualRmsPa=initial_residual,
                finalResidualRmsPa=final_residual, workingPeakPa=peak_pa, workingPeakQ=peak_q,
                terminalFlowMaxQ=terminal_q, passedSlice=passed, work=work)


def audit(runs, dll):
    digest = file_sha(dll)
    comparisons = []
    for divisor, (run_id, proof_sha) in INTEGRATED.items():
        root = runs / run_id
        launch, _, proof = receipt(root, divisor, 'guarded-port-block.json', proof_sha)
        need((launch['assemblyMvid'], launch['assemblySha256'].lower()) == INTEGRATED_BUILD,
             'integrated R14-C build identity')
        history = inspect_root(root)
        comparisons.append(dict(runId=run_id, divisor=divisor, nativeProofSha256=proof_sha,
                                historicalStiffness=history['stiffness'], nativeAccepted=history,
                                detached=compare(dll, proof)))
    failures = historical_failures(runs)
    need(file_sha(dll) == digest, 'managed replay assembly changed')
    return dict(managedAssemblySha256=digest, launches=0, fullR14CReplay=False,
                nativeFailures=failures, sliceComparisons=comparisons)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', type=Path, help='directory containing the pinned native R14-C runs')
    parser.add_argument('--dll', type=Path, default=DLL, help='existing managed replay assembly')
    args = parser.parse_args()
    report = audit(args.runs, args.dll.resolve())
    print(json.dumps(report, indent=2, allow_nan=False))
    if not all(case['detached']['passedSlice'] for case in report['sliceComparisons']):
        raise SystemExit(1)
