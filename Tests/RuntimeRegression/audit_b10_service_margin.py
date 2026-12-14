"""Audit deadline service margins in unheld Normal B v4 VentCycle traces.

Each counterfactual subtracts a measured span from the same cycle at the same
observed due timestamp. It does not reschedule later work or prove that the
span can be removed. Finishing the worker body is only a prerequisite for task
completion, consumption and a new launch.
"""

import argparse
import json
from itertools import pairwise
from pathlib import Path

from audit_b10_frame_clock import (INTERVAL, WORKER_STATE, audit as audit_clock,
                                  nearest_ranks, parse_cycles, parse_due)
from inspect_b10_cycle_fault import need, obj
from inspect_b10_interior_vent import MIC_STAMPS, MIC_SPANS, mic_timing_evidence, worker_stages


def read_clock(root):
    launch = obj(root / "launcher.json")
    clock = audit_clock(root, elapsed=launch.get("b10ElapsedVent") is True)
    identity = clock["identity"]
    need(identity["clockMode"] == "ordinary" and identity["numericalSchedule"] == "BoundedInterior",
         "requires the unheld Normal bounded arm")
    result = root / "result"
    run = obj(result / "run.json")
    with (result / "b10-clock-cycles.csv").open(encoding="utf-8-sig", newline="") as stream:
        cycles = parse_cycles(stream, end_tick=run["endTick"], bounded=True)
    with (result / "b10-due.csv").open(encoding="utf-8-sig", newline="") as stream:
        due = parse_due(stream, cycles, held=False)

    evidence = obj(result / "evidence.json")
    need(evidence["mapId"] == identity["mapId"] and evidence["startGameTick"] == cycles[0].launch_tick
         and evidence["exportGameTick"] == run["endTick"] and evidence["completedSolves"] == len(cycles),
         "worker evidence belongs to the same run")
    samples = evidence["samples"]
    mic_timing_evidence(samples, None, run, required=True)
    stages = worker_stages(samples, expected_count=len(cycles))["cycles"]
    frequency = clock["clock"]["stopwatchFrequency"]
    for cycle, sample in zip(cycles, samples, strict=True):
        timing = sample["micTiming"]
        need(sample["cycle"] == cycle.ordinal and timing["frequency"] == frequency
             and timing["launchTick"] == cycle.launch_tick and timing["syncTick"] == cycle.sync_tick
             and timing["sourceElapsedTicks"] == cycle.source_ticks
             and cycle.launch <= timing["launch"] and timing["sync"] <= cycle.sync,
             f"cycle {cycle.ordinal} task and map-clock join")
    return clock, cycles, due, samples, stages


def attempt_rows(cycles, due, samples, stages):
    rows = []
    tail = []
    # The last cycle has due observations but no successor in this measured window.
    for i, cycle in enumerate(cycles):
        next_launch = cycles[i + 1].launch_tick if i + 1 < len(cycles) else None
        end = next_launch if next_launch is not None else cycle.sync_tick
        timing = samples[i]["micTiming"]
        ms = 1000 / timing["frequency"]
        for tick in range(cycle.launch_tick + INTERVAL, end + 1, INTERVAL):
            attempt, = due[tick]
            row = dict(cycle=cycle.ordinal, launchTick=cycle.launch_tick, dueTick=tick,
                       firstDueForCycle=tick == cycle.launch_tick + INTERVAL,
                       attemptTimestamp=attempt.timestamp, local=WORKER_STATE[attempt.local],
                       patch=WORKER_STATE[attempt.patch], gas=WORKER_STATE[attempt.gas],
                       localBodyMarginMs=(attempt.timestamp - timing["taskEnd"]) * ms,
                       syncStampMarginMs=(attempt.timestamp - timing["sync"]) * ms)
            if next_launch is None:
                tail.append(row)
                continue
            row.update(skippedLaunch=tick < next_launch, nextLaunchTick=next_launch)
            if row["firstDueForCycle"]:
                row.update(stamps={key: timing[key] for key in MIC_STAMPS},
                           lifecycleMs={key: (timing[b] - timing[a]) * ms for key, (a, b) in MIC_SPANS.items()},
                           workerStagesMs=stages[i]["ms"])
            rows.append(row)
    return rows, tail


def margin_summary(rows):
    late = [row for row in rows if row["skippedLaunch"]]
    counts = {state: sum(row["local"] == state for row in late) for state in WORKER_STATE}
    return dict(attempts=len(rows), skipped=len(late), skippedLocalStates=counts,
                skippedWithPatchHandle=sum(row["patch"] != WORKER_STATE[0] for row in late),
                skippedWithGasHandle=sum(row["gas"] != WORKER_STATE[0] for row in late),
                skippedBodyEndedByStamp=sum(row["localBodyMarginMs"] >= 0 for row in late),
                skippedBodyLatenessMs=nearest_ranks([-row["localBodyMarginMs"] for row in late]))


def counterfactuals(deadlines):
    scenarios = {
        "asMeasured": lambda row: 0,
        "omitDispatchWait": lambda row: row["lifecycleMs"]["queueToTaskStartMs"],
        "omitAffineObservation": lambda row: row["workerStagesMs"]["observe"],
        "omitAffineObservationAndGuard": lambda row: sum(row["workerStagesMs"][stage] for stage in ("observe", "guard")),
        "omitPressureSolve": lambda row: row["lifecycleMs"]["solveMs"],
        "omitWorkerOutsidePressureSolve": lambda row: row["workerStagesMs"]["outsideSolve"],
    }
    missed = [row for row in deadlines if row["skippedLaunch"]]
    results = {}
    for name, omitted in scenarios.items():
        savings = [omitted(row) for row in missed]
        body_margin = [row["localBodyMarginMs"] + saving for row, saving in zip(missed, savings, strict=True)]
        sync_margin = [row["syncStampMarginMs"] + saving for row, saving in zip(missed, savings, strict=True)]
        results[name] = dict(originallyMissedDeadlines=len(missed),
                             modeledBodyLate=sum(value < 0 for value in body_margin),
                             modeledBodyLateCold=sum(row["cycle"] <= 5 and value < 0
                                                    for row, value in zip(missed, body_margin, strict=True)),
                             modeledBodyLateRecurring=sum(row["cycle"] > 5 and value < 0
                                                         for row, value in zip(missed, body_margin, strict=True)),
                             modeledSyncStampLate=sum(value < 0 for value in sync_margin),
                             remainingBodyLatenessMs=nearest_ranks([-value for value in body_margin if value < 0]))
    return results


def audit(root):
    clock, cycles, due, samples, stages = read_clock(root)
    slots, tail = attempt_rows(cycles, due, samples, stages)
    deadlines = [row for row in slots if row["firstDueForCycle"]]
    need(sum(row["skippedLaunch"] for row in slots) == clock["cycles"]["missedLaunchSlots"],
         "observed slot count agrees with launch gaps")
    return dict(archive=str(root), identity=clock["identity"], clock=clock["clock"],
                sourceTicks=clock["cycles"]["sourceTicks"], representedTicks=clock["cycles"]["representedTicks"],
                observedIntervalVetoAttempts=sum(attempt.veto for group in due.values() for attempt in group),
                terminalDueObservations=tail, nominalSlots=margin_summary(slots),
                firstDeadlines=margin_summary(deadlines),
                coldFirstDeadlines=margin_summary([row for row in deadlines if row["cycle"] <= 5]),
                recurringFirstDeadlines=margin_summary([row for row in deadlines if row["cycle"] > 5]),
                counterfactuals=counterfactuals(deadlines), attempts=slots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="+", help="Normal unheld B v4 archive root(s)")
    args = parser.parse_args()
    report = dict(schema="ao.b10.service-margin-audit.v1", archives=[audit(root) for root in args.root],
                  units="Lifecycle stamps use the archive stopwatch. Positive margin means the stamp precedes the due attempt.",
                  limits=["A skipped slot is an observed nominal launch opportunity without a launch. Each measured cycle with a successor has one first deadline. Terminal due attempts have no expected successor.",
                          "Interval vetoes are recorded by the AO gate only. Zero does not rule out waits elsewhere in the game.",
                          "Due status is sampled around the attempt timestamp. taskEnd is a worker-body marker before Task completion, while sync is captured after ordinary collection and before the full regression export finishes.",
                          "Subtracting a stage gives a same-trace timing sensitivity. It neither proves the stage is removable nor predicts actual readiness, gas service, a shifted tick sequence, pause behavior or edit safety.",
                          "The fixed sync-stamp sensitivity shifts the original sync stamp by the same savings. Actual collection is discrete and can happen at the due tick after its pre-tick observation.",
                          "Cold means cycles 1–5. These short archives use different elapsed command clocks and builds."])
    print(json.dumps(report, indent=2, allow_nan=False))
