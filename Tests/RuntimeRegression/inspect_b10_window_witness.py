"""B10-0032: selected actual window witness; detached frozen-history probes only."""
import argparse
import json
from pathlib import Path

SCHEDULE = [(1,4),(5,8),(9,12),(13,16),(17,20),(21,23),(24,24)]
FIELDS = ('x','z','beta','rhs')

def need(ok, message):
    if not ok:
        raise ValueError(message)

def verify(a, expected_solve=1):
    import numpy as np
    n = a['width']*a['height']
    need(a['schema']=='ao.b10.direct-terminal.v1' and a['solve']==expected_solve
         and not a['coarseGroups'] and not a['ductGroups'] and a['open']==[1,1]
         and a['portCells']==[2578,2585] and (a['width'],a['height'])==(250,250)
         and a['order']==[0,1] and a['counts']==[2] and a['starts']==[0] and a['offsets']==[0]
         and a['recordedFlow']==a['exactFlow'], 'terminal identity')
    def array(d,k,length=n,dtype=np.float32):
        v=np.asarray(d[k],dtype=dtype)
        need(v.shape==(length,) and np.isfinite(v).all(), 'invalid '+k)
        return v
    def same(d,k,e,l):
        return np.array_equal(array(d,k),array(e,l))
    omega=array(a,'omega')
    need(np.all((omega>0)&(omega<2)), 'omega range')
    mask=array(a,'mask')
    p=np.arange(n); w=a['width']; h=a['height']
    active=(mask>0)&(p%w>0)&(p%w<w-1)&(p//w>0)&(p//w<h-1)
    need(active.sum()>0 and all(active[c] for c in a['portCells']), 'active port mask')
    windows=a['windowWitness']; transitions=a['epochTransitions']
    need([(v['first'],v['last']) for v in windows]==SCHEDULE and len(transitions)==6, 'window cadence')
    for j,v in enumerate(windows):
        need(v['ports']==a['portCells'] and type(v['epoch']) is int and v['epoch']>0, 'window identity')
        for k in (*FIELDS,'pressureIn','pressureOut'):
            array(v,k)
        for k in ('flowIn','flowOut'):
            array(v,k,2,np.float64)
        if j:
            prev=windows[j-1]; t=transitions[j-1]
            need(same(prev,'pressureOut',v,'pressureIn') and prev['flowOut']==v['flowIn'], 'window state continuity')
            need(t['sweep']==prev['last'] and t['before']==prev['epoch'] and t['after']==v['epoch']
                 and t['final'] is (j==6), 'epoch continuity')
            changed=any(not same(prev,k,v,k) for k in FIELDS)
            need((t['before']!=t['after'])==changed and bool(t['change'])==changed, 'epoch coefficient identity')
    last=windows[-1]
    need(all(same(last,k,a,k) for k in FIELDS) and same(last,'pressureOut',a,'pressure')
         and last['flowOut']==a['recordedFlow'], 'terminal window identity')
    values,counts=np.unique(omega[active],return_counts=True)
    return dict(active=int(active.sum()),omegaHistogram=[dict(omega=float(v),cells=int(c)) for v,c in zip(values,counts)],
                epochs=[v['epoch'] for v in windows],transitions=transitions,
                windowFlowsQ=[dict(first=v['first'],last=v['last'],
                    inputQ=[q/a['fPerQ'] for q in v['flowIn']],outputQ=[q/a['fPerQ'] for q in v['flowOut']]) for v in windows])

def probe(a):
    """Float64 red-black with exact two-port block, frozen observed coefficients.
    Not the guarded Float32 kernel, no nonlinear coefficient recomputation.
    """
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve
    w,h=a['width'],a['height']; n=w*h
    def arr(d,k): return np.asarray(d[k],dtype=np.float32)
    allc=np.arange(n); mask=arr(a,'mask')
    c=allc[(mask>0)&(allc%w>0)&(allc%w<w-1)&(allc//w>0)&(allc//w<h-1)]
    idx=np.full(n,-1); idx[c]=np.arange(len(c)); pi=idx[a['portCells']]
    other=np.ones(len(c),bool); other[pi]=False
    colors=[np.flatnonzero(other&(((c%w+c//w)&1)==i)) for i in (0,1)]
    alpha,pn=arr(a,'alpha'),arr(a,'pn'); Y=np.asarray(a['packedY']).reshape(2,2); f0=np.asarray(a['f0'])
    qscale=a['fPerQ']; omega=arr(a,'omega')[c].astype(float)
    def flow(p): return (f0+Y@p[pi])/qscale
    def assemble(d):
        x,z,beta,rhs=(arr(d,k) for k in FIELDS)
        diag=(x[c-1]+x[c]+z[c-w]+z[c]+alpha[c]+beta[c]).astype(float)
        rows=[np.arange(len(c))]; cols=[rows[0]]; vals=[diag]
        for off,face in ((-1,x[c-1]),(1,x[c]),(-w,z[c-w]),(w,z[c])):
            good=idx[c+off]>=0
            rows.append(np.flatnonzero(good)); cols.append(idx[c[good]+off]); vals.append(-face[good].astype(float))
        rows.append(np.repeat(pi,2)); cols.append(np.tile(pi,2)); vals.append(Y.ravel())
        B=coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(len(c),len(c))).tocsr()
        v=rhs[c].astype(float)+alpha[c].astype(float)*pn[c].astype(float); v[pi]-=f0
        need(np.min(diag)>0 and np.min(np.asarray(B.sum(axis=1)))>0,'nonpositive represented margin')
        return B,diag,v
    inputs=a['windowWitness']
    matrices=[assemble(d) for d in inputs]
    B,diag,v=matrices[-1]; sol=spsolve(B,v)
    need(np.isfinite(sol).all() and max(abs((v-B@sol)/diag))*a['paPerUnit']<=1e-8,'terminal sparse reference')
    actual=arr(a,'pressure')[c].astype(float)
    initial=arr(inputs[0],'pressureIn')[c].astype(float)
    for d in inputs:
        need(np.all(arr(d,'pressureIn')[idx<0]==0) and np.all(arr(d,'pressureOut')[idx<0]==0),'fixed pressure scope')
    def summary(p):
        return dict(maxFlowErrorQ=float(max(abs(flow(p)-flow(sol)))),maxPressureErrorPa=float(max(abs(p-sol))*a['paPerUnit']),
                    maxAbsQ=float(max(abs(flow(p)))))
    results={}
    # One frozen history, original 24 sweeps; no additional Native launches.
    for label,weight in [('actualMap',omega),('fixed1.6',np.full(len(c),1.6)),('fixed1.8',np.full(len(c),1.8)),('fixed1.9',np.full(len(c),1.9))]:
        p=initial.copy(); windows=[]
        for d,(M,di,b) in zip(inputs,matrices):
            block=M[pi,:][:,pi].toarray()
            for _ in range(d['last']-d['first']+1):
                for color in colors: p[color]+=weight[color]*(b-M@p)[color]/di[color]
                p[pi]+=np.linalg.solve(block,(b-M@p)[pi])
            native=arr(d,'pressureOut')[c].astype(float)
            windows.append(dict(last=d['last'],q=flow(p).tolist(),maxDeltaNativeQ=float(max(abs(flow(p)-flow(native)))),
                                maxDeltaNativePa=float(max(abs(p-native))*a['paPerUnit'])))
        results[label]=dict(terminal=summary(p),windows=windows)
    return dict(nativeTerminal=summary(actual),referenceQ=flow(sol).tolist(),frozenHistory=results,
                disposition='DIAGNOSTIC_ONLY_NOT_NATIVE_REPLAY_OR_QUALIFICATION')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    a=json.loads((args.root/'result'/'b10-direct-terminal-0001.json').read_text(encoding='utf-8-sig'))
    result=verify(a); result.update(probe(a))
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(result['disposition'])

if __name__=='__main__': main()
