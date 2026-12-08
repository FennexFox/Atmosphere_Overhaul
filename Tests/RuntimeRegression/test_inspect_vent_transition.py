"""Synthetic contracts for the vent transition reader."""
import copy
import unittest

import numpy as np

import inspect_vent_transition as v


WIDTH, HEIGHT = 24, 24
FIXTURE = dict(fixture="B",geometryVersion=4,bCells=15,bathroomCells=15,
               ventDirX=1,ventDirZ=0,ventOpenSpeedMps=10,
               originX=5,originZ=-13,ventX=11,ventZ=12)
VENT, CELLS = v.geometry(FIXTURE, WIDTH, HEIGHT)


def make_cycle(k):
    opened = 11 <= k <= 30
    active = set(CELLS) if opened else set(CELLS)-{VENT}
    offsets = [-1,1,-WIDTH,WIDTH]
    rows = [[c,int(c in active),1,0,0,0,0,21,
             *[int(c in active and c+o in active) for o in offsets],
             0,0,0,0] for c in CELLS]
    stages = []
    for name in v.STAGES:
        s = dict(stage=name,ambientPa=90000,chokeActive=False,chokeFactor=None,
                 ventLimit=10 if opened else None,ventFaces=[VENT-1,VENT] if opened else None,
                 conductance=[1,1] if opened else None,rows=copy.deepcopy(rows))
        if name in ("setup","solved"):
            for row in s["rows"]:
                row.extend([int(row[1]>0),0,0,0])
            s.update(ports=[VENT+1],F0=[0],Y=[[0]],portPressure=[0],
                     workingFlow=[0],recordedFlow=[0],recordedPressure=[0],
                     recorded=True,paPerUnit=12,fPerQ=0.5)
        stages.append(s)
    cycle = dict(cycle=k,gameTick=6*k,open=opened,sweeps=24,path="CoupledCoarseSor",
                 dt=0.2,acceleration=2,h=1,toSolver=1/12,stages=stages)
    csv = dict(cycle=str(k),gameTick=str(6*k),actualOpen=str(int(opened)),
               commandOpen=str(int(opened)),ventGaugePa="0",ventWindMps="0",
               speedLimitMps="10" if opened else "0")
    return cycle,csv


def check(c, csv):
    return v.inspect_cycle(c,CELLS,VENT,WIDTH,csv,{"CoupledCoarseSor"},24)


class VentTransitionTests(unittest.TestCase):
    def test_geometry(self):
        self.assertEqual(len(CELLS),31)
        self.assertIn(VENT-1,CELLS)
        self.assertIn(VENT+1,CELLS)

    def test_geometry_bad_direction(self):
        with self.assertRaises(ValueError):
            v.geometry(dict(FIXTURE,ventDirX=0), WIDTH, HEIGHT)

    def test_open(self):
        c,r=make_cycle(11)
        result=check(c,r)
        self.assertEqual(result["reference"]["freeCells"],31)
        self.assertEqual(result["reference"]["referenceStatus"],"conditional_spd")
        self.assertEqual(len(result["conductance"]),2)
        self.assertEqual(result["gradientPredictionGapMps"],0)

    def test_closed(self):
        c,r=make_cycle(31)
        result=check(c,r)
        self.assertEqual(result["reference"]["freeCells"],30)
        self.assertEqual(result["ventSpeeds"]["observed"],None)

    def test_update(self):
        row0=np.zeros(16);row1=np.zeros(16)
        row0[4]=20
        self.assertEqual(v.update_expected(row0,row1,1,10),(20.,.5))
        row0[4]=4
        self.assertEqual(v.update_expected(row0,row1,1,10),(4.,1.))
        row0[4]=1e8
        self.assertAlmostEqual(v.update_expected(row0,row1,1,10)[1],1e-4)

    def test_wrong_conductance(self):
        c,r=make_cycle(11)
        c["stages"][3]["conductance"][0]=.5
        with self.assertRaisesRegex(ValueError,"conductance update mismatch"):
            check(c,r)

    def test_wrong_clamp(self):
        c,r=make_cycle(11)
        c["stages"][7]["rows"][CELLS.index(VENT)][6]=1
        with self.assertRaisesRegex(ValueError,"velocity clamp mismatch"):
            check(c,r)

    def test_changed_cell_on_conductance_update(self):
        c,r=make_cycle(11)
        c["stages"][3]["rows"][0][5]=1
        with self.assertRaisesRegex(ValueError,"changed cell fields"):
            check(c,r)

    def test_csv_mismatch(self):
        c,r=make_cycle(11)
        r["ventWindMps"]="1"
        with self.assertRaisesRegex(ValueError,"CSV mismatch"):
            check(c,r)

    def test_stage_order(self):
        c,r=make_cycle(11)
        c["stages"][0],c["stages"][1]=c["stages"][1],c["stages"][0]
        with self.assertRaises(ValueError):
            check(c,r)

    def test_stage_missing(self):
        c,r=make_cycle(11)
        c["stages"].pop()
        with self.assertRaisesRegex(ValueError,"stage count"):
            check(c,r)

    def test_nonfinite(self):
        c,r=make_cycle(11)
        c["stages"][0]["rows"][0][4]=float("inf")
        with self.assertRaises(ValueError):
            check(c,r)

    def test_port_mismatch(self):
        c,r=make_cycle(11)
        c["stages"][2]["portPressure"]=[1]
        with self.assertRaisesRegex(ValueError,"interior port pressure"):
            check(c,r)

    def test_fixed_boundary_and_duplicate_ports(self):
        # A single free row with a fixed atmospheric neighbor (w=2, p=3)
        # and two grilles at the same cell plus a fixed external port.
        # B=1+2+2, b=6+2*4-1=13, p*=2.6.
        row=[25,1,1,0,0,0,0,21,2,0,0,0,3,0,0,0,1,0,0,0]
        stage=dict(ports=[25,25,100],F0=[.5,.5,-1],
                   Y=[[1,0,-1],[0,1,-1],[-1,-1,2]],
                   portPressure=[0,0,4],workingFlow=[0,0,0],
                   recordedFlow=[0,0,0],recordedPressure=[0,0,4],
                   recorded=True,paPerUnit=1,fPerQ=1)
        result=v.conditional_reference(stage,np.array([row],dtype=float),10,1)
        self.assertEqual(result["fixedBoundaryFaces"],1)
        self.assertEqual(result["externalPorts"],1)
        self.assertAlmostEqual(result["pressureErrorRmsPa"],2.6)
        self.assertAlmostEqual(result["energyError"],.5*5*2.6**2)

    def test_full_schedule(self):
        cycles=[]; csv=[dict(cycle="0")]
        for k in range(1,41):
            c,r=make_cycle(k);cycles.append(c);csv.append(r)
        launch=dict(ventTransition=True,fixture="B",geometryVersion=4,scenario="Default",
                    profile="Off",solver="CoupledCoarse",warmup=0,measure=40,
                    ventSchedule="0:0,10:1,30:0",fanSchedule="0:100",
                    doorSchedule="0:0",grilleSchedule="0:1",ductSchedule="0:1",assemblyMvid="abc")
        run=dict(ventTransition=True,scenario="Default",profile="Off",solver="CoupledCoarse",
                 warmupCompleted=0,status="completed",measurementCompleted=40,measurementTarget=40,
                 assemblyMvid="abc",mapId=0,jacobiConfigured=False,pressureIterations=24)
        data=dict(schema="ao.vent-transition.v1",runId="run",enabled=False,unfinished=False,
                  error=None,started=40,assemblyMvid="abc",mapId=0,columns=list(v.COLUMNS),
                  width=WIDTH,height=HEIGHT,vent=VENT,cycles=cycles)
        result=v.inspect(data,launch,run,FIXTURE,csv,"run")
        self.assertEqual(result["stages"],440)
        self.assertEqual(result["conditionalReferenceStatuses"]["conditional_spd"],40)
        self.assertEqual([r["cycle"] for r in result["transition"]],[9,10,11,12,29,30,31,32])
        data["cycles"].pop()
        with self.assertRaisesRegex(ValueError,"cycle coverage"):
            v.inspect(data,launch,run,FIXTURE,csv,"run")


if __name__=="__main__":
    unittest.main()
