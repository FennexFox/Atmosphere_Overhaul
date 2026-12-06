import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import summarize_performance as sp


def synthetic(run_id="sample", solver="Legacy", scenario="Default", profile="Summary"):
    ident = dict(revision="revision", assemblyMvid="mvid", assemblySha256="assembly",
                 baseSaveSha256="save", gameVersion="1.7.test")
    launch = dict(schema="ao.regression-launch.v1", operation="run", **ident,
                  solver=solver, scenario=scenario, fixture="C", profile=profile,
                  warmup=100, measure=400, geometryVersion=1, roomWidth=12,
                  roomHeight=12, corridorLength=9, corridorWidth=1,
                  ductPressurePa=200, lobePressureDifferencePa=200, dirtyStatus="",
                  matrixTrace=False, runInBackground=True)
    run = dict(schema="ao.regression-window.v1", status="completed",
               reason="target_reached", solver=solver, scenario=scenario,
               profile=profile, assemblyMvid="mvid", warmupTarget=100,
               warmupCompleted=100, measurementTarget=400, measurementCompleted=400,
               armTick=1, startTick=601, endTick=3001, mapId=0,
               intervalTicks=6, pressureIterations=24)
    ctx = dict(mapId=0, mapWidth=250, mapHeight=250, simulationIntervalGameTicks=6,
               timeStep=0.1, pressureIterations=24, pressureAccelerationScale=2,
               compressibleSolverSetting=1, compressibleAdaptiveSetting=0,
               compressibleMinSweeps=3, compressibleMaxSweeps=120,
               compressibleSolveTolerance=0.1, deflationEvery=8, chokeEvery=8,
               capturedAtGameTick=601, exportedAtGameTick=3001, activeCells=60000,
               ductPortCount=2, ductNodeCount=8, ductConnectedComponents=1,
               nozzlePumpCount=0, enclosureComponentCount=3, airMoverComponentCount=4,
               lastSimulationElapsedGameTicks=6, compressibleActive=True,
               temporalPatchesActive=False, globalSubcyclingActive=False)
    paths = dict.fromkeys(set().union(*sp.PATHS.values()), 0)
    path = "packedSor" if scenario == "R09" or solver == "Legacy" else (
        "coupledRhsSor" if solver == "RhsOnly" else "coupledCoarseSor")
    paths[path] = 400
    outcomes = dict.fromkeys(sp.OUTCOMES, 0)
    if solver == "CoupledCoarse" and scenario == "Default":
        outcomes["accepted"] = 1200
    event = dict(invocations=400,
                 timingMs=dict(inclusiveTotal=400, inclusiveMean=1, exclusiveTotal=200,
                               median=0.9, p95=1.2, p99=1.5, maximum=2,
                               percentileSamples=400),
                 currentThreadAllocatedBytes=dict(inclusiveTotal=4000, exclusiveTotal=2000))
    evidence = dict(schema="ao.native-profile.v1", mode=profile, sampleWindowPerEvent=512,
                    context=ctx, solver=dict(compressibleSolveCount=400, pathCounts=paths,
                    coupledCoarseOutcomes=outcomes, meanSweeps=24, maximumSweeps=24, lastSweeps=24),
                    session=dict(elapsedMs=24000, processWideManagedAllocatedBytes=400000,
                                 gcCollectionDeltas=[1,0,0]),
                    residualDiagnostic=dict(enabledAtReset=False),
                    events=[dict(name=n, **copy.deepcopy(event)) for n in sp.TOP_EVENTS])
    fixture = dict(schema="ao.regression-fixture.v1", fixture="C", scenario=scenario,
                   geometryVersion=1, roomGaugePa=200, lobePressureDifferencePa=200,
                   ductRoomCells=35, aCells=144, bCells=144, corridorCells=9)
    entry = dict(runId=run_id, **ident, solver=solver, scenario=scenario, fixture="C",
                 profile=profile, dirtyStatus="", runtimeStatus="completed", reason="target_reached",
                 measurementCompleted=400, measurementTarget=400, validatorStatus="not_recorded")
    files = {"background-confirmed.txt": b"true", "isolated-ready.txt": b"mvid",
             "fixture-base.txt": b"ao.fixture-base.v1,C,save",
             "fixture-replay-confirmed.txt": b"ao.fixture-base.v1,C,save"}
    for name, value in (("launcher.json",launch), ("result/run.json",run),
                        ("result/evidence.json",evidence), ("result/fixture.json",fixture)):
        files[name] = json.dumps(value).encode()
    return entry, files


def change(files, name, fn):
    obj = json.loads(files[name])
    fn(obj)
    files[name] = json.dumps(obj).encode()


def full_plan():
    rows = []
    for p in ("Summary","Detailed"):
        for s in (("Default","R09") if p == "Summary" else ("Default",)):
            for m in sp.MODES:
                if s == "R09" and m == "RhsOnly":
                    continue
                for i in range(3 if p == "Summary" else 2):
                    rows.append(sp.inspect_profile(*synthetic(f"{p}-{s}-{m}-{i}",m,s,p)))
    return rows


def write_export(path, runs, corrupt=False, extra=False):
    entries = []
    with zipfile.ZipFile(path,"w") as z:
        for entry, files in runs:
            entry = copy.deepcopy(entry)
            entry["files"] = []
            for rel, data in files.items():
                entry["files"].append(dict(path=rel, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
                z.writestr(entry["runId"]+"/"+rel, data+b"x" if corrupt and rel=="launcher.json" else data)
            entries.append(entry)
        z.writestr("manifest.json",json.dumps(dict(schema="ao.regression-export.v1",runs=entries)))
        if extra:
            z.writestr("unlisted.txt",b"x")


class PerformanceTests(unittest.TestCase):
    def test_full_plan_and_ratios(self):
        report = sp.aggregate(full_plan())
        self.assertTrue(report["completePlan"])
        self.assertEqual(len(report["groups"]),8)
        self.assertEqual(len(report["runs"]),21)
        for group in report["groups"]:
            self.assertEqual(group["relativeToLegacy"]["solveCompressible.inclusiveMean"],1)
            self.assertEqual(group["metrics"]["processBytesPerCycle"]["median"],1000)

    def test_native_c_v1_omits_geometry_version(self):
        e, f = synthetic()
        change(f, "result/fixture.json", lambda v: v.pop("geometryVersion"))
        self.assertEqual(sp.inspect_profile(e, f)["settings"]["geometryVersion"], 1)

    def test_explicit_incompatible_geometry_version(self):
        e, f = synthetic()
        change(f, "result/fixture.json", lambda v: v.update(geometryVersion=4))
        with self.assertRaisesRegex(ValueError, "fixture geometry/seed mismatch"):
            sp.inspect_profile(e, f)

    def test_partial_explicit(self):
        r = sp.inspect_profile(*synthetic())
        with self.assertRaisesRegex(ValueError,"complete 21-run"):
            sp.aggregate([r])
        self.assertFalse(sp.aggregate([r],allow_partial=True)["completePlan"])

    def test_duplicate_run(self):
        r = sp.inspect_profile(*synthetic())
        with self.assertRaisesRegex(ValueError,"duplicate"):
            sp.aggregate([r,r],allow_partial=True)

    def test_unmatched_context(self):
        rows=full_plan()
        rows[-1]["context"]["timeStep"]=0.2
        with self.assertRaisesRegex(ValueError,"unmatched context"):
            sp.aggregate(rows)

    def test_unmatched_assembly(self):
        rows=full_plan()
        rows[-1]["identity"]["assemblyMvid"]="different"
        with self.assertRaisesRegex(ValueError,"unmatched identity"):
            sp.aggregate(rows)

    def test_inactive_uses_legacy(self):
        e,f=synthetic(solver="CoupledCoarse",scenario="R09")
        self.assertEqual(sp.inspect_profile(e,f)["pathCounts"]["packedSor"],400)
        def wrong(v):
            v["solver"]["pathCounts"]["packedSor"]=0
            v["solver"]["pathCounts"]["coupledCoarseSor"]=400
        change(f,"result/evidence.json",wrong)
        with self.assertRaisesRegex(ValueError,"unexpected dispatch"):
            sp.inspect_profile(e,f)

    def test_coarse_outcomes(self):
        e,f=synthetic(solver="CoupledCoarse")
        change(f,"result/evidence.json",lambda v:v["solver"]["coupledCoarseOutcomes"].update(accepted=1199))
        with self.assertRaisesRegex(ValueError,"correction count"):
            sp.inspect_profile(e,f)

    def test_numerical_instrumentation(self):
        e,f=synthetic()
        change(f,"launcher.json",lambda v:v.update(matrixTrace=True))
        with self.assertRaisesRegex(ValueError,"numerical instruments"):
            sp.inspect_profile(e,f)

    def test_wrong_samples(self):
        e,f=synthetic()
        change(f,"result/evidence.json",lambda v:v["events"][0]["timingMs"].update(percentileSamples=399))
        with self.assertRaisesRegex(ValueError,"incomplete percentile"):
            sp.inspect_profile(e,f)

    def test_nonfinite_timing(self):
        e,f=synthetic()
        change(f,"result/evidence.json",lambda v:v["events"][0]["timingMs"].update(p95=float("nan")))
        with self.assertRaisesRegex(ValueError,"invalid nonnegative"):
            sp.inspect_profile(e,f)

    def test_sample_ring_and_zero_event(self):
        e,f=synthetic(profile="Detailed")
        v=json.loads(f["result/evidence.json"])
        sub=copy.deepcopy(v["events"][0])
        sub["name"]="coupledCoarseAssembly"
        sub["invocations"]=1200
        sub["timingMs"].update(inclusiveTotal=1200,exclusiveTotal=600,percentileSamples=512)
        v["events"].append(sub)
        zero=copy.deepcopy(sub)
        zero["name"]="unused"
        zero["invocations"]=0
        zero["timingMs"].update(inclusiveTotal=0,exclusiveTotal=0,percentileSamples=0,
                                inclusiveMean=None,median=None,p95=None,p99=None,maximum=0)
        zero["currentThreadAllocatedBytes"].update(inclusiveTotal=0,exclusiveTotal=0)
        v["events"].append(zero)
        f["result/evidence.json"]=json.dumps(v).encode()
        row=sp.inspect_profile(e,f)
        self.assertEqual(row["scopes"]["coupledCoarseAssembly"]["percentileSamples"],512)
        self.assertNotIn("unused",row["scopes"])

    def test_export_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"e.zip"
            write_export(path,[synthetic()])
            rows=list(sp.read_export(path))
            self.assertEqual(rows[0][0]["runId"],"sample")
            write_export(path,[synthetic()],corrupt=True)
            with self.assertRaisesRegex(ValueError,"size/hash"):
                list(sp.read_export(path))
            write_export(path,[synthetic()],extra=True)
            with self.assertRaisesRegex(ValueError,"unlisted"):
                list(sp.read_export(path))

    def test_cli_report(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"e.zip"
            out=Path(d)/"r.json"
            write_export(p,[synthetic()])
            self.assertEqual(sp.main([str(p),"--allow-partial","--output",str(out)]),0)
            self.assertFalse(json.loads(out.read_text())["completePlan"])


if __name__ == "__main__":
    unittest.main()
