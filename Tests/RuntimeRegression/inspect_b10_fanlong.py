"""Inspect the isolated B-v4 ordinary bounded FanLong replay."""
import argparse
from itertools import pairwise
import json
import math
from pathlib import Path
import re
from uuid import UUID

from audit_b10_frame_clock import Cycle, INTERVAL, milliseconds, parse_cycles, parse_due, parse_frames
from audit_b10_frame_clock import summarize_cycles, summarize_due, summarize_frames
from inspect_b06_vent_candidate import LONG_SELECTED, LONG_STAGES, PHYSICAL_LIMITS, PORTS, REFERENCE_LIMITS, SAVE
from inspect_b06_vent_candidate import fan_long_report
from inspect_b10_coast import expect, fan_observations, powered_clocks, timed_terminal_exports, validate_sample
from inspect_b10_cycle_fault import obj, read, rows
from inspect_b10_immediate_powered import FAN_LONG, inspect_terminal, screen_flags
from inspect_b10_immediate_vent import finite
from inspect_b10_interior_vent import BOUNDED_SCHEDULE, BOUNDED_TOTALS, WORK
from inspect_b10_interior_vent import cost_evidence, key_values, mic_timing_evidence, registration_evidence, worker_stages
from inspect_b10_no_coarse import no_floor
from review_observation_checks import TRAJECTORY, need, port_cells, samples, window


CYCLES = 350
MAP_OWNER = "StagedFan"
FAN_SCHEDULE = "0:0,50:10,100:50,150:100,250:0"
ROOM_CELLS = {"ductRoom": 35, "A": 35, "B": 15, "bathroom": 15}
COMMAND_CHANGES = tuple(start+1 for start, _, _ in LONG_STAGES if start)
FRAME_FILES = ("b10-clock-cycles.csv", "b10-due.csv", "b10-frames.csv")


def fan_command(cycle):
    if cycle == 0:
        return 0
    return next(command for start, end, command in LONG_STAGES if start < cycle <= end)


def validate_identity(root, launch, run, trace, fixture, *, held=False):
    expect(launch, dict(
        schema="ao.regression-launch.v1", operation="run", fixture="B", scenario="Default", solver="RhsOnly",
        profile="Off", gameVersion="1.7.5028 rev893", geometryVersion=4, warmup=0, measure=CYCLES,
        roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1, ductPressurePa=200,
        lobePressureDifferencePa=200, loadMethod="ExplicitGameDataSaveLoader", runInBackground=True,
        matrixTrace=False, repeatIndex=1, b10CycleFault="OrdinaryDirectFan", b10Schedule=BOUNDED_SCHEDULE,
        b10MapOwner=MAP_OWNER, fanSchedule=FAN_SCHEDULE, doorSchedule="0:0", ventSchedule="0:0",
        grillePort="insideA", grilleSchedule="0:1", ductSchedule="0:1"), "FanLong launcher")
    expect(run, dict(
        schema="ao.regression-window.v1", scenario="Default", solver="RhsOnly", profile="Off",
        status="completed", reason="target_reached", measurementTarget=CYCLES, measurementCompleted=CYCLES,
        warmupTarget=0, warmupCompleted=0, pressureIterations=24, jacobiConfigured=False, mapId=0,
        armTick=1, startTick=6, intervalTicks=6, b10DirectAffine=True, b10Schedule=BOUNDED_SCHEDULE,
        b10MapOwner=MAP_OWNER), "FanLong run")
    frame_mode = launch.get("b10FrameClock", False)
    need(type(frame_mode) is bool and run.get("b10FrameClock", False) is frame_mode,
         "FanLong frame clock identity")
    for receipt in (launch, run):
        no_floor(receipt)
        need(receipt.get("b10MicIntervalGate", False) is held and not (held and frame_mode),
             "FanLong interval gate identity")
        need(not any(receipt.get(k) for k in (
            "b10Coast", "b10ElapsedVent", "b10MicTimingOnly", "b10MatchedR10",
            "b10Delivery", "b10Save", "b10PauseCollector", "b10ImmediateFault", "b10StagedNoCoarse",
            "b06Projection", "b06R10ControlRows", "b06VentAffine", "b05Affine", "b07bPacing",
            "b07bAccounting", "temporalProbe", "completedMist", "speedProbe", "b10FrameSpeed",
        )), "ordinary FanLong options")
    loaded = UUID(launch["assemblyMvid"])
    need(loaded.int != 0 and loaded == UUID(run["assemblyMvid"]) == UUID(read(root / "isolated-ready.txt").strip())
         and re.fullmatch(r"[0-9a-fA-F]{64}", launch["assemblySha256"])
         and re.fullmatch(r"[0-9a-f]{40}", launch["revision"])
         and launch["baseSaveSha256"].lower() == SAVE
         and type(run.get("endTick")) is int and run["endTick"] > 6, "FanLong loaded build, base and clock identity")
    expect(trace, dict(schema="ao.b10.independent-dispatch.v1", completedSolves=CYCLES, mapId=run["mapId"],
                       startGameTick=run["startTick"], exportGameTick=run["endTick"]), "FanLong dispatch")
    expect(fixture, dict(schema="ao.regression-fixture.v1", fixture="B", scenario="Default", geometryVersion=4,
                         originX=89, originZ=4, roomGaugePa=200, lobePressureDifferencePa=200,
                         powerPolicy="ideal_at_launch", fanX=104, fanZ=9, fanDirX=1, fanDirZ=0,
                         ductRoomCells=35, aCells=35, bCells=15, bathroomCells=15, ventX=95, ventZ=29), "FanLong fixture")
    return frame_mode


def recurring_service(cycles, work, frequency, *, exports=LONG_SELECTED):
    # Count scheduled instants strictly between launches. A pending
    # dispatch can start off the six-tick grid and shorten the next gap.
    def skipped(a, b):
        return (b.launch_tick - 1) // INTERVAL - a.launch_tick // INTERVAL

    rest = cycles[6:]
    summary = summarize_cycles(rest, frequency)
    gaps = [(a.ordinal, skipped(a, b)) for a, b in pairwise(rest) if skipped(a, b)]
    summary.update(missedLaunchSlots=sum(count for _, count in gaps),
                   launchGapsWithMisses=len(gaps),
                   offNominalLaunchTicks=[c.launch_tick for c in rest if c.launch_tick % INTERVAL])
    tasks = [(s["cycle"], s["micTiming"]["taskEnd"] - s["micTiming"]["taskStart"]) for s in work[6:]]
    return dict(firstCycle=rest[0].ordinal, incomingMissedSlots=skipped(cycles[5], rest[0]),
                cycles=summary, missedAfterExport=sum(n for i, n in gaps if i in exports),
                missedAfterDeferredCapture=sum(n for i, n in gaps if i in LONG_SELECTED and i not in exports),
                missedAfterOther=sum(n for i, n in gaps if i not in LONG_SELECTED),
                workerMs=milliseconds((ticks for _, ticks in tasks), frequency),
                workerWithoutSelectedExportsMs=milliseconds(
                    (ticks for i, ticks in tasks if i not in exports), frequency))


def verify_clocks(result, run, work, frame_mode, *, held=False):
    prepared = rows(result / "b10-powered-cycles.csv")
    need(len(prepared) == len(work) == CYCLES, "FanLong powered and worker cycle coverage")
    cycles, prior_launch, prior_sync = [], 0, run["armTick"]
    for ordinal, (row, sample) in enumerate(zip(prepared, work, strict=True), 1):
        launch, sync, source, pending = (int(row[k]) for k in ("launchTick", "syncTick", "elapsedTicks",
                                                               "pendingDuctGasAfterSync"))
        need(prior_sync <= launch < sync and launch - prior_launch == source > 0
             and (ordinal > 1 or launch == 6) and pending == 0 and ("intervalGate" in sample["micTiming"]) == held,
             f"FanLong ordinary launch and consumed batch at solve {ordinal}")
        raw = sample["micTiming"]
        cycles.append(Cycle(ordinal, launch, sync, source, 6, raw["launch"], raw["sync"], pending))
        prior_launch, prior_sync = launch, sync
    clocks = [run["armTick"], *(c.sync_tick for c in cycles)]
    window(clocks, run)
    admission = read(result / "b10-production-topology.csv").splitlines()
    need(admission == [f"{c.launch_tick},{stage},AffineCandidate,FanCandidate"
                       for c in cycles for stage in ("registry", "graph")], "FanLong map admissions")
    exports = timed_terminal_exports(run, LONG_SELECTED)
    registration = registration_evidence([c.source_ticks for c in cycles], clocks, run, True,
                                         terminal_cycles=exports)
    timing = mic_timing_evidence(work, registration, run, required=True, terminal_cycles=exports, interval_gate=held)
    if held:
        need(all(c.launch_tick == 6*c.ordinal and c.source_ticks == 6 for c in cycles),
             "FanLong held service calendar")
        spans = run["micFrameTicks"]
        need(isinstance(spans, list) and 0 < len(spans) <= 65536 and
             all(type(v) is int and v > 0 for v in spans), "invalid map frame intervals")
        ms = sorted(v*1000/timing["stopwatchFrequency"] for v in spans)
        timing["mapFrameSpacingMs"] = dict(count=len(ms), p95=ms[(95*len(ms)-1)//100],
                                           maximum=ms[-1], above100=sum(v > 100 for v in ms))
    costs = cost_evidence(work, True, terminal_cycles=exports)
    frequency = timing["stopwatchFrequency"]
    need(costs["stopwatchFrequency"] == frequency, "FanLong clock frequency")
    powered_clocks(cycles, prepared, work, frequency)
    timing.pop("matchedComparisonCycles", None)
    costs["excludedTerminalExports"] = list(exports)
    costs["deferredCaptures"] = [] if exports else list(LONG_SELECTED)
    stage_presence = ["workerStages" in sample for sample in work]
    need(not any(stage_presence) or all(stage_presence), "FanLong partial worker stage coverage")
    cycle_report = summarize_cycles(cycles, frequency)
    # Ordinary work can dispatch from coarseSimulationPending between hash ticks.
    starts = [c.launch_tick for c in cycles]
    cycle_report["missedLaunchSlots"] = len(set(range(run["startTick"], starts[-1], 6)) - set(starts))
    cycle_report["launchGapsWithMisses"] = sum(((a // 6 + 1) * 6) < b for a, b in pairwise(starts))
    cycle_report["offNominalLaunchTicks"] = registration["offNominalRegistrationTicks"]
    report = dict(cycles=cycle_report, registration=registration, timing=timing, costs=costs,
                  workerStages=worker_stages(work, expected_count=CYCLES) if all(stage_presence) else None)
    if not held:
        report["afterStartup"] = recurring_service(cycles, work, frequency, exports=exports)
    present = [(result / name).is_file() for name in FRAME_FILES]
    need(present == [frame_mode]*len(FRAME_FILES), "FanLong frame clock inventory")
    if frame_mode:
        with (result / FRAME_FILES[0]).open(encoding="utf-8-sig", newline="") as stream:
            framed = parse_cycles(stream, end_tick=run["endTick"], bounded=True, expected_count=CYCLES)
        with (result / FRAME_FILES[1]).open(encoding="utf-8-sig", newline="") as stream:
            due = parse_due(stream, framed, held=False)
        with (result / FRAME_FILES[2]).open(encoding="utf-8-sig", newline="") as stream:
            frames = parse_frames(stream)
        need(frames[0].frequency == frequency
             and framed[0].launch <= frames[0].start and frames[-1].end <= framed[-1].sync
             and framed[0].launch_tick <= frames[0].tick_start and frames[-1].tick_end <= framed[-1].sync_tick,
             "FanLong completed frame clock inside the replay")
        powered_clocks(framed, prepared, work, frequency)
        frame_cycles = summarize_cycles(framed, frequency)
        report["frameClock"] = dict(
            cycles=frame_cycles, due=summarize_due(due, framed, frequency, frame_cycles["missedLaunchSlots"]),
            allCompletedFrames=summarize_frames(frames, frequency),
            renderEnqueuedFrames=summarize_frames([f for f in frames if f.render_enqueued], frequency))
    return cycles, clocks, report


def verify_observations(result, clocks):
    flows, trajectory, topology, vents, fans = (rows(result / f"{name}.csv")
                                               for name in ("flows", "trajectory", "topology", "vent", "fan"))
    need(samples(flows, CYCLES, "port", PORTS, ("standardVolumeFlow",)) == clocks
         and samples(trajectory, CYCLES, "region", ROOM_CELLS, TRAJECTORY) == clocks
         and samples(topology, CYCLES, None, (None,), ()) == clocks, "FanLong synchronized fixture coverage")
    port_cells(flows, PORTS)
    by_flow = {(int(row["cycle"]), PORTS[row["port"]]): (int(row["gameTick"]), float(row["standardVolumeFlow"]))
               for row in flows}
    need(all(by_flow[0, cell][1] == 0 for cell in PORTS.values()), "FanLong seed grille flows")
    need(samples(vents, CYCLES, None, (None,), ("speedLimitMps", "ventGaugePa", "ventWindMps")) == clocks,
         "FanLong vent clock")
    for row in vents:
        expect(row, dict(commandOpen="0", actualOpen="0", portCells="15", bathroomCells="15", aggregateCount="2"),
               "FanLong sealed vent")
        need(all(float(row[k]) == 0 for k in ("speedLimitMps", "ventGaugePa", "ventWindMps")), "FanLong vent readout")
    for row in topology:
        expect(row, dict(doorOpen="0", roomSealed="1", roomCells="35", grillePort="insideA", grilleOpen="1",
                         ductConnected="1", ductNodes="42", ductComponents="1",
                         **{f"{port}Component": "0" for port in PORTS}), "FanLong topology")
    for row in trajectory:
        need(int(row["cells"]) == ROOM_CELLS[row["region"]]
             and float(row["minGaugePa"]) <= float(row["meanGaugePa"]) <= float(row["maxGaugePa"])
             and float(row["minTempC"]) <= float(row["maxTempC"]) and float(row["maxWindMps"]) >= 0,
             "FanLong trajectory bounds")
    return fans, flows, trajectory, by_flow


def verify_map_sample(sample, cycle, by_flow):
    no_floor(sample)
    need(sample.get("mapOwner") == MAP_OWNER, f"FanLong staged map owner at solve {cycle.ordinal}")
    validate_sample(sample, cycle.ordinal, cycle.sync_tick, True, PORTS, by_flow)
    need(sample["boundedRows"] >= 264 and 0 < sample["boundedNonzeros"] <= 1_048_576 + 250**2
         and sample["boundedWork"] <= 112_000_000, "FanLong bounded factor capacity and support")
    # The graph's direct Finish publishes a signed standard flow per port.
    need(type(sample.get("queueDt")) in (int, float) and finite(sample["queueDt"], "queueDt") > 0,
         "FanLong finite queued dt")


def inspect(root, *, held=False):
    result = root / "result"
    launch, run, trace, fixture = (obj(path) for path in (root / "launcher.json", result / "run.json",
                                                         result / "evidence.json", result / "fixture.json"))
    frame_mode = validate_identity(root, launch, run, trace, fixture, held=held)
    drain = key_values(result / "b10-ordinary-nominal.txt")
    need(drain == dict(schema="ao.b10.ordinary-nominal.v1", collections=str(CYCLES), pendingGas="False",
                       localConsumed="True", gasConsumed="True", failure="False")
         and not (root / "bootstrap-error.txt").exists() and not any((result / name).exists() for name in (
             "failure.txt", "b10-ordinary-fault.txt", "b07b-ticks.csv", "b10-accounting-cycles.csv"))
         and not any(result.glob("b10-port-block-rejected-*.csv")), "FanLong ordinary map collection without containment")
    need({p.name for p in result.glob("b10-direct-terminal-*.json")} ==
         {f"b10-direct-terminal-{c:04d}.json" for c in LONG_SELECTED}, "FanLong selected reference coverage")
    work = trace["samples"]
    cycles, clocks, clock_report = verify_clocks(result, run, work, frame_mode, held=held)
    fan_rows, flows, trajectory, by_flow = verify_observations(result, clocks)
    for sample, cycle in zip(work, cycles, strict=True):
        verify_map_sample(sample, cycle, by_flow)
    fans = fan_observations(fan_rows, [s["queueDt"] for s in work], clocks, command_at=fan_command)
    response = fan_long_report(fan_rows, trajectory, flows)
    references = [inspect_terminal(result, work[c-1], by_flow, FAN_LONG, bounded=True) for c in LONG_SELECTED]
    need(all(ref["referenceLimits"] == REFERENCE_LIMITS and ref["referenceWithinOriginalLimits"]
             and ref["projectedWithinLimit"] for ref in references), "original FanLong numerical and projected gates")
    def peak_gauge(row):
        return max(abs(float(row["minGaugePa"])), abs(float(row["maxGaugePa"])))

    coldest = min(trajectory, key=lambda row: float(row["minTempC"]))
    peak = max(trajectory, key=peak_gauge)
    metrics = dict(
        maxGaugePa=peak_gauge(peak),
        maxWindMps=max(float(row["maxWindMps"]) for row in trajectory),
        minTempC=float(coldest["minTempC"]),
        maxTempC=max(float(row["maxTempC"]) for row in trajectory),
        maxGrilleQ=max(abs(q) for _, q in by_flow.values()))
    failed = [k for k, cap in PHYSICAL_LIMITS.items() if (metrics[k] < cap if k == "minTempC" else metrics[k] > cap)]
    return dict(
        schema="ao.b10.fanlong-inspection.v1", cycles=CYCLES, numericalSchedule=BOUNDED_SCHEDULE, mapOwner=MAP_OWNER,
        assemblyMvid=run["assemblyMvid"], assemblySha256=launch["assemblySha256"], revision=launch["revision"],
        baseSaveSha256=SAVE, queueDrain=drain, portReceipts=CYCLES*len(PORTS),
        numericalDisposition="PASS_BOUNDED_SELECTED_REFERENCE_AND_PROJECTED_GROUPS",
        physicalDisposition="HOLD_PHYSICAL_REVIEW_OPEN",
        physicalScreen=dict(metrics=metrics, limits=PHYSICAL_LIMITS, withinOriginalScreen=not failed, failed=failed,
                            coldestObservation=coldest, peakAbsoluteGaugeObservation=peak),
        pressureScreens=screen_flags(work, trajectory), selectedReferences=references, fanResponse=response,
        fan=dict(requestSchedule=FAN_SCHEDULE, history=fans, power="IDEAL_AT_LAUNCH_MODEL_WATTS",
                 firstSnappedCycle=next((row["cycle"] for row in fans[251:] if row["spin"] == 0), None)),
        transitions=[dict(cycle=c, launchTick=cycles[c-1].launch_tick, syncTick=clocks[c],
                          requestedPercent=fans[c]["requestedPercent"], appliedSpeed=fans[c]["appliedSpeed"])
                     for c in COMMAND_CHANGES],
        queuedVolume=dict(
            signedByCell={cell: math.fsum(by_flow[c.ordinal, cell][1]*work[c.ordinal-1]["queueDt"] for c in cycles)
                          for cell in PORTS.values()},
            maxAbsNetPerCycle=max(abs(math.fsum(q*s["queueDt"] for q in s["queuedQ"])) for s in work)),
        work={key: sum(s[key] for s in work) for key in (*WORK, *BOUNDED_TOTALS)}, clock=clock_report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--interval-gate", action="store_true")
    args = parser.parse_args()
    report = inspect(args.root, held=args.interval_gate)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["numericalDisposition"], report["physicalDisposition"], report["cycles"])
