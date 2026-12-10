import copy
import unittest
from inspect_b06_vent_candidate import ARMS, BATH, B, VENT, rect, opened, support, request, quality, SELECTED, REFERENCE_LIMITS, PHYSICAL_LIMITS, PROJECTED_LIMIT, SAVE, refined_support, coverage, LONG_SELECTED, LONG_STAGES, fan_long_report

class TestVentCandidate(unittest.TestCase):
    def snapshot(self,is_open):
        # An unrelated, disjoint synthetic 163-cell region. Full-row closure is
        # tested by the existing B04 helper on actual runtime snapshots.
        groups=[dict(component=3,cells=sorted(rect(92,98,7,11))),dict(component=5,cells=sorted(rect(92,98,17,21))),dict(component=6,cells=sorted(B|BATH|{VENT} if is_open else B))]
        atm=[dict(enclosure=1,cells=list(range(12510,12673)))]
        if not is_open:atm.append(dict(enclosure=4,cells=sorted(BATH)))
        return dict(portCells=[2346,2355,4846,7346],portGroup=[0,-1,1,2],groups=groups,atmosphericGroups=atm)
    def test_closed_open(self):
        self.assertEqual(support(self.snapshot(False),False),263)
        self.assertEqual(support(self.snapshot(True),True),264)
    def test_transition_boundary(self):
        self.assertEqual([opened('Cycle',i) for i in (0,1,10,11,30,31,40)],[False,False,False,True,True,False,False])
        self.assertTrue(all(opened('Open',i) for i in range(41)))
        self.assertFalse(any(opened('FanRamp',i) for i in range(41)))
        with self.assertRaises(ValueError):opened('Cycle',41)
    def test_stale_partition(self):
        with self.assertRaises(ValueError):support(self.snapshot(False),True)
        with self.assertRaises(ValueError):support(self.snapshot(True),False)
    def test_overlap(self):
        s=self.snapshot(False);s['atmosphericGroups'][0]['cells'][0]=2346
        with self.assertRaises(ValueError):support(s,False)
    def test_wrong_port_assignment(self):
        s=self.snapshot(True);s['portGroup'][0]=2
        with self.assertRaises(ValueError):support(s,True)
    def test_support_wrong_cell(self):
        s=self.snapshot(True);s['groups'][2]['cells'][0]=9000
        with self.assertRaises(ValueError):support(s,True)
    def test_bath_not_independent_when_open(self):
        s=self.snapshot(True);s['atmosphericGroups'].append(dict(enclosure=4,cells=sorted(BATH)))
        with self.assertRaises(ValueError):support(s,True)
    def request_data(self,arm):
        v,f=ARMS[arm];n,_,_=coverage(arm)
        l=dict(operation='run',fixture='B',scenario='Default',solver='RhsOnly',profile='Off',gameVersion='1.7.5028 rev893',geometryVersion=4,warmup=0,measure=n,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=200,lobePressureDifferencePa=200,matrixTrace=False,b06VentAffine=arm,ventSchedule=v,fanSchedule=f,doorSchedule='0:0',grillePort='insideA',grilleSchedule='0:1',ductSchedule='0:1',baseSaveSha256=SAVE,assemblyMvid='abc')
        r=dict(status='completed',reason='target_reached',solver='RhsOnly',scenario='Default',profile='Off',b06VentAffine=arm,warmupTarget=0,warmupCompleted=0,measurementTarget=n,measurementCompleted=n,pressureIterations=24,jacobiConfigured=False,assemblyMvid='abc')
        return l,r
    def test_request(self):
        for arm in ARMS:request(*self.request_data(arm),arm)
    def test_request_negative(self):
        for key,value in [('baseSaveSha256','wrong'),('ventSchedule','0:0'),('fanSchedule','0:100'),('b06VentAffine','Closed'),('matrixTrace',True),('temporalProbe',True),('measure',39),('solver','Legacy')]:
            l,r=self.request_data('Open');l[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):request(l,r,'Open')
    def test_quality(self):
        refs=[dict(solve=i,reference={k:v/2 for k,v in REFERENCE_LIMITS.items()},projected=[0.,0.,0.]) for i in SELECTED];m=dict(PHYSICAL_LIMITS)
        self.assertTrue(quality(refs,m)['allScreensPass'])
        m['minTempC']=16.99;self.assertFalse(quality(refs,m)['physicalWithinScreen']);self.assertTrue(quality(refs,m)['referenceWithinGate'])
        refs[0]['projected'][0]=PROJECTED_LIMIT*2;self.assertFalse(quality(refs,m)['projectedWithinGate'])
        refs[0]['reference']['control_error_max_pa']=17;self.assertFalse(quality(refs,m)['referenceWithinGate'])
    def test_missing_sample(self):
        with self.assertRaises(ValueError):quality([],dict(PHYSICAL_LIMITS))

    def test_refined_open_and_closed(self):
        s=self.snapshot(True)
        s['coarseGroups']=[g['cells'] for g in s['groups'][:2]]+[sorted(BATH),sorted(B),[VENT]]+[g['cells'] for g in s['atmosphericGroups']]
        self.assertEqual(refined_support(s,True),6)
        closed=self.snapshot(False);closed['coarseGroups']=[g['cells'] for g in closed['groups']+closed['atmosphericGroups']]
        self.assertEqual(refined_support(closed,False),5)
        for key in ('OpenAggregate','CycleAggregate'):
            request(*self.request_data(key),key)
        self.assertEqual([opened('CycleAggregate',i) for i in (1,10,11,30,31,40)],[False,False,True,True,False,False])
    def test_refined_invalid(self):
        s=self.snapshot(True)
        good=[g['cells'] for g in s['groups'][:2]]+[sorted(BATH),sorted(B),[VENT]]+[g['cells'] for g in s['atmosphericGroups']]
        for trial in (good[:2]+[sorted(BATH|B|{VENT})]+good[-1:],good[:2]+[sorted(BATH),sorted(B),[7346]]+good[-1:],good[:2]+[sorted(BATH)[:-1],sorted(B),[VENT]]+good[-1:],good[:2]+[sorted(BATH)+[VENT],sorted(B),[VENT]]+good[-1:],good[1:2]+good[:1]+good[2:]):
            s['coarseGroups']=trial
            with self.assertRaises(ValueError):refined_support(s,True)

    def test_long_request_and_samples(self):
        self.assertEqual(coverage('FanLong'),(350,LONG_SELECTED,'b06-vent-v3-fan-long'))
        self.assertEqual(LONG_SELECTED,(1,50,51,100,101,150,151,250,251,350))
        self.assertFalse(opened('FanLong',350))
        with self.assertRaises(ValueError):opened('FanLong',351)
        for key,val in [('measure',40),('fanSchedule',ARMS['FanRamp'][1]),('ventSchedule','0:1')]:
            l,r=self.request_data('FanLong');l[key]=val
            with self.assertRaises(ValueError):request(l,r,'FanLong')
        l,r=self.request_data('Closed');l['measure']=350
        with self.assertRaises(ValueError):request(l,r,'Closed')
        refs=[dict(solve=i,reference={k:v/2 for k,v in REFERENCE_LIMITS.items()},projected=[0.,0.,0.]) for i in LONG_SELECTED]
        self.assertTrue(quality(refs,dict(PHYSICAL_LIMITS),LONG_SELECTED)['allScreensPass'])
        with self.assertRaises(ValueError):quality(refs[:-1],dict(PHYSICAL_LIMITS),LONG_SELECTED)

    def test_long_fan_response(self):
        fans=[];tr=[];flows=[]
        for i in range(351):
            c=next((c for a,b,c in LONG_STAGES if a<i<=b),0)
            fans.append(dict(cycle=i,gameTick=i*26,commandPercent=c,sampledSpeed=c/100,spinFraction=c/100,fanHeadPa=c*c/30,fanWatts=10 if c else 0,fanFlowM3s=-.02 if c else 0,chainStandardFlow=-.03))
            for r in ('ductRoom','A','B','bathroom'):
                tr.append(dict(cycle=i,gameTick=i*26,region=r,meanGaugePa=-c,minGaugePa=-c,maxGaugePa=-c,maxWindMps=.1,minTempC=19,maxTempC=21))
            for p,cell in {'inside':2346,'outside':2355,'insideA':4846,'insideB':7346}.items():flows.append(dict(cycle=i,gameTick=i*26,port=p,x=cell%250,z=cell//250,standardVolumeFlow=-.03))
        self.assertTrue(fan_long_report(fans,tr,flows)['fanResponseWithinGate'])
        fans[50]['gameTick']+=1
        with self.assertRaisesRegex(ValueError,'clocks'):fan_long_report(fans,tr,flows)
        fans[50]['gameTick']-=1
        flows[-1]['x']+=250;flows[-1]['z']-=1
        with self.assertRaisesRegex(ValueError,'label/cell'):fan_long_report(fans,tr,flows)
        flows[-1]['x']-=250;flows[-1]['z']+=1
        tr[-1]['maxWindMps']=float('nan')
        with self.assertRaisesRegex(ValueError,'nonfinite'):fan_long_report(fans,tr,flows)
        tr[-1]['maxWindMps']=.1
        fans[350]['spinFraction']=.02
        self.assertFalse(fan_long_report(fans,tr,flows)['fanResponseWithinGate'])
        fans[51]['commandPercent']=0
        with self.assertRaises(ValueError):fan_long_report(fans,tr,flows)
