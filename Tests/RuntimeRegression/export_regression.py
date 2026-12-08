"""Package original isolated-regression evidence without changing the runs."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile

SOLVERS = ('Legacy', 'RhsOnly', 'CoupledCoarse')
RUN_ID = re.compile(r'^\d{8}_\d{6}_\d{3}_[0-9a-f]{32}$', re.I)
ROOT_FILES = ('launcher.json', 'ao-regression.marker', 'baseline.txt', 'fixture-base.txt',
              'isolated-ready.txt', 'background-confirmed.txt', 'fixture-replay-confirmed.txt',
              'autoload-requested.txt', 'autoload-dispatched.txt', 'autoload-load-returned.txt',
              'autoload-identity-observed.txt', 'autoload-identity-confirmed.txt',
              'bootstrap-error.txt')
SETTINGS = ('fixture', 'profile', 'warmup', 'measure', 'roomWidth', 'roomHeight',
            'corridorLength', 'corridorWidth', 'ductPressurePa', 'lobePressureDifferencePa',
            'geometryVersion', 'ventSchedule', 'doorSchedule', 'grillePort', 'grilleSchedule',
            'ductSchedule', 'fanSchedule', 'matrixTrace', 'jacobiSweeps', 'stiffnessDivisor', 'temporalProbe', 'nativeProbe', 'frozenPressure', 'frozenCoupled', 'frozenPostSmooth', 'frozenTerminalProjection', 'atmosphericCorrection', 'ventTransition', 'multiAggregate', 'e4Timing',
            'guardedPortBlock', 'guardedPortFault', 'cBaseSweep',
            'b03bObserve', 'b03bManufactured', 'b03bLive', 'b03bTransport',
            'b03bWeightedJacobi', 'dynamicPort', 'dynamicPortCoarse', 'dynamicPortFault')


def read_json(path):
    with path.open(encoding='utf-8-sig') as f:
        obj = json.load(f)
    if not isinstance(obj, dict):
        raise ValueError(f'Not a JSON object: {path}')
    return obj


def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), 'st_file_attributes', 0) & 0x400)


def safe_file(path):
    return path.is_file() and not linked(path)


def safe_dir(path):
    return path.is_dir() and not linked(path)


def discover(root):
    runs, warnings = [], []
    for directory in sorted(root.iterdir()):
        if not RUN_ID.fullmatch(directory.name) or not safe_dir(directory):
            continue
        marker, launcher = directory / 'ao-regression.marker', directory / 'launcher.json'
        if not safe_file(marker) or not safe_file(launcher):
            continue
        try:
            if marker.read_text(encoding='utf-8-sig').strip() != 'ao-regression-v1':
                continue
            launch = read_json(launcher)
            if launch.get('schema') != 'ao.regression-launch.v1':
                raise ValueError('unsupported launcher schema')
            if launch.get('operation') != 'run':
                continue
            if launch.get('solver') not in SOLVERS:
                raise ValueError('unknown solver')
            if not launch.get('assemblyMvid') or not launch.get('revision'):
                raise ValueError('missing build identity')
        except (OSError, ValueError) as exc:
            warnings.append(f'{directory.name}: cannot read launcher: {exc}')
            continue
        result = directory / 'result'
        run_path = result / 'run.json'
        run, status = {}, 'incomplete'
        if safe_dir(result) and safe_file(run_path):
            try:
                run = read_json(run_path)
                if run.get('schema') != 'ao.regression-window.v1':
                    raise ValueError('unsupported run schema')
                status = run.get('status', 'unknown')
                if status not in ('completed', 'aborted'):
                    status = 'unknown'
                if status == 'completed' and not (run.get('reason') == 'target_reached'
                        and run.get('measurementCompleted') == launch.get('measure')
                        and run.get('warmupCompleted') == launch.get('warmup')):
                    status = 'inconsistent'
                if run.get('assemblyMvid') != launch.get('assemblyMvid'):
                    status = 'inconsistent'
            except (OSError, ValueError) as exc:
                warnings.append(f'{directory.name}: cannot read run.json: {exc}')
                status = 'unreadable'
        if safe_file(directory / 'bootstrap-error.txt'):
            status = 'bootstrap_failed'
        elif safe_dir(result) and safe_file(result / 'failure.txt'):
            status = 'failed'
        runs.append(dict(directory=directory, launch=launch, run=run, status=status))
    return runs, warnings


def group_key(item):
    launch = item['launch']
    # Default is not a unique scenario: A/B/B2 runs may have different geometry,
    # profiles, schedules and pressure seeds. Never collapse those experiments.
    return (launch['solver'], launch.get('scenario', 'Default'),
            tuple(launch.get(k) for k in SETTINGS))


def select(runs, *, solver='All', scenarios=(), run_ids=(), mvid=None,
           since=None, all_runs=False, include_incomplete=False):
    selected = []
    warnings = []
    scenario_set, id_set = set(scenarios), set(run_ids)
    for item in runs:
        launch, name = item['launch'], item['directory'].name
        if (solver != 'All' and launch['solver'] != solver
                or scenario_set and launch.get('scenario', 'Default') not in scenario_set
                or id_set and name not in id_set
                or mvid and launch['assemblyMvid'].lower() != mvid.lower()
                or since and name[:15] < since):
            continue
        if item['status'] in ('incomplete', 'unknown', 'unreadable') and not include_incomplete:
            warnings.append(f'{name}: no reliable terminal record; excluded (use -IncludeIncomplete after closing game).')
            continue
        selected.append(item)
    if not all_runs and not id_set:
        latest = {}
        for item in sorted(selected, key=lambda x: x['directory'].name):
            latest[group_key(item)] = item
        selected = list(latest.values())
    selected.sort(key=lambda x: x['directory'].name)
    missing_ids = id_set - {x['directory'].name for x in selected}
    if missing_ids:
        raise ValueError('Requested run IDs not selected: ' + ', '.join(sorted(missing_ids)))
    for scenario in sorted(scenario_set):
        # All includes optional RhsOnly, so only report missing per requested
        # scenario across the set; individual pairs are listed in manifest.
        if not any(x['launch'].get('scenario', 'Default') == scenario for x in selected):
            warnings.append(f'Missing requested scenario: {scenario}')
    if not selected:
        raise ValueError('No matching exportable measurement runs.')
    for key in ('assemblyMvid', 'assemblySha256', 'revision', 'baseSaveSha256', 'gameVersion'):
        values = {x['launch'].get(key) for x in selected}
        if len(values) > 1:
            warnings.append(f'Mixed {key}: ' + ', '.join(sorted(str(v) for v in values)))
    return selected, warnings


def result_files(directory):
    result = directory / 'result'
    if not safe_dir(result):
        return
    for folder, dirs, files in os.walk(result, followlinks=False):
        base = Path(folder)
        dirs[:] = sorted(d for d in dirs if safe_dir(base / d))
        for name in sorted(files):
            path = base / name
            if safe_file(path):
                yield path


def evidence_files(item, include_player_log, include_tracked_diff):
    directory = item['directory']
    yield from (directory / name for name in ROOT_FILES if safe_file(directory / name))
    yield from result_files(directory)
    if include_tracked_diff and safe_file(directory / 'tracked-diff.txt'):
        yield directory / 'tracked-diff.txt'
    if include_player_log or item['status'] != 'completed':
        for name in ('Player.log', 'Player-prev.log'):
            if safe_file(directory / name):
                yield directory / name
        # Enumerate actual directory entries once; Windows aliases Logs/logs.
        for sub in sorted(directory.iterdir()):
            if sub.name.casefold() == 'logs' and safe_dir(sub):
                for path in sorted(sub.iterdir()):
                    if path.suffix.lower() == '.log' and safe_file(path):
                        yield path


def export(selected, output, warnings, *, include_player_log=False, include_tracked_diff=False):
    output = Path(output).absolute()
    if output.exists():
        raise FileExistsError(f'Output exists: {output}')
    # Never create an archive inside any original measurement directory.
    if any(output.resolve().is_relative_to(x['directory'].resolve()) for x in selected):
        raise ValueError('Output must be outside the selected run directories.')
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = dict(schema='ao.regression-export.v1', createdUtc=dt.datetime.now(dt.timezone.utc).isoformat(),
                    warnings=list(warnings), runs=[])
    # A temporary sibling is removed on error. Publish only a complete archive.
    fd, tmp = tempfile.mkstemp(prefix='.ao-export-', suffix='.tmp', dir=output.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            archive_names = {'manifest.json'}
            for item in selected:
                directory, launch, run = item['directory'], item['launch'], item['run']
                entry = dict(runId=directory.name, solver=launch['solver'],
                             scenario=launch.get('scenario', 'Default'),
                             fixture=launch.get('fixture'), profile=launch.get('profile'),
                             revision=launch['revision'], assemblyMvid=launch['assemblyMvid'],
                             assemblySha256=launch.get('assemblySha256'), baseSaveSha256=launch.get('baseSaveSha256'),
                             gameVersion=launch.get('gameVersion'), dirtyStatus=launch.get('dirtyStatus'),
                             runtimeStatus=item['status'], reason=run.get('reason'),
                             measurementCompleted=run.get('measurementCompleted'),
                             measurementTarget=launch.get('measure'),
                             validatorStatus='not_recorded', files=[])
                for path in evidence_files(item, include_player_log, include_tracked_diff):
                    rel = path.relative_to(directory).as_posix()
                    data = path.read_bytes()
                    name = directory.name + '/' + rel
                    folded = name.casefold()
                    if folded in archive_names:
                        raise ValueError(f'Case-insensitive archive path collision: {name}')
                    archive_names.add(folded)
                    z.writestr(name, data)
                    entry['files'].append(dict(path=rel, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
                if (include_player_log or item['status'] != 'completed') and not any(
                        x['path'].lower().endswith('.log') for x in entry['files']):
                    manifest['warnings'].append(f'{directory.name}: no isolated Player.log found; global log not used.')
                manifest['runs'].append(entry)
            z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
        # Atomic no-replace publication of a completed sibling file. Hard links
        # work on NTFS and common POSIX filesystems. Fail closed on unsupported
        # filesystems; do not expose a partial copy or overwrite a racing writer.
        os.link(tmp, output)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return manifest


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--solver', choices=('All', *SOLVERS), default='All')
    p.add_argument('--scenarios', nargs='+', default=[])
    p.add_argument('--run-ids', nargs='+', default=[])
    p.add_argument('--mvid')
    p.add_argument('--since', help='Local run-directory timestamp, yyyyMMdd_HHmmss')
    p.add_argument('--all-runs', action='store_true')
    p.add_argument('--include-incomplete', action='store_true')
    p.add_argument('--include-player-log', action='store_true')
    p.add_argument('--include-tracked-diff', action='store_true')
    a = p.parse_args(argv)
    try:
        if a.since:
            dt.datetime.strptime(a.since, '%Y%m%d_%H%M%S')
        root = a.root.resolve(strict=True)
        if a.output.resolve().is_relative_to(root):
            raise ValueError('Output must be outside the regression root.')
        runs, warnings = discover(root)
        chosen, more = select(runs, solver=a.solver, scenarios=a.scenarios, run_ids=a.run_ids,
                              mvid=a.mvid, since=a.since, all_runs=a.all_runs,
                              include_incomplete=a.include_incomplete)
        manifest = export(chosen, a.output, warnings + more, include_player_log=a.include_player_log,
                          include_tracked_diff=a.include_tracked_diff)
        for run in manifest['runs']:
            print(f"{run['runId']}  {run['solver']} / {run['scenario']}  {run['runtimeStatus']}")
        for warning in manifest['warnings']:
            print('WARNING: ' + warning, file=sys.stderr)
        size = sum(f['bytes'] for r in manifest['runs'] for f in r['files'])
        print(f"Exported {len(chosen)} runs; evidence {size:,} bytes -> ZIP {a.output.stat().st_size:,} bytes")
        print(f'Archive: {a.output.absolute()}')
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print(f'Export failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
