"""ABBA full map comparison on temporary scalar and trial builds."""
import json
import sys
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from run import run, PINS
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_capacity import IMMEDIATE, arm, need


def compare(rows, native):
    need(len(rows) == 20*len(PINS), 'coverage')
    solve = native['solve']['mean']
    other = native['throughSync']['mean'] - solve
    for c in PINS:
        group = [r for r in rows if r['cycle'] == c]
        need(len({r['digest'] for r in group}) == 1 and group[0]['digest'], 'window parity')
        costs = {}
        for label, calls in [('original', 37), ('trial', 30)]:
            items = [r for r in group if r['arm'] == label]
            need([r['round'] for r in items] == list(range(5))*2, 'rounds')
            need(all((r['FullProducts'], r['GridSolves'], r['ProjectionProducts'], r['validations']) ==
                     (50, 43, 86, calls) and 0 < r['validation'] < r['ms'] for r in items), 'work')
            costs[label] = median(r['ms'] for r in items)
            print(c, label, {k: round(median(r[k] for r in items), 3)
                             for k in ('ms', 'validation', 'bytes')},
                  'sweep', round(median(r['time'][5] for r in items), 3))
        print('projected ms', other+solve*costs['trial']/costs['original'])


def main(root, output):
    need(root.name == IMMEDIATE, 'warm archive')
    with TemporaryDirectory() as tmp, output.open('w', encoding='utf8') as stream:
        for trial in [False, True, True, False]:
            path = Path(tmp)/'batch.jsonl'
            run(root, path, structure=trial)
            stream.write(path.read_text(encoding='utf8'))
    compare([json.loads(line) for line in output.read_text().splitlines()], arm(root, False)['ordinary12'])


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
