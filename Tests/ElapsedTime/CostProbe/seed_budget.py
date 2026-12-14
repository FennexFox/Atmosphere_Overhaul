"""R01 detached seed and ordinary-entry controls in disposable reduced-work builds."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import runpy
import shutil
import subprocess
import sys

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['AO_R01_COST'] = '0'
from run import PROJECT, ROOT, SIM, patch


def trial(base, folder, early):
    project = base / PROJECT
    for path in [*(ROOT / PROJECT).glob('*.cs*'), *(ROOT / SIM).glob('*.cs')]:
        target = base / path.relative_to(ROOT)
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(path, target)

    # Even the lower two raw starts exceed the working flow envelope.
    # Preserve the six-step first correction for all detached entries.
    ordinary = early * 5 + 4
    detached = 6 + early * 4 + 4
    patch(base / SIM / 'DynamicGuardedSolve.cs', 'result.Windows.Count<5 ? 6 : 3',
          'done==0 && entry!=GuardedPortBlock.SeedPolicy.WorkingOnly ? 6 : '
          f'result.Windows.Count<5 ? {early} : 2')
    patch(base / SIM / 'DynamicGuardedSolve.cs', 'witness.Window=result.Windows.Count+1;',
          'witness.Window=result.Windows.Count+1; '
          'System.Console.Error.WriteLine($"energy window={witness.Window} upper={witness.Upper:R}");')
    replay = project / 'SeedReplay.cs'
    patch(replay, 'i<5?6:3', f'!coarse && i==0 ? 6 : i<5 ? {early} : 2')
    patch(replay, 'steps==36', f'steps==(coarse ? {ordinary} : {detached})')
    subprocess.run(['dotnet', 'build', str(project), '-c', 'Release'], check=True)
    dll = project / 'bin/Release/net10.0/B10NoCoarseSchedule.Tests.dll'

    # Keep the independent reference and all accuracy thresholds intact.
    audit = base / 'audit.py'
    shutil.copyfile(ROOT / 'Tests/RuntimeRegression/audit_b10_r01_entry.py', audit)
    def counts(n):
        return n, n + 14, n + 7, 2 * (n + 7)
    patch(audit, '(36,50,43,86)',
          f"({counts(detached)} if arm=='direct' else {counts(ordinary)})")
    patch(audit, 'str(out)],check=True)', 'str(out)],check=True,stderr=subprocess.PIPE,text=True)')
    check = runpy.run_path(str(audit))
    cases, rejected = [], []
    for seed in check['PINS']:
        try:
            cases.append(check['compare'](folder, seed, dll=dll))
        except subprocess.CalledProcessError as ex:
            if not ex.stderr or 'uncertified stored block energy' not in ex.stderr or 'energy window=' not in ex.stderr:
                print(ex.stderr, file=sys.stderr)
                raise
            rejected.append(dict(seed=seed, reason=ex.stderr.splitlines()[0],
                                 site=next(line.strip() for line in ex.stderr.splitlines() if 'at SeedReplay.Run' in line)))
            print(rejected[-1])
    for case in cases:
        for arm in ('direct', 'preconditioned'):
            r = case[arm]
            print(case['seed'], arm, r['steps'], r['rows'][0]['check']['MaxFlowQ'], r['metrics'])
            del r['ms']
    return dict(early=early, dll=sha256(dll.read_bytes()).hexdigest(), cases=cases, rejected=rejected)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        results = [trial(Path(tmp) / str(n), Path(sys.argv[1]), n) for n in (4, 3)]
    Path(sys.argv[2]).write_text(json.dumps(results, indent=2, allow_nan=False))
    if any(t['rejected'] for t in results) or any(c[arm]['failures'] for t in results for c in t['cases'] for arm in ('direct', 'preconditioned')):
        raise SystemExit('Frozen R01 numerical screen failure')
