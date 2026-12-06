import csv
import json
import tempfile
import unittest
from pathlib import Path
from inspect_run import inspect, inspect_fixture, inspect_request
from test_check_diagnostics import fixture


def run_fixture():
    r = {'schema':'ao.regression-window.v1','status':'completed','reason':'target_reached',
         'warmupCompleted':0,'warmupTarget':0,'measurementTarget':1,'measurementCompleted':1,
         'armTick':100,'startTick':101,'endTick':107,'intervalTicks':6,'pressureIterations':8,
         'solver':'CoupledCoarse','profile':'Off','mapId':0,'assemblyMvid':'test'}
    e = fixture()
    e.update(mapId=0,startGameTick=101,exportGameTick=107,enabled=False)
    return r,e


class Tests(unittest.TestCase):
    def test_numerical(self):
        self.assertEqual(inspect(*run_fixture())[0], [])

    def test_wrong_count_mode_and_aborted(self):
        for changes in ({'measurementTarget':2},{'solver':'RhsOnly'},{'status':'aborted'}):
            r,e = run_fixture(); r.update(changes)
            self.assertTrue(inspect(r,e)[0])

    def test_launcher_request(self):
        r,e = run_fixture()
        launch = dict(schema='ao.regression-launch.v1',operation='run',solver='CoupledCoarse',profile='Off',
                      warmup=0,measure=1,assemblyMvid='test')
        self.assertEqual(inspect_request(r,launch),[])
        for key,value in (('solver','RhsOnly'),('profile','Detailed'),('warmup',10),('measure',100),('measure',True)):
            self.assertIn('launcher request mismatch: '+key,inspect_request(r,dict(launch,**{key:value})))
        self.assertIn('launcher MVID mismatch',inspect_request(r,dict(launch,assemblyMvid='other')))
        self.assertIn('invalid measurement launcher manifest',inspect_request(r,dict(launch,operation='prepare')))

    def test_wrong_tick_and_failed_solve(self):
        r,e = run_fixture(); e['exportGameTick'] = 108
        self.assertTrue(inspect(r,e)[0]); e['exportGameTick'] = 107
        e['summary']['failedCoupledSolves'] = 1
        self.assertTrue(inspect(r,e)[0])

    def test_fixture_trajectory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); r,_ = run_fixture()
            (p/'fixture.json').write_text(json.dumps(dict(schema='ao.regression-fixture.v1',fixture='C',originX=4,originZ=5,ductRoomCells=35,aCells=144,bCells=144,corridorCells=9,roomGaugePa=200,lobePressureDifferencePa=200,
                aGaugePa=100,bGaugePa=-100,corridorGaugePa=0,outsideGaugePa=0)))
            with (p/'trajectory.csv').open('w',newline='') as f:
                w = csv.writer(f); w.writerow('cycle gameTick region cells meanGaugePa minGaugePa maxGaugePa minTempC maxTempC maxWindMps'.split())
                for i in range(2):
                    for region,n,pressure in [('ductRoom',35,200),('A',144,100),('B',144,-100),('corridor',9,0)]:
                        w.writerow([i,100 if i == 0 else 107,region,n,pressure,pressure,pressure,21,21,0])
            with (p/'flows.csv').open('w',newline='') as f:
                w = csv.writer(f); w.writerow('cycle gameTick port x z standardVolumeFlow'.split())
                for i in range(2):
                    for port,x in (('inside',11),('outside',18)): w.writerow([i,100 if i == 0 else 107,port,x,10,0])
            self.assertEqual(inspect_fixture(p,r,'C',duct_pressure=200,lobe_difference=200),[])
            launch = dict(fixture='C', roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1,
                          ductPressurePa=200, lobePressureDifferencePa=200)
            self.assertEqual(inspect_fixture(p,r,'C',launch=launch),[])
            self.assertIn('launcher fixture geometry mismatch',inspect_fixture(p,r,'C',launch=dict(launch,roomWidth=13)))
            flows = p/'flows.csv'; original = flows.read_text()
            flows.write_text(original.replace('1,107,inside,11,10','1,106,inside,11,10'))
            self.assertIn('flows.csv: inconsistent cycle tick',inspect_fixture(p,r,'C'))
            flows.write_text(original.replace('1,107,inside,11,10','1,107,inside,12,10'))
            self.assertIn('grille coordinates mismatch',inspect_fixture(p,r,'C'))
            flows.write_text(original.replace('1,107,','1,108,'))
            trajectory = p/'trajectory.csv'; original_trajectory = trajectory.read_text()
            trajectory.write_text(original_trajectory.replace('1,107,','1,108,'))
            self.assertIn('invalid trajectory tick boundaries/order',inspect_fixture(p,r,'C'))
            trajectory.write_text(original_trajectory); flows.write_text(original)
            self.assertIn('requested duct pressure mismatch',inspect_fixture(p,r,'C',duct_pressure=4000))
            self.assertIn('requested lobe pressure difference mismatch',inspect_fixture(p,r,'C',lobe_difference=1000))
            self.assertTrue(inspect_fixture(p,r,'A'))
            (p/'trajectory.csv').write_text((p/'trajectory.csv').read_text().replace('200,200,200','200,199,201',1))
            self.assertIn('initial pressure mismatch',inspect_fixture(p,r,'C'))
            (p/'flows.csv').write_text('\n'.join((p/'flows.csv').read_text().splitlines()[:-1]))
            self.assertIn('flows.csv: missing or extra cycle/region rows',inspect_fixture(p,r,'C'))

    def test_pressure_metadata_and_stress_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); r,_ = run_fixture(); r['profile'] = 'Detailed'
            f = dict(schema='ao.regression-fixture.v1',fixture='A',originX=4,originZ=5,ductRoomCells=35,aCells=0,bCells=0,corridorCells=0,
                     roomGaugePa=4000,lobePressureDifferencePa=201,aGaugePa=100.5,bGaugePa=-100.5,corridorGaugePa=0,outsideGaugePa=0)
            path = p/'fixture.json'; path.write_text(json.dumps(f))
            self.assertEqual(inspect_fixture(p,r,'A',duct_pressure=4000,lobe_difference=201),[])
            f['bGaugePa'] = -100; path.write_text(json.dumps(f))
            self.assertIn('fixture initial pressure metadata mismatch',inspect_fixture(p,r,'A'))
            f['bGaugePa'] = -100.5; f['roomGaugePa'] = 4001; path.write_text(json.dumps(f))
            self.assertIn('invalid initial pressure parameters',inspect_fixture(p,r,'A'))

    def test_profile(self):
        r,_ = run_fixture(); r['profile']='Detailed'
        e = dict(schema='ao.native-profile.v1',mode='Detailed',context=dict(mapId=0,capturedAtGameTick=101,
                 exportedAtGameTick=107,pressureIterations=8,simulationIntervalGameTicks=6,compressibleActive=True,
                 temporalPatchesActive=False,globalSubcyclingActive=False),residualDiagnostic=dict(enabledAtReset=False),
                 solver=dict(compressibleSolveCount=1,pathCounts={'coupledCoarseSor':1},meanSweeps=8,maximumSweeps=8,lastSweeps=8,
                             coupledCoarseOutcomes=dict(accepted=1,error=0)),events=[dict(name=name,invocations=1,timingMs=dict(inclusiveMean=1,median=1,p95=1,p99=1)) for name in ('localSimulationStep','solveCompressible')])
        self.assertEqual(inspect(r,e)[0],[])
        e['solver']['pathCounts']={'sor':1}
        self.assertIn('unexpected solver dispatch',inspect(r,e)[0])
        e['solver']['pathCounts']={'coupledCoarseSor':1}; e['events'][0]['invocations']=0
        self.assertIn('localSimulationStep: invocation count mismatch',inspect(r,e)[0])


if __name__=='__main__': unittest.main()
