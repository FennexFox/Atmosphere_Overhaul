"""Audit captured R14-C Jacobi controls and one guarded detached continuation per divisor."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.sparse.linalg import spsolve

from audit_b10_general_convergence import assemble, file_sha
from audit_b10_interior import check_frames, max_abs, run_managed
from inspect_b03b_observation import Reader
from inspect_guarded_port import R14_SAVE, inspect_root, need, read


SCOPE = 'ao.b10.r14c-full-detached.v1'
MAGIC = 0x31524f41
PORTS = [2346, 2355, 4846, 7346]
SIZE = 250 * 250
NATIVE_SWEEPS = 23
CANDIDATE_SWEEPS = 24
WORK_PA, WORK_Q, REGION_PA, TERMINAL_Q = 16., 32., 5., .05


def read_capture(path):
    need(path.is_file() and path.stat().st_size <= 3 * 1024 * 1024, 'missing or oversized R14-C full capture')
    r = Reader(path.read_bytes())
    need(r.i32() == MAGIC and r.i32() == 1, 'R14-C full capture format')
    mvid, run_id, save = (r.string() for _ in range(3))
    w, h, divisor, native, candidate = (r.i32() for _ in range(5))
    pa, fq, pressure_cap, flow_cap = (r.f64() for _ in range(4))
    jacobi, fixed_omega, scale, sky, extent_cap = r.f32(), r.f32(), r.f32(), r.f32(), r.i32()
    need(save.lower() == R14_SAVE and (w, h) == (250, 250) and divisor in (1, 128) and
         (native, candidate) == (NATIVE_SWEEPS, CANDIDATE_SWEEPS) and pa > 0 and fq > 0 and
         (pressure_cap, flow_cap, jacobi) == (WORK_PA, WORK_Q, 1.) and scale >= 0 and sky >= 0 and extent_cap >= 3,
         'R14-C full capture scope')
    ports = list(r.ints(4))
    count = r.i32()
    need(ports == PORTS and count == 3, 'R14-C port and enclosure coverage')
    groups = [list(r.ints(4096)) for _ in range(count)]
    region = list(r.ints(SIZE))
    need(all(groups) and sum(map(len, groups)) <= 4096 and region and
         all(0 <= cell < SIZE for cells in [*groups, region] for cell in cells) and
         len(set(c for group in groups for c in group)) == sum(map(len, groups)) and len(set(region)) == len(region),
         'invalid R14-C support or regional membership')
    f0, initial_flow, packed_y = (list(r.vec('d', length)) for length in (4, 4, 16))
    row = {key: list(r.vec('f', SIZE)) for key in ('start', 'mask', 'x', 'z', 'alpha', 'beta', 'pn', 'rhs', 'omega', 'pressure')}
    recorded_flow = list(r.vec('d', 4))
    need(r.f.read(1) == b'' and f0 == [0.] * 4 and all(1 <= v <= np.float32(1.95) for v in row['omega']),
         'invalid affine source, relaxation map, or capture length')
    y = np.asarray(packed_y).reshape(4, 4)
    need(np.array_equal(y, y.T) and np.all(y.diagonal() >= 0) and np.all(y - np.diag(y.diagonal()) <= 0),
         'R14-C raw passive response')
    row.update(width=w, height=h, paPerUnit=pa, fPerQ=fq, portCells=ports, open=[1] * 4,
               counts=[4], starts=[0], offsets=[0], order=list(range(4)), packedY=packed_y, f0=f0,
               coarseGroups=groups, recordedFlow=recorded_flow)
    identity = dict(runId=run_id, assemblyMvid=mvid, saveSha256=save, divisor=divisor,
                    captureSha256=file_sha(path), nativeSweeps=native, candidateSweeps=candidate,
                    omega=dict(fixed=fixed_omega, scale=scale, sky=sky, extentCap=extent_cap))
    return identity, row, region, initial_flow


def load_control(root, divisor):
    root = root.resolve()
    result = root / 'result'
    need(not (result/'b10-r14c-full-error.txt').exists() and not (result/'b10-r14c-full.bin.tmp').exists(),
         'R14-C capture reported a failure')
    launch = read(root/'launcher.json')
    proof = read(result/'guarded-port-block.json')
    need(launch.get('b10StiffCapture') is True and launch['stiffnessDivisor'] == divisor,
         'R14-C full capture not requested for this divisor')
    control = inspect_root(root)
    identity, row, region, initial_flow = read_capture(result/'b10-r14c-full.bin')
    sha = launch['assemblySha256'].lower()
    need(len(sha) == 64 and all(c in '0123456789abcdef' for c in sha) and
         identity['runId'] == proof['runId'] == root.name and identity['assemblyMvid'] == launch['assemblyMvid'] and
         identity['divisor'] == divisor and identity['saveSha256'].lower() == launch['baseSaveSha256'].lower() and
         identity['nativeSweeps'] == proof['sweeps'], 'R14-C full capture provenance')
    identity.update(nativeAssemblySha256=sha, nativeProofSha256=file_sha(result/'guarded-port-block.json'))
    captured_groups = row['coarseGroups']
    need(all([[item[0] for item in frame['coarse']['rows'] if item[1] == index] for index in range(len(captured_groups))]
             == captured_groups for frame in proof['frames'] if 'coarse' in frame), 'R14-C full capture coarse membership')
    need(row['portCells'] == proof['ports'] and row['f0'] == proof['F0'] and
         row['packedY'] == [value for yrow in proof['Y'] for value in yrow] and
         row['paPerUnit'] == proof['paPerUnit'] and row['fPerQ'] == proof['fPerQ'] and
         row['recordedFlow'] == proof['recordedFlow'] and initial_flow == proof['initialFlow'] and
         region == proof['regionCells'] and [row['pressure'][c] for c in region] == proof['regionPressure'] and
         [row['start'][c] for c in PORTS] == proof['initialPortPressure'] and
         [row['pressure'][c] for c in PORTS] == proof['recordedPorts'], 'R14-C full capture versus native stored proof')
    return identity, row, region, initial_flow, control, proof


def reference(control):
    identity, row, region, initial_flow, historical, proof = control
    cells, lookup, grid, op, b, ports, y, f0 = assemble(row)
    d, pa, fq = grid.diagonal(), row['paPerUnit'], row['fPerQ']
    fixed = lookup < 0
    need(np.all(d > 0) and np.all(np.asarray(op.sum(axis=1)) > 0) and np.all(lookup[region] >= 0),
         'R14-C represented positivity or regional support')
    need(not any(row[key][i] for key in ('start', 'pressure') for i in np.flatnonzero(fixed)), 'nonzero R14-C fixed pressure')
    stiffness = float(np.max(y.diagonal()/d[ports]))
    target = .0445005 if identity['divisor'] == 1 else 5.696066
    need(abs(stiffness-target) <= .01*target and np.isclose(stiffness, historical['stiffness'], rtol=1e-12, atol=1e-12),
         'R14-C full represented stiffness')
    exact = spsolve(op, b)
    need(np.isfinite(exact).all() and max_abs((b-op@exact)*pa/d) < 1e-8, 'R14-C independent reference solve')

    def flow(p):
        return f0 + y @ p[ports]

    def metrics(p, observed_flow):
        need(np.allclose(flow(p), observed_flow, atol=1e-12, rtol=1e-12), 'R14-C raw affine flow mismatch')
        residual = (b-op@p)*pa/d
        error = (p-exact)*pa
        return dict(fullMaxPa=max_abs(p)*pa, regionMaxPa=max_abs(p[lookup[region]])*pa, terminalMaxQ=max_abs(observed_flow)/fq,
                    residualRmsPa=float(np.sqrt(np.mean(residual**2))), residualMaxPa=max_abs(residual),
                    pressureRmsErrorPa=float(np.sqrt(np.mean(error**2))), pressureMaxErrorPa=max_abs(error),
                    regionalMaxErrorPa=max_abs(error[lookup[region]]), flowMaxErrorQ=max_abs(flow(p)-flow(exact))/fq)

    start = metrics(np.asarray(row['start'], dtype=float)[cells], initial_flow)
    native = metrics(np.asarray(row['pressure'], dtype=float)[cells], row['recordedFlow'])
    for state, proof_key in ((start, 'initialResidual'), (native, 'finalResidual')):
        expected = proof[proof_key]
        need(expected[0] == len(cells) and np.allclose([state['residualRmsPa'], state['residualMaxPa']], expected[1:],
             atol=1e-10, rtol=1e-10), 'R14-C full residual versus native proof')
    need(np.isclose(start['fullMaxPa'], proof['initialMaxPa']) and np.isclose(native['fullMaxPa'], proof['finalMaxPa']) and
         np.isclose(native['regionMaxPa'], proof['finalRegionalMaxPa']), 'R14-C full stored pressure versus native proof')
    report = dict(identity, activeRows=len(cells), stiffness=stiffness, initial=start, nativeControl=native,
                  nativeFinalRegionWind=historical['finalRegionalMaxWind'])
    return report, row, cells, fixed, metrics, y, f0


def replay(dll, reference_data):
    report, row, cells, fixed, metrics, y, f0 = reference_data
    request = {key: row[key] for key in ('width', 'height', 'mask', 'x', 'z', 'alpha', 'beta', 'pn', 'rhs',
                                         'paPerUnit', 'fPerQ', 'coarseGroups', 'start', 'omega')}
    request.update(boundedR14Full=True, interior=True, mic=True, ports=PORTS, components=[0]*4, response=y.tolist(),
                   offset=f0.tolist(), flowLimitQ=WORK_Q, recordLimitQ=TERMINAL_Q, pressureLimitPa=WORK_PA)
    result = run_managed(dll, f"R14-C divisor {report['divisor']}", request)
    if 'rejection' in result:
        return dict(status='REJECTED_DETACHED', rejection=result['rejection'])

    frames = check_frames('R14-C full candidate', result, WORK_Q, False, sweeps=CANDIDATE_SWEEPS)
    work = result['work']
    need(work['sweeps'] == CANDIDATE_SWEEPS and work['factorBuilds'] == 1 and work['ports'] == 4 and
         work['boundedBuilds'] in (0, 1) and
         (work['boundedRows'] > 0 and work['micRows'] == 0 if work['boundedBuilds'] else work['micRows'] > 0),
         'R14-C bounded managed build and work identity')
    p = np.asarray(result['pressure'], dtype=np.float32)
    need(p.shape == (SIZE,) and np.isfinite(p).all() and not np.any(p[fixed]), 'R14-C candidate fixed or nonfinite field')
    values = metrics(p[cells].astype(float), result['flow'])
    start = report['initial']
    peak_pa = max(start['fullMaxPa'], values['fullMaxPa'], max(frame['maxPa'] for frame in frames))
    peak_q = max(start['terminalMaxQ'], values['terminalMaxQ'], max(frame['maxQ'] for frame in frames))
    screens = dict(workingPressure=peak_pa<=WORK_PA, workingFlow=peak_q<=WORK_Q,
                   finalRegionPressure=values['regionMaxPa']<=REGION_PA, finalFlow=values['terminalMaxQ']<=TERMINAL_Q,
                   scaledResidualNonincrease=values['residualRmsPa']<=start['residualRmsPa'])
    return dict(status='PASS_DETACHED_SCREENS' if all(screens.values()) else 'FAIL_DETACHED_SCREENS',
                referenceComparison=values, workingPeakPa=peak_pa, workingPeakQ=peak_q,
                maxStoredEnergyUpper=max(f['energyUpper'] for f in frames), screens=screens, work=work,
                elapsedMs=result['elapsedMs'], allocatedBytes=result['allocatedBytes'])


def audit(control_root, stiff_root, dll, prior_control=None):
    managed_sha = file_sha(dll)
    control = reference(load_control(control_root, 1))
    left = control[0]
    if prior_control is None:
        candidate = replay(dll, control)
    else:
        need(stiff_root is not None, 'reuse the control report only when proceeding to divisor 128')
        prior = read(prior_control)
        need(prior['schema'] == SCOPE and prior['managedAssemblySha256'] == managed_sha and
             len(prior['divisors']) == 1, 'R14-C prior control report scope')
        proved = prior['divisors'][0]
        need(all(proved[key] == left[key] for key in ('runId', 'captureSha256', 'nativeProofSha256', 'nativeAssemblySha256', 'divisor')),
             'R14-C prior control does not match present evidence')
        candidate = proved['candidate']
        need(candidate['status'] == 'PASS_DETACHED_SCREENS' and all(candidate['screens'].values()),
             'divisor 1 had not passed the detached screens')
    left['candidate'] = candidate
    reports = [left]
    if stiff_root is not None and candidate['status'] == 'PASS_DETACHED_SCREENS':
        stiff = reference(load_control(stiff_root, 128))
        right = stiff[0]
        need(right['assemblyMvid'] == left['assemblyMvid'] and right['nativeAssemblySha256'] == left['nativeAssemblySha256'],
             'R14-C divisor pair build identity')
        right['candidate'] = replay(dll, stiff)
        reports.append(right)
    need(file_sha(dll) == managed_sha, 'managed assembly changed during R14-C audit')
    return dict(schema=SCOPE, managedAssemblySha256=managed_sha, launches=0,
                candidateNativeAcceptance='NOT_RUN', candidateWindAndTransport='NOT_RUN',
                status='PASS_DETACHED_SCREENS' if all(r['candidate']['status'] == 'PASS_DETACHED_SCREENS' for r in reports) else 'FAIL_DETACHED_SCREENS',
                divisor128='REPLAYED' if len(reports) == 2 else 'NOT_RUN', divisors=reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('control', type=Path, help='divisor 1 run root')
    parser.add_argument('--stiff', type=Path, help='divisor 128 run root')
    parser.add_argument('--control-report', type=Path, help='reuse a passing divisor 1-only output from this auditor')
    parser.add_argument('--dll', type=Path, required=True, help='bounded managed replay DLL')
    args = parser.parse_args()
    report = audit(args.control, args.stiff, args.dll.resolve(), args.control_report)
    print(json.dumps(report, indent=2, allow_nan=False))
    return int(report['status'] != 'PASS_DETACHED_SCREENS')


if __name__ == '__main__':
    raise SystemExit(main())
