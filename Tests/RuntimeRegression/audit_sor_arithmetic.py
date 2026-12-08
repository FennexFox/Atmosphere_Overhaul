"""Independent binary32 sweep replay for the restricted 08a frozen capture.

Not a full native solve replay: each sweep starts from its recorded input;
coarse corrections are not reconstructed here. A matching sweep is evidence
consistent with the specified arithmetic, not identification of the backend.
"""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

from audit_roundoff_history import compare, f32, Model
from inspect_frozen_pressure import load, require


def round32(x):
    """Round a finite rational to IEEE binary32, nearest/ties-to-even."""
    x = F(x)
    if not x:
        return F(0)
    sign = -1 if x < 0 else 1
    x = abs(x)
    e = x.numerator.bit_length() - x.denominator.bit_length()
    if x < F(2)**e:
        e -= 1
    step = F(2)**max(-149, e-23)
    y = round(x/step)*step
    require(y < F(2)**128, 'binary32 overflow')
    return sign*y


def add(*args):
    x = args[0]
    for y in args[1:]:
        x = round32(x+y)
    return x


def sweep(rows, width, omega, pressure, packed):
    slots = {r[0]:i for i,r in enumerate(rows)}
    p = [f32(v) for v in pressure]
    for color in (0,1):
        for i,r in enumerate(rows):
            c = r[0]
            if (c%width+c//width)%2 != color:
                continue
            a,b,pn,rhs = map(f32,r[3:7]); w = f32(omega[i])
            faces = list(map(f32,r[9:13]))
            diag = add(*faces,a,b)
            require(diag == f32(r[13]) and diag > 0, 'packed/unpacked diagonal mismatch')
            neighbors = [p[slots[j]] if v else F(0) for j,v in zip((c-1,c+1,c-width,c+width),faces)]
            constant = add(rhs,round32(a*pn))
            if packed:
                k = round32(w/diag)
                p[i] = add(round32(round32(1-w)*p[i]),round32(constant*k),
                           *(round32(round32(v*k)*n) for v,n in zip(faces,neighbors)))
            else:
                gs = round32(add(constant,*(round32(v*n) for v,n in zip(faces,neighbors)))/diag)
                p[i] = add(p[i],round32(w*round32(gs-p[i])))
    return p


def replay(data):
    h = data['roundoffHistory']; rows = data['before']; width = data['width']
    require(data['path'] in ('PackedSor','Sor','CoupledCoarseSor'), 'unsupported SOR path')
    require(h['schema']=='ao.frozen-roundoff-history.v1' and h['error'] is None, 'invalid history')
    Model(rows,width,h['omega'])  # complete, fixed SPD support and omega validation
    stages = h['stages']; results = []
    for i,s in enumerate(stages):
        if s['stage'] != 'beforeSweep':
            continue
        t = stages[i+1]
        require(t['stage']=='afterSweep' and t['sweep']==s['sweep'], 'missing afterSweep')
        require(len(s['p'])==len(t['p'])==len(rows), 'pressure length')
        q = sweep(rows,width,h['omega'],s['p'],data['path']=='PackedSor')
        # Compare numeric binary32 values. Signed zero is not distinguished.
        diff = [abs(a-f32(b)) for a,b in zip(q,t['p'])]
        results.append(dict(sweep=s['sweep'],cells=len(rows),mismatches=sum(v!=0 for v in diff),maxDifference=float(max(diff))))
    require([s['sweep'] for s in results]==list(range(1,25)), 'incomplete sweep coverage')
    return dict(path=data['path'],sweeps=len(results),cells=sum(s['cells'] for s in results),
                mismatches=sum(s['mismatches'] for s in results),stages=results)


def audit_pair(legacy,candidate):
    certificate = compare(legacy,candidate)
    reports = [replay(load(root/'result'/'frozen-pressure.json')) for root in (legacy,candidate)]
    require(all(r['mismatches']==0 for r in reports), 'native SOR arithmetic mismatch: '+str([(r['path'],r['mismatches']) for r in reports]))
    return dict(sweepArithmeticConsistent=True, fullSolveReplayEstablished=False,
                roundingOnlyAttributionEstablished=False,
                strictLegacyEnergyNonRegression=certificate['strictLegacyEnergyNonRegression'],
                exactEnergyGap=certificate['exactEnergyGap'],energyGap=certificate['energyGap'],
                revision=certificate['revision'],assemblyMvid=certificate['assemblyMvid'],reports=reports)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('legacy',type=Path); p.add_argument('candidate',type=Path)
    args=p.parse_args()
    try:
        print(json.dumps(audit_pair(args.legacy,args.candidate),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,RuntimeError,ImportError) as ex:
        p.exit(1,'FAIL: SOR arithmetic audit: '+str(ex)+'\n')
