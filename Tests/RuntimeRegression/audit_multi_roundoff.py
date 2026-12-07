"""Exact frozen projected correction audit for the restricted B replay.

All coefficients are the captured IEEE values, interpreted as rationals.
This proves final float32 storage rounding for one full Galerkin step;
it is not an error bound for a time-integrated trajectory.
"""
from fractions import Fraction
import math
import numpy as np


def require(ok, message):
    if not ok:
        raise ValueError(message)


def f(x):
    return Fraction(float(x))


def dot(a, b):
    return sum((x*y for x, y in zip(a, b)), Fraction(0))


def norm(v):
    return math.hypot(*(float(x) for x in v))


def solve_exact(C, r):
    a = [list(row)+[v] for row,v in zip(C,r)]
    n = len(a)
    for k in range(n):
        i = max(range(k,n), key=lambda i: abs(a[i][k]))
        require(a[i][k] != 0, 'singular exact coarse operator')
        a[i],a[k] = a[k],a[i]
        for i in range(k+1,n):
            ratio = a[i][k]/a[k][k]
            for j in range(k+1,n+1):
                a[i][j] -= ratio*a[k][j]
            a[i][k] = Fraction(0)
    x = [Fraction(0)]*n
    for i in reversed(range(n)):
        x[i] = (a[i][-1]-dot(a[i][i+1:n],x[i+1:]))/a[i][i]
    return x


def rounding_radius(target, stored):
    """Check exact nearest float32 (ties-to-even) and return a local bound."""
    v = np.float32(stored)
    require(math.isfinite(float(v)) and float(v)==float(stored),
            'non-float32 stored pressure')
    lo = np.nextafter(v,np.float32(-np.inf),dtype=np.float32)
    hi = np.nextafter(v,np.float32(np.inf),dtype=np.float32)
    require(np.isfinite(lo) and np.isfinite(hi),'unbounded float32 spacing')
    center = f(v)
    lower, upper = (f(lo)+center)/2, (f(hi)+center)/2
    even = int(v.view(np.uint32))%2 == 0
    require(lower <= target <= upper and (even or lower < target < upper),
            'candidate is not rounded full Galerkin step')
    return max(center-lower,upper-center)


def storage_grid(magnitude):
    """Exact dyadic lattice covering the largest absolute endpoint."""
    if not magnitude:
        return Fraction(1, 2**149)
    exponent = magnitude.numerator.bit_length()-magnitude.denominator.bit_length()
    if magnitude < Fraction(2)**exponent:
        exponent -= 1
    return Fraction(2)**max(-149, exponent-23)


def uniform_storage_targets(p, membership, shift):
    grids = [storage_grid(max(max(abs(v),abs(v+d)) for v,k in zip(p,membership) if k==g))
             for g,d in enumerate(shift)]
    quantized = [round(d/grid)*grid for d,grid in zip(shift,grids)]
    return [v+quantized[k] for v,k in zip(p,membership)], grids


def exact_storage_energy(rec, width, cells, p, q):
    """Independent rational dE from full stencil and affine port map."""
    idx = {c:i for i,c in enumerate(cells)}
    rows = rec['basisRowsBefore']
    d = [v-u for u,v in zip(p,q)]
    energy = Fraction(0)
    for i,(c,row) in enumerate(zip(cells,rows)):
        alpha,beta,pn,rhs = map(f,row[1:5])
        r = rhs+alpha*(pn-p[i])-beta*p[i]
        action = (alpha+beta)*d[i]
        for k,nb in enumerate((c-1,c+1,c-width,c+width)):
            w = f(row[6+k]); j = idx.get(nb)
            r += w*((p[j] if j is not None else f(row[10+k]))-p[i])
            action += w*(d[i]-(d[j] if j is not None else 0))
        energy += d[i]*(-r+action/2)
    ports = [idx.get(t['z']*width+t['x']) for t in rec['ports']]
    for i,a in enumerate(ports):
        if a is None:
            continue
        flow = f(rec['F0'][i]); action = Fraction(0)
        for j,c in enumerate(ports):
            y = f(rec['Y'][i][j])
            flow += y*(p[c] if c is not None else f(rec['before']['portPressureUnits'][j]))
            if c is not None:
                action += y*d[c]
        energy += d[a]*(flow+action/2)
    return energy


def audit_record(rec, width, *, projected_limit=1e-6):
    """Call only AFTER verify_record has checked stencil and trace identity."""
    groups = rec['groups']
    cells = [c for g in groups for c in g['cellIds']]
    n,m = len(cells),len(groups)
    # This is intentionally NOT a general large-map rational solver.
    require(0<n<=101 and 0<m<=5, 'restricted B roundoff audit size')
    idx = {c:i for i,c in enumerate(cells)}
    membership = [k for k,g in enumerate(groups) for _ in g['cellIds']]
    rows = rec['basisRowsBefore']
    p = [f(r[5]) for r in rows]
    q = [f(r[5]) for r in rec['basisRowsAfter']]
    H = [[Fraction(0) for _ in cells] for _ in groups]
    b = [Fraction(0) for _ in groups]
    for i,(cell,row,k) in enumerate(zip(cells,rows,membership)):
        alpha,beta,pn,rhs = map(f,row[1:5])
        H[k][i] += alpha+beta
        b[k] += rhs+alpha*pn
        for d,nb in enumerate((cell-1,cell+1,cell-width,cell+width)):
            w = f(row[6+d])
            H[k][i] += w
            if nb in idx:
                H[k][idx[nb]] -= w
            else:
                b[k] += w*f(row[10+d])
    ports = [idx.get(t['z']*width+t['x']) for t in rec['ports']]
    for i,a in enumerate(ports):
        if a is None:
            continue
        k = membership[a]
        b[k] -= f(rec['F0'][i])
        for j,c in enumerate(ports):
            y = f(rec['Y'][i][j])
            if c is None:
                b[k] -= y*f(rec['before']['portPressureUnits'][j])
            else:
                H[k][c] += y
    r0 = [v-dot(h,p) for v,h in zip(b,H)]
    r1 = [v-dot(h,q) for v,h in zip(b,H)]
    before,after = [rec[s]['projectedResidual'] for s in ('before','after')]
    for exact, reported in ((r0,before),(r1,after)):
        require(len(exact)==len(reported) and all(
            math.isclose(float(x),y,rel_tol=1e-8,abs_tol=1e-10)
            for x,y in zip(exact,reported)), 'exact projected residual mismatch')
    status = rec['coarseOutcome']['status']
    result = dict(status=status, reason=rec['coarseOutcome']['reason'],
                  groups=[(g['component'],g['aggregate'],g['cells']) for g in groups],
                  before=before, after=after, normBefore=norm(before),
                  normAfter=norm(after), componentNorm=None, bound=None,
                  roundedCells=0, refined=any(g['aggregate']>0 for g in groups))
    if status != 'Accepted':
        return result
    C = [[Fraction(0) for _ in groups] for _ in groups]
    for k,h in enumerate(H):
        for j,v in enumerate(h):
            C[k][membership[j]] += v
    shift = solve_exact(C,r0)
    uniform = result['reason']=='uniform_storage_step'
    require(uniform or result['reason'] is None, 'unknown accepted storage contract')
    if uniform:
        # The alternate contract is not a generic relaxation. First reconstruct
        # and prove the rejected ordinary full step really increases energy.
        ordinary = [f(np.float32(float(v+shift[k]))) for v,k in zip(p,membership)]
        for v,k,w in zip(p,membership,ordinary):
            rounding_radius(v+shift[k],w)
        require(exact_storage_energy(rec,width,cells,p,ordinary)>0,
                'unnecessary uniform storage fallback')
        targets, grids = uniform_storage_targets(p,membership,shift)
        require(q==targets, 'not the exact uniform storage step')
        require(all(f(np.float32(float(v)))==v for v in q), 'nonrepresentable uniform target')
        require(exact_storage_energy(rec,width,cells,p,q)<=0, 'uniform storage energy ascent')
        require(all(abs(w-v)*f(rec['paPerUnit'])<=20000 for v,w in zip(p,q)),
                'uniform storage shift cap')
        radius = [grids[k]/2 for k in membership]
        require(all(abs(w-v-shift[k])<=r for v,k,w,r in zip(p,membership,q,radius)),
                'uniform storage quantization bound')
    else:
        radius = [rounding_radius(v+shift[k],w)
                  for v,k,w in zip(p,membership,q)]
    bound = [dot([abs(v) for v in h],radius) for h in H]
    require(all(abs(v)<=u for v,u in zip(r1,bound)), 'exact rounding bound exceeded')
    # Check the observed norm as well as the exact rational residual; the
    # absolute 1e-10 is the existing trace consistency tolerance, not a
    # replacement for the 1e-6 component gate.
    require(norm(after)<=norm(bound)+math.sqrt(m)*1e-10,
            'recorded projected residual exceeds rounding bound')
    component = {}
    observed = {}
    for g,v,w in zip(groups,r1,after):
        k=g['component']
        component[k]=component.get(k,Fraction(0))+v
        observed.setdefault(k,[]).append(w)
    cn = max(norm(component.values()), norm(math.fsum(v) for v in observed.values()))
    require(cn<=projected_limit,'component projected residual exceeds legacy limit')
    if not result['refined']:
        require(norm(after)<=projected_limit,'unrefined projected residual exceeds legacy limit')
    result.update(componentNorm=cn,bound=norm(bound),roundedCells=0 if uniform else n,
                  uniformCells=n if uniform else 0)
    if uniform:
        result['uniformShiftsPa'] = [float(next(w-v for v,w,k in zip(p,q,membership) if k==g)*f(rec['paPerUnit'])) for g in range(m)]
    return result
