"""Independent synthetic guards for the deliberately incomplete live projection."""
import copy
import json
import unittest
from array import array
from inspect_b03b_live import validate_request, validate_markers, inspect_rejected_prefix, pressure_initialization, check_normalized_initial
from inspect_b03b_observation import SAVE, inspect_observation, replay, f32
from test_b03b_observation import fixture, Writer

MID='12345678-1234-1234-1234-123456789abc'
RID='20261208_070400_858_315bb23cf18848aab5d804ad0b9864f2'

def request(solver='Legacy',sweeps=24):
    l=dict(b03bLive=True,b03bObserve=True,schema='ao.regression-launch.v1',operation='run',fixture='C',scenario='Default',profile='Off',measure=1,warmup=0,matrixTrace=True,gameVersion='1.7.5028 rev893',baseSaveSha256=SAVE,assemblyMvid=MID,assemblySha256='a'*64,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=1,lobePressureDifferencePa=1600,solver=solver,jacobiSweeps=23 if sweeps==23 else 0)
    r=dict(schema='ao.regression-window.v1',status='aborted',reason='simulation_failed',measurementCompleted=0,measurementTarget=1,warmupCompleted=0,warmupTarget=0,pressureIterations=sweeps,solver=solver,profile='Off',scenario='Default',jacobiConfigured=sweeps==23,assemblyMvid=MID)
    return l,r

def markers(sweeps=24):
    m=dict(seed=dict(ambientPa=2000,ductSeedPa=1,lobeDifferencePa=1600,nodeCount=2,nodePressureAbs=[2000,2000],nodeAmount=[.5,.5],zeroFlowHistory=True,unitThrottle=True),prepared=dict(ambientPa=2000,sameNetwork=True,zeroFlowHistory=True,unitThrottle=True),stop=dict(stage='afterMatrixTraceBeforeGradient',ambientPa=2000,sweeps=sweeps,recorded=True,transportAuthorized=False),quarantine=dict(expectedStop=True,hadPrepared=True,hadRecorded=True,noPendingDuctGas=True,clearedDucts=True,normalSynchronizationSkipped=True,completedCycle=False))
    for k,v in m.items():v.update(schema='ao.b03b-live-'+k+'.v1',runId=RID,assemblyMvid=MID)
    return m

def marker_reader(m):
    return lambda name:json.dumps(m[name.removeprefix('result/b03b-live-').removesuffix('.json')]).encode()


def wire(solver='Legacy',sweeps=24,*,bad=None,rejected=False):
    # Small manufactured binary; not claimed to match the full native fixture.
    h,s=fixture();n=h['n'];h.update(resetVersion=2,ambient=2000.,Y=array('d',[.01,-.01,-.01,.01]))
    p=array('f',[0.])*n;p[6]=2.;p[7]=-2.
    if bad=='pressure':p[8]=-1001.
    if bad=='flow':h['Y']=array('d',[1.,-1.,-1.,1.])
    q=h['Y'][0]*p[6]+h['Y'][1]*p[7]
    vel=[0.]*n;temp=[20.]*n;w=Writer()
    path=('PackedSor' if sweeps==24 else 'Jacobi') if solver=='Legacy' else ('CoupledCoarseSor' if sweeps==24 else 'CoupledCoarseJacobi')
    w.i(0x42303342,2);w.text(MID);w.text(RID);w.text(solver);w.i(5,5,sweeps,4,4)
    w.f(*(h[k] for k in ('h','dt','toPa','k','ambient','discharge')));w.d(h['pa'],h['fq']);w.i(*h['ports']);w.d(*h['Y']);w.d(*h['F0'])
    w.f(*h['mask']);w.f(*h['roof']);w.ints(h['enc']);w.u(*h['holes'])
    for k in ('alpha','pn','bx','bz','bs'):w.f(*h[k])
    if bad=='operator':s['X'][6]=.5
    w.state(s);corrections=[]
    def sample(stage,sweep,recorded=False):
        w.u(1);w.i(stage,sweep);w.f(*p);w.d(q,-q);w.d(q,-q);w.u(recorded)
        w.d(*( [q,-q] if recorded else [0.,0.]));w.d(*([2.,-2.] if recorded else [0.,0.]))
        return dict(portPressureUnits=[2.,-2.],exactFlow=[q,-q],workingFlow=[q,-q],recorded=recorded,recordedFlow=[q,-q] if recorded else [0.,0.],recordedPressureUnits=[2.,-2.] if recorded else [0.,0.])
    def update(k,terminal):
        nonlocal s
        w.u(2);w.i(k);w.u(terminal);w.f(*p);w.f(*vel);w.f(*vel);w.f(*temp);w.state(s)
        after,change,_=replay(h,s,p,vel,vel,temp);w.f(change);w.state(after)
        if not terminal:s=after
    sample(0,0)
    if rejected:
        p[6]=20.;p[7]=-20.;q=h['Y'][0]*p[6]+h['Y'][1]*p[7]
        sample(1,1);return w.b.getvalue(),request(solver,sweeps)[0],None
    for k in range(1,sweeps+1):
        before=sample(1,k)
        if solver=='Legacy' and (k%4==0 or k==sweeps):update(k,False)
        if k in (8,16,sweeps):
            after=sample(2,k);corrections.append(dict(sweep=k,ports=[dict(x=1,z=1),dict(x=2,z=1)],paPerUnit=1.,fPerQ=1.,Y=[list(h['Y'][:2]),list(h['Y'][2:])],F0=[0.,0.],before=before,after=after))
    final=sample(3,sweeps,True);update(sweeps,True);w.u(3);w.text(path);w.u(1);w.state(s);sample(4,sweeps,True);w.u(255)
    launch,_=request(solver,sweeps);trace=dict(width=5,height=5,assemblyMvid=MID,corrections=corrections,solveEnds=[dict(sweeps=sweeps,path=path,final=final)])
    return w.b.getvalue(),launch,trace

class TestLiveProjection(unittest.TestCase):
    def test_request_all_arms(self):
        for solver in ('Legacy','CoupledCoarse'):
            for sweeps in (23,24):self.assertEqual(validate_request(*request(solver,sweeps))[:2],(solver,sweeps))
    def test_completed_not_accepted(self):
        l,r=request();r.update(status='completed',measurementCompleted=1)
        with self.assertRaisesRegex(ValueError,'zero-cycle'):validate_request(l,r)
    def test_conflict(self):
        l,r=request();l['guardedPortBlock']=True
        with self.assertRaisesRegex(ValueError,'conflicting'):validate_request(l,r)
    def test_wrong_seed(self):
        l,r=request();l['lobePressureDifferencePa']=200
        with self.assertRaisesRegex(ValueError,'geometry/seeds'):validate_request(l,r)
    def test_markers(self):
        self.assertEqual(validate_markers(marker_reader(markers()),RID,MID,24),2)
    def test_node_reference(self):
        m=markers();m['seed']['nodePressureAbs'][0]=101325
        with self.assertRaisesRegex(ValueError,'initialization'):validate_markers(marker_reader(m),RID,MID,24)
    def test_transport_rejection(self):
        m=markers();m['stop']['transportAuthorized']=True
        with self.assertRaisesRegex(ValueError,'stop stage'):validate_markers(marker_reader(m),RID,MID,24)
    def test_unexpected_abort(self):
        m=markers();m['quarantine']['expectedStop']=False
        with self.assertRaisesRegex(ValueError,'quarantine'):validate_markers(marker_reader(m),RID,MID,24)
    def test_pending_gas(self):
        m=markers();m['quarantine']['noPendingDuctGas']=False
        with self.assertRaisesRegex(ValueError,'quarantine'):validate_markers(marker_reader(m),RID,MID,24)
    def test_binary_all_arms(self):
        for solver in ('Legacy','CoupledCoarse'):
            for sweeps in (23,24):self.assertEqual(inspect_observation(*wire(solver,sweeps))['peakExactQ'],.04)
    def test_binary_pressure(self):
        with self.assertRaisesRegex(ValueError,'live pressure guard'):inspect_observation(*wire(bad='pressure'))
    def test_binary_flow(self):
        with self.assertRaisesRegex(ValueError,'live flow guard'):inspect_observation(*wire(bad='flow'))
    def test_rejected_prefix_first_sweep(self):
        data,launch,_=wire(rejected=True)
        report=inspect_rejected_prefix(data,launch,RID,24)
        self.assertEqual(report['status'],'REJECTED_SAMPLE_DIAGNOSTIC_ONLY')
        self.assertEqual(report['samples'][-1]['reason'],'standard flow')
        self.assertEqual(report['samples'][-1]['sweep'],1)
        self.assertEqual(report['samples'][-1]['standardQ']['exact'],[.4,-.4])
        self.assertFalse(report['transportAuthorized'])
    def test_rejected_prefix_cannot_continue_past_guard(self):
        data,launch,_=wire(bad='flow')
        with self.assertRaisesRegex(ValueError,'continues past'):inspect_rejected_prefix(data,launch,RID,24)
    def test_rejected_prefix_wrong_identity(self):
        data,launch,_=wire(rejected=True)
        with self.assertRaisesRegex(ValueError,'identity'):inspect_rejected_prefix(data,launch,'wrong',24)
    def test_rejected_prefix_truncated(self):
        data,launch,_=wire(rejected=True)
        with self.assertRaisesRegex(ValueError,'truncated'):inspect_rejected_prefix(data[:-1],launch,RID,24)
    def test_rejected_prefix_never_passes_complete(self):
        data,launch,trace=wire(rejected=True)
        _,_,trace=wire()
        with self.assertRaisesRegex(ValueError,'live flow guard'):inspect_observation(data,launch,trace)
    def test_binary_operator(self):
        with self.assertRaisesRegex(ValueError,'live represented operator'):inspect_observation(*wire(bad='operator'))

    def test_codec_zero_round_trip(self):
        lo=f32(-303975);hi=f32(303975);span=f32(hi-lo)
        t=f32(f32(-lo)*f32(1/span));q=int(f32(t*65535))-32768
        self.assertEqual(q,-1)
        self.assertEqual(f32(f32(f32((q+32768)/65535)*span)+lo),-4.625)
    def test_normalized_marker_required(self):
        def missing(name):raise FileNotFoundError(name)
        self.assertIsNone(pressure_initialization(missing,RID,MID))
        with self.assertRaisesRegex(ValueError,'missing normalized'):pressure_initialization(missing,RID,MID,True)
    def test_normalized_marker_counts(self):
        m=dict(schema='ao.b03b-live-pressure-init.v1',runId=RID,assemblyMvid=MID,width=250,height=250,
            nonzeroSeedCells=323,zeroGaugeCells=62177,normalizedCells=57496,priorBackgroundMinPa=-13.90625,
            priorBackgroundMaxPa=0,verifiedStoredField=True)
        read=lambda _:json.dumps(m).encode()
        self.assertEqual(pressure_initialization(read,RID,MID,True),m)
        m['zeroGaugeCells']=62176
        with self.assertRaisesRegex(ValueError,'counts'):pressure_initialization(read,RID,MID,True)
    def test_normalized_initial_field(self):
        p=array('f',[0.])*62500
        for x0,z0,w,d,g in ((74,8,7,5,1.),(74,18,12,12,800.),(95,18,12,12,-800.)):
            for z in range(z0,z0+d):
                for x in range(x0,x0+w):p[z*250+x]=f32(g/12)
        h=dict(width=250,height=250,pa=12.,pn=array('f',p),mask=array('f',[1.])*62500)
        check_normalized_initial(h,p)
        p[2584]=f32(-4.625/12)
        with self.assertRaisesRegex(ValueError,'pressure differs at cell 2584'):check_normalized_initial(h,p)
        p[2584]=0.;h['pn'][2578]=0.
        with self.assertRaisesRegex(ValueError,'pn differs at cell 2578'):check_normalized_initial(h,p)

if __name__=='__main__':unittest.main()
