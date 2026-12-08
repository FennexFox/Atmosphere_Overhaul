"""Independently replay bounded B03b observer files, not candidate acceptance.

Wire values are little-endian IEEE binary32/64. Compare represented arrays and
actual candidate reset/update sequence, including known stale multiplier risk.
No assertion that a sampled pressure field is the physically correct solution.
"""
import argparse
from array import array
import io
import json
import math
import struct
import sys
import zipfile
from pathlib import Path

from inspect_b03b_baseline import inspect_export, jread, need, check_files, sha

SAVE = '66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d'
CAP = 128 * 1024 * 1024
FIELDS = ('X', 'Z', 'beta', 'rhs', 'mx', 'mz', 'ms')


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


class Reader:
    def __init__(self, data):
        need(0 < len(data) <= CAP, 'observer file size')
        self.f = io.BytesIO(data)

    def take(self, n):
        b = self.f.read(n)
        need(len(b) == n, 'truncated observation')
        return b

    def u8(self): return self.take(1)[0]
    def i32(self): return struct.unpack('<i', self.take(4))[0]
    def flag(self):
        n = self.u8(); need(n in (0, 1), 'invalid bool'); return bool(n)

    def vec(self, kind, n):
        a = array(kind); a.frombytes(self.take(n * a.itemsize))
        if sys.byteorder != 'little': a.byteswap()
        if kind in ('f', 'd'): need(all(math.isfinite(x) for x in a), 'nonfinite observation')
        return a

    def f32(self): return self.vec('f', 1)[0]
    def f64(self): return self.vec('d', 1)[0]
    def ints(self, cap):
        n = self.i32(); need(0 <= n <= cap, 'integer array size'); return self.vec('i', n)

    def string(self):
        # .NET BinaryWriter UTF8 string, seven-bit encoded byte length.
        n = self.u8(); need(n < 128, 'unexpected string length')
        return self.take(n).decode('ascii')


def read_state(r, n):
    s = dict(stamp=r.i32(), any=r.flag(), active=r.flag(),
             faces=r.ints(2*n), holes=r.ints(n))
    for key in FIELDS: s[key] = r.vec('f', n)
    need(s['active'], 'choke inactive')
    for key in ('mx','mz','ms'):
        need(all(f32(.0001) <= v <= 1 for v in s[key]), 'multiplier range')
    return s


def state_equal(a, b):
    # Byte equality checks even signed-zero identity on restoration.
    return all(a[k].tobytes() == b[k].tobytes() if isinstance(a[k], array)
               else a[k] == b[k] for k in a) and a.keys() == b.keys()


def mismatch(h, s):
    return sum(f32(a*b) != c for base,mul,rep in
               (('bx','mx','X'),('bz','mz','Z'),('bs','ms','beta'))
               for a,b,c in zip(h[base],s[mul],s[rep]))


def cap(h, up, down, kelvin, area):
    if up <= 0: return 0.
    if down > f32(f32(.9)*up): return math.inf
    g = f32(f32(up * f32(math.sqrt(f32(f32(1.4) / f32(287. * max(20.,kelvin)))))) * f32(.5787))
    return f32(f32(f32(f32(h['discharge'] * g) * h['dt']) * area) / f32(1.2))


def next_factor(old, q, limit):
    wanted = 1. if q <= limit else f32(limit/q)
    return max(f32(.0001),min(1.,min(wanted,f32(old*2))))


def replay(h, before, p, vx, vz, temp):
    """Port of scalar choke update using rounded intermediates. No native calls.

    Wire v1 preserves the historical stale reset. Wire v2 first reconciles
    stored coefficients and signed RHS, then rebuilds candidates. Never
    reinterpret the historical negative-control evidence as a fixed-path pass.
    """
    n=h['n']; w=h['width']; height=h['height']
    s={k:array(v.typecode,v) if isinstance(v,array) else v for k,v in before.items()}
    reset=s['stamp'] != h['encStamp'] or h['encStamp'] < 0
    changed=0.
    if reset:
        if h.get('resetVersion',1)==2:
            for z in range(1,height-1):
                for x in range(1,w-1):
                    i=z*w+x
                    for mk,rep,base,nb,vel in (('mx','X','bx',i+1,vx),('mz','Z','bz',i+w,vz)):
                        old=s[mk][i]
                        if old>=1:continue
                        df=f32(h[base][i]-s[rep][i]);s[rep][i]=h[base][i]
                        if df!=0:
                            ubar=f32(.5*f32(vel[i]+vel[nb]))
                            delta=f32(f32(df*ubar)/h['h'])
                            s['rhs'][i]=f32(s['rhs'][i]-delta)
                            if nb%w<w-1 and nb//w<height-1:s['rhs'][nb]=f32(s['rhs'][nb]+delta)
                        changed=max(changed,f32(f32(1-old)/old))
                    old=s['ms'][i]
                    if old<1:
                        s['beta'][i]=h['bs'][i]
                        changed=max(changed,f32(f32(1-old)/old))
        s['stamp']=h['encStamp']; faces=[];holes=[]
        for z in range(1,height-1):
            for x in range(1,w-1):
                i=z*w+x
                if h['mask'][i]<=0:continue
                if s['X'][i]>0 and (h['enc'][i] or h['enc'][i+1]):faces.append(i*2)
                if s['Z'][i]>0 and (h['enc'][i] or h['enc'][i+w]):faces.append(i*2+1)
                if h['holes'][i]:holes.append(i)
        s['faces']=array('i',faces);s['holes']=array('i',holes)
        for m in ('mx','mz','ms'):s[m]=array('f',[1.])*n
    ambient=max(0.,h['ambient']); any_choke=False
    need(len(set(s['faces']))==len(s['faces']) and len(set(s['holes']))==len(s['holes']), 'duplicate candidate')
    for code in s['faces']:
        i=code>>1; xaxis=(code&1)==0
        need(0<i%w<w-1 and 0<i//w<height-1 and 0<=i<n, 'face candidate outside interior')
        nb=i+1 if xaxis else i+w
        mk,rep,base=('mx','X','bx') if xaxis else ('mz','Z','bz')
        b=h[base][i]
        if b<=0:continue
        old=s[mk][i]; vel=vx if xaxis else vz
        ubar=f32(.5*f32(vel[i]+vel[nb])); phi=f32(f32(ubar/h['h'])+f32(p[i]-p[nb]))
        up,down=(i,nb) if phi>=0 else (nb,i)
        p_up=f32(ambient+f32(p[up]*h['toPa']))
        p_down=ambient if h['enc'][down]==0 and h['roof'][down]<=.5 else f32(ambient+f32(p[down]*h['toPa']))
        if p_up<=1000 or p_down>f32(f32(.9)*p_up):
            if old>=1:continue
            nxt=min(1.,f32(old*2))
        else:
            lim=cap(h,p_up,max(0.,p_down),f32(temp[up]+f32(273.15)),1.)
            nxt=next_factor(old,f32(f32(h['k']*abs(phi))*b),lim)
        if nxt<1:any_choke=True
        if nxt==old:continue
        changed=max(changed,abs(f32(f32(nxt-old)/old)))
        s[mk][i]=nxt;df=f32(b*f32(nxt-old));s[rep][i]=f32(b*nxt)
        delta=f32(f32(df*ubar)/h['h']);s['rhs'][i]=f32(s['rhs'][i]-delta)
        if nb%w<w-1 and nb//w<height-1:s['rhs'][nb]=f32(s['rhs'][nb]+delta)
    for i in s['holes']:
        need(0<=i<n and 0<i%w<w-1 and 0<i//w<height-1, 'sky candidate outside interior')
        bs=h['bs'][i]
        if bs<=0:continue
        cell=max(0.,f32(ambient+f32(p[i]*h['toPa'])));outward=cell>=ambient
        high,low=(cell,ambient) if outward else (ambient,cell)
        old=s['ms'][i]
        if high<=1000 or low>f32(f32(.9)*high):
            if old>=1:continue
            nxt=min(1.,f32(old*2))
        else:
            kelvin=f32((temp[i] if outward else -100.)+f32(273.15))
            nxt=next_factor(old,f32(f32(h['k']*abs(p[i]))*bs),cap(h,high,low,kelvin,f32(.2)))
        if nxt<1:any_choke=True
        if nxt!=old:
            changed=max(changed,abs(f32(f32(nxt-old)/old)));s['ms'][i]=nxt;s['beta'][i]=f32(bs*nxt)
    s['any']=any_choke
    return s,changed,reset


def read_header(r, *, candidate=False):
    need(r.i32()==(0x42303344 if candidate else 0x42303342),'observer magic')
    version=r.i32();need(version in ((1,2,3) if candidate else (1,2)),'observer schema')
    h=dict(resetVersion=min(version,2),mvid=r.string(),runId=r.string(),solver=r.string(),width=r.i32(),height=r.i32(),sweeps=r.i32(),airStamp=r.i32(),encStamp=r.i32())
    w,height=h['width'],h['height'];n=w*height;h['n']=n
    need(w>=3 and height>=3 and n<=131072 and h['sweeps'] in (23,24) and h['solver'] in (('RhsOnly',) if candidate else ('Legacy','CoupledCoarse')),'observer geometry/mode')
    need(h['airStamp']==h['encStamp'] and h['encStamp']>=0,'enclosure identity')
    for k in ('h','dt','toPa','k','ambient','discharge'):h[k]=r.f32()
    h['pa']=r.f64();h['fq']=r.f64()
    need(all(h[k]>0 for k in ('h','dt','toPa','k','discharge','pa','fq')), 'invalid scales')
    h['ports']=[r.i32(),r.i32()];need(all(0<=c<n and 0<c%w<w-1 and 0<c//w<height-1 for c in h['ports']),'port index')
    h['Y']=r.vec('d',4);h['F0']=r.vec('d',2)
    need(h['F0']==array('d',[0.,0.]) and h['Y'][1]==h['Y'][2] and h['Y'][1]<=0 and h['Y'][0]>=0 and h['Y'][3]>=0,'nonpassive response')
    h['mask']=r.vec('f',n);h['roof']=r.vec('f',n);h['enc']=r.ints(n);need(len(h['enc'])==n,'enclosure shape')
    h['holes']=r.take(n);need(all(v in (0,1) for v in h['holes']),'hole mask')
    for k in ('alpha','pn','bx','bz','bs'):h[k]=r.vec('f',n)
    if version==3:
        h['jacobiWeight']=r.f32();need(h['sweeps']==23 and h['jacobiWeight']==f32(2/3),'weighted candidate wire configuration')
    return h


def read_sample(r,h,stage,sweep):
    need(r.u8()==1 and r.i32()==stage and r.i32()==sweep,'sample cadence')
    p=r.vec('f',h['n']);exact=r.vec('d',2);working=r.vec('d',2);recorded=r.flag();frec=r.vec('d',2);prec=r.vec('d',2)
    pp=[p[c] for c in h['ports']]
    for i in range(2):
        f=h['F0'][i]
        for j in range(2):f+=h['Y'][2*i+j]*pp[j]
        need(math.isclose(f,exact[i],rel_tol=2e-12,abs_tol=2e-12),'affine flow mismatch')
    return dict(p=p,exact=exact,working=working,recorded=recorded,frec=frec,prec=prec)


def read_update(r,h,state,sample,sweep,terminal):
    need(r.u8()==2 and r.i32()==sweep and r.flag()==terminal,'choke update cadence')
    n=h['n'];p=r.vec('f',n);vx=r.vec('f',n);vz=r.vec('f',n);temp=r.vec('f',n)
    need(p.tobytes()==sample['p'].tobytes(),'update pressure differs from sample')
    before=read_state(r,n);need(state_equal(before,state),'coefficient/cache continuity')
    reported=r.f32();after=read_state(r,n)
    expected,change,reset=replay(h,before,p,vx,vz,temp)
    for k in after:
        if isinstance(after[k],array):
            need(expected[k]==after[k], 'independent choke replay mismatch: '+k)
        else:need(expected[k]==after[k], 'independent choke replay mismatch: '+k)
    need(reported==change,'reported change mismatch')
    counts={k:sum(a!=b for a,b in zip(before[k],after[k])) for k in FIELDS}
    drift=max((abs(a-b) for k in ('mx','mz','ms') for a,b in zip(before[k],after[k])),default=0.)
    out=dict(sweep=sweep,terminal=terminal,reset=reset,reportedChange=reported,
             multiplierDrift=drift,changed=counts,representationMismatchBefore=mismatch(h,before),representationMismatchAfter=mismatch(h,after))
    return after,out


def residual(h,s,p,flow):
    # Represented float32 diagonal, real arithmetic residual of the captured
    # row. Not the old packed solver's internal arithmetic or transport ledger.
    w=h['width'];n=h['n'];height=h['height'];bycell={}
    for c,v in zip(h['ports'],flow):bycell[c]=bycell.get(c,0.)+v
    r2=0.;maxr=0.;count=0
    for z in range(1,height-1):
        for x in range(1,w-1):
            c=z*w+x
            if h['mask'][c]<=0:continue
            faces=[s['X'][c-1],s['X'][c],s['Z'][c-w],s['Z'][c]]
            d=0.
            for v in faces+[h['alpha'][c],s['beta'][c]]:d=f32(d+v)
            if d<=0:continue
            v=s['rhs'][c]+h['alpha'][c]*h['pn'][c]-d*p[c]+sum(a*p[j] for a,j in zip(faces,(c-1,c+1,c-w,c+w)))-bycell.get(c,0.)
            v*=h['pa'];r2+=v*v;maxr=max(maxr,abs(v));count+=1
    need(count>0,'no active rows');return dict(rows=count,rmsPa=math.sqrt(r2/count),maxPa=maxr)


def check_trace(h,sample,t):
    need(sample['recorded']==t['recorded'],'trace record flag')
    pairs=(( [sample['p'][c] for c in h['ports']], t['portPressureUnits']),
           (sample['exact'],t['exactFlow']),(sample['working'],t['workingFlow']),
           (sample['frec'],t['recordedFlow']),(sample['prec'],t['recordedPressureUnits']))
    for a,b in pairs:
        need(len(a)==len(b)==2 and all(math.isclose(x,y,rel_tol=2e-12,abs_tol=2e-12) for x,y in zip(a,b)),'matrix trace cross-check')


def inspect_observation(data,launch,trace,*,capture=None):
    r=Reader(data);h=read_header(r);n=h['n'];total=h['sweeps']
    need(launch['b03bObserve'] is True and launch['baseSaveSha256'].lower()==SAVE and launch['solver']==h['solver'] and launch['assemblyMvid'].lower()==h['mvid'].lower(),'observation launcher identity')
    need(trace['width']==h['width'] and trace['height']==h['height'] and trace['assemblyMvid'].lower()==h['mvid'].lower(),'trace geometry/identity')
    need(len(trace['solveEnds'])==1 and trace['solveEnds'][0]['sweeps']==total,'trace final solve')
    corrections={x['sweep']:x for x in trace['corrections']}
    need(set(corrections)=={8,16,total} and len(trace['corrections'])==3,'trace correction schedule')
    for c in corrections.values():
        need([p['z']*h['width']+p['x'] for p in c['ports']]==h['ports'],'trace port identity')
        need(c['paPerUnit']==h['pa'] and c['fPerQ']==h['fq'] and c['Y']==[list(h['Y'][:2]),list(h['Y'][2:])] and c['F0']==list(h['F0']),'trace response')
    s=read_state(r,n);updates=[];samples=[];initial=read_sample(r,h,0,0)
    need(not initial['recorded'],'initial already recorded')
    live=launch.get('b03bLive') is True
    if live:
        need(h['ambient']==2000 and h['resetVersion']==2,'live ambient/schema')
    def metric(a,stage,sweep):
        if live:
            need(all(abs(v*h['pa'])<=2000 and (h['mask'][i]<=0 or h['ambient']+v*h['pa']>=1000)
                     for i,v in enumerate(a['p'])),'live pressure guard')
            need(all(abs(v)/h['fq']<=.1 for k in ('exact','working','frec') for v in a[k]),'live flow guard')
            need(mismatch(h,s)==0,'live represented operator')
            rr=residual(h,s,a['p'],a['exact'])
            need(all(math.isfinite(rr[k]) for k in ('rmsPa','maxPa')),'nonfinite live residual')
        maxcell=max(range(n),key=lambda i:abs(a['p'][i]));samples.append(dict(stage=stage,sweep=sweep,maxPressureCell=maxcell,
            maxPressurePa=abs(a['p'][maxcell])*h['pa'],maxExactQ=max(map(abs,a['exact']))/h['fq'],maxWorkingQ=max(map(abs,a['working']))/h['fq']))
    metric(initial,0,0);initial_r=residual(h,s,initial['p'],initial['exact']);initial_mismatch=mismatch(h,s)
    for k in range(1,total+1):
        sample=read_sample(r,h,1,k);metric(sample,1,k)
        if h['solver']=='Legacy' and (k%4==0 or k==total):
            s,out=read_update(r,h,s,sample,k,False);updates.append(out)
        if k in corrections:
            check_trace(h,sample,corrections[k]['before'])
            sample=read_sample(r,h,2,k);metric(sample,2,k);check_trace(h,sample,corrections[k]['after'])
    final=read_sample(r,h,3,total);metric(final,3,total);check_trace(h,final,trace['solveEnds'][0]['final'])
    need(final['recorded'],'missing final record');final_r=residual(h,s,final['p'],final['exact'])
    hypothetical,probe=read_update(r,h,s,final,total,True)
    probe_r=residual(h,hypothetical,final['p'],final['exact'])
    need(r.u8()==3 and r.string()==trace['solveEnds'][0]['path'] and r.flag(),'terminal restore record')
    restored=read_state(r,n);need(state_equal(s,restored),'terminal state not restored')
    after=read_sample(r,h,4,total);need(state_equal(final,after),'terminal pressure/flow not restored')
    need(r.u8()==255 and r.f.read()==b'','observer trailer')
    if live:
        need(initial_mismatch==mismatch(h,s)==0 and all(x['representationMismatchBefore']==x['representationMismatchAfter']==0 for x in updates+[probe]),'live update representation')
        need(all(math.isfinite(x[k]) for x in (initial_r,final_r,probe_r) for k in ('rmsPa','maxPa')),'nonfinite live residual')
    if capture is not None:capture.update(header=h,state=restored,sample=after)
    return dict(runId=h['runId'],solver=h['solver'],sweeps=total,samples=samples,updates=updates,terminalProbe=probe,
        initialRepresentationMismatch=initial_mismatch,finalRepresentationMismatch=mismatch(h,s),
        initialResidual=initial_r,finalResidual=final_r,terminalHypotheticalResidual=probe_r,
        peakPressurePa=max(x['maxPressurePa'] for x in samples),peakExactQ=max(x['maxExactQ'] for x in samples),peakWorkingQ=max(x['maxWorkingQ'] for x in samples))


def inspect_observed_export(path,expected=None):
    metrics=inspect_export(path,expected=expected);observations=[]
    with zipfile.ZipFile(path) as z:
        for item in metrics['arms']:
            rid=item['runId'];pre=rid+'/'
            name=pre+'result/b03b-observation.bin';need(z.getinfo(name).file_size<=CAP,'observer file cap')
            obs=inspect_observation(z.read(name),jread(z,pre+'launcher.json'),jread(z,pre+'result/matrix-trace.json'))
            need(obs['runId']==rid and obs['solver']==item['solver'] and obs['sweeps']==item['sweeps'],'observation arm binding')
            observations.append(obs)
    return dict(status='OBSERVATIONS_ONLY',candidateAuthorized=False,baseline=metrics,observations=observations)


def inspect_observed_bundle(path):
    with zipfile.ZipFile(path) as z:
        check_files(z,jread(z,'manifest.json'));r=jread(z,'result.json')
        need((r['status']=='OBSERVATIONS_COLLECTED' or (r['status']=='MANUFACTURED_COLLECTED' and r.get('manufacturedChoke') is True)) and r['candidate']=='NOT_RUN' and r['observeChoke'] is True and r['sourceUnchanged'] is True,'bundle incomplete')
        before=jread(z,'before/source.json');need(before==jread(z,'after/source.json'),'source snapshots differ')
        for stage in ('before','after'):
            for name,key in [('staged.diff','stagedSha256'),('unstaged.diff','unstagedSha256'),('untracked.z','untrackedPathsSha256')]:
                need(sha(z.read(stage+'/'+name))==before[key],'snapshot digest mismatch')
        copied=jread(z,'build-source-blobs.json')
        wanted={p:v for p,v in before['expectedBlobs'].items() if p.startswith(('1.6/Source/','1.7/Source/')) and not p.endswith('1.6/Source/AtmosphereOverhaul/AtmosphereOverhaul.csproj')}
        need(copied==wanted,'staged build source identity')
        m=inspect_observed_export(io.BytesIO(z.read('runtime.zip')),expected=r)
        need(m==jread(z,'observation-metrics.json'),'observation metrics mismatch')
        for arm in m['observations']:
            need(arm==jread(z,f"{arm['solver']}-{arm['sweeps']}-observation.json"),'per-arm summary mismatch')
        return m


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('archive',type=Path);a.add_argument('--runtime-only',action='store_true');args=a.parse_args()
    print(json.dumps((inspect_observed_export if args.runtime_only else inspect_observed_bundle)(args.archive),indent=2,allow_nan=False))
