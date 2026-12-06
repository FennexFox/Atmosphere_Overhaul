"""Verify E1b's new native support audit; not a correction or physics PASS."""
import argparse
import json
from pathlib import Path
import sys

REASONS = {
    'eligible', 'cell_limit', 'not_interior_roofed_air', 'grille',
    'nozzle_footprint', 'coupled_basis', 'storage_or_sky', 'nonfinite_state',
    'invalid_face', 'crossing_face', 'invalid_diagonal', 'disconnected',
}

def require(ok, label):
    if not ok:
        raise ValueError(label)

def ids(xs):
    require(isinstance(xs, list) and xs and all(type(x) is int and x >= 0 for x in xs),
            'invalid cell membership')
    require(xs == sorted(set(xs)), 'noncanonical cell membership')
    return set(xs)

def inspect(data):
    require(data['schema'] == 'ao.frozen-pressure-coupled-restricted.v1'
            and data['error'] is None and data['enabled'] is False, 'capture envelope')
    n = data['sweeps']
    require(type(n) is int and n > 0 and n <= 64, 'invalid sweep count')
    expected = list(range(8,n+1,8))
    if not expected or expected[-1] != n:
        expected.append(n)
    snaps = data['snapshots']
    require([(s['stage'],s['sweep']) for s in snaps] ==
            [('initial',0)] + [(stage,k) for k in expected for stage in ('before','after')]
            + [('final',n)], 'capture schedule')
    report = []
    for s in snaps:
        if s['stage'] != 'before':
            require('supportAudit' not in s, 'unexpected audit stage')
            continue
        a = s['supportAudit']
        isolated, duct = a['isolatedEnclosure'], a['ductEnclosure']
        require(type(isolated) is int and type(duct) is int and isolated > 0 and duct > 0
                and isolated != duct, 'invalid enclosure ids')
        ds = a['decisions']
        require(isinstance(ds,list) and ds and
                all(type(d['enclosure']) is int and d['reason'] in REASONS for d in ds)
                and [d['enclosure'] for d in ds] == list(range(1,len(ds)+1)), 'decision list')
        require(isolated <= len(ds) and duct <= len(ds), 'missing fixture decision')
        i, d = ds[isolated-1], ds[duct-1]
        require(i['reason']=='eligible' and d['reason']=='grille', 'fixture eligibility mismatch')
        rows = s['isolated']
        cells = ids([int(r[0]) for r in rows])
        require(all(type(r[0]) in (int,float) and r[0]==int(r[0]) and
                    r[14]==isolated and r[16]==len(rows) for r in rows), 'isolated row membership')
        require(ids(i['cells']) == cells, 'selected support differs from native rows')
        actual = {}
        for row in rows:
            g = row[15]
            require(type(g) in (float,int) and g==int(g) and g>0, 'aggregate id')
            actual.setdefault(int(g),[]).append(int(row[0]))
        require(isinstance(i['aggregates'],list), 'invalid aggregate payload')
        for group in i['aggregates']: ids(group)
        require(i['aggregates']==[sorted(actual[g]) for g in sorted(actual)], 'native aggregate list mismatch')
        require(all(r[17]==len(actual[int(r[15])]) for r in rows), 'partial aggregate')
        dr = s['duct']
        require(dr and all(r[14]==duct for r in dr), 'duct enclosure mismatch')
        duct_cells = {int(r[0]) for r in dr}
        require(not (cells & duct_cells) and not (cells & set(s['ports']))
                and bool(duct_cells & set(s['ports'])), 'port/support overlap')
        group_cells = {c for g in s['groups'] for c in g['cells']}
        require(not (cells & group_cells), 'coupled basis overlap')
        require(all(set(dec)==({'enclosure','reason','cells','aggregates'} if dec is i
                              else {'enclosure','reason'}) for dec in ds), 'unexpected decision payload')
        report.append({'sweep':s['sweep'],'enclosures':len(ds),'eligible':sum(
            v['reason']=='eligible' for v in ds),'isolatedCells':len(cells),
            'aggregates':len(actual),'ductReason':d['reason']})
    return report

def inspect_root(root):
    # Bind to original launcher, fixture and capture using existing E1b validator.
    from inspect_frozen_coupled import inspect_root as inspect_coupled
    inspect_coupled(root)
    path = root / 'result' / 'frozen-coupled.json'
    if path.stat().st_size > 16*1024*1024:
        raise ValueError('capture byte limit')
    return inspect(json.loads(path.read_text(encoding='utf-8-sig')))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(inspect_root(a.root),indent=2,allow_nan=False))
        print('PASS: native support classifier audit, not a correction or physics verdict')
        return 0
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,ImportError,RuntimeError) as ex:
        print('FAIL: atmospheric support:',ex,file=sys.stderr)
        return 1

if __name__=='__main__':
    sys.exit(main())
