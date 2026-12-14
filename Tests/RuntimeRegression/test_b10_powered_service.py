"""Exercise powered service joins with both scoped schedules and corrupt receipts."""

import csv
import json
from pathlib import Path
import tempfile
import unittest

import inspect_b10_coast as coast
import inspect_b10_fanlong as fanlong
from audit_b10_powered_service import CASES, HEADER, audit


MVID = "52829777-b900-4cc8-a016-9764e8c073ec"


def write_rows(path, data, header=None):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, header.split(",") if header else tuple(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def fixture(root, owner):
    result = root / "result"
    result.mkdir()
    case = CASES[owner]
    count = case["count"]
    endpoint = owner == "EndpointFan"
    mode = dict(b10MapOwner=owner, b10Schedule="BoundedInterior", b10PoweredService=True, b10FrameClock=True)
    if endpoint:
        mode.update(b10Coast=True)
    launch = dict(schema="ao.regression-launch.v1", operation="run", fixture=case["fixture"], scenario="Default",
                  solver="RhsOnly", profile="Off", gameVersion="1.7.5028 rev893", geometryVersion=case["geometry"],
                  warmup=0, measure=count, roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1,
                  ductPressurePa=200, lobePressureDifferencePa=200, loadMethod="ExplicitGameDataSaveLoader",
                  runInBackground=True, matrixTrace=False, repeatIndex=1, b10CycleFault="OrdinaryDirectFan",
                  fanSchedule=case["fan"], doorSchedule="0:0", ventSchedule="0:0", grillePort="insideA",
                  grilleSchedule=case["grille"], ductSchedule="0:1", assemblyMvid=MVID, assemblySha256="a"*64,
                  revision="b"*40, baseSaveSha256=case["base"], **mode)
    run = dict(schema="ao.regression-window.v1", status="completed", reason="target_reached", solver="RhsOnly",
               scenario="Default", profile="Off", measurementTarget=count, measurementCompleted=count,
               warmupTarget=0, warmupCompleted=0, pressureIterations=24, intervalTicks=6, jacobiConfigured=False,
               mapId=0, armTick=1, startTick=6, lastCompletedIntervalAtStart=0, b10DirectAffine=True,
               assemblyMvid=MVID, **mode)
    (root / "isolated-ready.txt").write_text(MVID, encoding="utf-8")
    (result / "b10-ordinary-nominal.txt").write_text(
        f"schema=ao.b10.ordinary-nominal.v1\ncollections={count}\npendingGas=False\nlocalConsumed=True\n"
        "gasConsumed=True\nfailure=False\n", encoding="utf-8")
    ports = case["ports"]
    order = ["outside", "insideB", "inside", "insideA"]
    cmd = coast.fan_command if endpoint else fanlong.fan_command
    dt = coast.f32(.2)
    series, fans, flows, topology, trajectory = [], [], [], [], []
    last_launch, spin = 0, 0.
    for step in range(count + 1):
        launch_tick = 17 if step == 2 else 6*step + 6*(step >= 7) + 6*(step >= 8)
        sync = {0: 1, 1: 17, 2: 18}.get(step, launch_tick + 3)
        opened = not endpoint or coast.grille_open(step)
        velocity = coast.f32(cmd(step) / 100)
        if step:
            spin = coast.spin_step(spin, velocity, dt)
        flow = .125*spin
        head = max(0., 300*spin*(spin-flow/1.5))
        fans.append(dict(cycle=step, gameTick=sync, commandPercent=cmd(step), sampledSpeed=velocity, spinFraction=spin,
                         fanHeadPa=head, fanFlowM3s=flow, chainStandardFlow=flow, fanWatts=(10+head*flow/.4 if spin else 0)))
        topology.append(dict(cycle=step, gameTick=sync, doorOpen=0, roomSealed=1, roomCells=case["regions"]["ductRoom"],
                             grillePort="insideA", grilleOpen=int(opened), ductConnected=1, ductNodes=case["nodes"],
                             ductComponents=1, **{f"{port}Component": 0 for port in ports}))
        for region, cells in case["regions"].items():
            trajectory.append(dict(cycle=step, gameTick=sync, region=region, cells=cells, meanGaugePa=100,
                                   minGaugePa=-120 if step == 1 else -10, maxGaugePa=200,
                                   minTempC=18 if step < 7 else 20, maxTempC=21, maxWindMps=.5 if step == 7 else 0))
        q = {port: -.125 if port == "inside" else 0. if port == "insideA" and not opened else .125 for port in ports}
        if not step:
            q = dict.fromkeys(ports, 0.)
        flows.extend(dict(cycle=step, gameTick=sync, port=port, x=cell % 250, z=cell // 250, standardVolumeFlow=q[port])
                     for port, cell in ports.items())
        if step:
            start = step*100_000
            series.append(dict(step=step, launch=launch_tick, sync=sync, elapsed=launch_tick-last_launch, represented=6,
                               pending=int(step == 2), frequency=1_000_000, start=start, workerStart=start+500,
                               workerEnd=start+50_000, finish=start+60_000, bytes=4096, sweeps=24, dt=dt, substeps=2,
                               **{f"q{i}": q[port] for i, port in enumerate(order)},
                               **{f"c{i}": ports[port] for i, port in enumerate(order)}))
            last_launch = launch_tick
    run["endTick"] = series[-1]["sync"]
    (root / "launcher.json").write_text(json.dumps(launch), encoding="utf-8")
    (result / "run.json").write_text(json.dumps(run), encoding="utf-8")
    for name, data in (("fan", fans), ("flows", flows), ("topology", topology), ("trajectory", trajectory)):
        write_rows(result / f"{name}.csv", data)
    return series


class PoweredServiceTests(unittest.TestCase):
    def test_both_schedules_and_recurring_timing(self):
        for owner, transitions in (("EndpointFan", [9, 17, 33, 41]), ("StagedFan", [51, 101, 151, 251])):
            with self.subTest(owner=owner), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                data = fixture(root, owner)
                write_rows(root / "result/b10-powered-service.csv", data, HEADER)
                report = audit(root)
                self.assertEqual(report["mapOwner"], owner)
                self.assertEqual(report["portFlowJoins"], 4*len(data))
                self.assertEqual([change["step"] for change in report["commandChanges"]], transitions)
                self.assertEqual(report["all"]["offNominalLaunchTicks"], [17])
                self.assertEqual(report["all"]["elapsedTicks"], 6*len(data)+12)
                recurring = report["sevenOnward"]
                self.assertEqual(recurring["elapsedTicks"], 6*(len(data)-6)+12)
                self.assertEqual(recurring["representedTicks"], 6*(len(data)-6))
                self.assertEqual(recurring["incomingMissedSlots"], 1)
                self.assertEqual(recurring["launchGapsWithMisses"], [{"afterStep": 7, "slots": 1}])
                self.assertEqual(recurring["workerMs"]["median"], 49.5)
                self.assertEqual(recurring["qRanges"]["inside"], [-.125, -.125])
                self.assertEqual(report["all"]["regions"]["B"]["minGaugePa"], -120)
                self.assertEqual(recurring["regions"]["B"]["minTempC"], 20)
                self.assertEqual(recurring["regions"]["B"]["maxWindMps"], .5)

    def test_queue_and_clock_corruption(self):
        for index, changes, error in (
            (0, {"elapsed": 5}, "synchronization ticks"), (1, {"launch": 16}, "synchronization ticks"),
            (1, {"pending": 0}, "dispatch slot"), (1, {"start": 159_999}, "wall clock"),
            (0, {"sweeps": 7}, "service work"), (0, {"substeps": 0}, "service work"),
            (0, {"c0": 0}, "cell identity"), (1, {"c0": 0}, "order changed"),
            (0, {"q0": "nan"}, "finite values"), (0, {"q0": 0}, "queue flow differs"),
        ):
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                data = fixture(root, "EndpointFan")
                data[index].update(changes)
                write_rows(root / "result/b10-powered-service.csv", data, HEADER)
                with self.assertRaisesRegex(ValueError, error):
                    audit(root)

    def test_provenance_and_observations(self):
        for name, old, new, message in (
            ("launcher.json", '"b10PoweredService": true', '"b10PoweredService": 1', "service markers"),
            ("result/run.json", '"b10FrameClock": true', '"b10FrameClock": false', "service markers"),
            ("result/run.json", '"b10PoweredService": true', '"b10MicIntervalGate": true', "service markers"),
            ("result/fan.csv", "9,69,100,", "9,69,0,", "fan request"),
            ("result/topology.csv", "17,117,0,1,48,insideA,0,", "17,117,0,1,48,insideA,1,", "topology"),
            ("result/flows.csv", "9,69,inside,73,9,", "9,69,inside,74,9,", "flow label/cell"),
            ("result/b10-ordinary-nominal.txt", "pendingGas=False", "pendingGas=True", "settled ordinary drain"),
        ):
            with self.subTest(name=name, message=message), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                data = fixture(root, "EndpointFan")
                write_rows(root / "result/b10-powered-service.csv", data, HEADER)
                path = root / name
                original = path.read_text(encoding="utf-8")
                self.assertIn(old, original)
                path.write_text(original.replace(old, new, 1), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    audit(root)

    def test_rejects_solver_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fixture(root, "StagedFan")
            (root / "result/evidence.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "solve trace"):
                audit(root)


if __name__ == "__main__":
    unittest.main()
