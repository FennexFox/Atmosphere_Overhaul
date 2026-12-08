"""Independent binary32 Jacobi replay, not a native solver or transport approval."""
from array import array
from inspect_b03b_observation import Reader, f32
from inspect_b03b_baseline import need, sha

WEIGHT = f32(2/3)
# 0024 accepted original candidate payloads, excluding only MVID/runId.
CONTROL = {
    (24,False): 'd048a86cfb760ad35256116b5f7eb2158f48850ee97a34c6f17bbc46434d6630',
    (24,True): '6df42372437ccd1f7d0a4077c719ee196f1bb91c620ca79bac0939ce5d4b0fc3',
    (23,False): '8a2da65822c61f915d1efda8cf0d5c1c29337424509f976124f6a5487d15bccd',
    (23,True): '9fc9d7d87ab1259a569f7b564a5f7876c93231dbd4368038c1e8e0b6621a9ec1',
}

def weight_identity(h,proof,launch,sweeps,*,allow_transport=False):
    requested=launch.get('b03bWeightedJacobi',False)
    need(type(requested) is bool,'weighted launch flag')
    need(('jacobiWeight' in h)==requested and ('jacobiWeight' in proof)==requested,'weighted wire/JSON/request identity')
    if requested:
        need(sweeps==23 and h['jacobiWeight']==proof['jacobiWeight']==WEIGHT and (not launch.get('b03bTransport') or (allow_transport and launch.get('b03bTransport') is True and launch.get('dynamicPortCoarse') is True))
             and launch.get('dynamicPortFault','None')=='None','weighted candidate configuration')
    return requested

def canonical_control(data,rid,mid,key):
    r=Reader(data);need(r.i32()==0x42303344 and r.i32()==2,'historical control wire')
    need(r.string().lower()==mid.lower() and r.string()==rid,'historical control identity')
    digest=sha(data[:8]+data[r.f.tell():]);need(digest==CONTROL[key],'0024 bitwise control mismatch')
    return digest

class Replay:
    # All arithmetic stores below round to binary32. The validated direct
    # block/coarse outputs are then applied, after checking their *input* rows
    # against this independent full-field replay. No NumPy dependency.
    def __init__(self,h,s,p,weight):
        self.h=h;self.p=array('f',p);self.weight=weight;w=h['width'];ports=set(h['ports'])
        self.rows=[];self.blocked=[]
        for z in range(1,h['height']-1):
            for x in range(1,w-1):
                c=z*w+x
                if c in ports:continue
                if h['mask'][c]<=0:self.blocked.append(c);continue
                a,b,d,e=s['X'][c-1],s['X'][c],s['Z'][c-w],s['Z'][c]
                diag=f32(f32(f32(f32(f32(a+b)+d)+e)+h['alpha'][c])+s['beta'][c])
                need(diag>0,'weighted row diagonal')
                base=f32(s['rhs'][c]+f32(h['alpha'][c]*h['pn'][c]))
                self.rows.append((c,a,b,d,e,diag,base))

    def smooth(self):
        read=self.p;write=array('f',read);w=self.h['width'];weight=self.weight
        for c in self.blocked:write[c]=0.
        for c,a,b,d,e,diag,base in self.rows:
            target=f32(f32(f32(f32(f32(base+f32(read[c-1]*a))+f32(read[c+1]*b))+f32(read[c-w]*d))+f32(read[c+w]*e))/diag)
            write[c]=target if weight==1 else f32(read[c]+f32(weight*f32(target-read[c])))
        self.p=write

    def neighbours(self,c):
        w=self.h['width'];return [self.p[c-1],self.p[c+1],self.p[c-w],self.p[c+w]]

    def port(self,frame):
        ports=sorted(self.h['ports']);need([self.p[c] for c in ports]==list(map(f32,frame['before'])),'weighted port pre-store')
        need([x for c in ports for x in self.neighbours(c)]==list(map(f32,frame['neighbours'])),'weighted port neighbour replay')
        for c,v in zip(ports,frame['after']):self.p[c]=f32(v)

    def coarse(self,frame):
        for r in frame['rows']:
            c=r[0];need(self.p[c]==f32(r[11]) and self.neighbours(c)==list(map(f32,r[13:17])),'weighted coarse input replay')
        for r in frame['rows']:self.p[r[0]]=f32(r[12])

    def boundary(self,p):
        need(self.p.tobytes()==p.tobytes(),'weighted full pressure boundary mismatch')
