"""Compare two reduced Immediate budgets with 36 on pinned full-map inputs."""
import json
import math
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

from run import PINS, run
from inspect_b10_immediate_powered import (
    PROJECTED_LIMIT, REFERENCE_LIMITS, VENT_LIMITS, need, projected, reference,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_capacity import IMMEDIATE, arm

BUDGETS = (36, 24, 19)


def check(data, trial):
    final = dict(data, **trial)
    result = reference(data, final, 250, 250)
    keys = ('control_error_rms_pa', 'control_error_max_pa', 'control_res_rms_pa',
            'control_res_max_pa', 'control_flow_error_q')
    limits = {k: min(v, VENT_LIMITS[k]) for k, v in zip(keys, REFERENCE_LIMITS['R05'], strict=True)}
    metrics = {k: result[k] for k in keys}
    for kind in ('ductGroups', 'coarseGroups'):
        values = projected(final, final[kind])
        need(len(values) == len(final[kind]) > 0 and all(map(math.isfinite, values)), kind)
        metrics[kind] = max(map(abs, values))
        limits[kind] = PROJECTED_LIMIT
    return metrics, [k for k, v in metrics.items() if not 0 <= v <= limits[k]]


def report(root, folder, output):
    rows = [json.loads(line) for line in output.read_text().splitlines()]
    need(len(rows) == len(PINS)*6*6, 'coverage')
    native = arm(root, False)['ordinary12']
    solve = native['solve']['mean']
    other = native['throughSync']['mean'] - solve
    failures = []
    for cycle in PINS:
        data = json.loads((root/'result'/f'b10-direct-terminal-{cycle:04}.json').read_text(encoding='utf-8-sig'))
        def series(name):
            samples = [r for r in rows if r['arm'] == name and r['cycle'] == cycle]
            need([r['round'] for r in samples] == list(range(6)), 'rounds')
            return samples
        baseline = series('S36')
        for n in BUDGETS:
            candidate = json.loads((folder/f'{cycle}-{n}.json').read_text())
            metrics, failed = check(data, candidate)
            need(n != 36 or not failed, 'control gate')
            if failed:
                failures.append((cycle, n, failed))
            print(cycle, n, metrics, failed)
            for name in (f'S{n}', f'V{n}'):
                group = series(name)
                need(all((r['FullProducts'], r['GridSolves'], r['ProjectionProducts']) ==
                         (n+14, n+7, 2*(n+7)) for r in group), 'work')
                need(all(r['validations'] == 37 and 0 < r['validation'] < r['ms']
                         for r in group), 'validation attribution')
                ratio = median(r['ms']/b['ms'] for r, b in zip(group, baseline))
                print(name, 'ms', round(median(r['ms'] for r in group), 3),
                      'MiB', round(median(r['bytes'] for r in group)/2**20, 3),
                      'validation ms', round(median(r['validation'] for r in group), 3),
                      'projected ms', round(other+ratio*solve, 3))
                if name == 'V36':
                    for fraction in (0.5, 1.0):
                        lower = median((r['ms'] - fraction*r['validation'])/b['ms']
                                       for r, b in zip(group, baseline))
                        print('validation sensitivity', fraction, round(other+lower*solve, 3))
    need(not failures, f'FanRamp reference failures {failures}')


if __name__ == '__main__':
    root, output = map(Path, sys.argv[1:])
    need(root.name == IMMEDIATE, 'expected warm FanRamp archive')
    with TemporaryDirectory() as tmp:
        run(root, output, hot=True, budget_dir=Path(tmp))
        report(root, Path(tmp), output)
