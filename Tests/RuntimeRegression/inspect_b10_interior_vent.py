"""Inspect an isolated B-v4 or BIndependent VentCycle run.

Apply the original B06 limits on B v4 and report them for comparison on
BIndependent. The selected terminal rows support fixed-operator checks.
The six transition receipts describe epoch changes without exposing each
window's operands. Failed and incomplete runs retain their own disposition.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from itertools import accumulate, pairwise
import json
import math
from pathlib import Path
import re
from statistics import median
from struct import pack, unpack
from uuid import UUID

from audit_b04d_reference import reference
from audit_b10_frame_clock import FRAME_SPEEDS, csv_rows, speed_observations, unsigned_fields, validate_speed_request
from audit_b10_vent_clocks import launch_intervals
from inspect_b06_vent_candidate import PROJECTED_LIMIT, REFERENCE_LIMITS, projected
from inspect_b10_cycle_fault import need, obj, read
from inspect_b10_immediate_vent import PORTS, REGIONS, SAVE, SELECTED, finite, rows, validate_groups, vent_faces, vent_is_open
from inspect_b10_independent_fixture import NAME as INDEPENDENT_NAME, disjoint_balance, validate_independent_fixture, validate_independent_vent_groups
from inspect_b10_speed import expect, observations, physical_screen


SCHEDULE = "InteriorMic"
BOUNDED_SCHEDULE = "BoundedInterior"
CYCLES = 40
SIZE = 250
TRANSITION_SWEEPS = (4, 8, 12, 16, 20, 23)
WORK = ("factorBuilds", "micSteps", "micCapped", "micReuses", "sweeps", "windows", "callbacks", "coarseCorrections")
BOUNDED_WORK = ("boundedRows", "boundedBuilds", "boundedNonzeros", "boundedWork", "triangularVisits", "liftVisits")
BOUNDED_TOTALS = ("boundedBuilds", "boundedWork", "triangularVisits", "liftVisits")
SCREENS = ("referencePass", "ductProjectionPass", "aggregateProjectionPass")
COST_FIELDS = ("frequency", "solve", "gen0", "collectCalls", "collectTotal", "collectPeak")
MIC_STAMPS = ("launch", "taskQueued", "taskStart", "solveStart", "solveEnd", "taskEnd", "sync")
# The float32 value may be serialized as .2 or expanded to its exact value.
GATE_SOLVER_DT = (0.2, unpack("!f", pack("!f", 0.2))[0])
PAUSED_HEADER = ("cycle", "launchTick", "syncTick", "resumeTick", "pauseFrame", "collectFrame", "resumeFrame",
                 "pauseStamp", "collectStamp", "resumeStamp", "liveAtPause", "queuedBefore", "queuedAfter",
                 "collections", "sourceTicks")
MIC_SPANS = {
    "launchToQueueMs": ("launch", "taskQueued"),
    "queueToTaskStartMs": ("taskQueued", "taskStart"),
    "taskStartToSolveMs": ("taskStart", "solveStart"),
    "solveMs": ("solveStart", "solveEnd"),
    "solveEndToTaskEndMs": ("solveEnd", "taskEnd"),
    "taskEndToSyncMs": ("taskEnd", "sync"),
    "workerTaskMs": ("taskStart", "taskEnd"),
    "launchToTaskStartMs": ("launch", "taskStart"),
    "solveStartToSyncMs": ("solveStart", "sync"),
    "launchToSyncMs": ("launch", "sync"),
}


def request(root, launch, run, *, mvid=None, sha256=None, timing_only=False, interval_gate=False, bounded=False,
            independent=False, save_sha256=None, speed="Normal", paused=False):
    validate_speed_request(launch, run, speed)
    need(speed == "Normal" or (bounded and timing_only and not independent), "accelerated frame clock timing scope")
    need(all(row.get("b10PauseCollector", False) is paused for row in (launch, run)),
         "paused collector launcher/run markers and explicit inspection mode")
    need(not paused or (bounded and interval_gate and not timing_only and not independent and speed == "Normal"
                        and not any(row.get("b10FrameClock") for row in (launch, run))), "paused collector scope")
    need(not launch.get('b10ElapsedVent') and not run.get('b10ElapsedVent'),
         "elapsed requests require the elapsed vent comparator")
    need((independent and bounded and not timing_only and not interval_gate and save_sha256 is not None)
         or (not independent and save_sha256 is None), "BIndependent requires --bounded --independent --save-sha256 and full captures")
    schedule = BOUNDED_SCHEDULE if bounded else SCHEDULE
    expect(launch, {
        "schema": "ao.regression-launch.v1", "operation": "run", "fixture": INDEPENDENT_NAME if independent else "B",
        "scenario": "Default", "solver": "RhsOnly", "profile": "Off", "gameVersion": "1.7.5028 rev893",
        "geometryVersion": 5 if independent else 4, "warmup": 0, "measure": CYCLES, "roomWidth": 12, "roomHeight": 12,
        "corridorLength": 9, "corridorWidth": 1, "matrixTrace": False, "runInBackground": True,
        "b10CycleFault": "OrdinaryDirectFan", "b10Schedule": schedule, "fanSchedule": "0:0",
        "ventSchedule": "0:0,10:1,30:0", "doorSchedule": "0:0", "grillePort": "insideA",
        "grilleSchedule": "0:1", "ductSchedule": "0:1",
    }, "launcher")
    # Early MIC carriers omitted these keys when the default seeds were used.
    pressure_default = None if bounded else 200
    need(launch.get("ductPressurePa", pressure_default) == launch.get("lobePressureDifferencePa", pressure_default) == 200,
         "launcher nominal pressure")
    if not independent:
        need(launch.get("baseSaveSha256", "").upper() == SAVE, "pinned B-v4 prepared save")
    need(not any(launch.get(key) for key in (
        "b05Affine", "b06VentAffine", "b06Projection", "b06R10ControlRows", "b07bPacing",
        "b07bAccounting", "b10ImmediateFault", "b10StagedNoCoarse", "temporalProbe",
        "b10PortFloor", "completedMist",
    )), "unexpected VentCycle launch option")
    loaded = UUID(launch["assemblyMvid"])
    digest = launch.get("assemblySha256", "")
    need(loaded.int != 0 and loaded == UUID(run["assemblyMvid"]) == UUID(read(root / "isolated-ready.txt").strip())
         and (mvid is None or loaded == UUID(mvid)), "loaded assembly MVID")
    need(re.fullmatch(r"[0-9a-fA-F]{64}", digest) and (sha256 is None or digest.lower() == sha256.lower()),
         "launcher assembly hash")
    need(re.fullmatch(r"[0-9a-f]{40}", launch.get("revision", "")), "launcher revision")
    expect(run, {
        "schema": "ao.regression-window.v1", "scenario": "Default", "solver": "RhsOnly", "profile": "Off",
        "warmupTarget": 0, "warmupCompleted": 0, "measurementTarget": CYCLES,
        "pressureIterations": 24, "jacobiConfigured": False, "temporalProbe": False,
        "armTick": 1, "startTick": 6, "intervalTicks": 6, "b10DirectAffine": True, "b10Schedule": schedule,
    }, "run")
    need(launch.get("b10MicTimingOnly", False) is timing_only and run.get("b10MicTimingOnly", False) is timing_only,
         "timing-only launcher/run markers and explicit inspection mode")
    need(launch.get("b10MicIntervalGate", False) is interval_gate and
         run.get("b10MicIntervalGate", False) is interval_gate, "interval-gate launcher/run markers and explicit inspection mode")
    if independent:
        return validate_independent_fixture(root, launch, run, save_sha256)
    expect(obj(root / "result" / "fixture.json"), {
        "geometryVersion": 4, "fixture": "B", "roomGaugePa": 200, "lobePressureDifferencePa": 200,
        "ventOpenSpeedMps": 10, "ventX": 95, "ventZ": 29,
    }, "fixture")


def sample_work(sample, cycle, *, bounded=False, port_rows=None, allow_bounded_mic=False,
                expected_components=(0, 0, 0, 0)):
    schedule = BOUNDED_SCHEDULE if bounded else SCHEDULE
    expect(sample, {"cycle": cycle, "path": "CoupledRhsSor", "numericalSchedule": schedule,
                    "generation": cycle, "components": list(expected_components), "seedPolicy": "WorkingOnly",
                    "sweeps": 24, "windows": 7, "callbacks": 6, "coarseCorrections": 0, "coarseSkips": 0},
           f"sample {cycle}")
    need("portFloorMask" not in sample, "unexpected port-floor path")
    for field in (*WORK, "micRows", "epoch", "gc0", "gameTick", "coarseSkips"):
        need(type(sample.get(field)) is int and sample[field] >= 0, f"invalid {field} at solve {cycle}")
    need(1 <= sample["factorBuilds"] == sample["epoch"] <= 7, f"factor/epoch work at solve {cycle}")
    if bounded:
        for field in BOUNDED_WORK:
            need(type(sample.get(field)) is int and sample[field] >= 0, f"invalid {field} at solve {cycle}")
        if port_rows is None:
            port_rows = len(set(PORTS.values()))
        if allow_bounded_mic and sample["boundedBuilds"] == 0:
            need(not any(sample[k] for k in BOUNDED_WORK)
                 and port_rows < sample["micRows"] <= (SIZE - 2)**2
                 and sample["micSteps"] <= 1536 and sample["micCapped"] + sample["micReuses"] <= 24,
                 f"bounded MIC work at solve {cycle}")
        else:
            coupled_rows = sample["boundedRows"]
            # The selected system contains the distinct port cells and at least
            # one nonport row. Each nonport row has a stored diagonal entry.
            need(port_rows < coupled_rows <= (SIZE - 2)**2 and sample["boundedNonzeros"] >= coupled_rows - port_rows
                 and sample["boundedBuilds"] == sample["factorBuilds"]
                 and sample["triangularVisits"] > 0 and sample["liftVisits"] > 0
                 and all(sample[k] == 0 for k in ("micRows", "micSteps", "micCapped", "micReuses")),
                 f"bounded direct work at solve {cycle}")
    else:
        need(sample["micSteps"] <= 1536 and sample["micCapped"] + sample["micReuses"] <= 24
             and 0 < sample["micRows"] <= SIZE**2 and not any(sample.get(k) for k in BOUNDED_WORK),
             "InteriorMic work bounds")
    for field, limit in (("rawPa", 2000), ("storedPa", 2000), ("rawQ", 40), ("storedQ", 40),
                         ("frameMaxPa", 2000), ("frameMaxQ", 40)):
        need(0 <= finite(sample.get(field), field) <= limit, f"{field} at solve {cycle}")
    for field in ("solveMs", "solveToSyncMs"):
        need(finite(sample.get(field), field) >= 0, f"negative {field} at solve {cycle}")


def terminal(result, sample, *, bounded=False, fixture=None):
    cycle = sample["cycle"]
    ports = list((PORTS if fixture is None else fixture.ports).values())
    direct = obj(result / f"b10-direct-terminal-{cycle:04d}.json")
    expect(direct, {"schema": "ao.b10.direct-terminal.v1", "solve": cycle, "generation": cycle,
                    "numericalSchedule": BOUNDED_SCHEDULE if bounded else SCHEDULE, "width": SIZE, "height": SIZE,
                    "portCells": ports, "components": [0] * 4, "open": [1] * 4,
                    "order": list(range(4)), "counts": [4], "starts": [0], "offsets": [0]},
           f"terminal {cycle}")
    need(not any(key in direct for key in ("baseRhs", "protocol", "nozzlePumps")), "unexpected terminal source law")
    if fixture is None:
        groups = validate_groups(direct, vent_is_open(cycle))
        groups["ventFaces"] = vent_faces(direct, cycle)
    else:
        groups = validate_independent_vent_groups(direct, vent_is_open(cycle), fixture)
        groups["ventFaces"] = vent_faces(direct, cycle, vent_cell=fixture.vent_cell)
    if bounded:
        represented_support = set(direct["portCells"]).union(*direct["coarseGroups"])
        need(len(represented_support) <= (sample["boundedRows"] or sample["micRows"]),
             f"bounded terminal support at solve {cycle}")
    transitions = direct.get("scheduleTransitions")
    need(isinstance(transitions, list) and len(transitions) == len(TRANSITION_SWEEPS), "selected six callback receipts")
    epoch = 1
    for transition, sweep in zip(transitions, TRANSITION_SWEEPS):
        change = transition.get("change")
        need(type(change) is int and 0 <= change <= 3 and type(transition.get("after")) is int,
             "transition change mask")
        expect(transition, {"sweep": sweep, "before": epoch, "after": epoch + int(change != 0)}, "transition")
        epoch = transition["after"]
    need(epoch == sample["epoch"], "selected terminal epoch")

    pa, fq = (finite(direct.get(key), key) for key in ("paPerUnit", "fPerQ"))
    need(pa > 0 and fq > 0 and direct.get("exactFlow") == direct.get("recordedFlow")
         and len(direct["exactFlow"]) == len(direct["f0"]) == 4 and len(direct["packedY"]) == 16,
         "terminal passive response")
    for g, (cell, observed) in enumerate(zip(ports, sample["ports"])):
        exact = finite(direct["f0"][g], "f0")
        for j, port in enumerate(ports):
            exact += finite(direct["packedY"][4*g+j], "packedY") * direct["pressure"][port]
        native = finite(direct["exactFlow"][g], "exactFlow")
        need(math.isclose(exact, native, rel_tol=2e-12, abs_tol=2e-12)
             and native / fq == observed["recordedQ"]
             and direct["pn"][cell] * pa == observed["initialPa"]
             and direct["pressure"][cell] * pa == observed["terminalPa"], "terminal pressure/flow join")

    scores = reference(direct, direct, SIZE, SIZE, regions=None if fixture is None else fixture.regions)
    if fixture is not None:
        need(all(type(scores[key]) in (float, int) and math.isfinite(scores[key]) and scores[key] >= 0
                 for key in REFERENCE_LIMITS), "BIndependent finite whole-operator reference metrics")
    duct = projected(direct, direct["ductGroups"])
    aggregate = projected(direct, direct["coarseGroups"])
    need(len(duct) == 3 and len(aggregate) == len(groups["coarseGroupCells"])
         and all(math.isfinite(v) for v in [*duct, *aggregate]), "projected residual coverage")
    if fixture is not None:
        groups["disjointBalance"] = disjoint_balance(direct, fixture, aggregate)
    return dict(solve=cycle, tick=sample["gameTick"], epoch=epoch, transitions=transitions,
                groups=groups, independentReference=scores, projectedDuctGroups=duct,
                projectedCoarseGroups=aggregate,
                referencePass=all(0 <= scores[k] <= limit for k, limit in REFERENCE_LIMITS.items()),
                ductProjectionPass=all(abs(v) <= PROJECTED_LIMIT for v in duct),
                aggregateProjectionPass=all(abs(v) <= PROJECTED_LIMIT for v in aggregate))


def progress_evidence(result, run, speed="Normal"):
    path = result / "progress.tsv"
    if not path.is_file():
        need(speed == "Normal", "missing accelerated progress log")
        return None
    lines = [line.split("\t") for line in read(path).splitlines()]
    need(all(len(line) == 6 for line in lines), "progress record shape")
    start = next((line for line in lines if line[:3] == ["measurement", "0/0", "0/40"]), None)
    end = next((line for line in reversed(lines) if line[0] in ("exporting", "aborting")), None)
    if start is None or end is None:
        need(speed == "Normal", "missing accelerated progress endpoints")
        return None
    need(int(start[3]) == run["startTick"] and int(end[3]) == run["endTick"] and start[4] == speed
         and end[2] == f"{run['measurementCompleted']}/40"
         and all(line[4] == speed for line in lines if line[0] == "measurement"), f"ordinary {speed} progress clocks")
    seconds = (datetime.fromisoformat(end[-1]) - datetime.fromisoformat(start[-1])).total_seconds()
    ticks = run["endTick"] - run["startTick"]
    need(seconds > 0 and ticks >= 0, "measurement progress time")
    return dict(start=start[-1], end=end[-1], seconds=seconds, gameTicks=ticks,
                observedTps=ticks/seconds, syncHz=run["measurementCompleted"]/seconds)


def key_values(path):
    pairs = [line.split("=", 1) for line in read(path).splitlines()]
    need(all(len(pair) == 2 for pair in pairs) and len({pair[0] for pair in pairs}) == len(pairs),
         f"invalid {path.name} receipt")
    return dict(pairs)


def failure_evidence(root, run):
    result = root / "result"
    detail = {}
    for path in (result / "failure.txt", root / "bootstrap-error.txt"):
        if path.is_file():
            detail[path.name] = read(path).strip()
    quarantine = result / "b10-ordinary-fault.txt"
    contained = None
    if quarantine.is_file():
        receipt = key_values(quarantine)
        needed = {"schema": "ao.b10.ordinary-fault.v1", "fault": "None", "ordinaryScheduler": "True",
                  "settled": "True", "paused": "True", "saveEntryRejected": "True", "reentryBlocked": "True",
                  "pendingGas": "False", "completedSteps": str(run["measurementCompleted"]),
                  "observedSteps": str(run["measurementCompleted"])}
        contained = all(receipt.get(k) == v for k, v in needed.items())
        detail[quarantine.name] = receipt
    witnesses = sorted(path.name for path in result.glob("b10-port-block-rejected-*"))
    return dict(reason=run.get("reason"), capture=detail, rejectionWitnesses=witnesses,
                containmentVerified=contained)


def distribution(values):
    return dict(minimum=min(values), median=median(values), maximum=max(values)) if values else None


def cost_evidence(samples, completed, *, terminal_cycles=SELECTED, pause_receipt=None):
    costs = []
    frequencies = set()
    for sample in samples:
        cycle, raw = sample["cycle"], sample.get("cost")
        need(isinstance(raw, dict) and all(type(raw.get(k)) is int for k in COST_FIELDS),
             f"cost counters at solve {cycle}")
        # The first paused collection deliberately bypasses CollectFinishedTasks
        # and its gas producer pass. Its own collect-to-sync span is in the receipt.
        if pause_receipt is not None and cycle == 1:
            need(raw["collectCalls"] == raw["collectTotal"] == raw["collectPeak"] == 0
                 and pause_receipt["collections"] == 1 and pause_receipt["stopwatchFrequency"] == raw["frequency"]
                 and pause_receipt["collectToSyncMs"] > 0, "paused collection must bypass ordinary polls")
        else:
            need(raw["collectCalls"] > 0, f"missing ordinary collection at solve {cycle}")
        need(raw["frequency"] > 0 and raw["solve"] > 0
             and raw["collectTotal"] >= raw["collectPeak"] >= 0 and raw["gen0"] >= sample["gc0"],
             f"bounded worker and collection measurements at solve {cycle}")
        frequencies.add(raw["frequency"])
        scale = 1000 / raw["frequency"]
        worker = raw["solve"] * scale
        prepared = float(sample["solveMs"])
        after_prepared = float(sample["solveToSyncMs"])
        need(math.isfinite(worker) and 0 < prepared <= worker, f"nested prepared solve timing at solve {cycle}")
        outside = worker - prepared
        # The prepared-end timer includes the worker's remaining work. The
        # receipt only bounds that suffix by the worker time outside preparation.
        costs.append(dict(cycle=cycle, selectedTerminalExport=cycle in terminal_cycles,
                          workerSolveMs=worker, preparedSolveMs=prepared, outsidePreparedMs=outside,
                          preparedEndToSyncMs=after_prepared, preparedStartToSyncMs=prepared + after_prepared,
                          workerEndToSyncLowerMs=max(0, after_prepared - outside),
                          workerEndToSyncUpperMs=after_prepared, workerGen0=raw["gen0"],
                          collectionCalls=raw["collectCalls"], collectionTotalMs=raw["collectTotal"] * scale,
                          collectionPeakMs=raw["collectPeak"] * scale))
    need(len(frequencies) <= 1, "inconsistent Stopwatch frequency")
    retained = [c for c in costs if not c["selectedTerminalExport"]]
    warm = [c["workerSolveMs"] for c in retained if c["cycle"] > 10 and c["workerGen0"] == 0]
    spacing = [b["gameTick"] - a["gameTick"] for a, b in pairwise(samples)
               if a["cycle"] not in terminal_cycles and b["cycle"] not in terminal_cycles]
    calls = sum(c["collectionCalls"] for c in retained)
    total = sum(c["collectionTotalMs"] for c in retained)
    return dict(
        scope="COMPLETED_RUN" if completed else "SYNCHRONIZED_PREFIX_ONLY",
        excludedTerminalExports=[c["cycle"] for c in costs if c["cycle"] in SELECTED],
        retainedCycles=len(retained), stopwatchFrequency=next(iter(frequencies), None),
        workerSolveMs=distribution([c["workerSolveMs"] for c in retained]),
        solvesOver100Ms=sum(c["workerSolveMs"] > 100 for c in retained),
        workerGen0=sum(c["workerGen0"] for c in retained),
        warmAfter10WithoutObservedGen0=dict(cycles=len(warm), medianWorkerMs=median(warm) if warm else None),
        collection=dict(calls=calls, totalMs=total, meanCallMs=total/calls if calls else None,
                        peakCallMs=max((c["collectionPeakMs"] for c in retained), default=None)),
        adjacentRetainedSyncGaps=dict(count=len(spacing), ticks=distribution(spacing)),
        preparedSolveMs=distribution([c["preparedSolveMs"] for c in retained]),
        outsidePreparedMs=distribution([c["outsidePreparedMs"] for c in retained]),
        preparedEndToSyncMs=distribution([c["preparedEndToSyncMs"] for c in retained]),
        preparedStartToSyncMs=distribution([c["preparedStartToSyncMs"] for c in retained]),
        workerEndToSyncBoundsMs=dict(lower=distribution([c["workerEndToSyncLowerMs"] for c in retained]),
                                     upper=distribution([c["workerEndToSyncUpperMs"] for c in retained])),
        perCycle=costs,
        limits={"collection": "polls and drain work, not dedicated wait timing",
                "workerEndToSync": "bounded because the worker-end timestamp is unavailable",
                "gen0": "process-wide increments observed during worker spans"},
    )


def registration_evidence(gaps, ticks, run, completed, *, terminal_cycles=SELECTED):
    if gaps is None:
        return None
    starts = list(accumulate(gaps))
    need(len(starts) == len(ticks)-1 and all(b > a for a, b in pairwise(starts)), "registration order")
    end = run["endTick"] if completed else max(run["startTick"], ticks[-1])
    interval = run["intervalTicks"]
    slots = set(range(run["startTick"], end, interval))
    observed = set(starts)
    # The final synchronization tick stops the completed experiment before
    # dispatch. A failed attempt is also outside a synchronized-prefix count.
    unoccupied = sorted(slots - observed)
    retained = [(a, b) for cycle, (a, b) in enumerate(pairwise(starts), 2)
                if cycle-1 not in terminal_cycles and cycle not in terminal_cycles]
    return dict(scope="COMPLETED_RUN" if completed else "SYNCHRONIZED_PREFIX_ONLY",
                nominalStartTick=run["startTick"], endTickExclusive=end,
                nominalSlots=len(slots), observedRegistrations=len(starts),
                offNominalRegistrationTicks=sorted(observed - slots),
                missedNominalSlots=len(unoccupied), missedNominalSlotTicks=unoccupied,
                registeredTicks=starts, registrationToSyncTicks=[sync-launch for launch, sync in zip(starts, ticks[1:])],
                adjacentRetainedRegistrationGaps=dict(count=len(retained), ticks=distribution([b-a for a, b in retained]),
                                                       missedNominalSlots=sum(a < tick < b for a, b in retained
                                                                              for tick in unoccupied)),
                note="Unoccupied nominal slots include diagnostic overhead and do not identify its cause")


def interval_gate_receipt(raw, cycle, interval):
    gate = raw.get("intervalGate")
    keys = ("polls", "held", "holdTicks")
    need(isinstance(gate, dict) and all(type(gate.get(key)) is int and gate[key] >= 0 for key in keys),
         f"interval-gate counters at solve {cycle}")
    deadline = raw["launchTick"] + interval
    need(raw["sourceElapsedTicks"] == interval and raw["solverDt"] in GATE_SOLVER_DT
         and raw["syncTick"] <= deadline, f"interval-gate source dt or deadline at solve {cycle}")
    polls, held, duration = (gate[key] for key in keys)
    need(type(gate.get("rechecks")) is int and gate["rechecks"] == max(0, polls-held-1),
         f"interval-gate repeated settlement at solve {cycle}")
    need((polls > 0) == (raw["syncTick"] == deadline) and
         (held < polls if polls else not held) and (held or not duration) and
         duration <= raw["sync"] - raw["launch"], f"interval-gate poll/hold receipt at solve {cycle}")
    return dict(deadlineTick=deadline, polls=polls, held=held, rechecks=gate["rechecks"], holdTicks=duration,
                holdMs=duration*1000/raw["frequency"])


def paused_collector_receipt(path, samples):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        receipt_rows = csv_rows(stream, PAUSED_HEADER)
        row = next(receipt_rows, ())
        need(row and next(receipt_rows, None) is None, "paused collector receipt row coverage")
        values = unsigned_fields(row, len(PAUSED_HEADER), "paused collector receipt")
    receipt = dict(zip(PAUSED_HEADER, values, strict=True))
    expect(receipt, dict(cycle=1, launchTick=6, syncTick=6, resumeTick=6, liveAtPause=1,
                         queuedBefore=1, queuedAfter=0, collections=1, sourceTicks=6), "paused collector")
    need(receipt["pauseFrame"] <= receipt["collectFrame"] < receipt["resumeFrame"], "paused collector frame order")
    need(len(samples) >= 2 and samples[0]["cycle"] == 1 and samples[1]["cycle"] == 2,
         "paused collector first and resumed samples")
    first, second = (sample["micTiming"] for sample in samples[:2])
    need(first["launchTick"] == first["syncTick"] == samples[0]["gameTick"] == 6
         and first["sourceElapsedTicks"] == second["sourceElapsedTicks"] == receipt["sourceTicks"]
         and second["launchTick"] == receipt["resumeTick"] + receipt["sourceTicks"],
         "paused collector launch, synchronization and source join")
    first_gate = first["intervalGate"]
    need(all(first_gate[key] == 0 for key in ("polls", "held", "rechecks", "holdTicks")), "paused collector gate polled")
    pause, collect, resume = (receipt[key] for key in ("pauseStamp", "collectStamp", "resumeStamp"))
    need(first["taskQueued"] <= pause <= collect <= first["sync"] <= resume < second["launch"]
         and first["taskEnd"] <= collect, "paused collector Stopwatch order")
    scale = 1000 / first["frequency"]
    return dict(receipt, stopwatchFrequency=first["frequency"], gatePolls=first_gate["polls"],
                pauseToCollectMs=(collect - pause) * scale, collectToSyncMs=(first["sync"] - collect) * scale,
                pauseToResumeMs=(resume - pause) * scale, resumeToNextLaunchMs=(second["launch"] - resume) * scale,
                nextLaunchTick=second["launchTick"])


def mic_timing_evidence(samples, registration, run, *, required, terminal_cycles=SELECTED, interval_gate=False):
    present = ["micTiming" in sample for sample in samples]
    if required or interval_gate or any(present):
        need(all(present), "incomplete MIC timing coverage")
    if not any(present):
        return None

    interval = run["intervalTicks"]
    budget_ms = interval * (1000/60)
    registered = registration["registeredTicks"] if registration is not None else None
    measured = []
    previous = None
    for ordinal, sample in enumerate(samples):
        cycle, raw = sample["cycle"], sample["micTiming"]
        fields = ("frequency", "launchTick", "syncTick", "sourceElapsedTicks", *MIC_STAMPS)
        need(isinstance(raw, dict) and all(type(raw.get(key)) is int and raw[key] > 0 for key in fields),
             f"MIC stopwatch/game-tick fields at solve {cycle}")
        need(type(raw.get("solverDt")) in (int, float) and 0 < finite(raw["solverDt"], "solverDt"),
             f"MIC solver dt at solve {cycle}")
        need(raw["frequency"] == sample["cost"]["frequency"]
             and raw["solveEnd"] - raw["solveStart"] == sample["cost"]["solve"]
             and all(raw[b] >= raw[a] for a, b in pairwise(MIC_STAMPS))
             and raw["solveEnd"] > raw["solveStart"], f"MIC stopwatch chain at solve {cycle}")
        need(raw["launchTick"] <= raw["syncTick"] == sample["gameTick"]
             and (registered is None or raw["launchTick"] == registered[ordinal]), f"MIC launch/sync identity at solve {cycle}")
        if previous is None:
            need(raw["launchTick"] == run["startTick"] and raw["sourceElapsedTicks"] == interval,
                 "MIC first source interval")
        else:
            need(raw["frequency"] == previous["frequency"] and previous["sync"] <= raw["launch"]
                 and previous["syncTick"] <= raw["launchTick"]
                 and raw["sourceElapsedTicks"] == raw["launchTick"] - previous["launchTick"],
                 f"MIC source interval or overlapping update at solve {cycle}")
        scale = 1000/raw["frequency"]
        spans = {key: (raw[end] - raw[start])*scale for key, (start, end) in MIC_SPANS.items()}
        row = dict(cycle=cycle, launchTick=raw["launchTick"], syncTick=raw["syncTick"],
                   sourceElapsedTicks=raw["sourceElapsedTicks"], solverDt=raw["solverDt"],
                   **spans, launchToSyncGameTicks=raw["syncTick"] - raw["launchTick"],
                   launchToSyncVsNominal=spans["launchToSyncMs"]/budget_ms,
                   solverShareOfLaunchToSync=spans["solveMs"]/spans["launchToSyncMs"],
                   syncAfterNextNominalTick=raw["syncTick"] > raw["launchTick"] + interval)
        if interval_gate:
            # The normal source interval check above binds consecutive launch ticks.
            row["intervalGate"] = interval_gate_receipt(raw, cycle, interval)
        measured.append(row)
        previous = raw

    intervals = []
    for a, b in pairwise(samples):
        before, after = a["micTiming"], b["micTiming"]
        scale = 1000/before["frequency"]
        gap = after["launchTick"] - before["launchTick"]
        intervals.append(dict(fromCycle=a["cycle"], toCycle=b["cycle"], launchGapTicks=gap,
                              launchGapMs=(after["launch"] - before["launch"])*scale,
                              syncToNextLaunchMs=(after["launch"] - before["sync"])*scale,
                              syncToNextLaunchTicks=after["launchTick"] - before["syncTick"],
                              launchGapVsNominal=gap/interval, missedNominalCadence=gap > interval,
                              priorSyncAfterNominalTick=before["syncTick"] > before["launchTick"] + interval))

    def summary(excluded):
        eligible = [row for row in measured if row["cycle"] not in excluded]
        adjacent = [row for row in intervals if row["fromCycle"] not in excluded and row["toCycle"] not in excluded]
        spans = {key: distribution([row[key] for row in eligible]) for key in MIC_SPANS}
        durations = sorted(row["launchToSyncMs"] for row in eligible)
        source_ticks = sum(row["sourceElapsedTicks"] for row in eligible)
        late = [row for row in adjacent if row["missedNominalCadence"]]
        return dict(cycles=len(eligible), adjacentIntervals=len(adjacent), timings=spans,
                    launchToSyncP95Ms=durations[math.ceil(.95*len(durations))-1] if durations else None,
                    launchToSyncGameTicks=distribution([row["launchToSyncGameTicks"] for row in eligible]),
                    launchToSyncVsNominal=distribution([row["launchToSyncVsNominal"] for row in eligible]),
                    solverShareOfLaunchToSync=distribution([row["solverShareOfLaunchToSync"] for row in eligible]),
                    launchesOverNominalMs=sum(row["launchToSyncMs"] > budget_ms for row in eligible),
                    syncAfterNextNominalTick=sum(row["syncAfterNextNominalTick"] for row in eligible),
                    sourceElapsedTicks=source_ticks, nominalSourceTicks=interval*len(eligible),
                    sourceElapsedVsNominal=source_ticks/(interval*len(eligible)) if eligible else None,
                    solverDtSum=sum(row["solverDt"] for row in eligible),
                    solverDt=distribution([row["solverDt"] for row in eligible]),
                    missedNominalCadence=len(late),
                    missedWithPriorSyncAfterNominalTick=sum(row["priorSyncAfterNominalTick"] for row in late),
                    intervalTimings={key: distribution([row[key] for row in adjacent]) for key in
                                     ("launchGapTicks", "launchGapMs", "syncToNextLaunchTicks", "syncToNextLaunchMs",
                                      "launchGapVsNominal")})

    first = samples[0]["micTiming"]
    wall_ms = (previous["sync"] - first["launch"])*1000/first["frequency"]
    game_ticks = previous["syncTick"] - first["launchTick"]
    result = dict(status="VERIFIED" if run["status"] == "completed" else "SYNCHRONIZED_PREFIX_ONLY",
                  registrationJoin=registration is not None, stopwatchFrequency=first["frequency"],
                  nominalBudgetAt60TpsMs=budget_ms, launchToFinalSyncMs=wall_ms, launchToFinalSyncTicks=game_ticks,
                  observedTps=game_ticks*1000/wall_ms, synchronizedCyclesPerSecond=len(samples)*1000/wall_ms,
                  actualTerminalExports=[row["cycle"] for row in measured if row["cycle"] in terminal_cycles],
                  allSynchronized=summary(()), matchedComparisonCycles=summary(SELECTED),
                  perCycle=measured, intervals=intervals, p95Method="nearest rank",
                  note="Solver dt is the configured solver time step, in solver seconds. Source elapsed is measured in game ticks.")
    if interval_gate:
        receipts = [row["intervalGate"] for row in measured]
        held_ms = sum(row["holdMs"] for row in receipts)
        result["intervalGate"] = dict(scope=result["status"], synchronizedSolves=len(receipts),
                                      deadlinesPolled=sum(row["polls"] > 0 for row in receipts),
                                      deadlinesHeld=sum(row["held"] > 0 for row in receipts),
                                      pollAttempts=sum(row["polls"] for row in receipts),
                                      busyVetoes=sum(row["held"] for row in receipts),
                                      totalHoldStopwatchTicks=sum(row["holdTicks"] for row in receipts),
                                      totalHoldMs=held_ms, heldFractionOfObservedWall=held_ms/wall_ms,
                                      holdMsAtHeldDeadlines=distribution([row["holdMs"] for row in receipts if row["held"]]),
                                      note="Reported holds span the first busy veto to the first settled poll. Later vetoes are outside that span.")
    return result


def worker_stages(samples, *, expected_count=CYCLES):
    names = ("acquire", "ground", "sources", "velocity", "advection", "diffusion", "thermo",
             "phaseEnd", "prepare", "assemble", "affine", "record", "publish")
    inner = ("factorAndRebind", "endpoints", "exterior", "observe", "correct", "guard")
    rows = []
    for sample in samples:
        w, t = sample.get("workerStages"), sample["micTiming"]
        need(isinstance(w, dict), "missing worker stages")
        for name, width in (("ticks", 14), ("allocated", 14), ("interior", 6)):
            values = w.get(name)
            need(isinstance(values, list) and len(values) == width and
                 all(type(v) is int and v >= 0 for v in values), f"stage counters {name}")
        stamps, alloc, blocks = w["ticks"], w["allocated"], w["interior"]
        need(stamps == sorted(stamps) and alloc == sorted(alloc) and
             t["taskQueued"] <= stamps[0] <= t["taskStart"] <= stamps[1] and
             stamps[9] <= t["solveStart"] < stamps[10] < stamps[11] <= stamps[12] <=
             t["solveEnd"] <= stamps[13] <= t["taskEnd"], "stage order")
        need(min(blocks) > 0 and sum(blocks) <= stamps[11]-stamps[10], "interior duration")
        need(type(w.get("heapBytes")) is int and w["heapBytes"] > 0, "heap sample")
        ms = 1000 / t["frequency"]
        costs = {k: (b-a)*ms for k, (a, b) in zip(names, pairwise(stamps))}
        costs.update({k: v*ms for k, v in zip(inner, blocks)})
        costs["otherAffine"] = costs["affine"]-sum(blocks)*ms
        costs["worker"] = (stamps[-1]-stamps[0])*ms
        costs["outsideSolve"] = costs["worker"]-(t["solveEnd"]-t["solveStart"])*ms
        rows.append(dict(cycle=sample["cycle"], ms=costs, heapBytes=w["heapBytes"],
                         allocated={k: b-a for k, (a, b) in zip(names, pairwise(alloc))},
                         workerBytes=alloc[-1]-alloc[0], gen0DuringSolve=sample["cost"]["gen0"]))

    def describe(group):
        return dict(ms={k: distribution([row["ms"][k] for row in group]) for k in rows[0]["ms"]},
                    workerBytes=distribution([row["workerBytes"] for row in group]),
                    heapBytes=distribution([row["heapBytes"] for row in group]),
                    gen0DuringSolve=sum(row["gen0DuringSolve"] for row in group))

    need(len(rows) == expected_count, "worker stage coverage")
    return dict(firstFive=describe(rows[:5]), remaining=describe(rows[5:]), cycles=rows,
                scope="Worker thread allocation, elapsed wall time, sampled managed heap. Inner spans nest in affine.")


def inspect(root: Path, *, mvid=None, sha256=None, timing_only=False, require_timing=False, interval_gate=False,
            bounded=False, require_stages=False, independent=False, save_sha256=None, speed="Normal", paused=False) -> dict:
    need(not independent or not require_stages, "BIndependent excludes timing-only worker stages")
    need(not paused or require_timing, "paused collector requires --require-timing")
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    fixture = request(root, launch, run, mvid=mvid, sha256=sha256, timing_only=timing_only, interval_gate=interval_gate,
                      bounded=bounded, independent=independent, save_sha256=save_sha256, speed=speed, paused=paused)
    count = run.get("measurementCompleted")
    completed = run.get("status") == "completed"
    need(type(count) is int and 0 <= count <= CYCLES and
         ((completed and count == CYCLES and run.get("reason") == "target_reached") or
          (run.get("status") == "aborted" and count < CYCLES)), "run completion status")
    pause_path = result / "b10-paused.csv"
    need(not paused or completed, "paused collector requires all 40 synchronized updates")
    need(paused or not pause_path.exists(), "paused collector receipt requires explicit inspection mode")
    trace = obj(result / "evidence.json")
    expect(trace, {"schema": "ao.b10.independent-dispatch.v1", "completedSolves": count,
                   "mapId": run["mapId"], "startGameTick": run["startTick"], "exportGameTick": run["endTick"]},
           "dispatch evidence")
    samples = trace.get("samples")
    need(isinstance(samples, list) and len(samples) == count, "synchronized dispatch coverage")
    ticks = [run["armTick"]]
    for cycle, sample in enumerate(samples, 1):
        sample_work(sample, cycle, bounded=bounded, allow_bounded_mic=independent)
        ticks.append(sample["gameTick"])
    need(all(b > a for a, b in pairwise(ticks)) and
         (not count or run["startTick"] <= ticks[1] <= ticks[-1] <= run["endTick"]) and
         (not completed or ticks[-1] == run["endTick"]), "synchronization clock order")

    ports = PORTS if fixture is None else fixture.ports
    regions = REGIONS if fixture is None else fixture.regions
    if fixture is None:
        states, _ = observations(result, ticks)
    else:
        states, _ = observations(result, ticks, ports=ports, region_cells={name: len(cells) for name, cells in regions.items()},
                                 vent_cells=(20, 41), duct_nodes=65, closed_room_cells=48)
    for row in rows(result / "vent.csv"):
        cycle = int(row["cycle"])
        limit = 10 if vent_is_open(cycle) else 0
        need(0 <= finite(row["ventWindMps"], "vent wind") <= finite(row["speedLimitMps"], "vent speed limit") == limit,
             f"vent speed envelope at cycle {cycle}")
    for state in states:
        for region in regions:
            prefix = f"region.{region}."
            need(state[prefix+"minGaugePa"] <= state[prefix+"meanGaugePa"] <= state[prefix+"maxGaugePa"],
                 "regional gauge extrema")
    for sample, state in zip(samples, states[1:]):
        sample_ports = sample.get("ports", [])
        need([p.get("cell") for p in sample_ports] == list(ports.values()), "sampled port layout")
        for port, item in zip(ports, sample_ports):
            q = finite(item.get("recordedQ"), "Record Q")
            need(q == finite(item.get("exactQ"), "exact Q") == state[f"flow.{port}.standardVolumeFlow"]
                 and abs(q) <= 4 and abs(finite(item.get("initialPa"), "initial Pa")) <= 2000
                 and abs(finite(item.get("terminalPa"), "terminal Pa")) <= 2000, "port working/Record envelope")

    expected = [cycle for cycle in SELECTED if cycle <= count]
    terminal_cycles = () if timing_only else SELECTED
    expected_terminals = [cycle for cycle in terminal_cycles if cycle <= count]
    available = {path.name for path in result.glob("b10-direct-terminal-*.json")}
    need(available == {f"b10-direct-terminal-{cycle:04d}.json" for cycle in expected_terminals}, "selected terminal file coverage")
    selected = [terminal(result, samples[cycle-1], bounded=bounded, fixture=fixture) for cycle in expected_terminals]
    failed_screens = [{"cycle": row["solve"], "screens": [key for key in SCREENS if not row[key]]}
                      for row in selected if not all(row[key] for key in SCREENS)]
    admitted = None
    unsynchronized_registration = None
    pairs = result / "b10-production-topology.csv"
    if pairs.is_file():
        admission = [line.split(",") for line in read(pairs).splitlines()]
        if completed or len(admission) in (2*count, 2*(count+1)):
            has_pending = not completed and len(admission) == 2*(count+1)
            if count:
                admitted = launch_intervals(admission, ticks[1:], has_pending)
            else:
                if has_pending:
                    need(admission == [[str(run["startTick"]), stage, "AffineCandidate", "FanCandidate"]
                                       for stage in ("registry", "graph")], "first unsynchronized registration")
                admitted = []
            if has_pending:
                unsynchronized_registration = int(admission[-2][0])
                need(ticks[-1] <= unsynchronized_registration <= run["endTick"], "unsynchronized registration clock")
                if interval_gate:
                    need(unsynchronized_registration == run["startTick"] + count*run["intervalTicks"],
                         "interval-gate unsynchronized registration clock")
    drain = None
    if completed:
        need(admitted is not None and not (result / "failure.txt").exists()
             and not (root / "bootstrap-error.txt").exists(), "completed run evidence")
        drain = key_values(result / "b10-ordinary-nominal.txt")
        need(drain == {"schema": "ao.b10.ordinary-nominal.v1", "collections": "40", "pendingGas": "False",
                       "localConsumed": "True", "gasConsumed": "True", "failure": "False"}, "queue/drain completion")

    frames = None
    if interval_gate and completed:
        spans = run.get("micFrameTicks")
        need(isinstance(spans, list) and 0 < len(spans) <= 65536 and
             all(type(v) is int and v > 0 for v in spans), "invalid map frame intervals")
        hz = samples[0]["micTiming"]["frequency"]
        ordered = sorted(1000.0*v/hz for v in spans)
        frames = dict(count=len(spans), medianMs=median(ordered),
                      p95Ms=ordered[(95*len(spans)-1)//100], maximumMs=ordered[-1],
                      above100Ms=sum(v > 100 for v in ordered))
    registration = registration_evidence(admitted, ticks, run, completed, terminal_cycles=terminal_cycles)
    mic_timing = mic_timing_evidence(samples, registration, run, required=require_timing or timing_only,
                                     terminal_cycles=terminal_cycles, interval_gate=interval_gate)
    pause_receipt = None
    progress = progress_evidence(result, run, speed)
    if paused:
        pause_receipt = paused_collector_receipt(pause_path, samples)
        mic_timing["note"] += " Cycle 1 includes an intentional pause at the launch tick."
        for rate in ("observedTps", "synchronizedCyclesPerSecond"):
            del mic_timing[rate]
        if progress is not None:
            for rate in ("observedTps", "syncHz"):
                del progress[rate]
    cost = cost_evidence(samples, completed, terminal_cycles=terminal_cycles, pause_receipt=pause_receipt)
    accelerated = None
    if speed != "Normal" and count:
        accelerated = speed_observations(samples, launch, run, speed, bounded=True)
        need(all(row["solverDt"] in GATE_SOLVER_DT for row in mic_timing["perCycle"]), "accelerated solver time step")
        mic_timing["note"] += " The 60-TPS budget is a fixed comparison baseline for this faster request."
    timings = {}
    for key in ("solveMs", "solveToSyncMs", "gc0"):
        values = [float(sample[key]) for sample in samples]
        timings[key] = dict(total=sum(values), median=median(values), maximum=max(values)) if values else None
    physical = physical_screen(states)
    elapsed = [b-a for a, b in pairwise(ticks)]
    signed = {}
    for name in ports:
        flow = [s[f"flow.{name}.standardVolumeFlow"] for s in states]
        nonzero = [value for value in flow if value]
        opened = flow[11:31]  # Index zero is the pre-solve observation.
        signed[name] = dict(minQ=min(flow), maxQ=max(flow), signChanges=sum(a*b < 0 for a, b in pairwise(nonzero)),
                            openSamples=len(opened), openPeakAbsQ=max(map(abs, opened), default=None),
                            openAdjacentReversals=sum(a*b < 0 for a, b in pairwise(opened)))
    if not completed:
        disposition = "FAIL_RUNTIME_PREFIX"
    elif timing_only:
        disposition = "NOT_RUN_TIMING_ONLY"
    elif failed_screens:
        disposition = "FAIL_SELECTED_REFERENCE_OR_PROJECTION"
    elif independent:
        disposition = "PASS_INDEPENDENT_EXECUTION_AND_REFERENCE_COVERAGE"
    else:
        disposition = "PASS_BOUNDED_SELECTED_REFERENCE_AND_PROJECTED_GROUPS"
    totals = (*WORK, *BOUNDED_TOTALS) if bounded else WORK
    per_cycle = ("cycle", "epoch", "micRows", "frameMaxPa", "frameMaxQ", "solveMs", "solveToSyncMs", "gc0", *WORK)
    if bounded:
        per_cycle += BOUNDED_WORK
    work = dict(totals={key: sum(sample[key] for sample in samples) for key in totals},
                epochs=sorted({sample["epoch"] for sample in samples}), timings=timings,
                retainedCosts=cost, micTiming=mic_timing, mapUpdateIntervals=frames,
                cappedCycles=[sample["cycle"] for sample in samples if sample["micCapped"]],
                perCycle=[{key: sample[key] for key in per_cycle} for sample in samples])
    if require_stages:
        need(bounded and timing_only and completed, "worker stage scope")
        work["stages"] = worker_stages(samples)
    if bounded:
        work["boundedDistributions"] = {key: distribution([sample[key] for sample in samples]) for key in BOUNDED_WORK}
    report = dict(
        schema="ao.b10.interior-vent-inspection.v1", numericalSchedule=BOUNDED_SCHEDULE if bounded else SCHEDULE, cycles=count,
        revision=launch["revision"], gameVersion=launch["gameVersion"], assemblyMvid=run["assemblyMvid"],
        assemblySha256=launch["assemblySha256"], baseSaveSha256=launch["baseSaveSha256"],
        numericalDisposition=disposition, failedSelectedScreens=failed_screens, selectedReferences=selected,
        timingOnly=timing_only, intervalGate=interval_gate,
        timingDisposition=mic_timing["status"] if mic_timing is not None else "NOT_AVAILABLE",
        physicalDisposition=("PREFIX_ONLY" if not completed else
                             "DIAGNOSTIC_ONLY_B06_COMPARISON" if independent else
                             "PASS_ORIGINAL_B06_SCREEN" if physical["withinOriginalScreen"] else "HOLD_ORIGINAL_B06_SCREEN"),
        physicalScreen=physical, signedFlow=signed, selectedStates={str(c): states[c] for c in expected},
        clock=dict(armTick=ticks[0], firstSyncTick=ticks[1] if count else None, lastSyncTick=ticks[-1],
                   endTick=run["endTick"], syncGapsTicks=elapsed, registrationGapsTicks=admitted,
                   nominalIntervalTicks=run["intervalTicks"], progress=progress,
                   registrations=registration, unsynchronizedRegistrationTick=unsynchronized_registration),
        work=work,
        queueDrain=drain, failure=None if completed else failure_evidence(root, run),
        coverage=dict(intraSolveOperatorRows="UNVERIFIED", originalCoarseShiftWitness="NOT RUN",
                      terminalReferences="NOT_RUN_TIMING_ONLY" if timing_only else "SELECTED_CAPTURES",
                      sourceElapsedTicks="VERIFIED" if mic_timing is not None else "UNVERIFIED",
                      solverDt="VERIFIED" if mic_timing is not None else "UNVERIFIED",
                      actualSourceDt="UNVERIFIED", acceptedSpeciesContent="UNVERIFIED",
                      frameTails="UNVERIFIED", retainedMemory="UNVERIFIED"),
    )
    if speed != "Normal":
        report.update(timeSpeed=speed, speedReadback=accelerated)
    if paused:
        report.update(pausedCollector=pause_receipt, timingScope="INTENTIONAL_PAUSE_AND_COLLECTION")
    if fixture is not None:
        report["fixture"] = INDEPENDENT_NAME
        report["fixtureOrigin"] = list(fixture.origin)
        report["b06ScreenScope"] = "DIAGNOSTIC_ONLY"
        report["unrelatedRoom"] = dict(
            cells=len(regions["disjoint"]), observations=len(states),
            minGaugePa=min(s["region.disjoint.minGaugePa"] for s in states),
            maxGaugePa=max(s["region.disjoint.maxGaugePa"] for s in states),
            minTempC=min(s["region.disjoint.minTempC"] for s in states),
            maxTempC=max(s["region.disjoint.maxTempC"] for s in states),
            maxWindMps=max(s["region.disjoint.maxWindMps"] for s in states),
            selectedReferenceCycles=[row["solve"] for row in selected])
        work["factorMethods"] = {"direct": [s["cycle"] for s in samples if s["boundedBuilds"]],
                                 "mic": [s["cycle"] for s in samples if not s["boundedBuilds"]]}
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mvid", help="Expected loaded assembly MVID")
    parser.add_argument("--sha256", help="Expected deployment DLL SHA-256")
    parser.add_argument("--timing-only", action="store_true", help="Inspect the marked control with no reference exports")
    parser.add_argument("--require-timing", action="store_true", help="Require MIC stopwatch stamps on every synchronized solve")
    parser.add_argument("--interval-gate", action="store_true", help="Inspect the marked six-tick gated run with hold receipts")
    parser.add_argument("--bounded", action="store_true", help="Require BoundedInterior (direct on B v4)")
    parser.add_argument("--independent", action="store_true", help="Inspect the full BIndependent v5 VentCycle")
    parser.add_argument("--save-sha256", help="Pinned BIndependent prepared-save SHA-256")
    parser.add_argument("--require-stages", action="store_true", help="Check 0111 worker timing and allocation receipts")
    parser.add_argument("--speed", choices=FRAME_SPEEDS, default="Normal", help="Require the specified frame clock speed")
    parser.add_argument("--paused", action="store_true", help="Inspect the same-tick paused collector trial")
    args = parser.parse_args()
    try:
        report = inspect(args.root, mvid=args.mvid, sha256=args.sha256,
                         timing_only=args.timing_only, require_timing=args.require_timing, interval_gate=args.interval_gate,
                         bounded=args.bounded, require_stages=args.require_stages,
                         independent=args.independent, save_sha256=args.save_sha256, speed=args.speed, paused=args.paused)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        # Preserve failure capture even if an incomplete export cannot be validated.
        report = dict(numericalDisposition="UNVERIFIED_EVIDENCE", error=str(error),
                      failureCapture={str(path.relative_to(args.root)): read(path).strip()
                                      for path in (args.root / "bootstrap-error.txt", args.root / "result" / "failure.txt")
                                      if path.is_file()})
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["numericalDisposition"], report.get("physicalDisposition", ""))
    numerical = report["numericalDisposition"]
    completed = (numerical == "NOT_RUN_TIMING_ONLY" and report.get("timingDisposition") == "VERIFIED"
                 if args.timing_only else numerical.startswith("PASS"))
    physical = "DIAGNOSTIC_ONLY_B06_COMPARISON" if args.independent else "PASS_ORIGINAL_B06_SCREEN"
    return 0 if completed and report["physicalDisposition"] == physical else 1


if __name__ == "__main__":
    raise SystemExit(main())
