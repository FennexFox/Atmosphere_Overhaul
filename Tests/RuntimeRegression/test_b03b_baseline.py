"""Synthetic archive controls: no RimWorld execution or solver acceptance."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from inspect_b03b_baseline import inspect_export, sha


def make(path, fault=None):
    files={}; runs=[]
    for i,(solver,sweeps) in enumerate([('Legacy',24),('CoupledCoarse',24),('Legacy',23),('CoupledCoarse',23)]):
        rid=f'20261207_100000_000_{i:032x}'; dll='a'*64; save='b'*64; mid='mvid'; revision='c'*40
        if fault=='identity' and i==3: save='d'*64
        desc=f'ao.fixture-base.v1,C,12,12,9,1,1,1,1,1,1,1,{save}'
        launch=dict(schema='ao.regression-launch.v1',operation='run',fixture='C',scenario='Default',profile='Off',warmup=0,measure=1,matrixTrace=True,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,ductPressurePa=200,lobePressureDifferencePa=200,solver=solver,assemblyMvid=mid,assemblySha256=dll,baseSaveSha256=save,revision=revision,gameVersion='1.7.1')
        if sweeps==23:launch['jacobiSweeps']=23
        run=dict(schema='ao.regression-window.v1',pressureIterations=sweeps,status='completed',reason='target_reached',measurementCompleted=1,measurementTarget=1,warmupCompleted=0,warmupTarget=0,solver=solver,profile='Off',scenario='Default',jacobiConfigured=sweeps==23,assemblyMvid=mid,intervalTicks=30)
        state=dict(portPressureUnits=[1,-1],exactFlow=[2,-2],workingFlow=[2,-2],recorded=True,recordedFlow=[2,-2],recordedPressureUnits=[1,-1])
        corr=[dict(solve=1,sweep=k,paPerUnit=2,fPerQ=4,before=state,after=state) for k in [8,16,sweeps]]
        if fault=='cadence' and i==0:corr[1]['sweep']=15
        if fault=='nonfinite' and i==0:state['exactFlow']=[float('nan'),0]
        if fault=='incomplete' and i==0:run['measurementCompleted']=0
        trace=dict(assemblyMvid=mid,solvesStarted=1,solveEnds=[dict(sweeps=sweeps,final=state)],corrections=corr)
        local={'launcher.json':json.dumps(launch),'result/run.json':json.dumps(run),'result/matrix-trace.json':json.dumps(trace),'fixture-base.txt':desc,'fixture-replay-confirmed.txt':desc,'isolated-ready.txt':mid,'result/trajectory.csv':'minGaugePa,maxGaugePa,maxWindMps,minTempC\n-200,100,2,15\n','result/flows.csv':'standardVolumeFlow\n0.5\n'}
        entry=dict(runId=rid,assemblyMvid=mid,assemblySha256=dll,baseSaveSha256=save,revision=revision,gameVersion='1.7.1',files=[])
        for n,v in local.items():
            b=v.encode();files[rid+'/'+n]=b;entry['files'].append(dict(path=n,bytes=len(b),sha256=sha(b)))
        runs.append(entry)
    if fault=='hash':files[next(iter(files))]+=b' '
    if fault=='extra':files['extra']=b'x'
    with zipfile.ZipFile(path,'w') as z:
        for n,b in files.items():z.writestr(n,b)
        z.writestr('manifest.json',json.dumps(dict(schema='ao.regression-export.v1',runs=runs)))


class TestBaseline(unittest.TestCase):
    def run_case(self,fault=None):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.zip';make(p,fault)
            if fault:
                with self.assertRaises(ValueError):inspect_export(p)
            else:
                result=inspect_export(p);self.assertEqual(len(result['arms']),4);self.assertFalse(result['candidateAuthorized']);self.assertEqual(result['arms'][0]['sampledExactFlowQ'],.5)
    def test_valid(self):self.run_case()
    def test_hash(self):self.run_case('hash')
    def test_extra(self):self.run_case('extra')
    def test_identity(self):self.run_case('identity')
    def test_cadence(self):self.run_case('cadence')
    def test_nonfinite(self):self.run_case('nonfinite')
    def test_incomplete(self):self.run_case('incomplete')

if __name__=='__main__': unittest.main()
