"""Describe completed main-thread frames in one isolated Normal VentCycle run."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from itertools import groupby, pairwise
import json
from pathlib import Path
import re
from uuid import UUID

from inspect_b06_vent_candidate import SAVE
from inspect_b10_cycle_fault import need, obj, read


FRAME_HEADER = (
    "frame", "osThreadId", "tickStart", "tickEnd", "startTimestamp", "endTimestamp",
    "stopwatchFrequency", "cpuCycles", "gen0Collections", "gen1Collections",
    "gen2Collections", "renderEnqueued",
)
FRAME_LIMITS_MS = (50, 100)
CYCLE_HEADER = (
    "cycle", "launchTick", "syncTick", "sourceTicks", "representedTicks",
    "launchTimestamp", "syncTimestamp", "pending",
)
DUE_HEADER = ("tick", "timestamp", "local", "patch", "gas", "veto")
WORKER_STATE = ("absent", "busy", "completed")
INTERVAL = 6
CYCLES = 40


@dataclass(frozen=True)
class Frame:
    ordinal: int
    os_thread_id: int
    tick_start: int
    tick_end: int
    start: int
    end: int
    frequency: int
    cpu_cycles: int
    gen0: int
    gen1: int
    gen2: int
    render_enqueued: int


@dataclass(frozen=True)
class Cycle:
    ordinal: int
    launch_tick: int
    sync_tick: int
    source_ticks: int
    represented_ticks: int
    launch: int
    sync: int
    pending: int


@dataclass(frozen=True)
class Due:
    tick: int
    timestamp: int
    local: int
    patch: int
    gas: int
    veto: int


def unsigned_fields(row, count, label):
    need(len(row) == count and all(value.isascii() and value.isdecimal() for value in row),
         f"{label} numeric fields")
    return [int(value) for value in row]


def csv_rows(stream, header):
    rows = csv.reader(stream, strict=True)
    need(tuple(next(rows, ())) == header, f"{header[0]} CSV header")
    return rows


def parse_frames(stream):
    rows = csv_rows(stream, FRAME_HEADER)
    frames = []
    for i, row in enumerate(rows):
        frame = Frame(*unsigned_fields(row, len(FRAME_HEADER), f"frame {i}"))
        need(frame.ordinal == i and frame.os_thread_id > 0 and frame.frequency > 0
             and frame.tick_start <= frame.tick_end and 0 < frame.start < frame.end and frame.cpu_cycles > 0
             and frame.render_enqueued in (0, 1), f"completed frame {i}")
        if frames:
            previous = frames[-1]
            need(frame.os_thread_id == previous.os_thread_id and frame.frequency == previous.frequency
                 and previous.end <= frame.start and previous.start < frame.start
                 and previous.tick_end == frame.tick_start, f"frame {i} clock or thread discontinuity")
        frames.append(frame)
    need(any(frame.render_enqueued for frame in frames), "no completed render-enqueued frames")
    return frames


def parse_cycles(stream, *, end_tick, bounded, expected_count=CYCLES):
    cycles = []
    for i, row in enumerate(csv_rows(stream, CYCLE_HEADER), 1):
        cycle = Cycle(*unsigned_fields(row, len(CYCLE_HEADER), f"cycle {i}"))
        prior = cycles[-1] if cycles else None
        gap = cycle.launch_tick - (prior.launch_tick if prior else 0)
        need(cycle.ordinal == i and cycle.represented_ticks == INTERVAL
             and gap >= INTERVAL and gap % INTERVAL == 0 and cycle.source_ticks == gap
             and cycle.launch_tick < cycle.sync_tick and 0 < cycle.launch < cycle.sync
             and (cycle.pending == 0 if bounded else cycle.pending in (0, 1)),
             f"cycle {i} interval, synchronization, or pending state")
        if prior:
            need(prior.sync_tick <= cycle.launch_tick and prior.sync <= cycle.launch,
                 f"cycle {i} synchronization precedes the next launch")
        cycles.append(cycle)
    need(len(cycles) == expected_count and cycles[0].launch_tick == INTERVAL and cycles[-1].sync_tick == end_tick,
         "cycle completion window")
    return cycles


def parse_due(stream, cycles, *, held):
    attempts = []
    for i, row in enumerate(csv_rows(stream, DUE_HEADER)):
        due = Due(*unsigned_fields(row, len(DUE_HEADER), f"due attempt {i}"))
        need(due.local in range(len(WORKER_STATE)) and due.patch in range(len(WORKER_STATE))
             and due.gas in range(len(WORKER_STATE)) and due.veto in (0, 1)
             and (held or due.veto == 0), f"due attempt {i} worker state or veto")
        if attempts:
            need(attempts[-1].tick <= due.tick and attempts[-1].timestamp <= due.timestamp,
                 f"due attempt {i} order")
        attempts.append(due)
    groups = {tick: list(rows) for tick, rows in groupby(attempts, key=lambda due: due.tick)}
    need(list(groups) == list(range(2 * INTERVAL, cycles[-1].sync_tick + 1, INTERVAL))
         and cycles[0].launch <= attempts[0].timestamp <= attempts[-1].timestamp <= cycles[-1].sync,
         "due tick coverage through final synchronization")
    launches = iter(cycles[1:])
    next_launch = next(launches, None)
    last_launch = cycles[0]
    for tick, group in groups.items():
        need(group[-1].veto == 0 and all(due.veto == 1 for due in group[:-1]),
             f"due tick {tick} retries must end in admission")
        need(last_launch.launch <= group[0].timestamp and
             (next_launch is None or group[-1].timestamp <= next_launch.launch),
             f"due tick {tick} launch timestamp order")
        if next_launch is not None and tick == next_launch.launch_tick:
            last_launch = next_launch
            next_launch = next(launches, None)
    need(next_launch is None, "due receipt for every launch after the first")
    return groups


def nearest_ranks(values):
    ordered = sorted(values)
    return dict(count=len(ordered), **{
        f"p{p}": ordered[(len(ordered) * p + 99) // 100 - 1] if ordered else None
        for p in (50, 95, 99)
    }, max=ordered[-1] if ordered else None)


def milliseconds(timestamps, frequency):
    return nearest_ranks(delta * 1000 / frequency for delta in timestamps)


def frame_spans(timestamps, frequency):
    return {
        **milliseconds(timestamps, frequency),
        "stalls": {f"over{cutoff}Ms": sum(
            delta * 1000 > cutoff * frequency for delta in timestamps) for cutoff in FRAME_LIMITS_MS},
    }


def summarize_frames(frames, frequency):
    work = [frame.end - frame.start for frame in frames]
    gaps = [right.start - left.start for left, right in pairwise(frames)]
    cpu_cycles = [frame.cpu_cycles for frame in frames]
    return dict(
        frames=len(frames),
        mainWorkMs=frame_spans(work, frequency),
        interStartGapMs=frame_spans(gaps, frequency),
        mainThreadCpuCycles={**nearest_ranks(cpu_cycles), "total": sum(cpu_cycles)},
        gc=dict(gen0Collections=sum(frame.gen0 for frame in frames),
                gen1Collections=sum(frame.gen1 for frame in frames),
                gen2Collections=sum(frame.gen2 for frame in frames),
                framesWithCollections=sum(bool(frame.gen0 or frame.gen1 or frame.gen2) for frame in frames)),
    )


def summarize_cycles(cycles, frequency):
    launch_gaps = [right.launch_tick - left.launch_tick for left, right in pairwise(cycles)]
    elapsed_ms = (cycles[-1].sync - cycles[0].launch) * 1000 / frequency
    elapsed_ticks = cycles[-1].sync_tick - cycles[0].launch_tick
    source = sum(cycle.source_ticks for cycle in cycles)
    represented = sum(cycle.represented_ticks for cycle in cycles)
    return dict(
        cycles=len(cycles),
        pendingCycles=[cycle.ordinal for cycle in cycles if cycle.pending],
        sourceTicks=source,
        representedTicks=represented,
        sourceMinusRepresentedTicks=source - represented,
        firstLaunchToFinalSyncTicks=elapsed_ticks,
        firstLaunchToFinalSyncMs=elapsed_ms,
        observedTps=elapsed_ticks * 1000 / elapsed_ms,
        missedLaunchSlots=sum(gap // INTERVAL - 1 for gap in launch_gaps),
        launchGapsWithMisses=sum(gap > INTERVAL for gap in launch_gaps),
        launchGapTicks=nearest_ranks(launch_gaps),
        launchGapMs=milliseconds((right.launch - left.launch for left, right in pairwise(cycles)), frequency),
        syncLagTicks=nearest_ranks(cycle.sync_tick - cycle.launch_tick for cycle in cycles),
        syncLagMs=milliseconds((cycle.sync - cycle.launch for cycle in cycles), frequency),
        syncGapTicks=nearest_ranks(right.sync_tick - left.sync_tick for left, right in pairwise(cycles)),
        syncGapMs=milliseconds((right.sync - left.sync for left, right in pairwise(cycles)), frequency),
        priorResultAgeAtNextSyncTicks=nearest_ranks(
            right.sync_tick - left.launch_tick for left, right in pairwise(cycles)),
        priorResultAgeAtNextSyncMs=milliseconds(
            (right.sync - left.launch for left, right in pairwise(cycles)), frequency),
    )


def summarize_due(groups, cycles, frequency, missed_launch_slots):
    launches = {cycle.launch_tick for cycle in cycles}
    first = [attempts[0] for attempts in groups.values()]
    launched = [due for due in first if due.tick in launches]
    skipped = [due for due in first if due.tick not in launches and due.tick < cycles[-1].launch_tick]
    tail = [due for due in first if due.tick > cycles[-1].launch_tick]
    need(len(skipped) == missed_launch_slots and len(launched) == len(cycles) - 1,
         "due skip count and launch gaps disagree")

    def counts(attempts):
        return {
            worker: {label: sum(getattr(due, worker) == i for due in attempts)
                     for i, label in enumerate(WORKER_STATE)}
            for worker in ("local", "patch", "gas")
        }

    retried = [attempts for attempts in groups.values() if len(attempts) > 1]
    return dict(
        dueTicks=len(first), attempts=sum(map(len, groups.values())),
        launchTicks=[due.tick for due in launched], skippedBeforeLastLaunchTicks=[due.tick for due in skipped],
        dueAfterLastLaunchTicks=[due.tick for due in tail],
        vetoAttempts=sum(len(attempts) - 1 for attempts in retried),
        retriedTicks=[attempts[0].tick for attempts in retried],
        firstToFinalAttemptMs=milliseconds((g[-1].timestamp - g[0].timestamp for g in retried), frequency),
        firstAttemptWorkers=dict(all=counts(first), launched=counts(launched), skipped=counts(skipped),
                                 afterLastLaunch=counts(tail)),
    )


def validate_identity(root, launch, run):
    solver = launch.get("solver")
    need(solver in ("Legacy", "RhsOnly"), "Normal VentCycle solver")
    bounded = solver == "RhsOnly"
    held = launch.get("b10MicIntervalGate", False)
    need(type(held) is bool and (bounded or not held), "interval hold requires BoundedInterior")
    for label, receipt, expected in (
        ("launcher", launch, {
            "schema": "ao.regression-launch.v1", "operation": "run", "fixture": "B", "geometryVersion": 4,
            "gameVersion": "1.7.5028 rev893", "loadMethod": "ExplicitGameDataSaveLoader", "warmup": 0,
            "measure": CYCLES, "repeatIndex": 1, "roomWidth": 12, "roomHeight": 12, "corridorLength": 9,
            "corridorWidth": 1, "matrixTrace": False, "runInBackground": True, "ductPressurePa": 200,
            "lobePressureDifferencePa": 200, "fanSchedule": "0:0", "ventSchedule": "0:0,10:1,30:0",
            "doorSchedule": "0:0", "grillePort": "insideA", "grilleSchedule": "0:1", "ductSchedule": "0:1",
            "b10CycleFault": "OrdinaryDirectFan" if bounded else None,
        }),
        ("run", run, {
            "schema": "ao.regression-window.v1", "solver": solver, "status": "completed", "reason": "target_reached",
            "warmupTarget": 0, "warmupCompleted": 0, "measurementTarget": CYCLES, "measurementCompleted": CYCLES,
            "pressureIterations": 24, "jacobiConfigured": False, "temporalProbe": False, "armTick": 1,
            "startTick": INTERVAL, "intervalTicks": INTERVAL,
        }),
    ):
        for key, value in expected.items():
            need(receipt.get(key) == value, f"{label}.{key} identity")
        need(receipt.get("scenario") == "Default" and receipt.get("profile") == "Off"
             and receipt.get("b10FrameClock") is True
             and receipt.get("b10Schedule") == ("BoundedInterior" if bounded else None)
             and receipt.get("b10MicIntervalGate", False) is held
             and receipt.get("b10MicTimingOnly", False) is bounded,
             f"{label} Normal frame-clock and schedule identity")
        need(not any(receipt.get(key) for key in (
            "speedProbe", "b10PortFloor", "completedMist", "b10Delivery", "b10MatchedR10", "b10ImmediateFault",
            "b10StagedNoCoarse", "b05Affine", "b06VentAffine", "b06Projection", "b06R10ControlRows",
            "b07bPacing", "b07bAccounting", "temporalProbe",
        )), f"{label} unexpected VentCycle option")
    need(run.get("b10DirectAffine", False) is bounded and type(run.get("mapId")) is int
         and type(run.get("endTick")) is int and run["endTick"] > INTERVAL, "run dispatch and clocks")
    save = launch.get("baseSaveSha256")
    need(isinstance(save, str) and save.lower() == SAVE, "pinned B-v4 prepared save")
    loaded = UUID(launch["assemblyMvid"])
    need(loaded.int != 0 and loaded == UUID(run["assemblyMvid"])
         == UUID(read(root / "isolated-ready.txt").strip()), "loaded assembly MVID")
    digest, revision = launch.get("assemblySha256"), launch.get("revision")
    need(isinstance(digest, str) and re.fullmatch(r"[A-Fa-f0-9]{64}", digest)
         and isinstance(revision, str) and re.fullmatch(r"[a-f0-9]{40}", revision),
         "launch assembly SHA256 and source revision")
    return dict(revision=revision, gameVersion=launch["gameVersion"], assemblyMvid=str(loaded),
                assemblySha256=digest.lower(), baseSaveSha256=save.lower(), mapId=run["mapId"],
                solver=solver, numericalSchedule="BoundedInterior" if bounded else "Legacy",
                clockMode="held" if held else "ordinary", timeSpeed="Normal")


def audit(root, *, elapsed=False):
    result = root / "result"
    run = obj(result / "run.json")
    launch = obj(root / "launcher.json")
    identity = validate_identity(root, launch, run)
    need(all(row.get("b10ElapsedVent", False) is elapsed for row in (launch, run))
         and (not elapsed or identity["clockMode"] == "ordinary"), "vent command clock identity")
    identity["commandClock"] = "elapsed" if elapsed else "completed"
    with (result / "b10-frames.csv").open(encoding="utf-8-sig", newline="") as stream:
        frames = parse_frames(stream)
    with (result / "b10-clock-cycles.csv").open(encoding="utf-8-sig", newline="") as stream:
        cycles = parse_cycles(stream, end_tick=run["endTick"], bounded=identity["solver"] == "RhsOnly")
    with (result / "b10-due.csv").open(encoding="utf-8-sig", newline="") as stream:
        due = parse_due(stream, cycles, held=identity["clockMode"] == "held")
    need(cycles[0].launch <= frames[0].start and frames[-1].end <= cycles[-1].sync
         and cycles[0].launch_tick <= frames[0].tick_start and frames[-1].tick_end <= cycles[-1].sync_tick,
         "completed frames inside the measurement window")
    frequency = frames[0].frequency
    cycles_summary = summarize_cycles(cycles, frequency)
    return dict(
        schema="ao.b10.frame-clock-audit.v1", identity=identity,
        clock=dict(stopwatchFrequency=frequency, osThreadId=frames[0].os_thread_id,
                   armTick=run["armTick"], firstLaunchTick=cycles[0].launch_tick, finalSyncTick=cycles[-1].sync_tick,
                   firstLaunchTimestamp=cycles[0].launch, finalSyncTimestamp=cycles[-1].sync,
                   firstCompleteFrameStartTimestamp=frames[0].start, lastCompleteFrameEndTimestamp=frames[-1].end),
        allCompletedFrames=summarize_frames(frames, frequency),
        renderEnqueuedFrames=summarize_frames([f for f in frames if f.render_enqueued], frequency),
        cycles=cycles_summary, due=summarize_due(due, cycles, frequency, cycles_summary["missedLaunchSlots"]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--elapsed", action="store_true")
    args = parser.parse_args()
    report = audit(args.root, elapsed=args.elapsed)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["identity"]["numericalSchedule"], report["identity"]["clockMode"],
          "frames", report["allCompletedFrames"]["frames"], "render-enqueued", report["renderEnqueuedFrames"]["frames"],
          "missed launch slots", report["cycles"]["missedLaunchSlots"])
