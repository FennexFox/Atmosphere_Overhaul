"""Describe completed main-thread frames in one isolated B-v4 VentCycle run."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from itertools import groupby, pairwise
import json
import math
from pathlib import Path
import re
from uuid import UUID

from inspect_b06_vent_candidate import SAVE
from inspect_b10_cycle_fault import need, obj, read
from inspect_b10_speed import mist_report, mist_wait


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
STOPPED_SERVICE_EXTENDED_CYCLES = 150
FRAME_SPEEDS = ("Normal", "Fast", "Superfast")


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


def parse_cycles(stream, *, end_tick, bounded, expected_count=CYCLES, pending_launches=None):
    cycles = []
    for i, row in enumerate(csv_rows(stream, CYCLE_HEADER), 1):
        cycle = Cycle(*unsigned_fields(row, len(CYCLE_HEADER), f"cycle {i}"))
        prior = cycles[-1] if cycles else None
        gap = cycle.launch_tick - (prior.launch_tick if prior else 0)
        valid_slot = (gap >= INTERVAL and gap % INTERVAL == 0 if pending_launches is None else
                      gap > 0 and (cycle.launch_tick % INTERVAL == 0 or cycle.launch_tick in pending_launches))
        valid_sync = (cycle.launch_tick < cycle.sync_tick if pending_launches is None else
                      cycle.launch_tick <= cycle.sync_tick)
        need(cycle.ordinal == i and cycle.represented_ticks == INTERVAL
             and valid_slot and cycle.source_ticks == gap and valid_sync and 0 < cycle.launch < cycle.sync
             and (cycle.pending == 0 if bounded else cycle.pending in (0, 1)),
             f"cycle {i} interval, synchronization, or pending state")
        if prior:
            need(prior.sync_tick <= cycle.launch_tick and prior.sync <= cycle.launch,
                 f"cycle {i} synchronization precedes the next launch")
        cycles.append(cycle)
    need(len(cycles) == expected_count and cycles[0].launch_tick == INTERVAL and cycles[-1].sync_tick == end_tick,
         "cycle completion window")
    return cycles


def parse_due(stream, cycles, *, held, allow_rechecks=False, pending_launches=None, recovery=False):
    need(held or not allow_rechecks, "due rechecks require the interval gate")
    need(not held or pending_launches is None, "pending launches require the ordinary clock")
    need(not recovery or pending_launches is not None, "recovery requires ordinary pending receipts")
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
    previous_due = None

    def consume_pending(upper_tick, upper_timestamp):
        nonlocal last_launch, next_launch
        while pending_launches is not None and next_launch is not None and next_launch.launch_tick < upper_tick:
            need(previous_due is not None and next_launch.launch_tick in pending_launches
                 and previous_due.tick < next_launch.launch_tick
                 and previous_due.timestamp <= next_launch.launch <= upper_timestamp,
                 "pending dispatch must follow its preceding nominal slot")
            need(recovery or last_launch.launch_tick < previous_due.tick,
                 "pending dispatch must follow an unused nominal slot")
            last_launch, next_launch = next_launch, next(launches, None)

    for tick, group in groups.items():
        consume_pending(tick, group[0].timestamp)
        vetoes = sum(due.veto for due in group)
        need(vetoes < len(group) and [due.veto for due in group] == [1]*vetoes + [0]*(len(group)-vetoes)
             and (allow_rechecks or vetoes == len(group)-1),
             f"due tick {tick} retries must end in admission")
        need(last_launch.launch <= group[0].timestamp and
             (next_launch is None or group[-1].timestamp <= next_launch.launch),
             f"due tick {tick} launch timestamp order")
        if next_launch is not None and tick == next_launch.launch_tick:
            last_launch = next_launch
            next_launch = next(launches, None)
        previous_due = group[-1]
    consume_pending(cycles[-1].sync_tick + 1, cycles[-1].sync)
    need(next_launch is None, "due receipt for every launch after the first")
    return groups


def verify_interval_receipts(cycles, due, samples, frequency, *, map_owner):
    # The frame observer runs immediately before the gate and has a separate QPC stamp.
    from inspect_b10_interior_vent import interval_gate_receipt

    need(len(samples) == len(cycles) and [c.launch_tick for c in cycles] ==
         list(range(INTERVAL, INTERVAL * (len(cycles)+1), INTERVAL)), "complete held interval calendar")
    measured = []
    for c, sample in zip(cycles, samples, strict=True):
        label = f"held interval cycle {c.ordinal}"
        deadline = c.launch_tick + INTERVAL
        need(type(sample.get("cycle")) is int and type(sample.get("generation")) is int
             and sample["cycle"] == sample["generation"] == c.ordinal and sample.get("gameTick") == c.sync_tick
             and sample.get("mapOwner") == map_owner and sample.get("numericalSchedule") == "BoundedInterior"
             and sample.get("path") == "CoupledRhsSor" and sample.get("sweeps") == 24
             and c.source_ticks == c.represented_ticks == INTERVAL and c.pending == 0,
             f"{label} owner, dispatch or clock")
        raw = sample.get("micTiming")
        need(isinstance(raw, dict) and all(type(raw.get(key)) is int and raw[key] == value for key, value in (
                 ("frequency", frequency), ("launchTick", c.launch_tick), ("syncTick", c.sync_tick),
                 ("sourceElapsedTicks", c.source_ticks)))
             and all(type(raw.get(k)) is int for k in ("launch", "taskEnd", "sync"))
             and c.launch <= raw["launch"] <= raw["taskEnd"] <= raw["sync"] <= c.sync,
             f"{label} worker/frame clocks")
        gate = interval_gate_receipt(raw, c.ordinal, INTERVAL)
        attempts = due.get(deadline, ())
        held = gate["held"]
        if gate["polls"] == 0:
            need(all(not row.veto and row.local == row.patch == 0 and row.timestamp >= raw["sync"]
                     for row in attempts), f"{label} due after early collection")
        else:
            need(len(attempts) == gate["polls"] and sum(row.veto for row in attempts) == held
                 and c.launch <= attempts[0].timestamp <= attempts[-1].timestamp <= raw["sync"],
                 f"{label} gate/due poll counts or clock")
            need(all(row.local != 0 and row.patch == 0 and (not row.veto or 1 in (row.local, row.gas))
                     and (row.gas == 0) == (attempts[0].gas == 0) for row in attempts)
                 and all(a.local <= b.local and a.gas <= b.gas for a, b in pairwise(attempts)),
                 f"{label} worker ownership during retries")
            # Each gate timestamp lies between its observer stamp and the next attempt,
            # or before collection for the final attempt.
            settled_end = attempts[held+1].timestamp if held+1 < len(attempts) else raw["sync"]
            need(raw["taskEnd"] <= settled_end, f"{label} worker body ended after gate admission")
            if held:
                need(attempts[held].timestamp - attempts[1].timestamp <= gate["holdTicks"] <=
                     settled_end - attempts[0].timestamp, f"{label} hold duration outside due timestamps")
        measured.append(dict(cycle=c.ordinal, **gate))
    total = sum(row["holdTicks"] for row in measured)
    return dict(deadlinesPolled=sum(row["polls"] > 0 for row in measured),
                deadlinesHeld=sum(row["held"] > 0 for row in measured),
                pollAttempts=sum(row["polls"] for row in measured),
                vetoAttempts=sum(row["held"] for row in measured),
                settledRechecks=sum(row["rechecks"] for row in measured),
                totalHoldTicks=total, totalHoldMs=total*1000/frequency, perCycle=measured)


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


def nominal_slots_between(left, right):
    return (right - 1) // INTERVAL - left // INTERVAL


def summarize_cycles(cycles, frequency, *, allow_off_slot=False):
    launch_gaps = [right.launch_tick - left.launch_tick for left, right in pairwise(cycles)]
    missed = ([nominal_slots_between(a.launch_tick, b.launch_tick) for a, b in pairwise(cycles)] if allow_off_slot
              else [gap // INTERVAL - 1 for gap in launch_gaps])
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
        missedLaunchSlots=sum(missed),
        launchGapsWithMisses=(sum(gap > 0 for gap in missed) if allow_off_slot else
                             sum(gap > INTERVAL for gap in launch_gaps)),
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


def summarize_due(groups, cycles, frequency, missed_launch_slots, *, allow_off_slot=False):
    launches = {cycle.launch_tick for cycle in cycles}
    first = [attempts[0] for attempts in groups.values()]
    launched = [due for due in first if due.tick in launches]
    skipped = [due for due in first if due.tick not in launches and due.tick < cycles[-1].launch_tick]
    tail = [due for due in first if due.tick > cycles[-1].launch_tick]
    off_slot = [cycle.launch_tick for cycle in cycles[1:] if cycle.launch_tick % INTERVAL] if allow_off_slot else []
    need(len(skipped) == missed_launch_slots and len(launched) + len(off_slot) == len(cycles) - 1,
         "due skip count and launch gaps disagree")

    def counts(attempts):
        return {
            worker: {label: sum(getattr(due, worker) == i for due in attempts)
                     for i, label in enumerate(WORKER_STATE)}
            for worker in ("local", "patch", "gas")
        }

    retried = [attempts for attempts in groups.values() if len(attempts) > 1]
    report = dict(
        dueTicks=len(first), attempts=sum(map(len, groups.values())),
        launchTicks=[due.tick for due in launched], skippedBeforeLastLaunchTicks=[due.tick for due in skipped],
        dueAfterLastLaunchTicks=[due.tick for due in tail],
        vetoAttempts=sum(due.veto for attempts in retried for due in attempts),
        retriedTicks=[attempts[0].tick for attempts in retried],
        firstToFinalAttemptMs=milliseconds((g[-1].timestamp - g[0].timestamp for g in retried), frequency),
        firstAttemptWorkers=dict(all=counts(first), launched=counts(launched), skipped=counts(skipped),
                                 afterLastLaunch=counts(tail)),
    )
    if allow_off_slot:
        report["offNominalLaunchTicks"] = off_slot
    return report


def after_startup(cycles, frames, due, frequency, *, allow_off_slot=False):
    # Paired unheld layouts only. Keep the fixed six-worker split from
    # the startup analysis independent of which deadlines happened to slip.
    rest = cycles[6:]
    first = rest[0]
    summary = summarize_cycles(rest, frequency, allow_off_slot=allow_off_slot)
    # Source ticks belong to the receiving cycle. The gap leading into
    # the first retained launch belongs to the preceding worker.
    incoming = (nominal_slots_between(cycles[5].launch_tick, first.launch_tick) if allow_off_slot
                else first.source_ticks // INTERVAL - 1)
    if not allow_off_slot:
        need(summary["sourceMinusRepresentedTicks"] == (incoming + summary["missedLaunchSlots"]) * INTERVAL,
             "post-start source intervals")
    retained = [frame for frame in frames if frame.start >= first.launch]
    later_due = {tick: attempts for tick, attempts in due.items() if tick > first.launch_tick}
    return dict(firstCycle=first.ordinal, firstLaunchTick=first.launch_tick,
                incomingMissedSlots=incoming, cycles=summary,
                allCompletedFrames=summarize_frames(retained, frequency),
                due=summarize_due(later_due, rest, frequency, summary["missedLaunchSlots"], allow_off_slot=allow_off_slot))


def validate_speed_request(launch, run, speed):
    need(speed in FRAME_SPEEDS, "unsupported frame clock speed")
    if speed == "Normal":
        need(not launch.get("speedProbe") and not run.get("speedProbe")
             and "b10FrameSpeed" not in launch and "b10FrameSpeed" not in run,
             "Normal requires unmarked frame clock speed")
    else:
        need(launch.get("speedProbe") == run.get("b10FrameSpeed") == speed
             and run.get("speedProbe", speed) == speed and launch.get("b10FrameSpeed", speed) == speed
             and all(row.get("b10FrameClock") is True for row in (launch, run)),
             "requested and runtime frame clock speed disagree")


def expected_measurement_count(launch, run, *, stopped_service):
    """Keep the historical 40-step contract; admit only explicit 150-step StoppedFan completion."""
    receipts = (launch.get("measure"), run.get("measurementTarget"), run.get("measurementCompleted"))
    if stopped_service and STOPPED_SERVICE_EXTENDED_CYCLES in receipts:
        need(receipts == (STOPPED_SERVICE_EXTENDED_CYCLES,) * 3
             and run.get("status") == "completed" and run.get("reason") == "target_reached",
             "StoppedFan 150-step completion identity")
        return STOPPED_SERVICE_EXTENDED_CYCLES
    need(receipts == (CYCLES,) * 3 and run.get("status") == "completed"
         and run.get("reason") == "target_reached", "40-step completion identity")
    return CYCLES


def speed_observations(samples, launch, run, speed, *, bounded):
    need(isinstance(samples, list) and bool(samples), "missing actual speed observations")
    previous = 0
    for i, sample in enumerate(samples, 1):
        need(sample.get("cycle") == i and sample.get("speed") == speed and sample.get("sweeps") == 24
             and sample.get("path") == ("CoupledRhsSor" if bounded else "PackedSor")
             and (not bounded or sample.get("numericalSchedule") == "BoundedInterior"),
             f"actual frame clock speed or solver at cycle {i}")
        wall = sample.get("wallMs")
        need(type(wall) in (float, int) and math.isfinite(wall) and wall > previous
             and all(key in sample for key in ("mistCalls", "mistWaitMs", "mistChecks")),
             f"speed observation fields at cycle {i}")
        previous = wall
    return dict(observedSpeed=speed, samples=len(samples), wallMsAtLastSync=previous,
                lockedMist=mist_report(samples, launch, run, immediate=False), mistWait=mist_wait(samples))


def validate_identity(root, launch, run, *, speed="Normal"):
    validate_speed_request(launch, run, speed)
    solver = launch.get("solver")
    need(solver in ("Legacy", "RhsOnly"), "VentCycle solver")
    bounded = solver == "RhsOnly"
    held = launch.get("b10MicIntervalGate", False)
    need(type(held) is bool and (bounded or not held), "interval hold requires BoundedInterior")
    stopped = launch.get("b10StoppedService", False)
    need(type(stopped) is bool and run.get("b10StoppedService", False) is stopped and
         (not stopped or (bounded and not held and speed == "Normal" and
                          all(r.get("b10MapOwner") == "StoppedFan" for r in (launch, run)))),
         "unheld StoppedFan service identity")
    measurement_count = expected_measurement_count(launch, run, stopped_service=stopped)
    for label, receipt, expected in (
        ("launcher", launch, {
            "schema": "ao.regression-launch.v1", "operation": "run", "fixture": "B", "geometryVersion": 4,
            "gameVersion": "1.7.5028 rev893", "loadMethod": "ExplicitGameDataSaveLoader", "warmup": 0,
            "measure": measurement_count, "repeatIndex": 1, "roomWidth": 12, "roomHeight": 12, "corridorLength": 9,
            "corridorWidth": 1, "matrixTrace": False, "runInBackground": True, "ductPressurePa": 200,
            "lobePressureDifferencePa": 200, "fanSchedule": "0:0", "ventSchedule": "0:0,10:1,30:0",
            "doorSchedule": "0:0", "grillePort": "insideA", "grilleSchedule": "0:1", "ductSchedule": "0:1",
            "b10CycleFault": "OrdinaryDirectFan" if bounded else None,
        }),
        ("run", run, {
            "schema": "ao.regression-window.v1", "solver": solver, "status": "completed", "reason": "target_reached",
            "warmupTarget": 0, "warmupCompleted": 0, "measurementTarget": measurement_count,
            "measurementCompleted": measurement_count,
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
             and receipt.get("b10MicTimingOnly", False) is (bounded and not stopped),
             f"{label} frame-clock and schedule identity")
        need(not any(receipt.get(key) for key in (
            "b10PortFloor", "completedMist", "b10Delivery", "b10MatchedR10", "b10ImmediateFault",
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
    identity = dict(revision=revision, gameVersion=launch["gameVersion"], assemblyMvid=str(loaded),
                assemblySha256=digest.lower(), baseSaveSha256=save.lower(), mapId=run["mapId"],
                solver=solver, numericalSchedule="BoundedInterior" if bounded else "Legacy",
                clockMode="held" if held else "ordinary", timeSpeed=speed)
    if stopped:
        identity.update(mapOwner="StoppedFan", stoppedService=True, measurementCount=measurement_count)
    return identity


def stopped_service_rows(result, run, expected_count=CYCLES):
    from audit_b10_bounded_delivery import read_rows
    from audit_b10_powered_service import HEADER, INTEGERS, verify_clocks

    need(not (result / "evidence.json").exists() and not any(result.glob("b10-direct-terminal-*.json")),
         "StoppedFan service excludes solver traces")
    data = read_rows(result / "b10-powered-service.csv", HEADER, INTEGERS)
    verify_clocks(data, run, expected_count)
    return data


def join_stopped_service(cycles, data, frequency):
    for c, row in zip(cycles, data, strict=True):
        need((c.ordinal, c.launch_tick, c.sync_tick, c.source_ticks, c.represented_ticks, frequency) ==
             tuple(row[k] for k in ("step", "launch", "sync", "elapsed", "represented", "frequency")) and
             row["start"] <= c.launch <= row["workerStart"] < row["workerEnd"] <= row["finish"] <= c.sync,
             f"StoppedFan service/frame clock join at cycle {c.ordinal}")


def accelerated_evidence(result, launch, run, speed, cycles, due, frequency, *, bounded, held):
    trace = obj(result / "evidence.json")
    expected = dict(schema="ao.b10.independent-dispatch.v1" if bounded else "ao.legacy-regression.v1",
                    mapId=run["mapId"], startGameTick=run["startTick"], exportGameTick=run["endTick"],
                    completedSolves=CYCLES)
    need(all(trace.get(key) == value for key, value in expected.items()), "accelerated dispatch identity")
    samples = trace.get("samples")
    need(isinstance(samples, list) and len(samples) == CYCLES, "accelerated synchronized evidence coverage")
    observed = speed_observations(samples, launch, run, speed, bounded=bounded)
    need(not any(result.glob("b10-direct-terminal-*.json")), "unexpected terminal exports in frame clock run")
    deadlines, ready = [], []
    for cycle, sample in zip(cycles, samples, strict=True):
        need(sample.get("gameTick") == cycle.sync_tick and sample.get("cost", {}).get("frequency") == frequency,
             f"accelerated frame/sync clock at cycle {cycle.ordinal}")
        deadline = due.get(cycle.launch_tick + INTERVAL)
        if deadline:
            deadlines.append(deadline[0].timestamp - cycle.launch)
        if bounded:
            raw = sample.get("micTiming", {})
            expected = dict(frequency=frequency, launchTick=cycle.launch_tick, syncTick=cycle.sync_tick,
                            sourceElapsedTicks=cycle.source_ticks)
            need(all(raw.get(key) == value for key, value in expected.items())
                 and all(type(raw.get(key)) is int for key in ("launch", "taskEnd", "sync"))
                 and cycle.launch <= raw["launch"] <= raw["taskEnd"] <= raw["sync"] <= cycle.sync,
                 f"accelerated worker/frame clock join at cycle {cycle.ordinal}")
            need(("intervalGate" in raw) == held, f"accelerated interval marker at cycle {cycle.ordinal}")
            if deadline:
                ready.append(deadline[0].timestamp - raw["taskEnd"])
        if held:
            need(cycle.source_ticks == INTERVAL and cycle.sync_tick <= cycle.launch_tick + INTERVAL,
                 f"accelerated interval cadence at cycle {cycle.ordinal}")
    return dict(speedReadback=observed,
                launchToFirstDueAttemptMs=milliseconds(deadlines, frequency),
                workerBodyEndBeforeFirstDueAttemptMs=milliseconds(ready, frequency) if bounded else None,
                workerBodyEndedByFirstDueAttempt=sum(span >= 0 for span in ready) if bounded else None)


def audit(root, *, elapsed=False, speed="Normal", interval_gate=False):
    result = root / "result"
    run = obj(result / "run.json")
    launch = obj(root / "launcher.json")
    identity = validate_identity(root, launch, run, speed=speed)
    need(all(row.get("b10ElapsedVent", False) is elapsed for row in (launch, run))
         and (not elapsed or (identity["clockMode"] == ("held" if interval_gate else "ordinary") and speed == "Normal"))
         and (not interval_gate or elapsed and identity["solver"] == "RhsOnly"), "vent command clock identity")
    stopped = identity.get("stoppedService", False)
    if stopped:
        need(elapsed and not interval_gate and not any(row.get(key) for row in (launch, run) for key in (
            "b10Coast", "b10PauseCollector", "b10Save", "b10Resume", "b10PartialDelivery", "b10PoweredService",
        )), "unheld elapsed StoppedFan conflicting option")
    measurement_count = identity.get("measurementCount", CYCLES)
    service = stopped_service_rows(result, run, measurement_count) if stopped else None
    pending_launches = {row["launch"] for row in service if row["pending"]} if stopped else None
    if interval_gate:
        need(all(row.get("b10MapOwner") == "StoppedFan" for row in (launch, run)), "held elapsed StoppedFan map owner")
        need(not any(row.get(key) for row in (launch, run) for key in (
            "b10Coast", "b10PauseCollector", "b10Save", "b10Resume", "b10PartialDelivery",
        )), "held elapsed conflicting option")
        identity["mapOwner"] = "StoppedFan"
    identity["commandClock"] = "elapsed" if elapsed else "completed"
    with (result / "b10-frames.csv").open(encoding="utf-8-sig", newline="") as stream:
        frames = parse_frames(stream)
    with (result / "b10-clock-cycles.csv").open(encoding="utf-8-sig", newline="") as stream:
        cycles = parse_cycles(stream, end_tick=run["endTick"], bounded=identity["solver"] == "RhsOnly",
                              expected_count=measurement_count,
                              pending_launches=pending_launches)
    with (result / "b10-due.csv").open(encoding="utf-8-sig", newline="") as stream:
        due = parse_due(stream, cycles, held=identity["clockMode"] == "held", allow_rechecks=interval_gate,
                        pending_launches=pending_launches,
                        recovery=stopped and run.get("b10NormalRecovery") is True)
    need(cycles[0].launch <= frames[0].start and frames[-1].end <= cycles[-1].sync
         and cycles[0].launch_tick <= frames[0].tick_start and frames[-1].tick_end <= cycles[-1].sync_tick,
         "completed frames inside the measurement window")
    frequency = frames[0].frequency
    if stopped:
        join_stopped_service(cycles, service, frequency)
    cycles_summary = summarize_cycles(cycles, frequency, allow_off_slot=stopped)
    report = dict(
        schema="ao.b10.frame-clock-audit.v1", identity=identity,
        clock=dict(stopwatchFrequency=frequency, osThreadId=frames[0].os_thread_id,
                   armTick=run["armTick"], firstLaunchTick=cycles[0].launch_tick, finalSyncTick=cycles[-1].sync_tick,
                   firstLaunchTimestamp=cycles[0].launch, finalSyncTimestamp=cycles[-1].sync,
                   firstCompleteFrameStartTimestamp=frames[0].start, lastCompleteFrameEndTimestamp=frames[-1].end),
        allCompletedFrames=summarize_frames(frames, frequency),
        renderEnqueuedFrames=summarize_frames([f for f in frames if f.render_enqueued], frequency),
        cycles=cycles_summary, due=summarize_due(due, cycles, frequency, cycles_summary["missedLaunchSlots"],
                                                 allow_off_slot=stopped),
    )
    if elapsed and not interval_gate:
        report["afterStartup"] = after_startup(cycles, frames, due, frequency, allow_off_slot=stopped)
    if speed != "Normal":
        report["acceleratedEvidence"] = accelerated_evidence(
            result, launch, run, speed, cycles, due, frequency,
            bounded=identity["solver"] == "RhsOnly", held=identity["clockMode"] == "held")
    if interval_gate:
        trace = obj(result / "evidence.json")
        expected = dict(schema="ao.b10.independent-dispatch.v1", mapId=run["mapId"],
                        startGameTick=run["startTick"], exportGameTick=run["endTick"], completedSolves=CYCLES)
        need(all(trace.get(key) == value for key, value in expected.items()) and isinstance(trace.get("samples"), list),
             "held elapsed dispatch identity")
        report["intervalGate"] = verify_interval_receipts(cycles, due, trace["samples"], frequency,
                                                         map_owner=identity["mapOwner"])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--elapsed", action="store_true")
    parser.add_argument("--interval-gate", action="store_true", help="Require Normal elapsed bounded StoppedFan")
    parser.add_argument("--speed", choices=FRAME_SPEEDS, default="Normal", help="Require the specified frame clock speed")
    args = parser.parse_args()
    report = audit(args.root, elapsed=args.elapsed or args.interval_gate, speed=args.speed, interval_gate=args.interval_gate)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["identity"]["numericalSchedule"], report["identity"]["clockMode"], report["identity"]["timeSpeed"],
          "frames", report["allCompletedFrames"]["frames"], "render-enqueued", report["renderEnqueuedFrames"]["frames"],
          "missed launch slots", report["cycles"]["missedLaunchSlots"])
