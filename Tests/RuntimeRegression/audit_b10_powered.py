"""Replay B04 powered transitions and the stopped-fan split with archived SOR controls and frozen Immediate corrections."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from audit_b04d_reference import LIMITS, SELECTED, reference
from audit_b10_nominal_regional import DLL
from inspect_b04_candidate import check, need
from inspect_b05_candidate import REFERENCE_KEYS

RUNS = {
    'R05': '20261208_195201_722_d4ef058ed789417ca48cfd7e3ea7bbb8',
    'R06': '20261208_195303_034_073b2625d7fc4718a09ff2e4d4f82a79',
    'R07': '20261208_195405_854_e523888b865d4591a09e9fe6d029de22',
    'R08': '20261208_195507_516_1ab26206f64743a7924b66b9992411af',
}
MVID = '297badfc-b1d4-4c63-a547-984dcb31ffbe'


def replay(root, arm, i):
    raw = (root / 'result' / f'b04-record-{i:04}.json').read_bytes()
    a = json.loads(raw)
    need((a['runId'], a['assemblyMvid'], a['arm'], a['solve'], a['pressureLimitPa']) ==
         (RUNS[arm], MVID, arm, i, 2000), 'record identity')
    need(a['finalEpoch'] == 1 and all(old == new == 1 for _, old, new in a['updates']), 'fixed epoch')
    response = np.zeros((4, 4))
    for start, count, off in zip(a['starts'], a['counts'], a['offsets'], strict=True):
        group = a['order'][start:start+count]
        response[np.ix_(group, group)] = np.array(a['packedY'][off:off+count**2]).reshape(count, count)
    active = np.flatnonzero(a['open'])
    closed = np.flatnonzero(np.logical_not(a['open']))
    need(not response[closed].any() and not response[:, closed].any() and
         not np.array(a['f0'])[closed].any() and not np.array(a['recordedFlow'])[closed].any(), 'closed response')
    data = {k: a[k] for k in ('width', 'height', 'mask', 'x', 'z', 'alpha', 'beta', 'pn', 'rhs',
                               'omega', 'paPerUnit', 'fPerQ')}
    for dst, src in [('ports', 'portCells'), ('components', 'components'), ('offset', 'f0'),
                     ('recordedFlow', 'recordedFlow')]:
        data[dst] = [a[src][j] for j in active]
    data.update(transitionB04=True, start=a['pn'], terminal=a['pressure'], flowLimitQ=40,
                response=response[np.ix_(active, active)].tolist(),
                coarseGroups=[g['cells'] for g in a['groups'] + a['atmosphericGroups']])
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp)/'input.json', Path(tmp)/'output.json'
        src.write_text(json.dumps(data, allow_nan=False))
        subprocess.run(['dotnet', str(DLL), '--grid-replay', str(src), str(dst)], check=True)
        r = json.loads(dst.read_bytes())
    work = [r[k] for k in ('FinalEpoch', 'FactorBuilds', 'KrylovSteps', 'FullProducts',
                           'GridSolves', 'ProjectionProducts', 'Sweeps')]
    need(work == [1, 1, 36, 50, 43, 86, 7], 'Immediate work')
    frames = r['frames']
    need(len(frames) == 7 and [j for j, f in enumerate(frames, 1) if f['scheduled']] == [2, 4, 7], 'cadence')
    for f in frames:
        need(0 <= f['MaxPressurePa'] <= 2000 and 0 <= f['MaxFlowQ'] <= 40, 'working limits')
        if f['scheduled'] and f['ResidualGuardUsed']:
            need(0 <= f['residualAfter'] <= f['residualLimit'], 'residual guard')
        elif f['scheduled']:
            need(f['CoarseSkippedEnergy'] == (f['upper'] > 0), 'energy guard')
    p = np.asarray(r['Pressure'], dtype=np.float32).astype(float)
    flow = np.zeros(4)
    flow[active] = r['InitialFlow']
    need(np.allclose(flow, response @ p[a['portCells']] + a['f0'], atol=1e-12, rtol=1e-12), 'flow law')
    metrics = reference(a, dict(a, pressure=p.tolist(), exactFlow=flow.tolist()), 250, 250)
    need(metrics['ref_res_max_pa'] < 1e-8 and metrics['control_max_q'] <= 4 and
         all(metrics[k] <= cap for k, cap in zip(REFERENCE_KEYS, LIMITS[arm])), 'reference screen')
    return dict(solve=i, sha256=hashlib.sha256(raw).hexdigest(), work=work,
                errors=[metrics[k] for k in REFERENCE_KEYS], terminalQ=metrics['control_max_q'],
                workingMaxPa=max(f['MaxPressurePa'] for f in frames),
                workingMaxQ=max(f['MaxFlowQ'] for f in frames),
                residualSweeps=sum(f['ResidualGuardUsed'] for f in frames),
                discarded=sum(f['CoarseSkippedEnergy'] for f in frames))


def audit(parent, arm):
    root = parent / RUNS[arm]
    launch = json.loads((root / 'launcher.json').read_bytes())
    need(launch['fanSchedule'] == ('0:0' if arm == 'R08' else '0:100') and launch['assemblyMvid'] == MVID, 'fan schedule or build')
    check(root, arm, joint=True, source_envelope=True, fixed_omega=True)
    return [replay(root, arm, i) for i in SELECTED]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parent', type=Path)
    args = parser.parse_args()
    print(json.dumps({arm: audit(args.parent, arm) for arm in RUNS}, indent=2, allow_nan=False))
