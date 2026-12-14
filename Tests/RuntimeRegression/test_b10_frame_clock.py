"""Synthetic controls for the isolated VentCycle clock receipts."""
import csv
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit_b10_frame_clock import (
    CYCLE_HEADER, DUE_HEADER, FRAME_HEADER, SAVE, after_startup, audit, expected_measurement_count, parse_cycles, parse_due, parse_frames,
    summarize_cycles, summarize_due, summarize_frames,
)
from audit_b10_powered_service import HEADER as SERVICE_HEADER
from inspect_b10_interior_vent import progress_evidence, request as timing_request


def csv_text(header, rows):
    stream = StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue()


def cycle_rows(*, miss=False, pending=False, final_lag=8):
    rows = []
    previous = 0
    for i in range(1, 41):
        launch = 6 * (i + int(miss and i >= 21))
        sync = launch + (final_lag if i == 40 else 1)
        rows.append((i, launch, sync, launch - previous, 6, launch * 100, sync * 100, int(pending and i == 4)))
        previous = launch
    return rows


def due_rows(cycles, held=False):
    launch_ticks = {row[1] for row in cycles}
    last_sync = cycles[-1][2]
    rows = []
    for tick in range(12, last_sync + 1, 6):
        busy = int(tick not in launch_ticks)
        if held and tick == 12:
            rows.append((tick, tick * 100 - 30, 1, 0, 0, 1))
            rows.append((tick, tick * 100 - 20, 2, 0, 1, 1))
        rows.append((tick, tick * 100 - 10, 2 - busy, 0, 2 - busy, 0))
    return rows


def frame_rows():
    return [
        (0, 1, 6, 7, 610, 615, 1000, 4000000000, 0, 0, 0, 1),
        (1, 1, 7, 8, 665, 715, 1000, 3000000000, 1, 0, 0, 0),
        (2, 1, 8, 9, 766, 867, 1000, 2000000000, 1, 1, 0, 1),
    ]


def write_run(root, *, bounded, held, speed="Normal", final_lag=None):
    mvid = "d149c429-8235-4645-b16a-33116d2d6720"
    solver = "RhsOnly" if bounded else "Legacy"
    common = dict(solver=solver, profile="Off", scenario="Default", assemblyMvid=mvid, b10FrameClock=True)
    if bounded:
        common.update(b10Schedule="BoundedInterior", b10MicTimingOnly=True)
    if held:
        common["b10MicIntervalGate"] = True
    launch = dict(**common, schema="ao.regression-launch.v1", operation="run", fixture="B", geometryVersion=4,
                  gameVersion="1.7.5028 rev893", loadMethod="ExplicitGameDataSaveLoader", warmup=0,
                  measure=40, repeatIndex=1, roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1,
                  matrixTrace=False, runInBackground=True, ductPressurePa=200, lobePressureDifferencePa=200,
                  fanSchedule="0:0", ventSchedule="0:0,10:1,30:0", doorSchedule="0:0", grillePort="insideA",
                  grilleSchedule="0:1", ductSchedule="0:1", baseSaveSha256=SAVE, assemblySha256="1" * 64,
                  revision="0" * 40)
    if final_lag is None:
        final_lag = 6 if speed != "Normal" and held else 8
    cycles = cycle_rows(miss=not held, pending=not bounded, final_lag=final_lag)
    run = dict(**common, schema="ao.regression-window.v1", status="completed", reason="target_reached",
               warmupTarget=0, warmupCompleted=0, measurementTarget=40, measurementCompleted=40,
               pressureIterations=24, jacobiConfigured=False, temporalProbe=False, armTick=1, startTick=6,
               endTick=cycles[-1][2], intervalTicks=6, mapId=0)
    if bounded:
        launch["b10CycleFault"] = "OrdinaryDirectFan"
        run["b10DirectAffine"] = True
    if speed != "Normal":
        launch["speedProbe"] = run["b10FrameSpeed"] = speed
    result = root / "result"
    result.mkdir()
    (root / "launcher.json").write_text(json.dumps(launch), encoding="utf-8")
    (root / "isolated-ready.txt").write_text(mvid, encoding="utf-8")
    (result / "run.json").write_text(json.dumps(run), encoding="utf-8")
    for filename, header, rows in (
        ("b10-frames.csv", FRAME_HEADER, frame_rows()),
        ("b10-clock-cycles.csv", CYCLE_HEADER, cycles),
        ("b10-due.csv", DUE_HEADER, due_rows(cycles, held)),
    ):
        (result / filename).write_text(csv_text(header, rows), encoding="utf-8")
    if speed != "Normal":
        evidence = dict(schema="ao.b10.independent-dispatch.v1" if bounded else "ao.legacy-regression.v1",
                        mapId=0, startGameTick=6, exportGameTick=run["endTick"], completedSolves=40, samples=[])
        for cycle, launch_tick, sync_tick, source, _, start, end, _ in cycles:
            sample = dict(cycle=cycle, gameTick=sync_tick, sweeps=24, speed=speed, wallMs=end - 600,
                          mistCalls=0, mistWaitMs=0, mistChecks=[], cost=dict(frequency=1000),
                          path="CoupledRhsSor" if bounded else "PackedSor")
            if bounded:
                timing = dict(frequency=1000, launchTick=launch_tick, syncTick=sync_tick, sourceElapsedTicks=source,
                              launch=start, taskEnd=end-1, sync=end)
                if held:
                    timing["intervalGate"] = {}
                sample.update(numericalSchedule="BoundedInterior", micTiming=timing)
            evidence["samples"].append(sample)
        (result / "evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
        (result / "fixture.json").write_text(json.dumps(dict(geometryVersion=4, fixture="B", roomGaugePa=200,
            lobePressureDifferencePa=200, ventOpenSpeedMps=10, ventX=95, ventZ=29)), encoding="utf-8")


def write_elapsed_gate(root):
    write_run(root, bounded=True, held=True, final_lag=6)
    result = root / "result"
    run_path = result / "run.json"
    for path in (root / "launcher.json", run_path):
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipt.update(b10ElapsedVent=True, b10MapOwner="StoppedFan")
        path.write_text(json.dumps(receipt), encoding="utf-8")
    cycles = cycle_rows(final_lag=6)
    cycles[0] = (1, 6, 12, 6, 6, 600, 1195, 0)
    due = [(12, 1150, 1, 0, 1, 1), (12, 1155, 2, 0, 1, 1),
           (12, 1160, 2, 0, 2, 0), (12, 1165, 2, 0, 2, 0)]
    due += [(tick, tick*100-10, 0, 0, 0, 0) for tick in range(18, 241, 6)]
    due.append((246, 24590, 2, 0, 0, 0))
    (result / "b10-clock-cycles.csv").write_text(csv_text(CYCLE_HEADER, cycles), encoding="utf-8")
    (result / "b10-due.csv").write_text(csv_text(DUE_HEADER, due), encoding="utf-8")
    trace = dict(schema="ao.b10.independent-dispatch.v1", mapId=0, startGameTick=6,
                 exportGameTick=246, completedSolves=40, samples=[])
    for c, launch_tick, sync_tick, source, _, launch, sync, _ in cycles:
        gate = {1: (4, 2, 1, 11), 40: (1, 0, 0, 0)}.get(c, (0, 0, 0, 0))
        trace["samples"].append(dict(cycle=c, generation=c, gameTick=sync_tick, mapOwner="StoppedFan", sweeps=24,
            path="CoupledRhsSor", numericalSchedule="BoundedInterior", micTiming=dict(frequency=1000,
                launchTick=launch_tick, syncTick=sync_tick, sourceElapsedTicks=source, solverDt=.2, launch=launch+1,
                taskEnd=1159 if c == 1 else sync-2, sync=sync-1,
                intervalGate=dict(zip(("polls", "held", "rechecks", "holdTicks"), gate)))))
    (result / "evidence.json").write_text(json.dumps(trace), encoding="utf-8")


class FrameClockTests(unittest.TestCase):
    def test_only_explicit_stopped_fan_completion_can_extend_to_150(self):
        launch = {"measure": 40}
        run = {"measurementTarget": 40, "measurementCompleted": 40,
               "status": "completed", "reason": "target_reached"}
        self.assertEqual(expected_measurement_count(launch, run, stopped_service=True), 40)
        self.assertEqual(expected_measurement_count(launch, run, stopped_service=False), 40)

        launch["measure"] = 150
        run.update(measurementTarget=150, measurementCompleted=150)
        self.assertEqual(expected_measurement_count(launch, run, stopped_service=True), 150)
        with self.assertRaisesRegex(ValueError, "40-step completion identity"):
            expected_measurement_count(launch, run, stopped_service=False)
        for bad in ((150, 150, 40), (150, 40, 150), (40, 150, 150)):
            launch["measure"], run["measurementTarget"], run["measurementCompleted"] = bad
            with self.subTest(receipts=bad), self.assertRaisesRegex(ValueError, "completion identity"):
                expected_measurement_count(launch, run, stopped_service=True)

    def test_stopped_service_pending_launch_and_due_slots(self):
        source = cycle_rows()
        source[9] = (10, 60, 67, 6, 6, 6000, 6695, 0)
        source[10] = (11, 67, 68, 7, 6, 6700, 6800, 0)
        source[11] = (12, 72, 73, 5, 6, 7200, 7300, 0)
        with self.assertRaisesRegex(ValueError, "cycle 11 interval"):
            parse_cycles(StringIO(csv_text(CYCLE_HEADER, source)), end_tick=248, bounded=True)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            write_run(root, bounded=True, held=False)
            result = root / "result"
            for path in (root / "launcher.json", result / "run.json"):
                receipt = json.loads(path.read_text(encoding="utf-8"))
                receipt.pop("b10MicTimingOnly")
                receipt.update(b10ElapsedVent=True, b10MapOwner="StoppedFan", b10StoppedService=True)
                if path.name == "run.json":
                    receipt["endTick"] = 248
                path.write_text(json.dumps(receipt), encoding="utf-8")
            (result / "b10-clock-cycles.csv").write_text(csv_text(CYCLE_HEADER, source), encoding="utf-8")
            (result / "b10-due.csv").write_text(csv_text(DUE_HEADER, due_rows(source)), encoding="utf-8")
            service = [(i, launch, sync, elapsed, represented, int(launch == 67), 1000,
                        start-2, start+2, end-2, end-1, 4096, 24, .2, 1, .125, -.125, 0, 0, 2346, 2355, 4846, 7346)
                       for i, launch, sync, elapsed, represented, start, end, _ in source]
            service_path = result / "b10-powered-service.csv"
            service_path.write_text(csv_text(SERVICE_HEADER.split(","), service), encoding="utf-8")
            report = audit(root, elapsed=True)
            self.assertEqual(report["identity"]["mapOwner"], "StoppedFan")
            self.assertEqual(report["cycles"]["sourceMinusRepresentedTicks"], 0)
            self.assertEqual(report["cycles"]["missedLaunchSlots"], 1)
            self.assertEqual(report["due"]["offNominalLaunchTicks"], [67])
            self.assertEqual(report["due"]["skippedBeforeLastLaunchTicks"], [66])
            self.assertEqual(report["afterStartup"]["cycles"]["missedLaunchSlots"], 1)
            bad = list(service[10])
            bad[8] = 6699
            service[10] = bad
            service_path.write_text(csv_text(SERVICE_HEADER.split(","), service), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "service/frame clock join"):
                audit(root, elapsed=True)
            (result / "evidence.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "excludes solver traces"):
                audit(root, elapsed=True)

    def test_accelerated_progress_must_match_the_selected_speed(self):
        run = dict(startTick=6, endTick=246, measurementCompleted=40)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, "missing accelerated progress"):
                progress_evidence(root, run, "Fast")
            lines = ["measurement\t0/0\t0/40\t6\tFast\t2026-12-13T00:00:00Z",
                     "measurement\t0/0\t20/40\t126\tFast\t2026-12-13T00:00:02Z",
                     "exporting\t0/0\t40/40\t246\tPaused\t2026-12-13T00:00:04Z"]
            path = root / "progress.tsv"
            path.write_text("\n".join(lines), encoding="utf-8")
            self.assertEqual(progress_evidence(root, run, "Fast")["observedTps"], 60)
            with self.assertRaisesRegex(ValueError, "Normal progress"):
                progress_evidence(root, run)
            lines[1] = lines[1].replace("Fast", "Normal")
            path.write_text("\n".join(lines), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Fast progress"):
                progress_evidence(root, run, "Fast")

    def test_nearest_rank_gap_stalls_cycles_and_gc(self):
        frames = parse_frames(StringIO(csv_text(FRAME_HEADER, frame_rows())))
        all_frames = summarize_frames(frames, 1000)
        render = summarize_frames([frame for frame in frames if frame.render_enqueued], 1000)
        self.assertEqual(all_frames["mainWorkMs"],
                         dict(count=3, p50=50., p95=101., p99=101., max=101.,
                              stalls=dict(over50Ms=1, over100Ms=1)))
        self.assertEqual(all_frames["interStartGapMs"]["p50"], 55.)
        self.assertEqual(render["interStartGapMs"]["p99"], 156.)
        self.assertEqual(render["mainThreadCpuCycles"]["total"], 6000000000)
        self.assertEqual(render["mainThreadCpuCycles"]["p50"], 2000000000)
        self.assertEqual(all_frames["gc"], dict(gen0Collections=2, gen1Collections=1, gen2Collections=0,
                                                framesWithCollections=2))

    def test_partial_clock_and_thread_changes_rejected(self):
        source = frame_rows()
        for index, field, value in ((1, 0, 2), (1, 1, 2), (1, 2, 8), (1, 4, 614), (1, 5, 665),
                                    (1, 6, 1001), (1, 7, 0), (1, 8, -1), (1, 11, 2)):
            frames = list(source)
            row = list(frames[index])
            row[field] = value
            frames[index] = row
            with self.subTest(field=field), self.assertRaises(ValueError):
                parse_frames(StringIO(csv_text(FRAME_HEADER, frames)))
        with self.assertRaisesRegex(ValueError, "numeric fields"):
            parse_frames(StringIO(csv_text(FRAME_HEADER, [source[0][:-1]])))
        with self.assertRaisesRegex(ValueError, "no completed render-enqueued frames"):
            parse_frames(StringIO(csv_text(FRAME_HEADER, [(*frame[:-1], 0) for frame in source])))

    def test_due_miss_final_tail_and_legacy_pending_are_distinct(self):
        source = cycle_rows(miss=True, pending=True)
        cycles = parse_cycles(StringIO(csv_text(CYCLE_HEADER, source)), end_tick=source[-1][2], bounded=False)
        summary = summarize_cycles(cycles, 1000)
        self.assertEqual(summary["missedLaunchSlots"], 1)
        self.assertEqual(summary["launchGapsWithMisses"], 1)
        self.assertEqual(summary["launchGapTicks"]["count"], 39)
        self.assertEqual(summary["pendingCycles"], [4])
        self.assertEqual((summary["sourceTicks"], summary["representedTicks"]), (246, 240))
        self.assertEqual(summary["priorResultAgeAtNextSyncTicks"]["p50"], 7)
        groups = parse_due(StringIO(csv_text(DUE_HEADER, due_rows(source))), cycles, held=False)
        result = summarize_due(groups, cycles, 1000, summary["missedLaunchSlots"])
        self.assertEqual(result["skippedBeforeLastLaunchTicks"], [126])
        self.assertEqual(result["dueAfterLastLaunchTicks"], [252])
        self.assertEqual(result["firstAttemptWorkers"]["skipped"]["gas"]["busy"], 1)
        with self.assertRaisesRegex(ValueError, "pending state"):
            parse_cycles(StringIO(csv_text(CYCLE_HEADER, source)), end_tick=source[-1][2], bounded=True)

    def test_held_retries_count_once_at_first_attempt(self):
        source = cycle_rows()
        cycles = parse_cycles(StringIO(csv_text(CYCLE_HEADER, source)), end_tick=source[-1][2], bounded=True)
        rows = due_rows(source, held=True)
        groups = parse_due(StringIO(csv_text(DUE_HEADER, rows)), cycles, held=True)
        result = summarize_due(groups, cycles, 1000, 0)
        self.assertEqual(result["vetoAttempts"], 2)
        self.assertEqual(result["retriedTicks"], [12])
        self.assertEqual(result["firstAttemptWorkers"]["launched"]["local"]["busy"], 1)
        self.assertEqual(result["firstAttemptWorkers"]["launched"]["gas"]["busy"], 0)
        self.assertEqual(result["firstToFinalAttemptMs"]["max"], 20)
        with self.assertRaisesRegex(ValueError, "veto"):
            parse_due(StringIO(csv_text(DUE_HEADER, rows)), cycles, held=False)
        with self.assertRaisesRegex(ValueError, "end in admission"):
            parse_due(StringIO(csv_text(DUE_HEADER, rows[:2] + rows[3:])), cycles, held=True)
        with self.assertRaisesRegex(ValueError, "coverage"):
            parse_due(StringIO(csv_text(DUE_HEADER, rows[:-1])), cycles, held=True)

    def test_startup_boundary_preserves_incoming_source_and_later_misses(self):
        rows = cycle_rows(miss=True)
        for i in range(6, len(rows)):
            n, start, end, source, represented, a, b, pending = rows[i]
            rows[i] = (n, start + 6, end + 6, source + (6 if i == 6 else 0),
                       represented, a + 600, b + 600, pending)
        cycles = parse_cycles(StringIO(csv_text(CYCLE_HEADER, rows)), end_tick=rows[-1][2], bounded=True)
        due = parse_due(StringIO(csv_text(DUE_HEADER, due_rows(rows))), cycles, held=False)
        frames = parse_frames(StringIO(csv_text(FRAME_HEADER, [
            (0, 1, 47, 48, 4790, 4801, 1000, 100, 0, 0, 0, 1),
            (1, 1, 48, 49, 4810, 4815, 1000, 100, 0, 0, 0, 1),
        ])))
        post = after_startup(cycles, frames, due, 1000)
        self.assertEqual(post["incomingMissedSlots"], 1)
        self.assertEqual(post["cycles"]["missedLaunchSlots"], 1)
        self.assertEqual(post["cycles"]["sourceMinusRepresentedTicks"], 12)
        self.assertEqual(post["due"]["skippedBeforeLastLaunchTicks"], [132])
        self.assertEqual(post["due"]["dueAfterLastLaunchTicks"], [258])
        self.assertEqual(post["allCompletedFrames"]["frames"], 1)
        self.assertEqual(summarize_cycles(cycles, 1000)["missedLaunchSlots"], 2)

    def test_elapsed_identity_requires_both_receipts_and_ordinary_clock(self):
        for held in (False, True):
            with self.subTest(held=held), TemporaryDirectory() as directory:
                root = Path(directory)
                write_run(root, bounded=True, held=held)
                for path in (root / "launcher.json", root / "result" / "run.json"):
                    with self.assertRaisesRegex(ValueError, "vent command clock"):
                        audit(root, elapsed=True)
                    receipt = json.loads(path.read_text(encoding="utf-8"))
                    receipt["b10ElapsedVent"] = True
                    path.write_text(json.dumps(receipt), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "vent command clock"):
                    audit(root)
                if held:
                    with self.assertRaisesRegex(ValueError, "vent command clock"):
                        audit(root, elapsed=True)
                else:
                    report = audit(root, elapsed=True)
                    self.assertEqual(report["identity"]["commandClock"], "elapsed")
                    self.assertEqual(report["afterStartup"]["firstCycle"], 7)
                    self.assertEqual(report["afterStartup"]["cycles"]["cycles"], 34)

    def test_held_elapsed_joins_gate_vetoes_and_downstream_rechecks(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            write_elapsed_gate(root)
            report = audit(root, elapsed=True, interval_gate=True)
            self.assertEqual(report["identity"]["mapOwner"], "StoppedFan")
            self.assertNotIn("afterStartup", report)
            self.assertEqual((report["cycles"]["sourceTicks"], report["cycles"]["representedTicks"]), (240, 240))
            self.assertEqual(report["due"]["vetoAttempts"], 2)
            gate = report["intervalGate"]
            self.assertEqual((gate["deadlinesPolled"], gate["vetoAttempts"], gate["settledRechecks"]), (2, 2, 1))
            self.assertEqual(gate["perCycle"][0]["holdTicks"], 11)
            with self.assertRaisesRegex(ValueError, "vent command clock"):
                audit(root, elapsed=True)
            run_path = root / "result" / "run.json"
            run = json.loads(run_path.read_text(encoding="utf-8"))
            run["b10MapOwner"] = "OpenFan"
            run_path.write_text(json.dumps(run), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "StoppedFan map owner"):
                audit(root, elapsed=True, interval_gate=True)

    def test_held_elapsed_rejects_crossed_dispatch_attempts_and_timing(self):
        for field, value, error in (
            ("generation", 2, "owner, dispatch or clock"), ("mapOwner", "FullFan", "owner, dispatch or clock"),
            ("polls", 5, "gate/due poll counts"), ("holdTicks", 20, "outside due timestamps"),
            ("taskEnd", 1170, "worker body ended after gate admission"),
        ):
            with self.subTest(field=field), TemporaryDirectory() as directory:
                root = Path(directory)
                write_elapsed_gate(root)
                path = root / "result" / "evidence.json"
                trace = json.loads(path.read_text(encoding="utf-8"))
                first = trace["samples"][0]
                if field in ("polls", "holdTicks"):
                    gate = first["micTiming"]["intervalGate"]
                    gate[field] = value
                    if field == "polls":
                        gate["rechecks"] += 1
                elif field == "taskEnd":
                    first["micTiming"][field] = value
                else:
                    first[field] = value
                path.write_text(json.dumps(trace), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, error):
                    audit(root, elapsed=True, interval_gate=True)

    def test_all_three_arms_and_exact_completion_identity(self):
        for bounded, held in ((False, False), (True, False), (True, True)):
            with self.subTest(bounded=bounded, held=held), TemporaryDirectory() as directory:
                root = Path(directory)
                write_run(root, bounded=bounded, held=held)
                report = audit(root)
                self.assertEqual(report["identity"]["clockMode"], "held" if held else "ordinary")
                self.assertEqual(report["identity"]["numericalSchedule"], "BoundedInterior" if bounded else "Legacy")
                self.assertEqual(report["allCompletedFrames"]["frames"], 3)
                self.assertEqual(report["renderEnqueuedFrames"]["frames"], 2)
                (root / "isolated-ready.txt").write_text("c149c429-8235-4645-b16a-33116d2d6720", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "MVID"):
                    audit(root)

    def test_accelerated_arms_require_explicit_speed_and_preserve_clock_scope(self):
        for speed in ("Fast", "Superfast"):
            for bounded, held in ((False, False), (True, False), (True, True)):
                with self.subTest(speed=speed, bounded=bounded, held=held), TemporaryDirectory() as directory:
                    root = Path(directory)
                    write_run(root, bounded=bounded, held=held, speed=speed)
                    report = audit(root, speed=speed)
                    self.assertEqual(report["identity"]["timeSpeed"], speed)
                    self.assertEqual(report["acceleratedEvidence"]["speedReadback"]["samples"], 40)
                    self.assertEqual(report["cycles"]["missedLaunchSlots"], 0 if held else 1)
                    self.assertGreater(report["acceleratedEvidence"]["launchToFirstDueAttemptMs"]["count"], 0)
                    with self.assertRaisesRegex(ValueError, "Normal requires"):
                        audit(root)
                    with self.assertRaisesRegex(ValueError, "clock speed disagree"):
                        audit(root, speed="Superfast" if speed == "Fast" else "Fast")
                    if bounded:
                        launch = json.loads((root / "launcher.json").read_text(encoding="utf-8"))
                        run = json.loads((root / "result" / "run.json").read_text(encoding="utf-8"))
                        self.assertIsNone(timing_request(root, launch, run, timing_only=True, interval_gate=held,
                                                         bounded=True, speed=speed))
                        with self.assertRaisesRegex(ValueError, "accelerated frame clock timing scope"):
                            timing_request(root, launch, run, interval_gate=held, bounded=True, speed=speed)

    def test_wrong_actual_speed_and_worker_clock_are_rejected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            write_run(root, bounded=True, held=False, speed="Fast")
            path = root / "result" / "evidence.json"
            evidence = json.loads(path.read_text(encoding="utf-8"))
            sample = evidence["samples"][19]
            sample["speed"] = "Normal"
            path.write_text(json.dumps(evidence), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "actual frame clock speed.*cycle 20"):
                audit(root, speed="Fast")
            sample["speed"] = "Fast"
            sample["micTiming"]["launchTick"] += 6
            path.write_text(json.dumps(evidence), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "worker/frame clock join.*cycle 20"):
                audit(root, speed="Fast")

    def test_accelerated_gate_cannot_admit_late_final_sync(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            write_run(root, bounded=True, held=True, speed="Superfast", final_lag=8)
            with self.assertRaisesRegex(ValueError, "accelerated interval cadence at cycle 40"):
                audit(root, speed="Superfast")


if __name__ == "__main__":
    unittest.main()
