import unittest
from inspect_b05_candidate import check_frames, check_sky

def frames(n=1):
    fs=[]
    for i in range(1,25):
        f=dict(sweep=i,epoch=1,coarse=bool(n and i in (8,16,24)),maxPa=300,maxQ=2,residualGuard=False,blockEnergyUpper=-1)
        if f['coarse']: f.update(jointRows=n,coarseEnergyUpper=-1)
        fs.append(f)
    return dict(coarse=bool(n),updates=[[i,1,1] for i in (4,8,12,16,20,23)],frames=fs,finalEpoch=1,initialResidual=[1,1,1],finalResidual=[0,0,0])
class Candidate(unittest.TestCase):
    def test_normal_and_no_coarse(self):
        self.assertEqual(check_frames(frames(),1),1);self.assertEqual(check_frames(frames(0),0),1)
    def test_changed_epoch(self):
        s=frames();s['updates']=[[i,1 if i==4 else 2,2] for i in (4,8,12,16,20,23)]
        for f in s['frames'][4:]:f['epoch']=2
        s['finalEpoch']=2;self.assertEqual(check_frames(s,1),2)
        s['frames'][4]['epoch']=1
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_coarse_skip(self):
        s=frames();f=s['frames'][7];f.update(coarseSkippedEnergyUpper=1,coarseUnchanged=True,coarseEnergyUpper=None)
        self.assertEqual(check_frames(s,1),1);f['coarseUnchanged']=False
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_extended_block_store_floor(self):
        s=frames(); s['blockCells']=[6,7]; f=s['frames'][0]
        f.update(blockEnergyUpper=0,blockSkippedEnergyUpper=1e-15,blockSkipResidualBefore=1e-8,
                 blockSkipResidualTrial=2e-8,blockSkipResidualFloor=1e-7,blockUnchanged=True)
        self.assertEqual(check_frames(s,1),1)
        f['blockSkipResidualBefore']=2e-7
        with self.assertRaises(ValueError):check_frames(s,1)
        f['blockSkipResidualBefore']=1e-8;f['blockUnchanged']=False
        with self.assertRaises(ValueError):check_frames(s,1)
        f['blockUnchanged']=True;del s['blockCells']
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_hard_cap(self):
        s=frames();s['frames'][0]['maxQ']=20.01
        with self.assertRaises(ValueError):check_frames(s,1)
    def test_sky(self):
        s=dict(skyGrille=1,skyActive=True,skyKey=0,open=[1,0],skyId=10);q=dict(skyGrille=1,skyId=10,skyQ=[-1],grilleQ=[1,0]);t=dict(skyStandardFlow='-1',activeSkyPorts='1')
        check_sky(s,q,t);q['skyQ']=[1]
        with self.assertRaises(ValueError):check_sky(s,q,t)
if __name__=='__main__':unittest.main()
