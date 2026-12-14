"""Reconstruct Normal represented time through the final settled publication."""

import argparse
import json
import math
from pathlib import Path

from audit_b10_bounded_delivery import POWERED, read_rows
from audit_b10_coast_checkpoint import inspect as inspect_coast_checkpoint
from audit_b10_elapsed_vent import inspect_stopped
from audit_b10_frame_clock import INTERVAL
import audit_b10_powered_service as powered
import audit_b10_resume_series as resumed
from inspect_b10_cycle_fault import need, obj
from inspect_b10_immediate_powered import inspect as inspect_powered_capture


def full_ticks(elapsed):
    return elapsed - elapsed % INTERVAL


def cadence_tail(points):
    first = len(points)
    while first and points[first - 1]["elapsedTicks"] == INTERVAL and points[first - 1]["syncLagTicks"] <= INTERVAL:
        first -= 1
    if first == len(points):
        return None
    begin, end = points[first], points[-1]
    return dict(firstPhase=begin["phase"], firstStep=begin["step"], firstLaunchTick=begin["launchTick"], steps=len(points)-first,
                outstandingThroughLaunchStartTicks=begin["outstandingThroughLaunchTicks"],
                outstandingThroughLaunchEndTicks=end["outstandingThroughLaunchTicks"])


def summarize(points):
    last = points[-1]
    result = dict(steps=len(points), firstLaunchTick=points[0]["launchTick"], finalLaunchTick=last["launchTick"],
                  finalSyncTick=last["syncTick"], elapsedTicks=sum(p["elapsedTicks"] for p in points),
                  representedTicks=len(points)*INTERVAL,
                  peakOutstandingBeforeCollectionTicks=max(p["outstandingBeforeCollectionTicks"] for p in points),
                  peakOutstandingAtSyncTicks=max(p["outstandingAtSyncTicks"] for p in points),
                  servicedPreviouslyDueTicks=sum(p["servicedPreviouslyDueTicks"] for p in points),
                  finalOutstandingThroughLaunchTicks=last["outstandingThroughLaunchTicks"],
                  finalOutstandingAtSyncTicks=last["outstandingAtSyncTicks"],
                  normalCadenceTail=cadence_tail(points))
    trial_ticks = [p["trialSourceTicks"] for p in points if "trialSourceTicks" in p]
    if trial_ticks:
        result["trialSourceTicks"] = sum(trial_ticks)
    return result


def reconstruct(phases, *, origin=0):
    """Account for the recorded cumulative quantity without assigning interval inputs."""
    need(bool(phases), "missing recovery clock phases")
    prior_launch = prior_sync = origin
    represented = 0
    boundaries, cleared_backlogs, segments = [], [], {}
    for phase, data in phases:
        need(phase not in segments and bool(data), "missing or duplicate recovery clock phase")
        incoming = dict(priorLaunchTick=prior_launch, priorSyncTick=prior_sync,
                        representedTicks=represented, outstandingAtSyncTicks=full_ticks(prior_sync-origin)-represented)
        points = []
        for step, row in enumerate(data, 1):
            launch, sync = row["launch"], row["sync"]
            need(row["step"] == step and row["represented"] == INTERVAL and
                 math.isclose(row["dt"], .2, rel_tol=0, abs_tol=1e-8), "missing, duplicate or unexpected recovery step")
            need(prior_launch < launch and prior_sync <= launch <= sync and prior_sync < sync and
                 row["elapsed"] == launch-prior_launch, "nonserial launch, elapsed or synchronization clock")
            due_launch, due_sync = full_ticks(launch-origin), full_ticks(sync-origin)
            before = due_sync - represented
            previous_backlog = full_ticks(prior_sync-origin)-represented
            serviced = min(previous_backlog, INTERVAL)
            represented += INTERVAL
            need(represented <= due_sync, "more time represented than is due at synchronization")
            point = dict(phase=phase, step=step, launchTick=launch, syncTick=sync, elapsedTicks=row["elapsed"],
                         syncLagTicks=sync-launch, dueThroughLaunchTicks=due_launch, dueThroughSyncTicks=due_sync,
                         representedThroughSyncTicks=represented, outstandingBeforeCollectionTicks=before,
                         outstandingThroughLaunchTicks=max(0, due_launch-represented),
                         representedAheadOfLaunchDueTicks=max(0, represented-due_launch),
                         outstandingAtSyncTicks=due_sync-represented, nominalDueAfterLaunchTicks=due_sync-due_launch,
                         incompleteNominalIntervalAtSyncTicks=(sync-origin) % INTERVAL,
                         servicedPreviouslyDueTicks=serviced)
            if "sourceTicks" in row:
                point["trialSourceTicks"] = row["sourceTicks"]
            if previous_backlog and not point["outstandingAtSyncTicks"]:
                cleared_backlogs.append(dict(phase=phase, step=step, syncTick=sync))
            prior_launch, prior_sync = launch, sync
            points.append(point)
        boundaries.extend(points)
        after_startup = None
        if len(points) > 6:
            after_startup = dict(summarize(points[6:]), incomingElapsedTicks=points[6]["elapsedTicks"],
                                 incomingOutstandingAtSyncTicks=points[5]["outstandingAtSyncTicks"])
        segments[phase] = dict(incoming=incoming, all=summarize(points), sevenOnward=after_startup)

    final = boundaries[-1]
    return dict(originTick=origin, nominalIntervalTicks=INTERVAL, all=summarize(boundaries), phases=segments,
                timeRecoveryAtFinalSync=("OUTSTANDING_NOMINAL_TIME" if final["outstandingAtSyncTicks"] else
                                         "NO_OUTSTANDING_FULL_INTERVAL"),
                inputEquivalence="UNVERIFIED_BY_TIMING",
                semantics=("Due counts whole nominal intervals on the original clock. Previously due service is a quantity, "
                           "with no inference about which inputs were processed. The final partial interval is below one "
                           "nominal interval and does not imply an active worker at the settled boundary."),
                clearedBacklogsAtSync=cleared_backlogs, finalBoundary=final, boundaries=boundaries)


def capture_rows(root):
    rows = read_rows(root / "result/b10-powered-cycles.csv", POWERED,
                     "cycle launchTick syncTick elapsedTicks pendingDuctGasAfterSync")
    need(all(row["pendingDuctGasAfterSync"] == 0 for row in rows), "capture synchronization left duct gas pending")
    return [dict(step=row["cycle"], launch=row["launchTick"], sync=row["syncTick"], elapsed=row["elapsedTicks"],
                 represented=INTERVAL, dt=row["dt"]) for row in rows]


def audit(root, capture=None):
    launch = obj(root / "launcher.json")
    is_series = type(launch.get("b10ResumeSeries")) is int and launch["b10ResumeSeries"] == 40
    is_powered = launch.get("b10PoweredService") is True
    is_stopped = launch.get("b10StoppedService") is True
    need(sum((is_series, is_powered, is_stopped)) == 1, "Normal recovery audit requires one supported archived service arm")
    if is_series:
        if capture is None:
            source = launch.get("checkpointSource")
            need(isinstance(source, str) and Path(source).is_absolute(), "series requires a paired checkpoint capture")
            capture = Path(source)
        if launch.get("fixture") == "BIndependent":
            coast = inspect_coast_checkpoint(capture, root, delivery_checkpoint=True, partial_delivery=True)
            saved = coast["partialDelivery"]["capture"]
            series = resumed.audit(root)
            boundary = saved["anchor"], saved["tick"]
            arm = "323-coast-resume"
            capture_count = 150
        else:
            need(launch.get("fixture") == "B", "unsupported Normal restore fixture")
            inspect_powered_capture(capture, "R07", bounded=True)
            series = resumed.audit_r07(capture, root)
            boundary = series["anchor"], series["checkpointTick"]
            arm = "327-r07-resume"
            capture_count = 40
        produced = capture_rows(capture)
        need(len(produced) == capture_count and (produced[-1]["launch"], produced[-1]["sync"]) == boundary,
             "capture clock does not end at the verified save boundary")
        data = read_rows(root / "result/b10-resume-series.csv", resumed.HEADER, resumed.INTEGERS)
        need((data[0]["launch"], data[0]["sync"]) == (series["firstLaunch"], series["firstSync"]),
             "first publication differs from verified resumed series")
        phases = [("capture", produced), ("resumed", data)]
    else:
        need(capture is None, "--capture is for a restored series")
        if is_powered:
            audited = powered.audit(root)
            powered.play_observations(root)
            arm = "324-" + audited["mapOwner"]
        else:
            inspect_stopped(root)
            arm = "325-stopped-vent"
        data = read_rows(root / "result/b10-powered-service.csv", powered.HEADER, powered.INTEGERS)
        phases = [("ordinary", data)]
    result = reconstruct(phases)
    for phase, summary in result["phases"].items():
        summary["clockMode"] = "held-capture-control" if arm == "323-coast-resume" and phase == "capture" else "ordinary"
    return dict(schema="ao.b10.normal-recovery.audit.v1", arm=arm, root=root.name, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--capture", type=Path, help="Companion checkpoint root. Defaults to the series launcher's source.")
    parser.add_argument("--summary", action="store_true", help="Omit the per-synchronization rows.")
    args = parser.parse_args()
    report = audit(args.root, args.capture)
    if args.summary:
        report.pop("boundaries")
    print(json.dumps(report, indent=2, allow_nan=False))
