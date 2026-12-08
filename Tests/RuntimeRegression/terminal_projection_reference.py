"""Exact dyadic certificate for the restricted terminal uniform-storage step.

The previous snapshot has already passed the closed-support/operator checks.
The external port is held fixed; this is not a full-map energy certificate.
"""
from fractions import Fraction as F
from audit_multi_roundoff import uniform_storage_targets
from audit_sor_arithmetic import round32
from inspect_frozen_pressure import require


def verify_region(rows, after, extra_terms=(), extra_diagonal=F(0), pa_per_unit=1):
    require(len(rows)==len(after)>0, 'terminal row count')
    require(all(a[:7]+a[8:]==b[:7]+b[8:] for a,b in zip(rows,after)), 'terminal changed operator')
    p=[F(r[7]) for r in rows]; q=[F(r[7]) for r in after]
    require(all(round32(v)==v for v in p+q), 'terminal pressure not binary32')
    h=sum(F(r[3])+F(r[4]) for r in rows)+extra_diagonal
    r=sum(F(x[6])+F(x[3])*F(x[5])-(F(x[3])+F(x[4]))*v for x,v in zip(rows,p))+sum(extra_terms)
    require(h>0, 'terminal nonpositive curvature')
    steps={b-a for a,b in zip(p,q)}
    require(len(steps)==1, 'terminal nonuniform stored shift')
    d=steps.pop(); gap=-d*r+d*d*h/2; signed_after=r-h*d
    require(abs(d)*F(pa_per_unit)<=20000, 'terminal actual shift cap')
    require(gap<=0 and abs(signed_after)<=abs(r), 'terminal stored energy/residual ascent')
    ideal=r/h
    if abs(ideal)*F(pa_per_unit)>20000:
        expected=p
    else:
        expected,_=uniform_storage_targets(p,[0]*len(p),[ideal])
        if any(round32(v)!=v or abs(v-a)*F(pa_per_unit)>20000 for a,v in zip(p,expected)):
            expected=p
    # A conservative native guard may decline an uncertain step. That fails
    # this experiment rather than being silently counted as improvement.
    require(q==expected, 'terminal did not attain expected representable uniform projection')
    return dict(shiftPa=float(d)*float(pa_per_unit), exactEnergyGap=str(gap),
                energyChange=float(gap), signedBefore=float(r), signedAfter=float(signed_after),
                applied=d!=0)


def verify_terminal(before, after):
    require(before['stage']=='postSmooth' and after['stage']=='terminal'
            and before['sweep']==after['sweep']==24, 'terminal stage sequence')
    require(before['ports']==after['ports'] and before['Y']==after['Y']
            and before['F0']==after['F0'] and before['paPerUnit']==after['paPerUnit'], 'terminal changed affine operator')
    ids={r[0] for r in before['duct']}
    ports=before['ports']; inside=[j for j,c in enumerate(ports) if c in ids]
    require(len(ports)==2 and len(inside)==1, 'terminal port membership')
    i=inside[0]; require(before['portPressure'][1-i]==after['portPressure'][1-i], 'terminal exterior pressure changed')
    y=before['Y']; pressure=before['portPressure']; scale=before['paPerUnit']
    terms=[-F(before['F0'][i])]+[-F(y[i][j])*F(pressure[j]) for j in range(2)]
    return dict(isolated=verify_region(before['isolated'],after['isolated'],pa_per_unit=scale),
                duct=verify_region(before['duct'],after['duct'],terms,F(y[i][i]),scale))
