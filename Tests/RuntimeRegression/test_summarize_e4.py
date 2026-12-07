import copy
import unittest
from summarize_e4 import classify,timing,EVENTS,EXPECTED

class E4Tests(unittest.TestCase):
    def setUp(self):
        self.launch=dict(scenario='Default',fixture='C',solver='Legacy',profile='Off',e4Timing=True,
                         warmup=0,measure=100,matrixTrace=False,ductPressurePa=200,lobePressureDifferencePa=200,assemblyMvid='x')
        self.run=dict(assemblyMvid='x',mapId=0,pressureIterations=24,jacobiConfigured=False)
        self.data=dict(schema='ao.e4-timing.v1',runId='r',assemblyMvid='x',mapId=0,stopwatchFrequency=1000,
                       events=[dict(name=e,count=0,ticks=0,maxTicks=0,threadBytes=0) for e in EVENTS])
        self.data['events'][0].update(count=100,ticks=1000,maxTicks=10,threadBytes=200)
    def test_plan(self): self.assertEqual(sum(EXPECTED.values()),19)
    def test_legacy(self):
        self.assertEqual(classify(self.launch),('RuntimeC','Legacy'))
        self.assertEqual(timing(self.launch,self.run,self.data,'r','RuntimeC','Legacy')['Solve']['msPerSolve'],10)
    def test_capture_rejected_in_clean(self):
        self.launch.update(profile='Summary',warmup=100,measure=400)
        with self.assertRaises(ValueError): classify(self.launch)
    def test_unplanned_multi(self):
        self.launch['multiAggregate']=True
        with self.assertRaises(ValueError): classify(self.launch)
    def test_bad_count(self):
        self.data['events'][0]['count']=99
        with self.assertRaises(ValueError): timing(self.launch,self.run,self.data,'r','RuntimeC','Legacy')
    def test_duplicate_scope(self):
        self.data['events'].append(copy.deepcopy(self.data['events'][0]))
        with self.assertRaises(ValueError): timing(self.launch,self.run,self.data,'r','RuntimeC','Legacy')
    def test_wrong_identity(self):
        self.data['mapId']=1
        with self.assertRaises(ValueError): timing(self.launch,self.run,self.data,'r','RuntimeC','Legacy')
