"""Offline controls for the ordinary staged-fan replay."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from audit_b10_frame_clock import Cycle
from audit_b10_jet_mixing import f32
from inspect_b10_coast import fan_observations, spin_step
from inspect_b10_fanlong import (
    BOUNDED_SCHEDULE, COMMAND_CHANGES, CYCLES, FAN_SCHEDULE, LONG_SELECTED, MAP_OWNER, PORTS, SAVE,
    fan_command, validate_identity, verify_clocks, verify_map_sample,
)
from inspect_b10_immediate_powered import FAN_LONG, expected_open, inspect_terminal


MVID = "ee24be85-6a98-493e-909a-6c32e6704515"


def launch_receipts():
    both = dict(scenario="Default", solver="RhsOnly", profile="Off", assemblyMvid=MVID,
                b10Schedule=BOUNDED_SCHEDULE, b10MapOwner=MAP_OWNER)
    launch = dict(**both, schema="ao.regression-launch.v1", operation="run", fixture="B", gameVersion="1.7.5028 rev893",
                  geometryVersion=4, warmup=0, measure=CYCLES, roomWidth=12, roomHeight=12, corridorLength=9,
                  corridorWidth=1, ductPressurePa=200, lobePressureDifferencePa=200,
                  loadMethod="ExplicitGameDataSaveLoader", runInBackground=True, matrixTrace=False, repeatIndex=1,
                  b10CycleFault="OrdinaryDirectFan", fanSchedule=FAN_SCHEDULE, doorSchedule="0:0", ventSchedule="0:0",
                  grillePort="insideA", grilleSchedule="0:1", ductSchedule="0:1", assemblySha256="a"*64,
                  revision="a"*40, baseSaveSha256=SAVE)
    run = dict(**both, schema="ao.regression-window.v1", status="completed", reason="target_reached",
               measurementTarget=CYCLES, measurementCompleted=CYCLES, warmupTarget=0, warmupCompleted=0,
               pressureIterations=24, jacobiConfigured=False, mapId=0, armTick=1, startTick=6, intervalTicks=6,
               endTick=2110, b10DirectAffine=True)
    trace = dict(schema="ao.b10.independent-dispatch.v1", completedSolves=CYCLES, mapId=0,
                 startGameTick=6, exportGameTick=run["endTick"])
    fixture = dict(schema="ao.regression-fixture.v1", fixture="B", scenario="Default", geometryVersion=4,
                   originX=89, originZ=4, roomGaugePa=200, lobePressureDifferencePa=200, powerPolicy="ideal_at_launch",
                   fanX=104, fanZ=9, fanDirX=1, fanDirZ=0, ductRoomCells=35, aCells=35, bCells=15,
                   bathroomCells=15, ventX=95, ventZ=29)
    return launch, run, trace, fixture


class FanLongTests(unittest.TestCase):
    def test_original_checkpoints_and_command_edges(self):
        self.assertEqual(LONG_SELECTED, (1, 50, 51, 100, 101, 150, 151, 250, 251, 350))
        self.assertEqual(COMMAND_CHANGES, (51, 101, 151, 251))
        self.assertEqual([fan_command(c) for c in (0, *LONG_SELECTED)], [0, 0, 0, 10, 10, 50, 50, 100, 100, 0, 0])
        ticks = [1, *range(10, 10+6*CYCLES, 6)]
        spin = 0.
        rows = []
        for cycle, tick in enumerate(ticks):
            requested = fan_command(cycle)
            speed = f32(requested/100)
            spin = spin_step(spin, speed, f32(.2))
            flow = .1*spin
            head = max(0., 300*spin*(spin-flow/1.5))
            rows.append(dict(cycle=cycle, gameTick=tick, commandPercent=requested, sampledSpeed=speed, spinFraction=spin,
                             fanHeadPa=head, fanFlowM3s=flow, chainStandardFlow=0 if cycle == 0 else max(.05, flow),
                             fanWatts=0 if not spin else 10 + head*flow/.4))
        report = fan_observations(rows, [f32(.2)]*CYCLES, ticks, command_at=fan_command)
        self.assertEqual(report[0]["spin"], 0)
        self.assertEqual(next(r["cycle"] for r in report[251:] if not r["spin"]), 343)
        self.assertEqual(report[-1]["chainStandardFlow"], .05)
        rows[51]["sampledSpeed"] = .5
        with self.assertRaisesRegex(ValueError, "applied command"):
            fan_observations(rows, [f32(.2)]*CYCLES, ticks, command_at=fan_command)

    def test_long_terminal_scope_preserves_short_arms(self):
        self.assertEqual([expected_open(FAN_LONG, c) for c in LONG_SELECTED], [[1]*4]*len(LONG_SELECTED))
        with self.assertRaisesRegex(ValueError, "FanLong cycle"):
            expected_open(FAN_LONG, 351)
        with self.assertRaisesRegex(ValueError, "powered arm/cycle"):
            expected_open("FanRamp", 51)
        with self.assertRaisesRegex(ValueError, "requires bounded B v4"):
            inspect_terminal(Path(), {}, {}, FAN_LONG)

    def test_isolated_interval_requires_both_receipts(self):
        launch, run, trace, fixture = launch_receipts()
        with patch("inspect_b10_fanlong.read", return_value=MVID):
            launch["b10MicIntervalGate"] = True
            with self.assertRaises(ValueError):
                validate_identity(Path(), launch, run, trace, fixture, held=True)
            run["b10MicIntervalGate"] = True
            self.assertFalse(validate_identity(Path(), launch, run, trace, fixture, held=True))
            with self.assertRaises(ValueError):
                validate_identity(Path(), launch, run, trace, fixture)

    def test_exact_staged_owner_and_ordinary_request(self):
        launch, run, trace, fixture = launch_receipts()
        with patch("inspect_b10_fanlong.read", return_value=MVID + "\n"):
            self.assertFalse(validate_identity(Path(), launch, run, trace, fixture))
            for extra in (dict(b10MapOwner="OpenFan"), dict(measure=40), dict(b10MicIntervalGate=True),
                          dict(b10PortFloor=True), dict(b10FrameClock=True), dict(fanSchedule="0:100")):
                with self.subTest(extra=extra), self.assertRaises(ValueError):
                    validate_identity(Path(), {**launch, **extra}, run, trace, fixture)
            self.assertTrue(validate_identity(Path(), {**launch, "b10FrameClock": True},
                                              {**run, "b10FrameClock": True}, trace, fixture))

    def test_queue_record_and_staged_map_owner(self):
        cycle = Cycle(1, 6, 11, 6, 6, 60, 110, 0)
        sample = dict(cycle=1, generation=1, gameTick=11, path="CoupledRhsSor", numericalSchedule=BOUNDED_SCHEDULE,
                      seedPolicy="WorkingOnly", components=[0]*4, sweeps=24, windows=7, callbacks=6,
                      factorBuilds=1, epoch=1, coarseCorrections=0, coarseSkips=0, micRows=0, micSteps=0, micCapped=0,
                      micReuses=0, boundedRows=264, boundedBuilds=1, boundedNonzeros=2860, boundedWork=17983,
                      triangularVisits=152880, liftVisits=24960, gc0=0, rawPa=200, storedPa=200,
                      frameMaxPa=200, poweredMaxPa=200, rawQ=25, storedQ=25, frameMaxQ=25, poweredMaxQ=25,
                      solveMs=25., solveToSyncMs=8., queueDt=f32(.2), queueSubsteps=1, queuedQ=[3, -1, -1, -1],
                      mapOwner=MAP_OWNER)
        sample["ports"] = [dict(cell=cell, initialPa=0., terminalPa=20., exactQ=q, recordedQ=q)
                           for cell, q in zip(PORTS.values(), sample["queuedQ"], strict=True)]
        flows = {(1, p["cell"]): (11, p["recordedQ"]) for p in sample["ports"]}
        verify_map_sample(sample, cycle, flows)
        for field, value in (("mapOwner", "OpenFan"), ("portFloorMask", 0), ("seedPolicy", "InitialCoarse"),
                             ("queuedQ", [3, -1, 1, -1]), ("queueSubsteps", 0), ("components", [0, 0, 1, 1]),
                             ("boundedRows", 263), ("boundedWork", 112_000_001), ("rawQ", 41)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_map_sample({**sample, field: value}, cycle, flows)

    def test_ordinary_clock_keeps_misses_and_rejects_pending_or_held(self):
        _, run, _, _ = launch_receipts()
        prepared, work, admitted = [], [], []
        previous = 0
        for c in range(1, CYCLES+1):
            start = 6*(c + int(c >= 100)) + int(c == 101)
            sync = start+4
            stamp = start*10_000
            source = start-previous
            admitted += [f"{start},{stage},AffineCandidate,FanCandidate" for stage in ("registry", "graph")]
            prepared.append(dict(cycle=str(c), launchTick=str(start), syncTick=str(sync), elapsedTicks=str(source), dt=".2",
                                 pendingDuctGasAfterSync="0", ambientTempC="18", ambientHumidity="0.5",
                                 ambientWindX="0", ambientWindZ="0"))
            work.append(dict(cycle=c, gameTick=sync, queueDt=f32(.2), solveMs=20., solveToSyncMs=2., gc0=0,
                             cost=dict(frequency=10_000, solve=500, gen0=0, collectCalls=1, collectTotal=0, collectPeak=0),
                             micTiming=dict(frequency=10_000, launchTick=start, syncTick=sync, sourceElapsedTicks=source,
                                            solverDt=.2, launch=stamp, taskQueued=stamp+1, taskStart=stamp+2,
                                            solveStart=stamp+3, solveEnd=stamp+503, taskEnd=stamp+504, sync=stamp+600)))
            previous = start
        with (TemporaryDirectory() as path, patch("inspect_b10_fanlong.rows", return_value=prepared),
              patch("inspect_b10_fanlong.read", return_value="\n".join(admitted))):
            _, _, report = verify_clocks(Path(path), run, work, False)
            self.assertEqual(report["cycles"]["sourceTicks"], 2106)
            self.assertEqual(report["cycles"]["representedTicks"], 2100)
            self.assertEqual(report["cycles"]["missedLaunchSlots"], 2)
            self.assertEqual(report["cycles"]["offNominalLaunchTicks"], [613])
            post = report["afterStartup"]
            self.assertEqual(post["cycles"]["offNominalLaunchTicks"], [613])
            self.assertEqual(post["cycles"]["missedLaunchSlots"], 2)
            self.assertEqual(post["cycles"]["sourceMinusRepresentedTicks"], 6)
            self.assertEqual((post["missedAfterExport"], post["missedAfterOther"]), (1, 1))
            self.assertEqual(post["workerMs"]["count"], 344)
            self.assertEqual(post["workerWithoutSelectedExportsMs"]["count"], 335)
            self.assertEqual(report["costs"]["excludedTerminalExports"], list(LONG_SELECTED))
            deferred = dict(run, b10DeferredTerminalCount=len(LONG_SELECTED))
            _, _, current = verify_clocks(Path(path), deferred, work, False)
            self.assertEqual(current["costs"]["retainedCycles"], 350)
            self.assertEqual(current["costs"]["deferredCaptures"], list(LONG_SELECTED))
            after = current["afterStartup"]
            self.assertEqual((after["missedAfterExport"], after["missedAfterDeferredCapture"],
                              after["missedAfterOther"]), (0, 1, 1))
            self.assertEqual(after["workerWithoutSelectedExportsMs"]["count"], 344)
            with self.assertRaisesRegex(ValueError, "deferred terminal coverage"):
                verify_clocks(Path(path), dict(run, b10DeferredTerminalCount=9), work, False)
            with self.assertRaisesRegex(ValueError, "frame clock inventory"):
                verify_clocks(Path(path), run, work, True)
            work[1]["micTiming"]["intervalGate"] = {}
            with self.assertRaisesRegex(ValueError, "ordinary launch"):
                verify_clocks(Path(path), run, work, False)
            del work[1]["micTiming"]["intervalGate"]
            prepared[1]["pendingDuctGasAfterSync"] = "1"
            with self.assertRaisesRegex(ValueError, "consumed batch"):
                verify_clocks(Path(path), run, work, False)


if __name__ == "__main__":
    unittest.main()
