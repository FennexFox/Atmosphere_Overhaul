"""Offline precision interventions; not a native acceptance or full-map replay."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
from audit_coarse_arithmetic import audit_pair, correction, geometry, store
from audit_roundoff_history import Model, f32
from audit_sor_arithmetic import round32, sweep
from compare_atmospheric_roundoff import compare_rows
from inspect_frozen_pressure import load, require

SOR_MODES = ('PackedSor', 'Sor', 'Sor64', 'Packed64', 'ExactStore')
COARSE_MODES = ('Legacy', 'Candidate', 'SingleStore')


def sum64(values, initial=0.0):
    # Explicit left-to-right binary64 additions, independent of Python sum implementation.
    for value in values:
        initial += value
    return initial


def precise_sweep(rows, width, omega, pressure, mode):
    require(mode in SOR_MODES, 'unknown sweep mode')
    require(len(pressure)==len(rows), 'sweep pressure length')
    model = Model(rows, width, omega)
    if mode in ('PackedSor', 'Sor'):
        return [float(v) for v in sweep(rows,width,omega,pressure,mode=='PackedSor')]
    p = [f32(v) for v in pressure]
    # Recompute diagonal from stored coefficients, not rounded packed diagonal.
    # Each color sees the other color's stored binary32 values. No FMA.
    for color in (0,1):
        for i,c in enumerate(model.colors):
            if c != color: continue
            a,b,w = model.diag[i],model.b[i],model.omega[i]
            e = model.edges[i]
            if mode=='ExactStore':
                v=p[i]+w*(b-model.alpha[i]*p[i]+sum(f*(p[j]-p[i]) for j,f in e))/a
                p[i]=round32(v)
            else:
                a,b,w=map(float,(a,b,w)); old=float(p[i])
                if mode=='Sor64':
                    gs=sum64((float(f)*float(p[j]) for j,f in e), b)/a
                    v=old+w*(gs-old)
                else:
                    k=w/a
                    v=(1-w)*old+b*k
                    for j,f in e: v+=float(f)*k*float(p[j])
                p[i]=f32(store(v))
    return list(map(float,p))


def precise_correction(rows,width,pressure,mode):
    require(mode in COARSE_MODES,'unknown coarse mode')
    q,shifts,_=correction(rows,width,pressure,mode=='Legacy')
    if mode!='SingleStore': return q
    groups,_,_=geometry(rows,width)
    shift=dict(zip(groups,shifts))
    p=[float(f32(v))+shift[r[15]] for r,v in zip(rows,pressure)]
    a=[float(f32(r[3])) for r in rows]
    b=[float(f32(r[6]))+ai*float(f32(r[5])) for ai,r in zip(a,rows)]
    constant=sum64(bi-ai*v for bi,ai,v in zip(b,a,p))/sum64(a)
    return [store(v+constant) for v in p]


def simulate(data,sor,coarse):
    rows=data['before']; width=data['width']; omega=data['roundoffHistory']['omega']
    require(data['sweeps']==24,'unsupported sweep budget')
    model=Model(rows,width,omega)
    p=[r[7] for r in rows]; ascents=[]
    for k in range(1,25):
        p=precise_sweep(rows,width,omega,p,sor)
        if k%8==0:
            q=precise_correction(rows,width,p,coarse)
            old=list(map(f32,p)); delta=[f32(v)-u for v,u in zip(q,old)]
            gap=-sum(r*d for r,d in zip(model.residual(old),delta))+model.norm2(delta)/2
            if gap>0: ascents.append(dict(sweep=k,exactEnergyChange=str(gap)))
            p=q
    return [r[:7]+[v]+r[8:] for r,v in zip(rows,p)],ascents


def experiment(legacy,candidate):
    proof=audit_pair(legacy,candidate)
    l,c=(load(root/'result'/'frozen-pressure.json') for root in (legacy,candidate))
    reports=[]
    for sor in SOR_MODES:
        for coarse in COARSE_MODES:
            out,ascents=simulate(l,sor,coarse)
            if (sor,coarse)==('PackedSor','Legacy'):
                require(out==l['after'],'legacy replay drift')
            if (sor,coarse)==('Sor','Candidate'):
                require(out==c['after'],'candidate replay drift')
            report=compare_rows(l['before'],l['after'],out,l['width'],l['toSolver'])
            reports.append(dict(sor=sor,coarse=coarse,**report,
                                nonRegression=Fraction(report['exactEnergyGap'])<=0,coarseEnergyAscents=ascents))
    extra=[]
    # Different work budget: never count these as a matched 24-sweep pass.
    for sor,coarse in [('Sor','Candidate'),('Sor64','SingleStore')]:
        out,_=simulate(l,sor,coarse)
        p=[r[7] for r in out]
        for k in range(25,28):
            p=precise_sweep(l['before'],l['width'],l['roundoffHistory']['omega'],p,sor)
            out=[r[:7]+[v]+r[8:] for r,v in zip(l['before'],p)]
            extra.append(dict(sor=sor,coarse=coarse,sweeps=k,
                              **compare_rows(l['before'],l['after'],out,l['width'],l['toSolver'])))
    return dict(revision=proof['revision'],assemblyMvid=proof['assemblyMvid'],
                scope='offline scheduled isolated 297-cell fixed operator; acceptance not replayed',
                runtimeGateClosed=False, variants=reports, differentBudgetExploration=extra)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('legacy',type=Path); p.add_argument('candidate',type=Path)
    a=p.parse_args()
    try: print(json.dumps(experiment(a.legacy,a.candidate),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,RuntimeError,ImportError) as ex:
        p.exit(1,'FAIL: precision experiment: '+str(ex)+'\n')
