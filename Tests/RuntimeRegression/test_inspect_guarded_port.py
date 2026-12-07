import copy
import json
import tempfile
import unittest
from pathlib import Path
from inspect_guarded_port import verify_frames, inspect_root


def proof():
    first=dict(sweep=1,before=[1,-1],after=[0,0],neighbours=[0,-1,0,0,1,0,0,0],flow=[0,0],maxPa=12,maxQ=20,energyUpper=-4.999999999)
    zero=dict(before=[0,0],after=[0,0],neighbours=[0]*8,flow=[0,0],maxPa=0,maxQ=0,energyUpper=0)
    return dict(width=4,height=4,ports=[5,6],cells=[5,6],Y=[[1,-1],[-1,1]],F0=[0,0],paPerUnit=12,fPerQ=.101325,
        rows=[[5,2,0,1,0,0,0,1,0,0],[6,2,0,1,0,0,1,0,0,0]],initialPortPressure=[1,-1],initialFlow=[2,-2],
        initialMaxPa=12,initialMaxQ=20,frames=[first]+[dict(zero,sweep=k) for k in range(2,24)],recordedPorts=[0,0],recordedFlow=[0,0])


class TestGuardedEvidence(unittest.TestCase):
    def test_exact_descent(self):
        a=verify_frames(proof(),23)
        self.assertEqual((a['sweeps'],a['portStores'],a['exactRoundedReferenceMatches'],a['descents']),(23,46,46,1))
    def test_wrong_energy_bound(self):
        p=proof();p['frames'][0]['energyUpper']=-6
        with self.assertRaisesRegex(ValueError,'energy'):verify_frames(p,23)
    def test_ascent(self):
        p=proof();p['frames'][0]['after']=[2,-2]
        with self.assertRaisesRegex(ValueError,'energy'):verify_frames(p,23)
    def test_approximate_but_not_direct(self):
        p=proof();p['frames'][0]['after']=[.5,-.5];p['frames'][0]['energyUpper']=0
        with self.assertRaisesRegex(ValueError,'reference'):verify_frames(p,23)
    def test_flow_mismatch(self):
        p=proof();p['frames'][0]['flow']=[1,0]
        with self.assertRaisesRegex(ValueError,'flow mismatch'):verify_frames(p,23)
    def test_adjacent_port_mismatch(self):
        p=proof();p['frames'][0]['neighbours'][1]=0
        with self.assertRaisesRegex(ValueError,'adjacent'):verify_frames(p,23)
    def test_missing_frame(self):
        p=proof();p['frames'].pop()
        with self.assertRaisesRegex(ValueError,'sweep count'):verify_frames(p,23)
    def test_pressure_cap(self):
        p=proof();p['frames'][0]['maxPa']=2001
        with self.assertRaisesRegex(ValueError,'pressure envelope'):verify_frames(p,23)
    def test_rounded_diagonal(self):
        p=proof();p['rows'][0][1]=3
        with self.assertRaisesRegex(ValueError,'diagonal'):verify_frames(p,23)
    def build(self,root,fault):
        d=root/'result';d.mkdir(parents=True);mvid='test-mvid'
        launch=dict(schema='ao.regression-launch.v1',assemblyMvid=mvid,operation='run',loadMethod='ExplicitGameDataSaveLoader',fixture='C',scenario='Default',solver='RhsOnly',profile='Off',guardedPortBlock=True,guardedPortFault=fault,measure=1,warmup=0,repeatIndex=1,matrixTrace=False,ductPressurePa=200,lobePressureDifferencePa=200,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,jacobiSweeps=23,baseSaveSha256="a"*64)
        run=dict(schema='ao.regression-window.v1',assemblyMvid=mvid,solver='RhsOnly',scenario='Default',profile='Off',pressureIterations=23,jacobiConfigured=True,measurementTarget=1,measurementCompleted=0,warmupTarget=0,warmupCompleted=0,mapId=0,startTick=1,endTick=2,status='aborted',reason='simulation_failed')
        p=dict(schema='ao.guarded-port.v1',assemblyMvid=mvid,runId=root.name,width=4,height=4,status='rejected',fault=fault,injected=True,restored=True,recorded=False,commitStarted=fault=='Record',recordedBeforeRollback=fault=='Record',completedScratchSweeps=23 if fault=='Record' else 2)
        e=dict(schema='ao.coupled-diagnostics.v1',mapId=0,width=4,height=4,startGameTick=1,exportGameTick=2,enabled=False,summary=dict(coarseOutcomes={'Accepted':0},completedCoupledSolves=0,recordedSamples=0,sampledSolves=0,failedCoupledSolves=1),samples=[])
        if fault=='None':
            run.update(status='completed',reason='target_reached',measurementCompleted=1)
            p.update(proof(),status='accepted',method='Jacobi',sweeps=23,coarseCorrections=0,recorded=True,writeBufferUnchanged=True,precommitUnchanged=True)
            e['summary'].update(completedCoupledSolves=1,recordedSamples=1,sampledSolves=1,failedCoupledSolves=0)
            e['samples']=[dict(mode='RhsOnly',localSolver='Jacobi',sweeps=23,validFinalSample=True,recorded=True,corrections=[],portCount=2,paPerUnit=12,fPerQ=.101325,ambientPa=100000,ports=[dict(grille=g,cell=c,recordedFlowSolverUnits=0,exactFlowSolverUnits=0,absolutePressurePa=100000) for g,c in enumerate([5,6])])]
        for path,obj in ((root/'launcher.json',launch),(d/'run.json',run),(d/'guarded-port-block.json',p),(d/'evidence.json',e)):path.write_text(json.dumps(obj))
        for name,v in [('isolated-ready.txt',mvid),('autoload-dispatched.txt',mvid),('baseline.txt','1,0,4,4'),('autoload-identity-confirmed.txt','1,0,4,4'),('ao-regression.marker','ao-regression-v1'),('background-confirmed.txt','true'),('fixture-replay-confirmed.txt','ao.fixture-base.v1,C,12,12,9,1,0,0,1,0,4,4,'+'a'*64),('fixture-base.txt','ao.fixture-base.v1,C,12,12,9,1,0,0,1,0,4,4,'+'a'*64)]: (root/name).write_text(v)
        (d/'trajectory.csv').write_text('cycle,gameTick,region,cells,meanGaugePa,minGaugePa,maxGaugePa,minTempC,maxTempC,maxWindMps\n' + ''.join(f'0,1,{r},1,0,0,0,21,21,0\n' for r in ('ductRoom','A','B','corridor')), encoding='utf-8-sig')
        (d/'flows.csv').write_text('cycle,gameTick,port,x,z,standardVolumeFlow\n0,1,inside,1,1,0\n0,1,outside,2,1,0\n', encoding='utf-8-sig')
        return run,p,e
    def root(self,t):return Path(t)/('20261207_150000_000_'+'a'*32)
    def test_nominal(self):
        with tempfile.TemporaryDirectory() as t:
            root=self.root(t);self.build(root,'None');self.assertEqual(inspect_root(root)['status'],'accepted')
    def test_scratch_and_record(self):
        for fault in ('Scratch','Record'):
            with tempfile.TemporaryDirectory() as t:
                root=self.root(t);self.build(root,fault);self.assertEqual(inspect_root(root,True)['completedSolves'],0)
                with self.assertRaises(ValueError):inspect_root(root)
    def test_rejection_not_restored(self):
        with tempfile.TemporaryDirectory() as t:
            root=self.root(t);_,p,_=self.build(root,'Record');p['restored']=False;(root/'result/guarded-port-block.json').write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'rollback'):inspect_root(root,True)
    def test_rejected_transport_flag(self):
        with tempfile.TemporaryDirectory() as t:
            root=self.root(t);_,_,e=self.build(root,'Record');e['summary']['recordedSamples']=1;(root/'result/evidence.json').write_text(json.dumps(e))
            with self.assertRaisesRegex(ValueError,'completed or recorded'):inspect_root(root,True)

    def test_abort_baseline_rejects_completed_cycle(self):
        for filename in ('trajectory.csv','flows.csv'):
            with tempfile.TemporaryDirectory() as t:
                root=self.root(t);self.build(root,'Scratch');p=root/'result'/filename
                lines=p.read_text(encoding='utf-8-sig').splitlines()
                p.write_text('\n'.join(lines+['1,'+lines[1].split(',',1)[1]])+'\n')
                with self.assertRaisesRegex(ValueError,'completed fixture cycle'):inspect_root(root,True)
    def test_abort_baseline_rejects_duplicate_membership(self):
        with tempfile.TemporaryDirectory() as t:
            root=self.root(t);self.build(root,'Record');p=root/'result/flows.csv'
            p.write_text(p.read_text(encoding='utf-8-sig').replace('outside','inside'))
            with self.assertRaisesRegex(ValueError,'baseline membership'):inspect_root(root,True)
    def test_abort_baseline_rejects_wrong_tick(self):
        with tempfile.TemporaryDirectory() as t:
            root=self.root(t);self.build(root,'Scratch');p=root/'result/flows.csv'
            p.write_text(p.read_text(encoding='utf-8-sig').replace('0,1,inside','0,2,inside'))
            with self.assertRaisesRegex(ValueError,'baseline tick'):inspect_root(root,True)
    def test_abort_baseline_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as t:
            root=self.root(t);self.build(root,'Record');(root/'result/trajectory.csv').unlink()
            with self.assertRaisesRegex(ValueError,'missing/oversized'):inspect_root(root,True)
    def test_abort_baseline_rejects_bad_shape(self):
        with tempfile.TemporaryDirectory() as t:
            root=self.root(t);self.build(root,'Scratch');p=root/'result/flows.csv'
            p.write_text(p.read_text(encoding='utf-8-sig').replace('0,1,inside,1,1,0','0,1,inside,1,1'))
            with self.assertRaisesRegex(ValueError,'malformed'):inspect_root(root,True)


def four_port_proof(divisor=128):
    # Four adjacent cells; exact zero RHS, all four are port cells.
    # An exactly symmetric response has a small negative represented row sum;
    # the positive atmospheric storage still certifies the coupled operator.
    from fractions import Fraction as F
    from inspect_guarded_port import R14_TARGET
    d=R14_TARGET[divisor]; off=-(d+2**-44)/3
    y=[[d if i==j else off for j in range(4)] for i in range(4)]
    p=[.0625,-.0625,0,0]; ports=[5,6,9,10]
    f=[sum(y[i][j]*p[j] for j in range(4)) for i in range(4)]
    ns=[p[ports.index(c+k)] if c+k in ports else 0 for c in ports for k in (-1,1,-4,4)]
    first=dict(sweep=1,before=p,after=[0]*4,neighbours=ns,flow=[0]*4,maxPa=.75,maxQ=max(abs(x) for x in f)/.101325+1e-9,energyUpper=0)
    zero=dict(before=[0]*4,after=[0]*4,neighbours=[0]*16,flow=[0]*4,maxPa=0,maxQ=0,energyUpper=0)
    return dict(width=4,height=4,ports=ports,cells=ports,Y=y,F0=[0]*4,paPerUnit=12,fPerQ=.101325,
        rows=[[c,1,0,1,0,0,0,0,0,0] for c in ports],initialPortPressure=p,initialFlow=f,
        initialMaxPa=.75,initialMaxQ=first['maxQ'],frames=[first]+[dict(zero,sweep=k) for k in range(2,24)],
        recordedPorts=[0]*4,recordedFlow=[0]*4,stiffnessDivisor=divisor,pressureLimitPa=16,flowLimitQ=32,
        finalMaxPa=0,initialResidual=[4,1,2],finalResidual=[4,0,0])


class TestR14GuardedEvidence(unittest.TestCase):
    def test_four_port_exact_reference(self):
        for divisor in (1,128):
            p=four_port_proof(divisor);a=verify_frames(p,23,True)
            self.assertEqual((a['portStores'],a['exactRoundedReferenceMatches'],a['descents']),(92,92,1))
    def test_mismatched_divisor(self):
        p=four_port_proof();p['stiffnessDivisor']=1
        with self.assertRaisesRegex(ValueError,'stiffness mismatch'):verify_frames(p,23,True)
    def test_higher_divisor(self):
        p=four_port_proof();p['stiffnessDivisor']=256
        with self.assertRaisesRegex(ValueError,'historical stiffness divisor'):verify_frames(p,23,True)
    def test_nonpositive_combined_storage(self):
        p=four_port_proof();p['Y'][0][1]=p['Y'][1][0]=-20
        with self.assertRaisesRegex(ValueError,'combined operator'):verify_frames(p,23,True)
    def test_unsafe_peak(self):
        p=four_port_proof();p['frames'][0]['maxQ']=33
        with self.assertRaisesRegex(ValueError,'flow envelope'):verify_frames(p,23,True)
    def test_wrong_final_residual(self):
        p=four_port_proof();p['finalResidual']=[4,2,3]
        with self.assertRaisesRegex(ValueError,'full-row residual'):verify_frames(p,23,True)
    def test_unsafe_final_pressure(self):
        p=four_port_proof();p['finalMaxPa']=6
        with self.assertRaisesRegex(ValueError,'final pressure envelope'):verify_frames(p,23,True)


class TestRejectedR14Scratch(unittest.TestCase):
    def rejected(self):
        p=four_port_proof(1)
        p['finalScratchPorts']=p.pop('recordedPorts');p['finalScratchFlow']=p.pop('recordedFlow')
        p.update(stiffness=.0445005,finalMaxPa=6,finalMaxQ=0,maxPressureCell=5,maxPressureSignedPa=-6,pressureGate=False,flowGate=True,residualGate=True)
        p['frames'][-1]['maxPa']=6
        return p
    def test_rejected_audit(self):
        p=self.rejected()
        r=verify_frames(p,23,True,rejected_scratch=True)
        self.assertEqual(r['status'],'rejected_scratch_audited')
        self.assertFalse(r['pressureGate'])
    def test_normal_gate_not_bypassed(self):
        p=self.rejected();p['recordedPorts']=p['finalScratchPorts'];p['recordedFlow']=p['finalScratchFlow']
        with self.assertRaisesRegex(ValueError,'final pressure envelope'):verify_frames(p,23,True)
    def test_bad_gate(self):
        p=self.rejected();p['pressureGate']=True
        with self.assertRaisesRegex(ValueError,'gate mismatch'):verify_frames(p,23,True,rejected_scratch=True)
    def test_bad_final_flow(self):
        p=self.rejected();p['finalScratchFlow'][0]=1
        with self.assertRaisesRegex(ValueError,'final flow'):verify_frames(p,23,True,rejected_scratch=True)


def integrated_proof():
    p=four_port_proof(1);p['height']=5
    p.update(coarseCandidate='native-component-rounded-galerkin-v1',coarseCorrections=3,
             finalMaxPa=13,finalRegionalMaxPa=3,regionCells=[5,6,9,10,13],regionPressure=[0,0,0,0,.25])
    # One isolated nonport row. Its independent exact coarse shift is .25,
    # stored energy change -.03125. Later shifts and energies are zero.
    for k in (8,16,23):
        old=0 if k==8 else .25;shift=.25-old
        p['frames'][k-1].update(maxPa=13,coarse=dict(
            rows=[[13,0,1,.25,1,0,0,0,0,0,0,old,.25,0,0,0,0]],
            shift=[shift],ports=[0]*4,flow=[0]*4,energyUpper=-.03125 if k==8 else 0))
    return p


class TestIntegratedR14GuardedEvidence(unittest.TestCase):
    def test_integrated_projection_and_region(self):
        a=verify_frames(integrated_proof(),23,True)
        self.assertEqual((a['coarseCorrections'],a['coarseDescents'],a['finalRegionalMaxPa']),(3,1,3))
    def test_wrong_cadence(self):
        p=integrated_proof();del p['frames'][7]['coarse']
        with self.assertRaisesRegex(ValueError,'cadence'):verify_frames(p,23,True)
    def test_wrong_energy(self):
        p=integrated_proof();p['frames'][7]['coarse']['energyUpper']=-1
        with self.assertRaisesRegex(ValueError,'coarse energy'):verify_frames(p,23,True)
    def test_wrong_shift(self):
        p=integrated_proof();p['frames'][7]['coarse']['shift']=[.125]
        with self.assertRaisesRegex(ValueError,'stored shift'):verify_frames(p,23,True)
    def test_stale_basis(self):
        p=integrated_proof();p['frames'][15]['coarse']['rows'][0][3]=.5
        with self.assertRaisesRegex(ValueError,'basis changed'):verify_frames(p,23,True)
    def test_bad_region(self):
        p=integrated_proof();p['regionPressure'][-1]=0
        with self.assertRaisesRegex(ValueError,'regional/coarse'):verify_frames(p,23,True)
    def test_final_global_limit(self):
        p=integrated_proof();p['finalMaxPa']=17
        with self.assertRaisesRegex(ValueError,'final pressure envelope'):verify_frames(p,23,True)
    def test_bad_final_flow(self):
        p=integrated_proof();p['frames'][-1]['coarse']['flow'][0]=1
        with self.assertRaisesRegex(ValueError,'affine flow mismatch'):verify_frames(p,23,True)
    def test_cross_port_projected_matrix(self):
        from fractions import Fraction as F
        from inspect_guarded_port import verify_coarse
        # A=I, Y=[[1,-1],[-1,1]], so B=[[2,-1],[-1,2]].
        # Two different coarse groups, r=[3,0], exact shifts=[2,1].
        spec=[[5,1,3,1,0,0,0,0,0,0],[6,1,0,1,0,0,0,0,0,0]]
        coarse=dict(rows=[[5,0,1,3,1,0,0,0,0,0,0,0,2,0,0,0,0],
                          [6,1,1,0,1,0,0,0,0,0,0,0,1,0,0,0,0]],
                    shift=[2,1],ports=[2,1],flow=[1,-1],energyUpper=-3)
        post,basis,energy,_,_=verify_coarse(coarse,[5,6],[5,6],[[F(1),F(-1)],[F(-1),F(1)]],
                                            [F(0),F(0)],4,4,[F(0),F(0)],spec,None)
        self.assertEqual((post,energy),([2,1],-3))
