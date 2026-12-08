"""Synthetic wire, scalar branch, reset, rollback and corruption controls."""
import io
import struct
import unittest
from array import array
from inspect_b03b_observation import (SAVE, FIELDS, f32, inspect_observation, replay,
                                      mismatch, state_equal)


def fixture():
    n=25
    h=dict(n=n,width=5,height=5,encStamp=4,airStamp=4,h=1.,dt=f32(.2),toPa=1.,k=1.,ambient=100000.,discharge=f32(.42),pa=1.,fq=1.,ports=[6,7],
           Y=array('d',[1.,-1.,-1.,1.]),F0=array('d',[0.,0.]),mask=array('f',[1.])*n,
           roof=array('f',[1.])*n,enc=array('i',[0])*n,holes=bytearray(n),alpha=array('f',[1.])*n,pn=array('f',[0.])*n,
           bx=array('f',[0.])*n,bz=array('f',[0.])*n,bs=array('f',[0.])*n)
    h['enc'][6]=h['enc'][7]=1;h['bx'][6]=1.;h['bs'][6]=.25;h['holes'][6]=1
    s=dict(stamp=4,any=False,active=True,faces=array('i',[12]),holes=array('i',[6]),
           X=array('f',h['bx']),Z=array('f',h['bz']),beta=array('f',h['bs']),rhs=array('f',[0.])*n,
           mx=array('f',[1.])*n,mz=array('f',[1.])*n,ms=array('f',[1.])*n)
    return h,s


class Writer:
    def __init__(self):self.b=io.BytesIO()
    def i(self,*v):self.b.write(struct.pack('<'+'i'*len(v),*v))
    def f(self,*v):self.b.write(struct.pack('<'+'f'*len(v),*v))
    def d(self,*v):self.b.write(struct.pack('<'+'d'*len(v),*v))
    def u(self,*v):self.b.write(bytes(v))
    def text(self,s):self.u(len(s));self.b.write(s.encode('ascii'))
    def ints(self,a):self.i(len(a),*a)
    def state(self,s):
        self.i(s['stamp']);self.u(s['any'],s['active']);self.ints(s['faces']);self.ints(s['holes'])
        for k in FIELDS:self.f(*s[k])


def wire(solver='Legacy',sweeps=24,*,bad=None):
    h,s=fixture();w=Writer();n=h['n'];p=array('f',[0.])*n;p[6]=2;p[7]=-2
    vel=[0.]*n;temp=[20.]*n;mid='12345678-1234-1234-1234-123456789abc';rid='20261208_070400_858_315bb23cf18848aab5d804ad0b9864f2'
    path=('PackedSor' if sweeps==24 else 'Jacobi') if solver=='Legacy' else ('CoupledCoarseSor' if sweeps==24 else 'CoupledCoarseJacobi')
    w.i(0x42303342,1);w.text(mid);w.text(rid);w.text(solver);w.i(5,5,sweeps,4,4)
    w.f(*(h[k] for k in ('h','dt','toPa','k','ambient','discharge')));w.d(h['pa'],h['fq']);w.i(*h['ports']);w.d(*h['Y']);w.d(*h['F0'])
    w.f(*h['mask']);w.f(*h['roof']);w.ints(h['enc']);w.u(*h['holes'])
    for k in ('alpha','pn','bx','bz','bs'):w.f(*h[k])
    w.state(s);corrections=[]
    def sample(stage,sweep,recorded=False):
        w.u(1);w.i(stage,sweep);w.f(*p);w.d(4.,-4. if bad!='affine' or stage!=0 else 0.);w.d(4.,-4.);w.u(recorded)
        w.d(*( [4.,-4.] if recorded else [0.,0.]));w.d(*([2.,-2.] if recorded else [0.,0.]))
        return dict(portPressureUnits=[2.,-2.],exactFlow=[4.,-4.],workingFlow=[4.,-4.],recorded=recorded,recordedFlow=[4.,-4.] if recorded else [0.,0.],recordedPressureUnits=[2.,-2.] if recorded else [0.,0.])
    def update(k,terminal):
        w.u(2);w.i(k);w.u(terminal);w.f(*p);w.f(*vel);w.f(*vel);w.f(*temp);w.state(s);w.f(0.)
        if bad=='update' and k==4:
            s['rhs'][6]=1.;w.state(s);s['rhs'][6]=0.
        else:w.state(s)
    sample(0,0)
    for k in range(1,sweeps+1):
        before=sample(1,k if bad!='cadence' or k!=4 else 5)
        if solver=='Legacy' and (k%4==0 or k==sweeps):update(k,False)
        if k in (8,16,sweeps):
            after=sample(2,k)
            corrections.append(dict(sweep=k,ports=[dict(x=1,z=1),dict(x=2,z=1)],paPerUnit=1.,fPerQ=1.,Y=[[1.,-1.],[-1.,1.]],F0=[0.,0.],before=before,after=after))
    final=sample(3,sweeps,True);update(sweeps,True);w.u(3);w.text(path);w.u(bad!='restore');w.state(s);sample(4,sweeps,True);w.u(255)
    data=w.b.getvalue()
    launch=dict(b03bObserve=True,baseSaveSha256=SAVE,solver=solver,assemblyMvid=mid)
    trace=dict(width=5,height=5,assemblyMvid=mid,corrections=corrections,solveEnds=[dict(sweeps=sweeps,path=path,final=final)])
    return data,launch,trace


class TestObservation(unittest.TestCase):
    def test_wire_controls(self):
        for solver in ('Legacy','CoupledCoarse'):
            for sweeps in (23,24):
                with self.subTest(solver=solver,sweeps=sweeps):
                    obs=inspect_observation(*wire(solver,sweeps));self.assertEqual(len(obs['samples']),sweeps+5)
                    self.assertEqual(len(obs['updates']),6 if solver=='Legacy' else 0)
                    self.assertEqual(obs['terminalProbe']['multiplierDrift'],0.)
                    self.assertEqual(obs['peakPressurePa'],2.);self.assertEqual(obs['peakExactQ'],4.)
    def test_face_and_sky(self):
        h,s=fixture();p=[0.]*25;p[6]=30000.;vx=[2.]*25;vz=[0.]*25;t=[20.]*25
        out,change,reset=replay(h,s,p,vx,vz,t)
        # Direct scalar equation in real arithmetic, compared to binary32 result.
        g=130000* (1.4/(287*293.15))**.5 * .5787
        face=.42*g*.2/1.2/(30000+2);sky=.42*g*.2*.2/1.2/(30000*.25)
        self.assertAlmostEqual(out['mx'][6],face,places=9);self.assertAlmostEqual(out['ms'][6],sky,places=9)
        self.assertEqual(out['X'][6],out['mx'][6]);self.assertEqual(out['beta'][6],f32(.25*out['ms'][6]))
        self.assertAlmostEqual(out['rhs'][6],2*(1-face),places=6);self.assertEqual(out['rhs'][6],-out['rhs'][7]);self.assertTrue(out['any']);self.assertFalse(reset);self.assertGreater(change,.99)
        self.assertEqual(mismatch(h,out),0)
    def test_reset_exposes_stale_row(self):
        h,s=fixture();s['stamp']=3;s['mx'][6]=.5;s['X'][6]=.5;s['any']=True
        out,change,reset=replay(h,s,[0.]*25,[0.]*25,[0.]*25,[20.]*25)
        self.assertTrue(reset);self.assertEqual(change,0.);self.assertEqual(out['mx'][6],1.);self.assertEqual(out['X'][6],.5)
        self.assertEqual(mismatch(h,s),0);self.assertEqual(mismatch(h,out),1)
    def test_reset_reconciles_removed_face_and_sky(self):
        h,s=fixture();h['resetVersion']=2;h['enc'][6]=h['enc'][7]=0;h['holes'][6]=0
        s.update(stamp=3,any=True);s['mx'][6]=s['ms'][6]=.25;s['X'][6]=.25;s['beta'][6]=.0625
        s['rhs'][6]=1.5;s['rhs'][7]=-1.5
        out,change,reset=replay(h,s,[0.]*25,[2.]*25,[0.]*25,[20.]*25)
        self.assertTrue(reset);self.assertEqual(change,3.);self.assertFalse(out['any'])
        self.assertEqual(list(out['faces']),[]);self.assertEqual(list(out['holes']),[])
        self.assertEqual(mismatch(h,out),0);self.assertEqual(out['rhs'][6],0.);self.assertEqual(out['rhs'][7],0.)
    def test_reset_overlapping_signed_faces(self):
        h,s=fixture();h['resetVersion']=2;h['bz'][6]=1.;s['stamp']=3;s['any']=True
        s['mx'][6]=.25;s['X'][6]=.25;s['mz'][6]=.5;s['Z'][6]=.5
        s['rhs'][6]=-.5;s['rhs'][7]=-1.5;s['rhs'][11]=2.
        out,change,_=replay(h,s,[0.]*25,[2.]*25,[-4.]*25,[20.]*25)
        self.assertEqual(mismatch(h,out),0);self.assertEqual(change,3.)
        self.assertEqual([out['rhs'][i] for i in (6,7,11)],[0.,0.,0.])
    def test_reset_boundary_and_rechoke(self):
        h,s=fixture();h['resetVersion']=2;h['bx'][8]=1.;s['stamp']=3;s['mx'][8]=s['X'][8]=.5;s['any']=True
        s['rhs'][8]=1.;s['rhs'][9]=7.
        p=[0.]*25;p[6]=30000.
        out,change,_=replay(h,s,p,[2.]*25,[0.]*25,[20.]*25)
        self.assertEqual(out['rhs'][8],0.);self.assertEqual(out['rhs'][9],7.)
        self.assertLess(out['mx'][6],1.);self.assertGreaterEqual(change,1.);self.assertEqual(mismatch(h,out),0)
    def test_unit_reset_is_noop(self):
        h,s=fixture();h['resetVersion']=2;s['stamp']=3
        out,change,reset=replay(h,s,[0.]*25,[2.]*25,[0.]*25,[20.]*25)
        self.assertTrue(reset);self.assertEqual(change,0.)
        for key in FIELDS:self.assertEqual(out[key].tobytes(),s[key].tobytes())
    def test_recovery(self):
        h,s=fixture();s['mx'][6]=.2;s['X'][6]=f32(.2);s['any']=True
        out,change,reset=replay(h,s,[0.]*25,[0.]*25,[0.]*25,[20.]*25)
        self.assertEqual(out['mx'][6],f32(.4));self.assertEqual(out['X'][6],f32(.4));self.assertEqual(change,1.)
    def test_reject_update(self):
        with self.assertRaisesRegex(ValueError,'replay mismatch'):inspect_observation(*wire(bad='update'))
    def test_reject_affine(self):
        with self.assertRaisesRegex(ValueError,'affine'):inspect_observation(*wire(bad='affine'))
    def test_reject_cadence(self):
        with self.assertRaisesRegex(ValueError,'cadence'):inspect_observation(*wire(bad='cadence'))
    def test_reject_restore(self):
        with self.assertRaisesRegex(ValueError,'restore'):inspect_observation(*wire(bad='restore'))
    def test_truncate(self):
        data,launch,trace=wire()
        with self.assertRaises(ValueError):inspect_observation(data[:-2],launch,trace)
    def test_extra(self):
        data,launch,trace=wire()
        with self.assertRaisesRegex(ValueError,'trailer'):inspect_observation(data+b'x',launch,trace)
    def test_signed_zero_identity(self):
        self.assertFalse(state_equal({'p':array('f',[0.])},{'p':array('f',[-0.])}))


if __name__=='__main__':unittest.main()
