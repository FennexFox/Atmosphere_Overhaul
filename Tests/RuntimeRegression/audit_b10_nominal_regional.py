"""Replay the three paced R10 records with frozen coefficients and no live admission."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from audit_b04d_reference import reference
from audit_b10_general_convergence import file_sha
from inspect_b06_r10_candidate import (REFERENCE_LIMITS, REGIONAL_LIMITS, SELECTED,
                                       check_native_partition, need, passive, regional_math, support)

ARCHIVE_SHA = '3d1bd0359a4d242184b4c6de15326c877e653f23aa8c923e3a488994828be8c1'
RUN = 'runs/20261209_164001_617_475e4edf5d1444659c0b62a981896431'
DLL = Path(__file__).parents[1] / 'B10NoCoarseSchedule/bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll'


def replay(a, solve):
    need(a['solve'] == solve and a['protocol'] == 'b06-r10-v2-aggregate'
         and a['epochChangeMask'] == [0]*6 and a['finalEpoch'] == 1
         and (a['pressureLimitPa'], a['flowLimitQ'], a['recordLimitQ']) == (2000, 20, 6),
         'nominal unchanged operator and guards')
    passive(a)
    support(a, aggregate=True)
    check_native_partition(a)
    data = {k: a[k] for k in ('width', 'height', 'mask', 'x', 'z', 'alpha', 'beta', 'pn', 'rhs',
                               'components', 'coarseGroups', 'paPerUnit', 'fPerQ', 'flowLimitQ',
                               'omega', 'recordedFlow')}
    y = np.array(a['packedY']).reshape(2, 2)
    data.update(nominalR10=True, ports=a['portCells'], start=a['pn'], response=y.tolist(),
                offset=a['f0'], terminal=a['pressure'])
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp)/'input.json', Path(tmp)/'output.json'
        src.write_text(json.dumps(data, allow_nan=False))
        subprocess.run(['dotnet', str(DLL), '--grid-replay', str(src), str(dst)], check=True)
        r = json.loads(dst.read_bytes())
    need([r[k] for k in ('FinalEpoch', 'FactorBuilds', 'KrylovSteps', 'FullProducts', 'GridSolves',
                          'ProjectionProducts', 'Sweeps')] == [1, 1, 36, 50, 43, 86, 7], 'Immediate work')
    frames = r['frames']
    need(len(frames) == 7 and [i for i, f in enumerate(frames, 1) if f['scheduled']] == [2, 4, 7],
         'coarse cadence')
    for frame in frames:
        need(not frame['ResidualGuardUsed'] and 0 <= frame['MaxPressurePa'] <= 2000
             and 0 <= frame['MaxFlowQ'] <= 20, 'stored guard')
        need(frame['CoarseSkippedEnergy'] == (frame['upper'] > 0), 'coarse energy')
    p = np.array(r['Pressure'], dtype=np.float32).astype(float)
    flow = r['InitialFlow']
    need(np.allclose(flow, y @ p[a['portCells']] + a['f0'], atol=1e-12, rtol=1e-12), 'affine flow')
    candidate = dict(a, pressure=p.tolist(), exactFlow=flow, recordedFlow=flow)
    metrics = reference(a, candidate, 250, 250)
    regions = regional_math(candidate)
    need(metrics['ref_res_max_pa'] < 1e-8 and metrics['control_max_q'] <= 6, 'reference or flow ceiling')
    need(all(0 <= metrics[k] <= v for k, v in REFERENCE_LIMITS.items()), 'sparse accuracy')
    need(all(0 <= regions[k]['rms'] <= v for k, v in REGIONAL_LIMITS.items()), 'regional RMS')
    return dict(solve=solve, reference=metrics, regional=regions,
                discarded=[i for i, f in enumerate(frames, 1) if f['CoarseSkippedEnergy']])


def audit(path):
    need(file_sha(path) == ARCHIVE_SHA, 'paced archive identity')
    with ZipFile(path) as z:
        names = {n.replace('\\', '/'): n for n in z.namelist()}
        cfg = json.loads(z.read(names[f'{RUN}/launcher.json']))
        need((cfg['scenario'], cfg['fixture'], cfg['solver'], cfg['ductPressurePa'],
              cfg['lobePressureDifferencePa']) == ('R10', 'C', 'RhsOnly', 200, 200), 'launch')
        return [replay(json.loads(z.read(names[f'{RUN}/result/b06-r10-record-{i:04}.json'])), i)
                for i in SELECTED]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    print(json.dumps(audit(parser.parse_args().archive), indent=2, allow_nan=False))
