import copy
import unittest
from inspect_b06_r10_candidate import passive, quality, support, REGIONS, REGIONAL_LIMITS, REFERENCE_LIMITS, PHYSICAL_LIMITS, SELECTED


def sample():
    return dict(portCells=[2578,2585],open=[1,1],components=[0,0],order=[0,1],counts=[2],starts=[0],offsets=[0],portIds=[9,10],skyCount=0,fanCount=0,nozzleCount=0,f0=[.2,-.2],packedY=[1.,-1.,-1.,1.],recordedPressure=[1.,0.],recordedFlow=[1.2,-1.2],exactFlow=[1.2,-1.2])

def refs():
    return [dict(solve=i,terminal={'reference':{k:v/2 for k,v in REFERENCE_LIMITS.items()}},regional={k:{'rms':v/2} for k,v in REGIONAL_LIMITS.items()}) for i in SELECTED]

class R10Candidate(unittest.TestCase):
    def test_passive_inertia(self): passive(sample())
    def test_unbalanced_intercept(self):
        s=sample();s['f0'][1]=0
        with self.assertRaises(ValueError):passive(s)
    def test_wrong_port(self):
        s=sample();s['portCells'][0]=2577
        with self.assertRaises(ValueError):passive(s)
    def test_active_source(self):
        for key in ('skyCount','fanCount','nozzleCount'):
            s=sample();s[key]=1
            with self.assertRaises(ValueError):passive(s)
    def test_incorrect_record(self):
        s=sample();s['exactFlow']=[0.,0.]
        with self.assertRaises(ValueError):passive(s)
    def test_unbalanced_y(self):
        s=sample();s['packedY'][3]=2.
        with self.assertRaises(ValueError):passive(s)
    def test_quality_pass(self): self.assertTrue(quality(refs(),PHYSICAL_LIMITS)['allScreensPass'])
    def test_region_gate_separate(self):
        r=refs();r[2]['regional']['A']['rms']=2*REGIONAL_LIMITS['A'];q=quality(r,PHYSICAL_LIMITS)
        self.assertFalse(q['regionalWithinGate']);self.assertTrue(q['referenceWithinGate']);self.assertFalse(q['allScreensPass'])
    def test_direct_gate_separate(self):
        r=refs();r[0]['terminal']['reference']['control_error_max_pa']=91.;q=quality(r,PHYSICAL_LIMITS)
        self.assertFalse(q['referenceWithinGate']);self.assertTrue(q['regionalWithinGate'])
    def test_trajectory_gate_separate(self):
        m=dict(PHYSICAL_LIMITS,minTempC=16.99);q=quality(refs(),m);self.assertFalse(q['physicalWithinScreen']);self.assertTrue(q['referenceWithinGate'])
    def test_sample_coverage(self):
        with self.assertRaises(ValueError):quality(refs()[:2],PHYSICAL_LIMITS)
    def test_missing_support(self):
        with self.assertRaises(ValueError):support(dict(groups=[{'cells':REGIONS['ductRoom']}],atmosphericGroups=[],portGroup=[0,-1]))
    def test_regions(self): self.assertEqual([len(x) for x in REGIONS.values()],[35,144,144,9])


    def aggregate_sample(self):
        aux=[6*250+18,6*250+24]+[z*250+x for z in (7,17) for x in range(15,28)]+[z*250+x for z in range(8,17) for x in range(14,29)]
        large=REGIONS['A']+REGIONS['B']+REGIONS['corridor']
        return dict(groups=[{'cells':REGIONS['ductRoom']}],portGroup=[0,-1],
            atmosphericGroups=[{'enclosure':1,'cells':aux},{'enclosure':2,'cells':large}],
            coarseGroups=[REGIONS['ductRoom'],aux,REGIONS['A'],REGIONS['B']]+[[c] for c in REGIONS['corridor']])

    def test_aggregate_support(self):
        self.assertEqual(support(self.aggregate_sample(),True),495)

    def test_aggregate_protocol_separation(self):
        s=self.aggregate_sample()
        with self.assertRaises(ValueError):support(s)
        del s['coarseGroups']
        self.assertEqual(support(s),495)
        with self.assertRaises(ValueError):support(s,True)

    def test_aggregate_duplicate(self):
        s=self.aggregate_sample()
        s['coarseGroups'][-1]=s['coarseGroups'][-2]
        with self.assertRaises(ValueError):support(s,True)

    def test_aggregate_merged_corridor(self):
        s=self.aggregate_sample()
        s['coarseGroups']=s['coarseGroups'][:4]+[REGIONS['corridor']]
        with self.assertRaises(ValueError):support(s,True)

    def test_aggregate_crossing(self):
        s=self.aggregate_sample()
        s['coarseGroups'][2]=list(s['coarseGroups'][2])
        s['coarseGroups'][2][0]=REGIONS['B'][0]
        with self.assertRaises(ValueError):support(s,True)

    def test_native_partition_passage(self):
        from inspect_b06_r10_candidate import native_aggregate_partition
        w=9; x=[0.]*81; z=[0.]*81
        left=[20,21,29,30]; right=[24,25,33,34]
        # 2x2 lobes joined by two horizontal passage cells at 31 and 32.
        cells=left+right+[31,32]
        for c in cells:
            if c+1 in cells: x[c]=1.
            if c+w in cells: z[c]=1.
        self.assertEqual(sorted(map(tuple,native_aggregate_partition(dict(width=w,x=x,z=z),cells))),
                         sorted(map(tuple,[left,right,[31],[32]])))


class AffineTemporalAdmission(unittest.TestCase):
    def setUp(self):
        self.launch = dict(operation='run', fixture='C', scenario='R10', solver='RhsOnly',
            profile='Off', geometryVersion=1, gameVersion='1.7.5028 rev893', warmup=0,
            measure=40, roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1,
            ductPressurePa=200, lobePressureDifferencePa=200, matrixTrace=False,
            fanSchedule=None, ventSchedule=None, doorSchedule=None, grillePort=None,
            grilleSchedule=None, ductSchedule=None,
            baseSaveSha256='66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d',
            temporalProbe=True, b05Affine=True, b06R10Affine=True, b06R10Aggregate=True, assemblyMvid='test')
        self.run=dict(temporalProbe=True,b05Affine=True,b06R10Affine=True,b06R10Aggregate=True,
            solver='RhsOnly',scenario='R10',profile='Off',measurementTarget=40,warmupTarget=0,
            intervalTicks=6,pressureIterations=24,jacobiConfigured=False,assemblyMvid='test')

    def test_exact_request(self):
        from inspect_temporal import affine_temporal_request
        self.assertTrue(affine_temporal_request(self.run,self.launch))

    def test_missing_or_conflicting_request(self):
        from inspect_temporal import affine_temporal_request
        for key,value in dict(temporalProbe=False,b05Affine=False,b06R10Affine=False,b06R10Aggregate=False,
                scenario='R09',fixture='B',solver='Legacy',measure=10,geometryVersion=4,ductPressurePa=600,
                matrixTrace=True,fanSchedule='0:100',baseSaveSha256='bad',b06VentAffine='Closed',
                b05Jet=True,jacobiSweeps=23,stiffnessDivisor=128,assemblyMvid='other').items():
            with self.subTest(key=key):
                self.assertFalse(affine_temporal_request(self.run,dict(self.launch,**{key:value})))
        for key,value in dict(temporalProbe=False,b05Affine=False,b06R10Aggregate=False,
                measurementTarget=10,pressureIterations=23,intervalTicks=3,jacobiConfigured=True,
                assemblyMvid='other').items():
            with self.subTest(run=key):
                self.assertFalse(affine_temporal_request(dict(self.run,**{key:value}),self.launch))
