"""A posteriori energy-norm propagation certificate for a shared frozen SOR/GS model.

Local discrepancies include all native arithmetic/order effects (not just stores).
A bound does not by itself prove candidate superiority or a rounding-only cause.
"""
import argparse
from fractions import Fraction as F
import json
import math
from pathlib import Path
import struct

from compare_atmospheric_roundoff import compare_roots
from inspect_frozen_pressure import load, require


def f32(x):
    require(type(x) in (int, float) and math.isfinite(x), 'nonfinite history value')
    require(struct.unpack('<f', struct.pack('<f', x))[0] == x, 'not exact binary32')
    return F(x)


def sqrt_upper(x):
    """Exact upward dyadic bound (absolute resolution 2^-80)."""
    require(x >= 0, 'negative squared norm')
    scale = 1 << 80
    n = (x.numerator * scale**2 + x.denominator - 1)//x.denominator
    q = math.isqrt(n)
    return F(q + (q*q < n), scale)


class Model:
    def __init__(self, rows, width, omega, *, max_aggregates=16):
        n = len(rows)
        require(0 < n <= 297 and len(omega) == n, 'history support size')
        ids = [r[0] for r in rows]
        require(ids == sorted(set(ids)), 'history cell order')
        slots = {c:i for i,c in enumerate(ids)}
        self.alpha = [f32(r[3]) for r in rows]
        require(all(a > 0 and a == self.alpha[0] for a in self.alpha)
                and all(r[4] == 0 for r in rows), 'nonuniform storage or sky')
        self.b = [f32(r[6])+f32(r[3])*f32(r[5]) for r in rows]
        self.omega = [f32(v) for v in omega]
        require(all(0 < v < 2 for v in self.omega), 'SOR relaxation range')
        self.colors = [(c%width+c//width)%2 for c in ids]
        self.edges = [[] for _ in ids]
        for i,r in enumerate(rows):
            for d,c in enumerate((ids[i]-1,ids[i]+1,ids[i]-width,ids[i]+width)):
                w = f32(r[9+d])
                if not w: continue
                require(w > 0 and c in slots, 'crossing face')
                j = slots[c]
                require(self.colors[i] != self.colors[j] and w == f32(rows[j][9+(d^1)]), 'asymmetric/non-bipartite face')
                self.edges[i].append((j,w))
        self.diag = [a+sum(w for _,w in e) for a,e in zip(self.alpha,self.edges)]
        self.groups = [[i for i,r in enumerate(rows) if r[15]==g] for g in sorted({r[15] for r in rows})]
        require(1 < len(self.groups) <= min(n, max_aggregates), 'unsupported aggregate count')
        for group in self.groups:
            require(all(rows[i][17]==len(group) for i in group), 'partial aggregate')
        # Precompute the aggregate directional quadratic form.
        self.boundaries = []
        for group in self.groups:
            members = set(group)
            cross = [(i,j,w) for i in group for j,w in self.edges[i] if j not in members]
            self.boundaries.append((group,cross,sum(self.alpha[i] for i in group)+sum(w for _,_,w in cross)))

    def residual(self, p):
        return [b-a*v+sum(w*(p[j]-v) for j,w in e) for b,a,v,e in zip(self.b,self.alpha,p,self.edges)]

    def norm2(self, d):
        return sum(a*v*v for a,v in zip(self.alpha,d))+sum(w*(d[i]-d[j])**2 for i,e in enumerate(self.edges) for j,w in e if j>i)

    def sweep(self, p):
        p = list(p)
        for color in (0,1):
            for i,c in enumerate(self.colors):
                if c == color:
                    p[i] += self.omega[i]*(self.b[i]-self.alpha[i]*p[i]+sum(w*(p[j]-p[i]) for j,w in self.edges[i]))/self.diag[i]
        return p

    def correction(self, p):
        # Successive exact line minimizations along aggregate indicators;
        # 24 GS passes, then a constant enclosure direction minimization.
        p = list(p)
        for _ in range(24):
            for group,cross,diag in self.boundaries:
                r = sum(self.b[i]-self.alpha[i]*p[i] for i in group)+sum(w*(p[j]-p[i]) for i,j,w in cross)
                shift = r/diag
                for i in group: p[i] += shift
        shift = sum(b-a*v for b,a,v in zip(self.b,self.alpha,p))/sum(self.alpha)
        return [v+shift for v in p]


def audit(data):
    require(data['sweeps']==24 and data['path'] in ('Sor','PackedSor','CoupledCoarseSor'), 'unsupported history dispatch')
    h = data['roundoffHistory']
    require(h['schema']=='ao.frozen-roundoff-history.v1' and h['error'] is None, 'history schema/capture error: '+str(h.get('error')))
    model = Model(data['before'],data['width'],h['omega'])
    p = [f32(r[7]) for r in data['before']]
    stages = h['stages']
    expected = [(stage,k) for k in range(1,25) for stage in (('beforeSweep','afterSweep','afterCorrection') if k%8==0 else ('beforeSweep','afterSweep'))]
    require([(s['stage'],s['sweep']) for s in stages]==expected, 'incomplete or reordered history')
    totals = {'afterSweep':F(0),'afterCorrection':F(0)}
    entries = []
    for stage in stages:
        q = [f32(v) for v in stage['p']]
        require(len(q)==len(p), 'history pressure length')
        kind = stage['stage']
        if kind=='beforeSweep':
            require(q==p, 'unobserved pressure write between stages')
        else:
            ideal = model.sweep(p) if kind=='afterSweep' else model.correction(p)
            defect = sqrt_upper(model.norm2([v-u for v,u in zip(q,ideal)]))
            totals[kind]+=defect
            entries.append(dict(stage=kind,sweep=stage['sweep'],defectEnergyNormUpper=float(defect)))
        p=q
    require(p==[f32(r[7]) for r in data['after']], 'unobserved final pressure write')
    return model,p,totals,entries


def compare(legacy, candidate):
    result=compare_roots(legacy,candidate)  # clean build and exact matched endpoint inputs
    l,c=(load(root/'result'/'frozen-pressure.json') for root in (legacy,candidate))
    require(len(l['before'])==297, 'default C isolated geometry required')
    require(l['path'] in ('Sor','PackedSor') and c['path']=='CoupledCoarseSor', 'wrong comparison path')
    require(l['roundoffHistory']['omega']==c['roundoffHistory']['omega'], 'different relaxation maps')
    # Verify candidate coarse branch and support against independent frozen validator.
    from inspect_atmospheric_correction import inspect_root as inspect_atmospheric
    inspect_atmospheric(candidate)
    coupled=load(candidate/'result'/'frozen-coupled.json')
    reports=[s['atmosphericCorrection'] for s in coupled['snapshots'] if s['stage']=='before']
    require([r['sweep'] for r in reports]==[8,16,24], 'candidate correction coverage')
    stage_map={(s['sweep'],s['stage']):s['p'] for s in c['roundoffHistory']['stages']}
    for report in reports:
        regions=[r for r in report['regions'] if [row[0] for row in r['rowsBefore']]==[row[0] for row in c['before']]]
        require(len(regions)==1 and regions[0]['status']=='Accepted', 'candidate ideal branch not followed')
        region=regions[0]; k=report['sweep']
        require([row[7] for row in region['rowsBefore']]==stage_map[k,'afterSweep']
                and region['pressureAfter']==stage_map[k,'afterCorrection'], 'candidate history/correction mismatch')
    model,pl,tl,el=audit(l)
    _,pc,tc,ec=audit(c)
    # Each exact sweep and coarse map is nonexpansive in A-norm, so
    # ||native-ideal||_A <= sum of local defects; common initial state.
    bound=sum(tl.values())+sum(tc.values())
    observed2=model.norm2([v-u for v,u in zip(pc,pl)])
    require(observed2<=bound**2, 'propagation bound violated')
    # Convert to an energy-gap envelope without inverse or rounded subtraction.
    residual=model.residual(pl)
    dual=sqrt_upper(sum(r*r for r in residual)/min(model.alpha))
    envelope=dual*bound+bound**2/2
    gap=F(result['exactEnergyGap'])
    require(abs(gap)<=envelope, 'energy envelope violated')
    result.update(propagationBoundEstablished=True, boundScope='observed isolated fixed 24-sweep shared exact model; all implementation defects, not rounding-only attribution',
                  exactPairEnergyNormUpper=str(bound),pairEnergyNormUpper=float(bound),
                  observedPairEnergyNormUpper=float(sqrt_upper(observed2)),
                  exactPropagationEnergyEnvelope=str(envelope),propagationEnergyEnvelope=float(envelope),
                  strictLegacyEnergyNonRegression=(gap<=0), roundingOnlyAttributionEstablished=False,
                  legacyDefects={k:float(v) for k,v in tl.items()},candidateDefects={k:float(v) for k,v in tc.items()},
                  legacyStages=el,candidateStages=ec)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('legacy',type=Path); p.add_argument('candidate',type=Path)
    args=p.parse_args()
    try:
        print(json.dumps(compare(args.legacy,args.candidate),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,RuntimeError,ImportError) as ex:
        p.exit(1,'FAIL: history audit: '+str(ex)+'\n')
