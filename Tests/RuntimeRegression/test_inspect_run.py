import csv
import json
import tempfile
import unittest
from pathlib import Path
from inspect_run import inspect, inspect_fixture, inspect_request, inspect_fan, inspect_vent, vent_commands, inspect_topology, topology_commands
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

    def test_legacy_numerical(self):
        r,_ = run_fixture(); r['solver'] = 'Legacy'
        e = dict(schema='ao.legacy-regression.v1',mapId=0,startGameTick=101,exportGameTick=107,
                 completedSolves=1,minAdaptiveSweeps=4,maxAdaptiveSweeps=32,
                 samples=[dict(cycle=1,gameTick=107,path='Sor',sweeps=8)])
        self.assertEqual(inspect(r,e)[0],[])
        e['samples'][0].update(path='AdaptiveSor',sweeps=16)
        self.assertEqual(inspect(r,e)[0],[])
        e['samples'][0]['sweeps']=33
        self.assertIn('unexpected legacy sweep count',inspect(r,e)[0])
        e['samples'][0].update(path='CoupledCoarseSor',sweeps=8)
        self.assertIn('unexpected legacy dispatch',inspect(r,e)[0])
        e['samples'][0].update(path='Sor',gameTick=106)
        self.assertIn('legacy solve tick mismatch',inspect(r,e)[0])
        e['samples'][0]['gameTick']=107; e['completedSolves']=0
        self.assertIn('legacy solve count mismatch',inspect(r,e)[0])
        e['completedSolves']=1; r['status']='aborted'
        self.assertIn('window did not complete',inspect(r,e)[0])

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
            r['solver']='Legacy'
            legacy = dict(samples=[dict(cycle=1,gameTick=107)])
            self.assertEqual(inspect_fixture(p,r,'C',evidence=legacy),[])
            legacy['samples'][0]['gameTick']=106
            self.assertIn('legacy solve/trajectory tick mismatch',inspect_fixture(p,r,'C',evidence=legacy))
            r['solver']='CoupledCoarse'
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

    def test_multiroom_trajectory(self):
        for name in ('B2', 'B'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp); r,_ = run_fixture()
                f = dict(schema='ao.regression-fixture.v1',fixture=name,originX=4,originZ=5,
                         ductRoomCells=35,aCells=35,bCells=35 if name == 'B' else 0,corridorCells=0,
                         roomGaugePa=200,lobePressureDifferencePa=200,aGaugePa=100,bGaugePa=-100,
                         corridorGaugePa=0,outsideGaugePa=0)
                metadata = p/'fixture.json'; metadata.write_text(json.dumps(f))
                regions = [('ductRoom',200),('A',100)] + ([('B',-100)] if name == 'B' else [])
                ports = [('inside',11,10),('outside',18,10),('insideA',11,20)] + ([('insideB',11,30)] if name == 'B' else [])
                with (p/'trajectory.csv').open('w',newline='') as out:
                    w = csv.writer(out); w.writerow('cycle gameTick region cells meanGaugePa minGaugePa maxGaugePa minTempC maxTempC maxWindMps'.split())
                    for i,tick in enumerate((100,107)):
                        for label,pressure in regions:
                            w.writerow([i,tick,label,35,pressure,pressure,pressure,21,21,0])
                flows = p/'flows.csv'
                with flows.open('w',newline='') as out:
                    w = csv.writer(out); w.writerow('cycle gameTick port x z standardVolumeFlow'.split())
                    for i,tick in enumerate((100,107)):
                        for label,x,z in ports: w.writerow([i,tick,label,x,z,0])
                launch = dict(fixture=name,roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,
                              ductPressurePa=200,lobePressureDifferencePa=200)
                self.assertEqual(inspect_fixture(p,r,name,launch=launch),[])
                original = flows.read_text()
                flows.write_text(original.replace('insideA,11,20','insideA,11,21',1))
                self.assertIn('grille coordinates mismatch',inspect_fixture(p,r,name,launch=launch))
                flows.write_text('\n'.join(original.splitlines()[:-1]))
                self.assertIn('flows.csv: missing or extra cycle/region rows',inspect_fixture(p,r,name,launch=launch))
                flows.write_text(original)
                metadata.write_text(json.dumps(dict(f,aCells=36)))
                self.assertIn('invalid fixture region sizes',inspect_fixture(p,r,name,launch=launch))
                # The new geometry deliberately moves the exterior port and
                # cannot pass with a v1 launcher/trajectory or missing fan rows.
                metadata.write_text(json.dumps(dict(f,geometryVersion=2,fanX=19,fanZ=10,fanDirX=1,fanDirZ=0,powerPolicy='ideal_at_launch')))
                launch.update(geometryVersion=2,fanSchedule='0:100')
                flows.write_text(original.replace('outside,18,10','outside,20,10'))
                fan = p/'fan.csv'
                fan.write_text('cycle,gameTick,commandPercent,sampledSpeed,spinFraction,fanHeadPa,fanFlowM3s,chainStandardFlow,fanWatts\n0,100,0,0,0,0,0,0,0\n1,107,100,1,0.1,3,0.1,0.1,11\n')
                self.assertEqual(inspect_fixture(p,r,name,launch=launch),[])
                self.assertIn('launcher geometry version mismatch',inspect_fixture(p,r,name,launch=dict(launch,geometryVersion=1)))
                flows.write_text(original)
                self.assertIn('grille coordinates mismatch',inspect_fixture(p,r,name,launch=launch))

    def test_fan_schedule(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            ticks = {0:100,1:107,2:113,3:119}
            launch = dict(fanSchedule='0:0,1:100,2:0')
            data = ('cycle,gameTick,commandPercent,sampledSpeed,spinFraction,fanHeadPa,fanFlowM3s,chainStandardFlow,fanWatts\n'
                    '0,100,0,0,0,0,0,0,0\n1,107,0,0,0,0,0,0.1,0\n'
                    '2,113,100,1,0.1,3,0.1,0.1,11\n3,119,0,0,0.09,2,0.1,0.1,10\n')
            path = p/'fan.csv'; path.write_text(data)
            self.assertEqual(inspect_fan(p,3,ticks,launch),[])
            path.write_text(data.replace('2,113,100,1','2,113,50,1'))
            self.assertIn('fan command mismatch',inspect_fan(p,3,ticks,launch))
            path.write_text(data.replace('3,119,0,0,0.09','3,119,0,0,0.2'))
            self.assertIn('fan spin response inconsistent with command',inspect_fan(p,3,ticks,launch))
            path.write_text(data.replace('3,119','3,120'))
            self.assertIn('fan trajectory tick mismatch',inspect_fan(p,3,ticks,launch))
            path.write_text(data)
            self.assertIn('invalid launcher fan schedule',inspect_fan(p,3,ticks,dict(fanSchedule='0:0,3:100')))

    def test_vent_schedule(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); ticks = {0:100,1:107,2:113,3:119}
            launch = dict(ventSchedule='0:0,1:1,2:0')
            data = ('cycle,gameTick,commandOpen,actualOpen,portCells,bathroomCells,aggregateCount,speedLimitMps,ventGaugePa,ventWindMps\n'
                    '0,100,0,0,15,15,2,0,0,0\n1,107,0,0,15,15,2,0,0,0\n2,113,1,1,31,31,3,10,-100,0.1\n3,119,0,0,15,15,2,0,0,0\n')
            path=p/'vent.csv'; path.write_text(data)
            self.assertEqual(inspect_vent(p,3,ticks,launch),[])
            self.assertEqual(vent_commands('0:1',1),{0:1,1:1})
            for bad in ('','1:0','0:2','0:01','0:0,0:1','0:0,3:1','0:0,2:1,1:0'):
                with self.assertRaises(ValueError): vent_commands(bad,3)
            path.write_text(data.replace('2,113,1,1,31,31,3','2,113,1,0,15,15,2'))
            self.assertIn('vent command mismatch',inspect_vent(p,3,ticks,launch))
            self.assertIn('vent topology mismatch',inspect_vent(p,3,ticks,launch))
            path.write_text(data.replace('3,119','3,120'))
            self.assertIn('vent trajectory tick mismatch',inspect_vent(p,3,ticks,launch))
            path.write_text(data)
            self.assertIn('invalid launcher vent schedule',inspect_vent(p,3,ticks,dict(ventSchedule='0:0,3:1')))

    def test_partitioned_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); r,_=run_fixture()
            f=dict(schema='ao.regression-fixture.v1',fixture='B',originX=4,originZ=5,
                   ductRoomCells=35,aCells=35,bCells=15,bathroomCells=15,corridorCells=0,
                   roomGaugePa=200,lobePressureDifferencePa=200,aGaugePa=100,bGaugePa=-100,
                   corridorGaugePa=0,outsideGaugePa=0,geometryVersion=3,
                   fanX=19,fanZ=10,fanDirX=1,fanDirZ=0,powerPolicy='ideal_at_launch',
                   ventX=10,ventZ=30,ventDirX=1,ventDirZ=0,ventOpenSpeedMps=10)
            (p/'fixture.json').write_text(json.dumps(f))
            with (p/'trajectory.csv').open('w',newline='') as out:
                w=csv.writer(out); w.writerow('cycle gameTick region cells meanGaugePa minGaugePa maxGaugePa minTempC maxTempC maxWindMps'.split())
                for i,tick in enumerate((100,107)):
                    for label,cells,pressure in [('ductRoom',35,200),('A',35,100),('B',15,-100),('bathroom',15,-100)]:
                        w.writerow([i,tick,label,cells,pressure,pressure,pressure,21,21,0])
            with (p/'flows.csv').open('w',newline='') as out:
                w=csv.writer(out); w.writerow('cycle gameTick port x z standardVolumeFlow'.split())
                for i,tick in enumerate((100,107)):
                    for label,x,z in [('inside',11,10),('outside',20,10),('insideA',11,20),('insideB',11,30)]: w.writerow([i,tick,label,x,z,0])
            (p/'fan.csv').write_text('cycle,gameTick,commandPercent,sampledSpeed,spinFraction,fanHeadPa,fanFlowM3s,chainStandardFlow,fanWatts\n0,100,0,0,0,0,0,0,0\n1,107,100,1,0.1,3,0.1,0.1,11\n')
            (p/'vent.csv').write_text('cycle,gameTick,commandOpen,actualOpen,portCells,bathroomCells,aggregateCount,speedLimitMps,ventGaugePa,ventWindMps\n0,100,1,1,31,31,3,10,-100,0\n1,107,1,1,31,31,3,10,-99,0.1\n')
            launch=dict(fixture='B',roomWidth=12,roomHeight=12,corridorLength=9,corridorWidth=1,
                        ductPressurePa=200,lobePressureDifferencePa=200,geometryVersion=3,fanSchedule='0:100',ventSchedule='0:1')
            self.assertEqual(inspect_fixture(p,r,'B',launch=launch),[])
            self.assertIn('vent command mismatch',inspect_fixture(p,r,'B',launch=dict(launch,ventSchedule='0:0')))
            (p/'fixture.json').write_text(json.dumps(dict(f,ventX=11)))
            self.assertIn('fixture interior vent metadata mismatch',inspect_fixture(p,r,'B',launch=launch))

    def test_dynamic_topology(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); n=3; ticks={i:100+i for i in range(4)}
            launch=dict(doorSchedule='0:0,1:1,2:0',grilleSchedule='0:1,1:0,2:1',ductSchedule='0:1,1:0,2:1',grillePort='insideA')
            ports={'inside':(11,10),'outside':(20,10),'insideA':(11,20),'insideB':(11,30)}
            path=p/'topology.csv'
            data='cycle,gameTick,doorOpen,roomSealed,roomCells,grillePort,grilleOpen,ductConnected,ductNodes,ductComponents,insideComponent,outsideComponent,insideAComponent,insideBComponent\n'
            data+='0,100,0,1,35,insideA,1,1,42,1,0,0,0,0\n1,101,0,1,35,insideA,1,1,42,1,0,0,0,0\n2,102,1,0,60000,insideA,0,0,41,2,1,1,0,0\n3,103,0,1,35,insideA,1,1,42,1,0,0,0,0\n'
            path.write_text(data)
            flows=p/'flows.csv'; flows.write_text('cycle,port,standardVolumeFlow\n2,insideA,0\n')
            check=lambda l=launch: inspect_topology(p,n,ticks,l,{},ports)
            self.assertEqual(check(),[])
            path.write_text(data.replace('41,2,1,1,0,0','41,2,1,0,0,0'))
            self.assertIn('duct partition mismatch',check()); path.write_text(data)
            flows.write_text('cycle,port,standardVolumeFlow\n2,insideA,0.01\n')
            self.assertIn('closed grille has nonzero flow',check()); flows.write_text('cycle,port,standardVolumeFlow\n2,insideA,0\n')
            self.assertIn('dynamic topology command/tick mismatch',check(dict(launch,doorSchedule='0:0')))
            self.assertIn('invalid launcher dynamic topology schedule',check(dict(launch,doorSchedule='0:1')))
            path.write_text(data.replace('1,0,60000','1,1,35'))
            self.assertIn('door connectivity mismatch',check()); path.write_text(data)
            records=[]
            for k in range(1,4):
                split=k==2
                ps=[dict(x=x,z=z,airOpen=(label=='outside' or (split and label=='inside')),group=-1 if label=='outside' or (split and label=='inside') else 0,
                         airComponent=1 if label=='outside' or (split and label=='inside') else 2,
                         ductComponent=int(split and label in ('insideA','insideB')),
                         opening=int(not(split and label=='insideA')),open=not(split and label=='insideA')) for label,(x,z) in ports.items()]
                records.append(dict(solve=k,ports=ps,ductNodes=41 if split else 42,ductComponents=2 if split else 1,F0=[0]*4,Y=[[0]*4 for _ in range(4)]))
            trace=dict(corrections=records,maxSolves=40)
            (p/'matrix-trace.json').write_text(json.dumps(trace))
            self.assertEqual(check(dict(launch,matrixTrace=True)),[])
            records[1]['Y'][2][2]=1
            (p/'matrix-trace.json').write_text(json.dumps(trace))
            self.assertIn('closed grille has nonzero response',check(dict(launch,matrixTrace=True)))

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
