"""Small synthetic evidence-checker tests; not Native solve tests."""
import copy, csv, json, tempfile, unittest, struct
from pathlib import Path
try:
    from inspect_b04_candidate import check, SELECTED, FIELDS
except ModuleNotFoundError:
    from check_b04_candidate import check, SELECTED, FIELDS

class Cases(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)/'run'; self.result=self.root/'result';self.result.mkdir(parents=True)
        self.write(self.root/'launcher.json',{'assemblyMvid':'test','solver':'RhsOnly'})
        self.write(self.result/'run.json',dict(assemblyMvid='test',status='completed',reason='target_reached',measurementCompleted=40,measurementTarget=40,pressureIterations=24,jacobiConfigured=False,armTick=1,startTick=2,endTick=41))
        self.write(self.result/'evidence.json',{})
        topo=[];flows=[];traj=[];names=('inside','outside','insideA','insideB');cells=[6,7,8,11]
        flows.extend(dict(cycle=0,gameTick=1,port=name,x=c%5,z=c//5,standardVolumeFlow=0) for name,c in zip(names,cells))
        for i in range(41):
            for region in ('ductRoom','A','B','bathroom'):
                traj.append(dict(cycle=i,gameTick=i+1,region=region,meanGaugePa=0,minGaugePa=-1,maxGaugePa=1,maxWindMps=.01,minTempC=20,maxTempC=21))
        for i in range(1,41):
            op=0 if 11<=i<=30 else 1;common=dict(assemblyMvid='test',runId='run',arm='R06',solve=i,generation=i)
            topo.append(dict(cycle=i,doorOpen=0,grillePort='insideA',grilleOpen=op,**{n+'Component':0 for n in names}))
            for name,c,f in zip(names,cells,(.1,-.1,0,0)): flows.append(dict(cycle=i,gameTick=i+1,port=name,x=c%5,z=c//5,standardVolumeFlow=f))
            s=dict(common,schema='ao.b04.record.v1',width=5,height=5,airStamp=1,sweeps=24,coarse=True,paPerUnit=1,fPerQ=1,portIds=[10,11,12,13],portCells=cells,components=[0]*4,order=list(range(4)),counts=[4],starts=[0],offsets=[0],open=[1,1,op,1],packedY=[0]*16,f0=[.1,-.1,0,0],recordedFlow=[.1,-.1,0,0],exactFlow=[.1,-.1,0,0],recordedPressure=[0]*4,portGroup=[0,-1,1,2],groups=[dict(component=j+1,cells=[c]) for j,c in enumerate((6,8,11))],updates=[[j,1,1] for j in (4,8,12,16,20,23)],frames=[dict(sweep=j,epoch=1,coarse=j in (8,16,24),residualGuard=False,maxPa=1,maxQ=.1,blockEnergyUpper=0,coarseEnergyUpper=0) for j in range(1,25)],initialResidual=[4,0,0],finalResidual=[4,0,0],finalEpoch=1)
            if i in SELECTED:
                s.update({k:[0]*25 for k in FIELDS});s['mask']=[int(c in cells) for c in range(25)]
            self.write(self.result/f'b04-record-{i:04d}.json',s)
            self.write(self.result/f'b04-queued-{i:04d}.json',dict(common,schema='ao.b04.queued.v1',substeps=1,dt=1,grilleQ=[.1,-.1,0,0],chainQ=[0],nodeAmount=[1]))
        for name,rows in (('topology',topo),('flows',flows),('trajectory',traj)):
            with (self.result/(name+'.csv')).open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    def tearDown(self): self.temp.cleanup()
    @staticmethod
    def write(p,v): p.write_text(json.dumps(v),encoding='utf-8')
    def change(self,name,func):
        p=self.result/name;s=json.loads(p.read_text());func(s);self.write(p,s)
    def test_good(self): self.assertEqual(check(self.root,'R06')['recordedAndQueued'],40)
    def test_missing_trajectory_row(self):
        p=self.result/'trajectory.csv'; lines=p.read_text(encoding='utf-8').splitlines()
        p.write_text('\n'.join(lines[:-1])+'\n',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'observation coverage'):check(self.root,'R06')
    def test_nonfinite_trajectory_row(self):
        p=self.result/'trajectory.csv'; lines=p.read_text(encoding='utf-8').splitlines()
        lines[-1]=lines[-1].replace('0.01','nan')
        p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'nonfinite observation'):check(self.root,'R06')
    def joint(self):
        for i in range(1,41):
            def record(s):
                s.update(protocol='v2',atmosphericGroups=[dict(enclosure=4,cells=[12])])
                for f in s['frames']:
                    if f['coarse']: f['jointRows']=4
                if i in SELECTED:
                    s['mask'][12]=1;s['alpha'][12]=1
                    for k in ('roof','physicalX','physicalZ','ventX','ventZ'):s[k]=[0]*25
                    s['roof'][12]=1
            self.change(f'b04-record-{i:04d}.json',record)
            self.change(f'b04-queued-{i:04d}.json',lambda s:s.update(protocol='v2'))
    def test_joint_good(self):
        self.joint();self.assertEqual(check(self.root,'R06',joint=True)['recordedAndQueued'],40)
    def test_joint_crossing(self):
        self.joint();self.change('b04-record-0001.json',lambda s:s['physicalX'].__setitem__(12,1))
        with self.assertRaisesRegex(ValueError,'crossing face'):check(self.root,'R06',joint=True)
    def test_joint_overlap(self):
        self.joint();self.change('b04-record-0001.json',lambda s:s['atmosphericGroups'][0].update(cells=[6]))
        with self.assertRaisesRegex(ValueError,'joint support membership'):check(self.root,'R06',joint=True)
    def test_joint_coverage(self):
        self.joint();self.change('b04-record-0001.json',lambda s:s['frames'][7].update(jointRows=3))
        with self.assertRaisesRegex(ValueError,'joint correction coverage'):check(self.root,'R06',joint=True)
    def test_coarse_skip(self):
        self.joint();self.change('b04-record-0001.json',lambda s:s['frames'][7].update(coarseSkippedEnergyUpper=1e-12,coarseEnergyUpper=None,coarseUnchanged=True))
        self.assertEqual(check(self.root,'R06',joint=True)['skippedCoarseEnergyTrials'],1)
    def test_coarse_skip_not_unchanged(self):
        self.joint();self.change('b04-record-0001.json',lambda s:s['frames'][7].update(coarseSkippedEnergyUpper=1e-12,coarseEnergyUpper=None,coarseUnchanged=False))
        with self.assertRaisesRegex(ValueError,'discarded coarse energy'):check(self.root,'R06',joint=True)
    def test_coarse_skip_wrong_stage(self):
        self.joint();self.change('b04-record-0001.json',lambda s:s['frames'][0].update(coarseSkippedEnergyUpper=1e-12,coarseEnergyUpper=None,coarseUnchanged=True))
        with self.assertRaisesRegex(ValueError,'discarded coarse energy'):check(self.root,'R06',joint=True)
    def source_envelope(self):
        self.joint()
        for i in range(1,41):
            self.change(f'b04-record-{i:04d}.json',lambda s:s.update(pressureLimitPa=2000))
    def test_source_envelope_explicit(self):
        self.source_envelope();self.change('b04-record-0001.json',lambda s:s['frames'][0].update(maxPa=501))
        p=self.result/'trajectory.csv'
        p.write_text(p.read_text().replace('-1,1,','-550,1,',1))
        result=check(self.root,'R06',joint=True,source_envelope=True)
        self.assertEqual(result['framesOverFirstTrial500Pa'],1)
        self.assertEqual(result['trajectoryRowsOverFirstTrial500Pa'],1)
        with self.assertRaisesRegex(ValueError,'record identity'):check(self.root,'R06',joint=True)
    def test_source_envelope_cap(self):
        self.source_envelope();self.change('b04-record-0001.json',lambda s:s['frames'][0].update(maxPa=2000.01))
        with self.assertRaisesRegex(ValueError,'frame schedule/envelope'):check(self.root,'R06',joint=True,source_envelope=True)
    def test_source_envelope_missing_identity(self):
        self.joint()
        with self.assertRaisesRegex(ValueError,'record identity'):check(self.root,'R06',joint=True,source_envelope=True)
    def test_source_envelope_old_cap(self):
        self.joint();self.change('b04-record-0001.json',lambda s:s['frames'][0].update(maxPa=501))
        with self.assertRaisesRegex(ValueError,'frame schedule/envelope'):check(self.root,'R06',joint=True)
    def test_source_envelope_other_limits(self):
        self.source_envelope();self.change('b04-record-0001.json',lambda s:s['frames'][0].update(maxQ=40.01))
        with self.assertRaisesRegex(ValueError,'frame schedule/envelope'):check(self.root,'R06',joint=True,source_envelope=True)
    def fixed_omega(self):
        self.source_envelope(); value=struct.unpack("<f",struct.pack("<f",1.65))[0]
        for i in range(1,41):
            def record(s):
                s['fixedOmega']=value
                if 'omega' in s: s['omega']=[value]*len(s['omega'])
            self.change(f'b04-record-{i:04d}.json',record)
    def test_fixed_omega_explicit(self):
        self.fixed_omega(); self.assertEqual(check(self.root,'R06',True,True,True)['recordedAndQueued'],40)
        with self.assertRaisesRegex(ValueError,'fixed omega record identity'):check(self.root,'R06',True,True)
    def test_fixed_omega_map(self):
        self.fixed_omega();self.change('b04-record-0011.json',lambda s:s['omega'].__setitem__(6,1.6))
        with self.assertRaisesRegex(ValueError,'fixed omega snapshot'):check(self.root,'R06',True,True,True)
    def test_fixed_omega_identity_and_scope(self):
        self.source_envelope()
        with self.assertRaisesRegex(ValueError,'fixed omega record identity'):check(self.root,'R06',True,True,True)
        with self.assertRaisesRegex(ValueError,'fixed omega scope'):check(self.root,'R06',True,False,True)
    def test_bad_queue(self):
        self.change('b04-queued-0001.json',lambda s:s['grilleQ'].__setitem__(0,.2))
        with self.assertRaisesRegex(ValueError,'transport rate'):check(self.root,'R06')
    def test_generation(self):
        self.change('b04-record-0011.json',lambda s:s.update(generation=10))
        with self.assertRaisesRegex(ValueError,'generation'):check(self.root,'R06')
    def test_inactive_response(self):
        self.change('b04-record-0011.json',lambda s:s['packedY'].__setitem__(2,.1))
        with self.assertRaisesRegex(ValueError,'inactive response'):check(self.root,'R06')
    def test_guard(self):
        self.change('b04-record-0001.json',lambda s:s['frames'][0].update(blockEnergyUpper=1))
        with self.assertRaisesRegex(ValueError,'energy'):check(self.root,'R06')

if __name__=='__main__':unittest.main()
