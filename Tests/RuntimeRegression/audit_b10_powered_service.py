"""Join ordinary powered service receipts to the synchronized map observations."""

import argparse
import json
import math
from pathlib import Path
import re
from uuid import UUID

from audit_b10_bounded_delivery import read_rows
from audit_b10_coast_checkpoint import PORTS as COAST_PORTS
from audit_b10_resume_series import window as service_window
from inspect_b06_vent_candidate import PORTS as FANLONG_PORTS, SAVE as FANLONG_SAVE
import inspect_b10_coast as coast
from inspect_b10_cycle_fault import need, obj, read, rows
import inspect_b10_fanlong as fanlong
from inspect_b10_interior_vent import BOUNDED_SCHEDULE, key_values
from review_observation_checks import TRAJECTORY, port_cells, samples


HEADER = ("step,launch,sync,elapsed,represented,pending,frequency,start,workerStart,workerEnd,finish,bytes,"
          "sweeps,dt,substeps,q0,q1,q2,q3,c0,c1,c2,c3")
INTEGERS = ("step launch sync elapsed represented pending frequency start workerStart workerEnd finish bytes "
            "sweeps substeps c0 c1 c2 c3")
CASES = {
    "EndpointFan": dict(fixture="BIndependent", geometry=5, count=coast.CYCLES, fan=coast.FAN_SCHEDULE,
                        grille=coast.GRILLE_SCHEDULE, ports=COAST_PORTS, base=coast.BASE_SAVE, nodes=65,
                        regions={"ductRoom": 48, "A": 36, "B": 20, "bathroom": 20, "disjoint": 24}),
    "StagedFan": dict(fixture="B", geometry=4, count=fanlong.CYCLES, fan=fanlong.FAN_SCHEDULE,
                      grille="0:1", ports=FANLONG_PORTS, base=FANLONG_SAVE, nodes=42, regions=fanlong.ROOM_CELLS),
}
CONFLICTS = (
    "b10MicIntervalGate", "b10MicTimingOnly", "b10PauseCollector", "b10Delivery", "b10Save", "b10Resume",
    "b10ResumeSeries", "b10PartialDelivery", "b10Battery", "b10ElapsedVent", "b10MatchedR10", "b10ImmediateFault",
    "b10StagedNoCoarse", "b10PortFloor", "portFloorMask", "b05Affine", "b06VentAffine", "b06Projection",
    "b06R10ControlRows", "b07bPacing", "b07bAccounting", "completedMist", "temporalProbe", "speedProbe",
)


def identity(root, launch, run):
    owner = launch.get("b10MapOwner")
    need(owner in CASES, "powered service map owner")
    case = CASES[owner]
    coast.expect(launch, dict(schema="ao.regression-launch.v1", operation="run", fixture=case["fixture"],
                             scenario="Default", solver="RhsOnly", profile="Off", gameVersion="1.7.5028 rev893",
                             geometryVersion=case["geometry"], warmup=0, measure=case["count"], roomWidth=12,
                             roomHeight=12, corridorLength=9, corridorWidth=1, ductPressurePa=200,
                             lobePressureDifferencePa=200, loadMethod="ExplicitGameDataSaveLoader",
                             runInBackground=True, matrixTrace=False, repeatIndex=1, b10CycleFault="OrdinaryDirectFan",
                             b10Schedule=BOUNDED_SCHEDULE, fanSchedule=case["fan"], doorSchedule="0:0",
                             ventSchedule="0:0", grillePort="insideA", grilleSchedule=case["grille"],
                             ductSchedule="0:1"), "powered service launcher")
    coast.expect(run, dict(schema="ao.regression-window.v1", status="completed", reason="target_reached",
                           solver="RhsOnly", scenario="Default", profile="Off", measurementTarget=case["count"],
                           measurementCompleted=case["count"], warmupTarget=0, warmupCompleted=0, pressureIterations=24,
                           intervalTicks=6, jacobiConfigured=False, mapId=0, armTick=1, startTick=6,
                           lastCompletedIntervalAtStart=0, b10DirectAffine=True, b10MapOwner=owner,
                           b10Schedule=BOUNDED_SCHEDULE), "powered service run")
    for receipt in (launch, run):
        need(receipt.get("b10PoweredService") is True and
             receipt.get("b10Coast", False) is (owner == "EndpointFan") and
             receipt.get("b10FrameClock") is True and
             receipt.get("matrixTrace", False) is False and not any(receipt.get(key) for key in CONFLICTS) and
             receipt.get("b10FrameSpeed", "Normal") == "Normal", "ordinary untraced powered service markers")
    mvid = UUID(launch["assemblyMvid"])
    need(mvid.int != 0 and mvid == UUID(run["assemblyMvid"]) == UUID(read(root / "isolated-ready.txt").strip()) and
         re.fullmatch(r"[0-9a-fA-F]{64}", launch["assemblySha256"]) and re.fullmatch(r"[0-9a-f]{40}", launch["revision"]) and
         launch["baseSaveSha256"].lower() == case["base"].lower() and type(run.get("endTick")) is int,
         "powered service loaded build and base identity")
    return owner, case


def verify_clocks(data, run, count):
    need(len(data) == count, "powered service cycle coverage")
    prior_launch, prior_sync, prior_finish = 0, run["armTick"], 0
    for step, row in enumerate(data, 1):
        launch, sync = row["launch"], row["sync"]
        need(row["step"] == step and row["sweeps"] == 24 and row["represented"] == 6 and row["substeps"] > 0 and
             math.isclose(row["dt"], .2, rel_tol=0, abs_tol=1e-8), "powered service work")
        need(prior_sync <= launch <= sync and (step != 1 or launch == run["startTick"]) and
             row["elapsed"] == launch - prior_launch > 0, "powered service launch and synchronization ticks")
        need(row["pending"] in (0, 1) and (launch % 6 == 0 or row["pending"]), "powered service dispatch slot")
        need(row["frequency"] == data[0]["frequency"] > 0 and row["bytes"] >= 0 and row["start"] > 0 and
             prior_finish <= row["start"] <= row["workerStart"] < row["workerEnd"] <= row["finish"],
             "powered service wall clock and allocation")
        prior_launch, prior_sync, prior_finish = launch, sync, row["finish"]
    need(prior_sync == run["endTick"], "powered service final synchronization tick")


def verify_observations(result, data, run, owner, case):
    flows, topology, trajectory, fans = (rows(result / f"{name}.csv")
                                         for name in ("flows", "topology", "trajectory", "fan"))
    ports, regions, count = case["ports"], case["regions"], case["count"]
    clocks = [run["armTick"], *(row["sync"] for row in data)]
    need(samples(flows, count, "port", ports, ("standardVolumeFlow",)) == clocks and
         samples(topology, count, None, (None,), ()) == clocks and
         samples(trajectory, count, "region", regions, TRAJECTORY) == clocks, "powered service observation ticks")
    port_cells(flows, ports)
    by_flow = {(int(row["cycle"]), ports[row["port"]]): float(row["standardVolumeFlow"]) for row in flows}
    need(all(by_flow[0, cell] == 0 for cell in ports.values()), "powered service seed grille flows")
    opened = coast.grille_open if owner == "EndpointFan" else lambda _: True
    for row in topology:
        coast.expect(row, dict(doorOpen="0", roomSealed="1", roomCells=str(regions["ductRoom"]), grillePort="insideA",
                               grilleOpen=str(int(opened(int(row["cycle"])))), ductConnected="1",
                               ductNodes=str(case["nodes"]), ductComponents="1",
                               **{f"{port}Component": "0" for port in ports}), "powered service topology")
    for row in trajectory:
        need(int(row["cells"]) == regions[row["region"]] and
             float(row["minGaugePa"]) <= float(row["meanGaugePa"]) <= float(row["maxGaugePa"]) and
             float(row["minTempC"]) <= float(row["maxTempC"]) and float(row["maxWindMps"]) >= 0,
             "powered service trajectory region and extrema")
    order = tuple(data[0][f"c{i}"] for i in range(4))
    need(set(order) == set(ports.values()), "powered service queue cell identity")
    for row in data:
        step = row["step"]
        need(tuple(row[f"c{i}"] for i in range(4)) == order, "powered service queue order changed")
        need(all(row[f"q{i}"] == by_flow[step, cell] for i, cell in enumerate(order)),
             "powered service queue flow differs from published flow")
        need(opened(step) or by_flow[step, ports["insideA"]] == 0, "powered service closed grille flow")
    command = coast.fan_command if owner == "EndpointFan" else fanlong.fan_command
    fan_states = coast.fan_observations(fans, [coast.f32(row["dt"]) for row in data], clocks, command_at=command)
    return trajectory, order, fan_states


def timing(data, prior_launch, prior_sync, order, ports):
    # Match the prior cadence reports by counting nominal slots strictly between dispatches.
    def missed(a, b):
        return (b - 1) // 6 - a // 6

    report = service_window([dict(row, sourceTicks=row["elapsed"]) for row in data], prior_sync)
    gaps = [{"afterStep": a["step"], "slots": missed(a["launch"], b["launch"])} for a, b in zip(data, data[1:])
            if missed(a["launch"], b["launch"]) > 0]
    report.update(incomingMissedSlots=missed(prior_launch, data[0]["launch"]),
                  missedLaunchSlots=sum(gap["slots"] for gap in gaps), launchGapsWithMisses=gaps,
                  offNominalLaunchTicks=[row["launch"] for row in data if row["launch"] % 6],
                  queueSubsteps=sum(row["substeps"] for row in data), maxQueueSubsteps=max(row["substeps"] for row in data))
    ranges = dict(zip(order, report["qRanges"], strict=True))
    report["qRanges"] = {port: ranges[cell] for port, cell in ports.items()}
    return report


def regional_extrema(trajectory, regions, first_step):
    result = {}
    for region in regions:
        selected = [row for row in trajectory if row["region"] == region and int(row["cycle"]) >= first_step]
        result[region] = dict(minGaugePa=min(float(row["minGaugePa"]) for row in selected),
                              maxGaugePa=max(float(row["maxGaugePa"]) for row in selected),
                              minTempC=min(float(row["minTempC"]) for row in selected),
                              maxTempC=max(float(row["maxTempC"]) for row in selected),
                              maxWindMps=max(float(row["maxWindMps"]) for row in selected))
    return result


def audit(root):
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    owner, case = identity(root, launch, run)
    need(not any(path.exists() for path in (result / "evidence.json", result / "failure.txt",
                                           root / "bootstrap-error.txt", result / "b10-preflight-rejected.txt")) and
         not any(result.glob("b10-direct-terminal-*.json")) and not any(result.glob("b10-port-block-rejected-*.csv")),
         "unexpected powered service solve trace or failure artifact")
    need(key_values(result / "b10-ordinary-nominal.txt") ==
         dict(schema="ao.b10.ordinary-nominal.v1", collections=str(case["count"]), pendingGas="False",
              localConsumed="True", gasConsumed="True", failure="False"), "powered service settled ordinary drain")
    data = read_rows(result / "b10-powered-service.csv", HEADER, INTEGERS)
    verify_clocks(data, run, case["count"])
    trajectory, order, fan_states = verify_observations(result, data, run, owner, case)
    all_steps = timing(data, 0, run["armTick"], order, case["ports"])
    recurring = timing(data[6:], data[5]["launch"], data[5]["sync"], order, case["ports"])
    all_steps["regions"] = regional_extrema(trajectory, case["regions"], 1)
    recurring["regions"] = regional_extrema(trajectory, case["regions"], 7)
    changes = [dict(step=i, launch=data[i-1]["launch"], sync=data[i-1]["sync"], fanPercent=b["requestedPercent"],
                    insideAOpen=owner != "EndpointFan" or coast.grille_open(i))
               for i, (a, b) in enumerate(zip(fan_states, fan_states[1:]), 1)
               if a["requestedPercent"] != b["requestedPercent"] or
               (owner == "EndpointFan" and coast.grille_open(i-1) != coast.grille_open(i))]
    return dict(schema="ao.b10.powered-service.audit.v1", mapOwner=owner, fixture=case["fixture"],
                revision=launch["revision"], assemblyMvid=launch["assemblyMvid"], assemblySha256=launch["assemblySha256"],
                baseSaveSha256=launch["baseSaveSha256"], portFlowJoins=4*len(data), all=all_steps, sevenOnward=recurring,
                commandChanges=changes)


def play_observations(root):
    """Join the independent frame clock and summarize actual structure changes."""
    from audit_b10_frame_clock import parse_frames, summarize_frames
    from audit_b10_elapsed_vent import damage_settings, expected_damage_layout

    result = root / "result"
    run = obj(result / "run.json")
    data = read_rows(result / "b10-powered-service.csv", HEADER, INTEGERS)
    cycles = rows(result / "b10-clock-cycles.csv")
    need(len(cycles) == len(data) and all(
        (int(c["cycle"]), int(c["launchTick"]), int(c["syncTick"]), int(c["sourceTicks"]),
         int(c["representedTicks"]), int(c["pending"])) ==
        (r["step"], r["launch"], r["sync"], r["elapsed"], 6, 0) and
        r["start"] <= int(c["launchTimestamp"]) <= r["workerStart"] and r["finish"] <= int(c["syncTimestamp"])
        for c, r in zip(cycles, data)), "powered service frame clock join")
    due = rows(result / "b10-due.csv")
    end = run["endTick"]
    need([int(d["tick"]) for d in due] == list(range(12, end+1, 6)) and
         all(d["veto"] == "0" for d in due), "powered service due coverage or veto")
    stamps = [int(cycles[0]["launchTimestamp"]), *(int(d["timestamp"]) for d in due),
              int(cycles[-1]["syncTimestamp"])]
    need(stamps == sorted(stamps), "due clock order")
    with (result / "b10-frames.csv").open(encoding="utf-8-sig", newline="") as stream:
        frames = parse_frames(stream)
    hz = data[0]["frequency"]
    need(frames[0].frequency == hz and frames[0].start >= stamps[0] and frames[-1].end <= stamps[-1],
         "powered frame window")
    retained = [f for f in frames if f.start >= int(cycles[6]["launchTimestamp"])]
    need(len(retained) > 1, "recurring frame coverage")
    meta = {r["key"]: r["value"] for r in rows(result / "b10-play-damage-meta.csv")}
    ticks = rows(result / "b10-play-damage-ticks.csv")
    changes = rows(result / "b10-play-damage-changes.csv")
    case = CASES[run["b10MapOwner"]]
    nb, nr = (188, 271) if case["geometry"] == 5 else tuple(map(len, expected_damage_layout()))
    coast.expect(meta, dict(schema="ao.b10-play-damage.v1", fixture=case["fixture"], completed="1",
                            geometryVersion=str(case["geometry"]), trackedBuildings=str(nb),
                            trackedConstructedRoofsAtStart=str(nr), startTick="6", endTick=str(end-1),
                            observedTicks=str(end-7), recordedChanges=str(len(changes)), droppedChanges="0"),
                 "service damage metadata")
    damage_settings(meta)
    need([int(t["tick"]) for t in ticks] == list(range(7, end)) and
         all(int(t["trackedBuildings"]) == nb for t in ticks), "service damage coverage")
    need(sum(c["kind"] == "building_initial" for c in changes) == nb and
         sum(c["kind"] == "roof_initial" for c in changes) == nr, "service initial structures")
    actual = [c for c in changes if c["kind"] not in ("building_initial", "roof_initial")]
    return dict(dueAttempts=len(due), vetoes=0, frames=summarize_frames(frames, hz),
                sevenOnward=summarize_frames(retained, hz), buildings=nb, roofs=nr, observedTicks=len(ticks),
                changes=len(actual), maxHpLost=max(int(t["hpLost"]) for t in ticks),
                maxDestroyed=max(int(t["destroyedBuildings"]) for t in ticks),
                minRemainingRoofs=min(int(t["trackedRoofsRemaining"]) for t in ticks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    report = audit(root)
    report["play"] = play_observations(root)
    print(json.dumps(report, indent=2, allow_nan=False))
