"""Exact dyadic energy gap for matched frozen outputs; not a propagation bound.

The local final-store envelope is deliberately limited to rounding each
already-computed iterate once. It is not a bound on SOR/GS/choke history.
"""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import struct

from inspect_frozen_pressure import inspect_root, load, require


def exact(value):
    return Fraction(value)


def float32_step_envelope(value):
    """Larger of the two half-ULPs around a finite binary32 value."""
    bits = struct.unpack('<I', struct.pack('<f', value))[0]
    magnitude = bits & 0x7fffffff
    if magnitude == 0:
        return Fraction(1, 2**150)
    require(magnitude < 0x7f7fffff, 'unsupported float32 endpoint')
    unpack = lambda n: exact(struct.unpack('<f', struct.pack('<I', n))[0])
    v = unpack(magnitude)
    return max(v-unpack(magnitude-1), unpack(magnitude+1)-v)/2


def compare_rows(before, legacy, candidate, width, to_solver):
    """Compute E(candidate)-E(legacy) without computing A^-1 or subtracting energies."""
    n = len(before)
    require(n > 0 and len(legacy) == len(candidate) == n, 'row count')
    slots = {r[0]: i for i,r in enumerate(before)}
    require(len(slots) == n, 'duplicate cell')
    fixed = [i for i in range(20) if i != 7]
    require(all(len(r)==20 and all(r[k]==before[i][k] for k in fixed)
                for rows in (legacy,candidate) for i,r in enumerate(rows)),
            'operator or membership differs')
    alpha = [exact(r[3])+exact(r[4]) for r in before]
    b = [exact(r[6])+exact(r[3])*exact(r[5]) for r in before]
    pl = [exact(r[7]) for r in legacy]
    pn = [exact(r[7]) for r in candidate]
    delta = [v-u for u,v in zip(pl,pn)]
    u = [float32_step_envelope(float(a))+float32_step_envelope(float(b))
         for a,b in zip(pl,pn)]
    r = [b[i]-alpha[i]*pl[i] for i in range(n)]
    quadratic = sum(alpha[i]*delta[i]**2 for i in range(n))
    bound_quad = sum(alpha[i]*u[i]**2 for i in range(n))
    for i,row in enumerate(before):
        c = row[0]
        for d,nb in enumerate((c-1,c+1,c-width,c+width)):
            w = exact(row[9+d])
            if w == 0:
                continue
            require(nb in slots, 'crossing face')
            j = slots[nb]
            require(w > 0 and w == exact(before[j][9+(d^1)]), 'asymmetric face')
            r[i] += w*(pl[j]-pl[i])
            if j > i:
                quadratic += w*(delta[i]-delta[j])**2
                bound_quad += w*(u[i]+u[j])**2
    linear = sum(di*ri for di,ri in zip(delta,r))
    gap = -linear+quadratic/2
    bound = sum(abs(ri)*ui for ri,ui in zip(r,u))+bound_quad/2
    exceeds = sum(abs(di)>ui for di,ui in zip(delta,u))
    # This envelope concerns two final roundings of a shared unrounded
    # value. It intentionally overestimates rather than relies on tie rules.
    return dict(cells=n, exactEnergyGap=str(gap), energyGap=float(gap),
                exactFinalStoreEnvelope=str(bound), finalStoreEnvelope=float(bound),
                cellsOutsideFinalStoreEnvelope=exceeds,
                maxPressureDifferencePa=float(max(map(abs,delta))/exact(to_solver)),
                rmsPressureDifferencePa=math.sqrt(float(sum(di**2 for di in delta)/n))/to_solver,
                gapWithinFinalStoreEnvelope=abs(gap)<=bound,
                propagationBoundEstablished=False)


def compare_roots(legacy_root, candidate_root):
    # These validators verify row identity, complete support, fixture replay,
    # float32 roundtrip, fixed operator, and independent reference solution.
    legacy_metrics = inspect_root(legacy_root)
    candidate_metrics = inspect_root(candidate_root)
    ll,cl = (load(root/'launcher.json') for root in (legacy_root,candidate_root))
    require(ll['solver']=='Legacy' and cl['solver']=='CoupledCoarse'
            and cl.get('atmosphericCorrection') is True
            and not ll.get('atmosphericCorrection'), 'incorrect comparison paths')
    for k in ('revision','assemblyMvid','assemblySha256','baseSaveSha256','gameVersion',
              'fixture','scenario','geometryVersion','ductPressurePa','lobePressureDifferencePa',
              'roomWidth','roomHeight','corridorLength','corridorWidth'):
        require(ll[k]==cl[k], 'unmatched launcher '+k)
    require(ll['dirtyStatus']==cl['dirtyStatus']=='', 'comparison must use clean builds')
    l,c = (load(root/'result'/'frozen-pressure.json') for root in (legacy_root,candidate_root))
    for k in ('width','height','mapId','dt','acceleration','h','toSolver','ambientPa',
              'referencePa','sweeps','ports','physicalFaces','columns','before'):
        require(l[k]==c[k], 'unmatched frozen system '+k)
    result=compare_rows(l['before'],l['after'],c['after'],l['width'],l['toSolver'])
    result.update(legacyEnergy=legacy_metrics['after']['energyError'],
                  candidateEnergy=candidate_metrics['after']['energyError'],
                  revision=ll['revision'], assemblyMvid=ll['assemblyMvid'],
                  legacyRun=legacy_root.name,candidateRun=candidate_root.name)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('legacy',type=Path)
    p.add_argument('candidate',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(compare_roots(a.legacy,a.candidate),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,RuntimeError,ImportError) as ex:
        p.exit(1,'FAIL: exact energy comparison: '+str(ex)+'\\n')
