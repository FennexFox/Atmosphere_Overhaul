"""Recheck the 0009 cold and post-Choke branches at reduced work, offline only."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from run import PROJECT, ROOT, SIM, patch

ENGINE_SHA = 'e264ffd1d8aeed1e2b1fd1e7ae75dbdb78accfc0cd7e70fb933ec05ca865f6cd'


def stage(base, first):
    for path in [*(ROOT/PROJECT).glob('*.cs*'), *(ROOT/SIM).glob('*.cs'),
                 ROOT/'Tests/RuntimeRegression/audit_b10_changed_epoch.py']:
        target = base/path.relative_to(ROOT)
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(path, target)
    # Adjust only the schedule and exact work receipts. Keep all original guards,
    # fault probes, independent direct solves and compiled Choke feedback.
    steps = 5*first + 4
    patch(base/SIM/'DynamicGuardedSolve.cs', 'result.Windows.Count<5 ? 6 : 3',
          f'result.Windows.Count<5 ? {first} : 2')
    cs = base/PROJECT/'ChangedEpochReplay.cs'
    patch(cs, 'Trial(arm, new[] { 6, 6, 6, 6, 6, 3, 3 }, true, true)',
          'Trial(arm, new[] { '+', '.join(map(str, [first]*5+[2, 2]))+' }, true, true)')
    patch(base/PROJECT/'ChokeOracle.cs', 'result.KrylovSteps!=36', f'result.KrylovSteps!={steps}')
    audit = base/'Tests/RuntimeRegression/audit_b10_changed_epoch.py'
    for field, old, new in [('KrylovSteps',36,steps), ('FullProducts',50,steps+14),
                            ('GridSolves',43,steps+7), ('ProjectionProducts',86,2*(steps+7))]:
        patch(cs, f'actual.{field}=={old}', f'actual.{field}=={new}')
        patch(audit, f'{field}={old}', f'{field}={new}')
    for label in ('balanced36Sor7','resumed36Sor7'):
        patch(audit, f'"{label}":(36,7)', f'"{label}":({steps},7)')
    subprocess.run(['dotnet','build', str(base/PROJECT), '-c','Release'], check=True)
    spec = importlib.util.spec_from_file_location('budget_audit', audit)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('game', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    engine = args.game/'Mods/Atmosphere_Overhaul_Dev/1.7/Assemblies/AtmosphereOverhaul.dll'
    if hashlib.sha256(engine.read_bytes()).hexdigest() != ENGINE_SHA:
        raise ValueError('Expected the pinned 178 engine')
    results = []
    for first in (4, 3):
        with TemporaryDirectory() as tmp:
            audit = stage(Path(tmp), first)
            inputs = []
            data = audit.archived_windows(args.archive, inputs)
            for branch, label in [('cold','balanced36Sor7'), ('postChoke','resumed36Sor7')]:
                row = audit.feedback(data, inputs, label, engine=[engine, args.game])
                row['branch'] = branch
                row['schedule'] = [first]*5 + [2, 2]
                del row['arm']  # Historical dispatch keys contain the old step count.
                results.append(row)
                print(branch, row['steps'], row['terminalResidual'], row['changes'], row['originalProjectionScreens'], flush=True)
    args.output.write_text(json.dumps(results, allow_nan=False, indent=2))
    if not all(r['originalProjectionScreens'] for r in results):
        raise SystemExit('Reduced budget failed the original projection screens')


if __name__ == '__main__':
    main()
