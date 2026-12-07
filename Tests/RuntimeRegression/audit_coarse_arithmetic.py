"""Independent replay of coarse pressure arithmetic on the isolated 08a support.

Legacy uses BFS order, per-face binary64 GS and two binary32 stores with
binary32 shifts. Candidate uses sorted rows and grouped faces, binary64 GS,
and two binary32 stores with binary64 shifts. CPython float operations model
individual binary64 operations, without fused multiply-add. The scope is a
closed, unpumped enclosure disjoint from duct ports; not the duct system.
"""
import argparse
from collections import deque
import json
import math
from pathlib import Path
import struct

from audit_roundoff_history import Model, f32
from compare_atmospheric_roundoff import compare_rows
from audit_sor_arithmetic import audit_pair as audit_sor_pair, sweep
from inspect_frozen_pressure import load, require


def store(x):
    require(math.isfinite(x), 'nonfinite coarse arithmetic')
    return struct.unpack('<f', struct.pack('<f', x))[0]


def geometry(rows, width, *, max_aggregates=16):
    ids = [r[0] for r in rows]
    slots = {c:i for i,c in enumerate(ids)}
    g_ids = sorted({r[15] for r in rows})
    groups = {g:[i for i,r in enumerate(rows) if r[15]==g] for g in g_ids}
    edges = [[] for _ in rows]
    for i,r in enumerate(rows):
        for j,w in zip((r[0]-1,r[0]+1,r[0]-width,r[0]+width),r[9:13]):
            if w:
                require(j in slots and w>0, 'coarse crossing face')
                edges[i].append((slots[j],float(w)))
    require(1<len(groups)<=min(len(rows),max_aggregates) and all(g>0 for g in groups), 'coarse group count')
    require(len({r[14] for r in rows})==1 and rows[0][14]>0 and
            all(r[16]==len(rows) and r[17]==len(groups[r[15]]) for r in rows), 'partial coarse support')
    # BuildAggregates scans seeds in increasing cell order, then traverses
    # each connected aggregate with left/right/down/up BFS.
    require([min(v) for v in groups.values()]==sorted(min(v) for v in groups.values()), 'aggregate seed order')
    bfs={}
    for g,members in groups.items():
        seen={members[0]}; q=deque(seen); order=[]
        while q:
            i=q.popleft(); order.append(i)
            for j,_ in edges[i]:
                if rows[j][15]==g and j not in seen:
                    seen.add(j); q.append(j)
        require(seen==set(members), 'disconnected aggregate')
        bfs[g]=order
    return groups,edges,bfs


def correction(rows, width, pressure, legacy, *, max_aggregates=16):
    require(len(pressure)==len(rows), 'coarse pressure length')
    Model(rows,width,[1.0]*len(rows),max_aggregates=max_aggregates)
    groups,edges,bfs=geometry(rows,width,max_aggregates=max_aggregates)
    p=[float(f32(v)) for v in pressure]
    alpha=[float(f32(r[3])) for r in rows]
    pn=[float(f32(r[5])) for r in rows]
    rhs=[float(f32(r[6])) for r in rows]
    b=[r+a*v for r,a,v in zip(rhs,alpha,pn)]
    gid=[r[15] for r in rows]
    residual={g:0.0 for g in groups}; diag=residual.copy(); shifts=residual.copy()
    off={g:[] for g in groups}
    if legacy:
        cell_r=residual.copy(); cell_w=residual.copy()
        for g,order in bfs.items():
            r=w=0.0
            for i in order:
                r += rhs[i]+alpha[i]*(pn[i]-p[i])
                w += alpha[i]  # beta=0, so alpha+beta is exact binary32
            cell_r[g],cell_w[g]=r,w
            for i in order:
                for j,face in edges[i]:
                    if gid[j]!=g:
                        r -= face*(p[i]-p[j]); w += face
                        off[g].append((gid[j],face))
            residual[g],diag[g]=r,w
    else:
        grouped={g:{} for g in groups}
        for i,g in enumerate(gid):
            diag[g]+=alpha[i]; r=b[i]-alpha[i]*p[i]
            for j,w in edges[i]:
                r+=w*(p[j]-p[i]); h=gid[j]
                if h!=g:
                    diag[g]+=w; grouped[g][h]=grouped[g].get(h,0.0)+w
            residual[g]+=r
        off={g:sorted(v.items()) for g,v in grouped.items()}
    for _ in range(24):
        for g in groups:
            v=residual[g]
            for h,w in off[g]: v+=w*shifts[h]
            require(diag[g]>0, 'nonpositive coarse diagonal')
            shifts[g]=v/diag[g]
    if legacy:
        sa={g:store(v) for g,v in shifts.items()}
        r=w=0.0
        for g in groups:
            r+=cell_r[g]-sa[g]*cell_w[g]; w+=cell_w[g]
        constant=store(r/w)
        p1=[store(v+sa[g]) for v,g in zip(p,gid)]
    else:
        p1=[store(v+shifts[g]) for v,g in zip(p,gid)]
        r=w=0.0
        for i,v in enumerate(p1):
            r+=b[i]-alpha[i]*v; w+=alpha[i]
        constant=r/w
    return [store(v+constant) for v in p1],list(shifts.values()),constant


def replay(data, coupled=None):
    rows=data['before']; width=data['width']; legacy=data['path'] in ('Sor','PackedSor')
    require(legacy or data['path']=='CoupledCoarseSor', 'unsupported coarse path')
    require(len(rows)==297 and all(r[9:13]==f for r,f in zip(rows,data['physicalFaces']))
            and len(data['physicalFaces'])==len(rows), 'unsupported closed geometry')
    require(not set(r[0] for r in rows)&set(data['ports']), 'duct overlap')
    h=data['roundoffHistory']; stages={(s['sweep'],s['stage']):s['p'] for s in h['stages']}
    require(len(stages)==len(h['stages'])==51,'incomplete coarse history')
    p=[r[7] for r in rows]; reports=[]; coarse_reports={}
    if not legacy:
        require(coupled is not None,'candidate correction evidence missing')
        for snap in coupled['snapshots']:
            if snap['stage']=='before':
                rs=[r for r in snap['atmosphericCorrection']['regions'] if [x[0] for x in r['rowsBefore']]==[x[0] for x in rows]]
                require(len(rs)==1 and rs[0]['status']=='Accepted','candidate coarse branch')
                coarse_reports[snap['sweep']]=rs[0]
        require(set(coarse_reports)=={8,16,24},'candidate coarse schedule')
    for k in range(1,25):
        require(p==stages[k,'beforeSweep'],'recursive beforeSweep mismatch')
        p=[float(v) for v in sweep(rows,width,h['omega'],p,data['path']=='PackedSor')]
        require(p==stages[k,'afterSweep'],'recursive afterSweep mismatch')
        if k%8==0:
            p,shifts,constant=correction(rows,width,p,legacy)
            expected=stages[k,'afterCorrection']
            diff=[abs(a-b) for a,b in zip(p,expected)]
            require(len(expected)==len(p) and not any(diff),f'coarse pressure mismatch at sweep {k}: {sum(v!=0 for v in diff)} cells, max {max(diff)}')
            if not legacy:
                region=coarse_reports[k]
                require(shifts==region['aggregateShifts'] and constant==region['constantShift'],'candidate coarse shift arithmetic mismatch')
            reports.append(dict(sweep=k,cells=len(p),mismatches=0,constantShift=constant,aggregateShifts=shifts))
    require(p==[r[7] for r in data['after']],'recursive endpoint mismatch')
    return dict(path=data['path'],sweeps=24,corrections=3,coarseCells=3*len(p),endpointCells=len(p),reports=reports)


def cross_paths(data):
    """Offline scheduled 2x2 arithmetic intervention; mixed paths do not replay acceptance gates."""
    rows=data['before']; width=data['width']; omega=data['roundoffHistory']['omega']
    outputs={}
    for packed in (True,False):
        for legacy in (True,False):
            p=[r[7] for r in rows]
            for k in range(1,25):
                p=[float(v) for v in sweep(rows,width,omega,p,packed)]
                if k%8==0: p,_,_=correction(rows,width,p,legacy)
            outputs[packed,legacy]=[r[:7]+[v]+r[8:] for r,v in zip(rows,p)]
    baseline=outputs[True,True]
    return [dict(sor='PackedSor' if packed else 'Sor',coarse='Legacy' if legacy else 'Candidate',
                 **compare_rows(rows,baseline,out,width,data['toSolver']))
            for (packed,legacy),out in outputs.items()]


def audit_pair(legacy,candidate):
    certificate=audit_sor_pair(legacy,candidate)
    l,c=(load(root/'result'/'frozen-pressure.json') for root in (legacy,candidate))
    # Frozen default C validator and prior independent support audit are
    # prerequisites; the isolated fixture has no nozzle pump sources.
    reports=[replay(l),replay(c,load(candidate/'result'/'frozen-coupled.json'))]
    require(l['path']=='PackedSor', '2x2 intervention requires observed PackedSor baseline')
    cross=cross_paths(l)
    require(cross[-1]['exactEnergyGap']==certificate['exactEnergyGap'], 'offline mixed-path endpoint gap mismatch')
    return dict(revision=certificate['revision'],assemblyMvid=certificate['assemblyMvid'],
                isolatedPressureReplayEstablished=True,fullMapReplayEstablished=False,
                arithmeticConsistentWithObservedGap=True,
                strictLegacyEnergyNonRegression=certificate['strictLegacyEnergyNonRegression'],
                exactEnergyGap=certificate['exactEnergyGap'],energyGap=certificate['energyGap'],reports=reports,offlineCrossPaths=cross)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('legacy',type=Path); p.add_argument('candidate',type=Path); a=p.parse_args()
    try: print(json.dumps(audit_pair(a.legacy,a.candidate),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,IndexError,RuntimeError,ImportError) as ex:
        p.exit(1,'FAIL: coarse arithmetic audit: '+str(ex)+'\n')
