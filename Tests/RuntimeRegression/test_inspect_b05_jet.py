import unittest
from inspect_b05_jet import verify_rows

class JetControl(unittest.TestCase):
    def sample(self):
        fixture={'originX':10,'originZ':10}; ticks={0:1,1:7}
        common=dict(ownerId=9,centerX=11,centerZ=15,width=30,height=30,power=.001,fuel=500,registered=0,prepared=0,sources=0,pumps=0,elapsedGameTicks=0,dt=.2,acceleration=1,substeps=0,gasQueuePending=0,running=0,flamedOut=0)
        windows=[dict(common,cycle=0,gameTick=1),dict(common,cycle=1,gameTick=7,fuel=499.9,registered=2,prepared=2,sources=2,pumps=2,elapsedGameTicks=6,substeps=1,running=1)]
        row=dict(cycle=1,gameTick=7,inlet=463,commandCount=1,commandTicks=6,nominalVolumes=.01,requestedRate=.05,rate=.04,head=100,sweptPerPa=.0001,pinInlet=0,pinOutlet=0,pinInletPressure=0,pinOutletPressure=0,footprint='463;464',weights='.5;.5',scaledVolumes=.008,acceptedVolumes=.007,acceptedWater=.001,speed=.1,dirX=-1,dirZ=0)
        sources=[dict(row,index=0,outlet=459,path='459;458'),dict(row,index=1,outlet=458,path='458;457')]
        return windows,sources,ticks,fixture
    def test_good(self):
        report=verify_rows(*self.sample());self.assertEqual(report['maxSources'],2);self.assertEqual(report['positiveCycles'],1)
    def test_bad_volume_direction_and_path(self):
        for field,value in [('acceptedVolumes',.1),('scaledVolumes',.01),('dirX',1),('path','459;460'),('weights','.5;.6'),('commandCount',0)]:
            windows,sources,ticks,fixture=self.sample();sources[0][field]=value
            with self.assertRaises(ValueError):verify_rows(windows,sources,ticks,fixture)
    def test_missing_handoff_and_duplicate(self):
        windows,sources,ticks,fixture=self.sample();windows[1]['gasQueuePending']=1
        with self.assertRaises(ValueError):verify_rows(windows,sources,ticks,fixture)
        windows,sources,ticks,fixture=self.sample();sources[1]['outlet']=459;sources[1]['path']='459;458'
        with self.assertRaises(ValueError):verify_rows(windows,sources,ticks,fixture)
    def test_no_actual_transfer(self):
        windows,sources,ticks,fixture=self.sample()
        for s in sources:s['acceptedVolumes']=0
        with self.assertRaises(ValueError):verify_rows(windows,sources,ticks,fixture)
if __name__=='__main__':unittest.main()
