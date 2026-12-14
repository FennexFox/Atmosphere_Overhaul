"""Audit a complete Normal input-queue recovery run."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path

from audit_b10_bounded_delivery import read_rows
from audit_b10_elapsed_vent import inspect_stopped
from audit_b10_frame_clock import DUE_HEADER, INTERVAL, Due, csv_rows, expected_measurement_count, nearest_ranks, parse_cycles, unsigned_fields
from audit_b10_jet_mixing import f32
from audit_b10_normal_recovery import full_ticks
import audit_b10_powered_service as powered
from inspect_b10_coast import fan_command as endpoint_command
from inspect_b10_cycle_fault import need, obj, rows
from inspect_b10_fanlong import fan_command


CHANNELS = ("oxygen", "mist", "mix", "heat", "water")
HEADER = "end,launch,sync,observed,waiting,cells,rates,points,fan,frequency,captureCost,captureBytes"
HEADER += "," + ",".join((*CHANNELS, "fanAtCut"))
INTEGERS = " ".join(field for field in HEADER.split(",") if field not in ("fan", "fanAtCut"))
END_HEADER = "tick,observed,committed,queued,active,completed"
ENVIRONMENT_HEADER = "skin,canopy"
QUEUE_LIMIT = 24
MAP_CELLS = 250 * 250
STARTUP_STEPS = 6
CUTS_PER_CANOPY = 600 // INTERVAL
FAN_COMMAND = {"StagedFan": fan_command, "EndpointFan": endpoint_command, "StoppedFan": lambda step: 0}


def due_clock(stream, cycles):
    attempts = [Due(*unsigned_fields(row, len(DUE_HEADER), "recovery due"))
                for row in csv_rows(stream, DUE_HEADER)]
    ticks = [row.tick for row in attempts]
    stamps = [row.timestamp for row in attempts]
    need(ticks == list(range(2 * INTERVAL, cycles[-1].sync_tick + 1, INTERVAL)) and
         all(row.local in (0, 1, 2) and row.gas in (0, 1, 2) and row.patch == row.veto == 0
             for row in attempts), "recovery nominal due coverage or worker state")
    bounds = [cycles[0].launch, *stamps, cycles[-1].sync]
    need(bounds == sorted(bounds), "recovery due timestamp order")
    # Nominal due is witnessed by a tick prefix, before any launch or sync at that tick.
    for cycle in cycles:
        for tick, stamp in ((cycle.launch_tick, cycle.launch), (cycle.sync_tick, cycle.sync)):
            index = bisect_right(ticks, tick)
            need(bounds[index] <= stamp <= bounds[index + 1],
                 f"recovery due timestamp at step {cycle.ordinal}, tick {tick}")
    return len(attempts)


def verify_end(markers, last):
    expected = dict(tick=last["sync"], observed=last["observed"], committed=last["end"],
                    queued=last["waiting"], active=0, completed=1)
    need(markers == [expected], "recovery final settled receipt")
    return expected


def verify_environment(markers, count):
    need(len(markers) == 1, "one recovery environment receipt")
    receipt = markers[0]
    need(0 <= receipt["skin"] <= count and receipt["canopy"] == (count + CUTS_PER_CANOPY - 1) // CUTS_PER_CANOPY,
         "recovery environment application counts")
    return receipt


def terminal_balance_clear(timeline):
    final = timeline[-1]
    return final["queuedAfterSync"] == final["outstandingAtSyncTicks"] == final["unsealedDueAtSyncTicks"] == 0


def read_resets(path):
    return read_rows(path,
                     "tick,committed,observed,queued,cell,opening,activeSurvivors,ambient,mask,pressure,"
                     "temperature,vapor,mist,oxygen,residual,leak,expansion,inactiveMask,inactiveP,inactiveT,"
                     "inactiveV,inactiveMist,inactiveOxygen,inactiveResidual,inactiveLeak,inactiveExpansion",
                     "tick committed observed queued cell opening activeSurvivors oxygen inactiveOxygen")


def verify_map_changes(events, resets, cuts, ports):
    by_end = {cut["end"]: cut for cut in cuts}
    last = used = 0
    for event in events:
        at, tick, observed, collecting, changed, survivors = (
            event[key] for key in ("notified", "refresh", "observed", "collecting", "changed", "survivors"))
        need(last <= at <= tick and observed in by_end and observed <= at <= observed + INTERVAL and
             collecting in (0, 1) and 0 <= changed <= MAP_CELLS - survivors and survivors >= len(ports),
             "map refresh chronology")
        cut = by_end[observed]
        if collecting:
            need(tick == cut["sync"] and cut["waiting"] == 0 and at >= cut["launch"], "map collection boundary")
        else:
            following = by_end.get(observed + INTERVAL)
            need(following and cut["sync"] <= tick == following["launch"] == following["end"],
                 "idle map boundary")
        seen = set()
        for row in resets[used:used + changed]:
            cell = row["cell"]
            need(row["tick"] == tick and row["observed"] == observed and row["queued"] == collecting and
                 row["committed"] == observed - collecting * INTERVAL and row["activeSurvivors"] == survivors and
                 0 <= cell < MAP_CELLS and cell not in ports and cell not in seen and row["opening"] in (0, 1) and
                 row["mask"] == 1 and row["inactiveMask"] == 0 and row["ambient"] > 0 and
                 0 <= row["oxygen"] <= 100, "map receiver or reset")
            seen.add(cell)
        used += changed
        last = tick
    need(used == len(resets), "map reset coverage")
    return dict(events=events, resets=resets)


def verify_edits(records, edges, cuts):
    need(len(records) == 2, "both recovery vent resets")
    for row, name in zip(records, ("open", "close"), strict=True):
        edge = edges[name]
        committed = (edge["cycle"] - 1) * INTERVAL
        tick = edge["launchTick"]
        # If already queued, the current due cut is reserved before editing.
        # If idle, capture follows the edit at this same launch.
        observed = full_ticks(tick) if tick > committed + INTERVAL else committed
        need(row["tick"] == tick == cuts[edge["cycle"] - 1]["launch"] and
             row["opening"] == int(name == "open") and row["cell"] == 29 * 250 + 95 and
             row["committed"] == committed and row["observed"] == observed and
             row["queued"] * INTERVAL == observed - committed, "vent reset ownership")
        need(row["activeSurvivors"] == records[0]["activeSurvivors"] > 0 and row["mask"] > 0 and row["inactiveMask"] == 0 and
             row["ambient"] > 0 and 0 <= row["oxygen"] <= 100, "vent reset state")
        weight = (1 if name == "open" else -1) * 5 * max(1000, row["ambient"] + row["pressure"]) / 101325
        row["signedWeight"] = weight
        row["weightedReset"] = {k: weight * row[k] for k in ("temperature", "vapor", "mist", "oxygen")}
    return records


def settlements(recovery, service, cycles, fans, *, map_owner="StagedFan", device_clock=False):
    need(bool(service) and len(recovery) == len(service) == len(cycles) == len(fans),
         "recovery settlement coverage")
    points = []
    previous_observed = previous_launch = previous_sync = 0
    for step, (cut, work, clock, fan) in enumerate(zip(recovery, service, cycles, fans, strict=True), 1):
        end, launch, sync, observed = (cut[key] for key in ("end", "launch", "sync", "observed"))
        due_launch, due_sync = full_ticks(launch), full_ticks(sync)
        need((step, launch, sync, launch - previous_launch, INTERVAL, 0) ==
             (clock.ordinal, clock.launch_tick, clock.sync_tick, clock.source_ticks, clock.represented_ticks,
              clock.pending) and (step, launch, sync, clock.source_ticks, clock.represented_ticks) ==
             tuple(work[key] for key in ("step", "launch", "sync", "elapsed", "represented")),
             f"recovery service clock join at step {step}")
        need(end == step * INTERVAL <= launch <= sync and
             (end == launch or work["pending"] == 1) and
             work["start"] <= clock.launch <= work["workerStart"] < work["workerEnd"] <= work["finish"] <= clock.sync,
             f"recovery dispatched a future cut or inconsistent work at step {step}")
        need(launch == max(previous_sync, end), f"recovery skipped its first free launch at step {step}")
        # Settlement can run before capture of a full interval due on this same tick.
        need(observed % INTERVAL == 0 and
             max(end, previous_observed, due_launch, full_ticks(sync - 1)) <= observed <= due_sync,
             f"recovery missing, rewound or future observation at step {step}")
        waiting = cut["waiting"]
        need(waiting == (observed - end) // INTERVAL and 0 <= waiting < QUEUE_LIMIT,
             f"recovery queue depth at step {step}")
        cells, rates, points_count = (cut[key] for key in ("cells", "rates", "points"))
        need(0 <= cells <= MAP_CELLS and 0 <= rates <= 1024 and 0 <= points_count <= MAP_CELLS and
             all(0 <= cut[channel] <= cells for channel in CHANNELS),
             f"recovery captured input counts at step {step}")
        frequency, cost, size = (cut[key] for key in ("frequency", "captureCost", "captureBytes"))
        need(frequency == work["frequency"] > 0 and cost >= 0 and size >= 0,
             f"recovery capture cost at step {step}")
        command = FAN_COMMAND[map_owner](step)
        need((int(fan["cycle"]), int(fan["gameTick"]), int(fan["commandPercent"])) == (step, sync, command) and
             0 <= cut["fan"] <= 1 and 0 <= cut["fanAtCut"] <= 1 and
             f32(cut["fan"]) == f32(float(fan["sampledSpeed"])) == f32(command / 100),
             f"recovery applied fan command at step {step}")
        need(not device_clock or f32(cut["fan"]) == f32(cut["fanAtCut"]),
             f"recovery fan changed after capture at step {step}")
        need(map_owner != "StoppedFan" or cut["fanAtCut"] == 0, f"recovery fan stopped at cut {step}")
        points.append(dict(step=step, inputEndTick=end, launchTick=launch, syncTick=sync,
                           launchElapsedTicks=work["elapsed"], representedTicks=work["represented"],
                           observedThroughTick=observed, queuedAfterSync=waiting, queueBeforeSettlement=waiting + 1,
                           wholeDueThroughLaunchTicks=due_launch, outstandingThroughLaunchTicks=due_launch - end,
                           wholeDueThroughSyncTicks=due_sync, outstandingAtSyncTicks=due_sync - end,
                           unsealedDueAtSyncTicks=due_sync - observed, partialAtSyncTicks=sync % INTERVAL,
                           fanCommandPercent=command, fanAtLaunch=cut["fan"], fanAtCut=cut["fanAtCut"],
                           fanChangedSinceCut=f32(cut["fanAtCut"]) != f32(cut["fan"]),
                           captureMs=cost * 1000 / frequency, captureBytes=size,
                           cells=cells, rates=rates, points=points_count, **{key: cut[key] for key in CHANNELS}))
        previous_observed, previous_launch, previous_sync = observed, launch, sync
    return points


def summarize(points, prior=None):
    first, last = points[0], points[-1]
    clearances = {"queue": [], "wholeDue": []}
    prior_queue = prior["queuedAfterSync"] if prior else 0
    prior_due = prior["outstandingAtSyncTicks"] if prior else 0
    cadence_start = None
    for point in points:
        queued, due = point["queuedAfterSync"], point["outstandingAtSyncTicks"]
        boundary = dict(step=point["step"], syncTick=point["syncTick"])
        if prior_queue and not queued:
            clearances["queue"].append(boundary)
        if prior_due and not due:
            clearances["wholeDue"].append(boundary)
        if (point["launchElapsedTicks"] == INTERVAL and point["launchTick"] == point["inputEndTick"] and
                point["syncTick"] - point["launchTick"] <= INTERVAL):
            cadence_start = cadence_start or point
        else:
            cadence_start = None
        prior_queue, prior_due = queued, due
    return dict(steps=len(points), firstStep=first["step"], finalStep=last["step"],
                firstLaunchTick=first["launchTick"], finalSyncTick=last["syncTick"],
                incomingLaunchElapsedTicks=first["launchElapsedTicks"],
                incomingQueuedAfterSync=prior["queuedAfterSync"] if prior else 0,
                incomingOutstandingAtSyncTicks=prior["outstandingAtSyncTicks"] if prior else 0,
                actualLaunchElapsedTicks=sum(p["launchElapsedTicks"] for p in points),
                representedTicks=sum(p["representedTicks"] for p in points),
                lateLaunches=sum(p["launchTick"] > p["inputEndTick"] for p in points),
                peakInputLatenessTicks=max(p["launchTick"] - p["inputEndTick"] for p in points),
                peakQueueDepth=max(p["queueBeforeSettlement"] for p in points),
                peakQueuedAfterSync=max(p["queuedAfterSync"] for p in points),
                peakOutstandingBeforeSettlementTicks=max(p["outstandingAtSyncTicks"] + INTERVAL for p in points),
                peakOutstandingAtSyncTicks=max(p["outstandingAtSyncTicks"] for p in points),
                finalQueued=last["queuedAfterSync"], finalOutstandingAtSyncTicks=last["outstandingAtSyncTicks"],
                finalUnsealedDueAtSyncTicks=last["unsealedDueAtSyncTicks"], finalPartialTicks=last["partialAtSyncTicks"],
                clearances=clearances,
                normalCadenceTail=dict(firstStep=cadence_start["step"], firstLaunchTick=cadence_start["launchTick"],
                                       steps=last["step"] - cadence_start["step"] + 1) if cadence_start else None,
                captureMs=dict(nearest_ranks(p["captureMs"] for p in points), total=sum(p["captureMs"] for p in points)),
                captureBytes=dict(nearest_ranks(p["captureBytes"] for p in points),
                                  total=sum(p["captureBytes"] for p in points)),
                fanAtCutDifferences=[dict(step=p["step"], inputEndTick=p["inputEndTick"], launchTick=p["launchTick"],
                                          applied=p["fanAtLaunch"], atCut=p["fanAtCut"])
                                     for p in points if p["fanChangedSinceCut"]],
                capturedInputCounts={key: dict(cutsWithNonzero=sum(p[key] > 0 for p in points),
                                               total=sum(p[key] for p in points), peak=max(p[key] for p in points))
                                     for key in ("cells", "rates", "points", *CHANNELS)})


def audit(root):
    result = root / "result"
    owner = obj(root / "launcher.json").get("b10MapOwner")
    need(owner in FAN_COMMAND, "recovery map owner")
    if owner == "StoppedFan":
        launch = obj(root / "launcher.json")
        run = obj(result / "run.json")
        count = expected_measurement_count(launch, run, stopped_service=True)
        baseline = inspect_stopped(root)
        elapsed = baseline["bounded"]
        play = dict(frames=elapsed["frames"], damage=elapsed["damage"])
        need(elapsed["fullRunClock"]["cycles"] == count, "StoppedFan full recovery completion count")
    else:
        baseline = powered.audit(root)
        need(not (result / "b10-vent-service.csv").exists(), "powered recovery arm excludes elapsed vent commands")
        play = powered.play_observations(root)
        count = powered.CASES[owner]["count"]
    service = read_rows(result / "b10-powered-service.csv", powered.HEADER, powered.INTEGERS)
    cuts = read_rows(result / "b10-recovery.csv", HEADER, INTEGERS)
    fans = rows(result / "fan.csv")
    run = obj(result / "run.json")
    end_tick = run["endTick"]
    device_clock = run.get("b10RecoveryDeviceClock", False)
    need(type(device_clock) is bool and
         obj(result / "fixture.json").get("powerPolicy") == ("ideal_at_cut" if device_clock else "ideal_at_launch"),
         "recovery power policy and capture clock")
    with (result / "b10-clock-cycles.csv").open(encoding="utf-8-sig", newline="") as stream:
        cycles = parse_cycles(stream, end_tick=end_tick, bounded=True, expected_count=count,
                              pending_launches={row["launch"] for row in service if row["pending"]})
    with (result / "b10-due.csv").open(encoding="utf-8-sig", newline="") as stream:
        due_attempts = due_clock(stream, cycles)
    timeline = settlements(cuts, service, cycles, fans[1:], map_owner=owner, device_clock=device_clock)
    if owner == "StoppedFan":
        play["ventService"] = {
            name: dict(edge, inputEndTick=timeline[edge["cycle"] - 1]["inputEndTick"])
            for name, edge in elapsed["ventService"].items()
        }
        edits = read_resets(result / "b10-recovery-vent.csv")
        play["resets"] = verify_edits(edits, play["ventService"], cuts)
    if run.get("b10RecoveryMapClock") is True:
        header = "notified,refresh,observed,collecting,changed,survivors"
        events = read_rows(result / "b10-recovery-map.csv", header, header.replace(",", " "))
        play["mapChanges"] = verify_map_changes(events, read_resets(result / "b10-recovery-resets.csv"),
                                                cuts, {service[0][f"c{i}"] for i in range(4)})
    final = verify_end(read_rows(result / "b10-recovery-end.csv", END_HEADER, END_HEADER.replace(",", " ")),
                       cuts[-1])
    recovered = terminal_balance_clear(timeline)
    environment = verify_environment(read_rows(result / "b10-recovery-environment.csv", ENVIRONMENT_HEADER,
                                               ENVIRONMENT_HEADER.replace(",", " ")), count)
    return dict(schema="ao.b10.recovery-service.audit.v1", mapOwner=owner, service=baseline, play=play,
                dueAttempts=due_attempts, environmentApplications=environment, deviceClock=device_clock,
                terminalReceipt=final, terminalBalanceClear=recovered, all=summarize(timeline),
                sevenOnward=summarize(timeline[STARTUP_STEPS:], timeline[STARTUP_STEPS - 1]), timeline=timeline,
                semantics=("Actual launch elapsed and six represented ticks measure service. Whole due ticks include a "
                           "full boundary incurred at synchronization, even if capture on that tick has yet to run. "
                           "Device clock runs bind power at input end. Earlier runs issued it by solver ordinal. "
                           "StoppedFan vents follow their chronological cut. Captured channel "
                           "counts record nonzero incidences and do not establish input equivalence or amounts. "
                           "Capture cost accounts for the settled cuts only. Costs of cuts still queued were not exported."))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--summary", action="store_true", help="omit the per-settlement timeline")
    args = parser.parse_args()
    report = audit(args.root)
    if args.summary:
        del report["timeline"]
    print(json.dumps(report, indent=2, allow_nan=False))
