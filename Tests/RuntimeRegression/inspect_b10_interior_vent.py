"""Inspect the isolated B-v4 InteriorMic VentCycle feasibility run.

Apply the original B06 reference, projected-group, and trajectory limits to the
identified build. The selected terminal rows support fixed-operator checks.
The six transition receipts describe epoch changes without exposing each
window's operands. Failed and incomplete runs retain their own disposition.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from itertools import pairwise
import json
import math
from pathlib import Path
import re
from statistics import median
from uuid import UUID

from audit_b04d_reference import reference
from audit_b10_vent_clocks import launch_intervals
from inspect_b06_vent_candidate import PROJECTED_LIMIT, REFERENCE_LIMITS, projected
from inspect_b10_cycle_fault import need, obj, read
from inspect_b10_immediate_vent import PORTS, REGIONS, SAVE, SELECTED, finite, rows, validate_groups, vent_faces, vent_is_open
from inspect_b10_speed import expect, observations, physical_screen


SCHEDULE = "InteriorMic"
CYCLES = 40
SIZE = 250
TRANSITION_SWEEPS = (4, 8, 12, 16, 20, 23)
WORK = ("factorBuilds", "micSteps", "micCapped", "micReuses", "sweeps", "windows", "callbacks", "coarseCorrections")
SCREENS = ("referencePass", "ductProjectionPass", "aggregateProjectionPass")


def request(root, launch, run, *, mvid=None, sha256=None):
    expect(launch, {
        "schema": "ao.regression-launch.v1", "operation": "run", "fixture": "B",
        "scenario": "Default", "solver": "RhsOnly", "profile": "Off", "gameVersion": "1.7.5028 rev893",
        "geometryVersion": 4, "warmup": 0, "measure": CYCLES, "roomWidth": 12, "roomHeight": 12,
        "corridorLength": 9, "corridorWidth": 1, "matrixTrace": False, "runInBackground": True,
        "b10CycleFault": "OrdinaryDirectFan", "b10Schedule": SCHEDULE, "fanSchedule": "0:0",
        "ventSchedule": "0:0,10:1,30:0", "doorSchedule": "0:0", "grillePort": "insideA",
        "grilleSchedule": "0:1", "ductSchedule": "0:1",
    }, "launcher")
    need(launch.get("ductPressurePa", 200) == launch.get("lobePressureDifferencePa", 200) == 200,
         "launcher nominal pressure")
    need(launch.get("baseSaveSha256", "").upper() == SAVE, "pinned B-v4 prepared save")
    need(not any(launch.get(key) for key in (
        "b05Affine", "b06VentAffine", "b06Projection", "b06R10ControlRows", "b07bPacing",
        "b07bAccounting", "b10ImmediateFault", "b10StagedNoCoarse", "temporalProbe",
        "b10PortFloor", "completedMist", "speedProbe",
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
        "armTick": 1, "startTick": 6, "intervalTicks": 6, "b10DirectAffine": True, "b10Schedule": SCHEDULE,
    }, "run")
    expect(obj(root / "result" / "fixture.json"), {
        "geometryVersion": 4, "fixture": "B", "roomGaugePa": 200, "lobePressureDifferencePa": 200,
        "ventOpenSpeedMps": 10, "ventX": 95, "ventZ": 29,
    }, "fixture")


def sample_work(sample, cycle):
    expect(sample, {"cycle": cycle, "path": "CoupledRhsSor", "numericalSchedule": SCHEDULE,
                    "generation": cycle, "components": [0] * 4, "seedPolicy": "WorkingOnly",
                    "sweeps": 24, "windows": 7, "callbacks": 6, "coarseCorrections": 0, "coarseSkips": 0},
           f"sample {cycle}")
    need("portFloorMask" not in sample, "unexpected port-floor path")
    for field in (*WORK, "micRows", "epoch", "gc0", "gameTick", "coarseSkips"):
        need(type(sample.get(field)) is int and sample[field] >= 0, f"invalid {field} at solve {cycle}")
    need(1 <= sample["factorBuilds"] == sample["epoch"] <= 7
         and sample["micSteps"] <= 1536 and sample["micCapped"] + sample["micReuses"] <= 24
         and 0 < sample["micRows"] <= SIZE**2,
         "InteriorMic work bounds")
    for field, limit in (("rawPa", 2000), ("storedPa", 2000), ("rawQ", 40), ("storedQ", 40),
                         ("frameMaxPa", 2000), ("frameMaxQ", 40)):
        need(0 <= finite(sample.get(field), field) <= limit, f"{field} at solve {cycle}")
    for field in ("solveMs", "solveToSyncMs"):
        need(finite(sample.get(field), field) >= 0, f"negative {field} at solve {cycle}")


def terminal(result, sample):
    cycle = sample["cycle"]
    direct = obj(result / f"b10-direct-terminal-{cycle:04d}.json")
    expect(direct, {"schema": "ao.b10.direct-terminal.v1", "solve": cycle, "generation": cycle,
                    "numericalSchedule": SCHEDULE, "width": SIZE, "height": SIZE,
                    "portCells": list(PORTS.values()), "components": [0] * 4, "open": [1] * 4,
                    "order": list(range(4)), "counts": [4], "starts": [0], "offsets": [0]},
           f"terminal {cycle}")
    need(not any(key in direct for key in ("baseRhs", "protocol", "nozzlePumps")), "unexpected terminal source law")
    groups = validate_groups(direct, vent_is_open(cycle))
    groups["ventFaces"] = vent_faces(direct, cycle)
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
    for g, (cell, observed) in enumerate(zip(PORTS.values(), sample["ports"])):
        exact = finite(direct["f0"][g], "f0")
        for j, port in enumerate(PORTS.values()):
            exact += finite(direct["packedY"][4*g+j], "packedY") * direct["pressure"][port]
        native = finite(direct["exactFlow"][g], "exactFlow")
        need(math.isclose(exact, native, rel_tol=2e-12, abs_tol=2e-12)
             and native / fq == observed["recordedQ"]
             and direct["pn"][cell] * pa == observed["initialPa"]
             and direct["pressure"][cell] * pa == observed["terminalPa"], "terminal pressure/flow join")

    scores = reference(direct, direct, SIZE, SIZE)
    duct = projected(direct, direct["ductGroups"])
    aggregate = projected(direct, direct["coarseGroups"])
    need(len(duct) == 3 and len(aggregate) == len(groups["coarseGroupCells"])
         and all(math.isfinite(v) for v in [*duct, *aggregate]), "projected residual coverage")
    return dict(solve=cycle, tick=sample["gameTick"], epoch=epoch, transitions=transitions,
                groups=groups, independentReference=scores, projectedDuctGroups=duct,
                projectedCoarseGroups=aggregate,
                referencePass=all(0 <= scores[k] <= limit for k, limit in REFERENCE_LIMITS.items()),
                ductProjectionPass=all(abs(v) <= PROJECTED_LIMIT for v in duct),
                aggregateProjectionPass=all(abs(v) <= PROJECTED_LIMIT for v in aggregate))


def progress_evidence(result, run):
    path = result / "progress.tsv"
    if not path.is_file():
        return None
    lines = [line.split("\t") for line in read(path).splitlines()]
    need(all(len(line) == 6 for line in lines), "progress record shape")
    start = next((line for line in lines if line[:3] == ["measurement", "0/0", "0/40"]), None)
    end = next((line for line in reversed(lines) if line[0] in ("exporting", "aborting")), None)
    if start is None or end is None:
        return None
    need(int(start[3]) == run["startTick"] and int(end[3]) == run["endTick"] and start[4] == "Normal"
         and end[2] == f"{run['measurementCompleted']}/40"
         and all(line[4] == "Normal" for line in lines if line[0] == "measurement"), "ordinary Normal progress clocks")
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


def inspect(root: Path, *, mvid=None, sha256=None) -> dict:
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    request(root, launch, run, mvid=mvid, sha256=sha256)
    count = run.get("measurementCompleted")
    completed = run.get("status") == "completed"
    need(type(count) is int and 0 <= count <= CYCLES and
         ((completed and count == CYCLES and run.get("reason") == "target_reached") or
          (run.get("status") == "aborted" and count < CYCLES)), "run completion status")
    trace = obj(result / "evidence.json")
    expect(trace, {"schema": "ao.b10.independent-dispatch.v1", "completedSolves": count,
                   "mapId": run["mapId"], "startGameTick": run["startTick"], "exportGameTick": run["endTick"]},
           "dispatch evidence")
    samples = trace.get("samples")
    need(isinstance(samples, list) and len(samples) == count, "synchronized dispatch coverage")
    ticks = [run["armTick"]]
    for cycle, sample in enumerate(samples, 1):
        sample_work(sample, cycle)
        ticks.append(sample["gameTick"])
    need(all(b > a for a, b in pairwise(ticks)) and
         (not count or run["startTick"] <= ticks[1] <= ticks[-1] <= run["endTick"]) and
         (not completed or ticks[-1] == run["endTick"]), "synchronization clock order")

    states, _ = observations(result, ticks)
    for row in rows(result / "vent.csv"):
        cycle = int(row["cycle"])
        limit = 10 if vent_is_open(cycle) else 0
        need(0 <= finite(row["ventWindMps"], "vent wind") <= finite(row["speedLimitMps"], "vent speed limit") == limit,
             f"vent speed envelope at cycle {cycle}")
    for state in states:
        for region in REGIONS:
            prefix = f"region.{region}."
            need(state[prefix+"minGaugePa"] <= state[prefix+"meanGaugePa"] <= state[prefix+"maxGaugePa"],
                 "regional gauge extrema")
    for sample, state in zip(samples, states[1:]):
        ports = sample.get("ports", [])
        need([p.get("cell") for p in ports] == list(PORTS.values()), "sampled port layout")
        for port, item in zip(PORTS, ports):
            q = finite(item.get("recordedQ"), "Record Q")
            need(q == finite(item.get("exactQ"), "exact Q") == state[f"flow.{port}.standardVolumeFlow"]
                 and abs(q) <= 4 and abs(finite(item.get("initialPa"), "initial Pa")) <= 2000
                 and abs(finite(item.get("terminalPa"), "terminal Pa")) <= 2000, "port working/Record envelope")

    expected = [cycle for cycle in SELECTED if cycle <= count]
    available = {path.name for path in result.glob("b10-direct-terminal-*.json")}
    need(available == {f"b10-direct-terminal-{cycle:04d}.json" for cycle in expected}, "selected terminal file coverage")
    selected = [terminal(result, samples[cycle-1]) for cycle in expected]
    failed_screens = [{"cycle": row["solve"], "screens": [key for key in SCREENS if not row[key]]}
                      for row in selected if not all(row[key] for key in SCREENS)]
    admitted = None
    pairs = result / "b10-production-topology.csv"
    if pairs.is_file():
        admission = [line.split(",") for line in read(pairs).splitlines()]
        if completed or len(admission) == 2 * (count + 1):
            if count:
                admitted = launch_intervals(admission, ticks[1:], not completed)
            else:
                need(admission == [[str(run["startTick"]), stage, "AffineCandidate", "FanCandidate"]
                                   for stage in ("registry", "graph")], "first rejected admission")
                admitted = []
    drain = None
    if completed:
        need(admitted is not None and not (result / "failure.txt").exists()
             and not (root / "bootstrap-error.txt").exists(), "completed run evidence")
        drain = key_values(result / "b10-ordinary-nominal.txt")
        need(drain == {"schema": "ao.b10.ordinary-nominal.v1", "collections": "40", "pendingGas": "False",
                       "localConsumed": "True", "gasConsumed": "True", "failure": "False"}, "queue/drain completion")

    timings = {}
    for key in ("solveMs", "solveToSyncMs", "gc0"):
        values = [float(sample[key]) for sample in samples]
        timings[key] = dict(total=sum(values), median=median(values), maximum=max(values)) if values else None
    physical = physical_screen(states)
    elapsed = [b-a for a, b in pairwise(ticks)]
    signed = {}
    for name in PORTS:
        flow = [s[f"flow.{name}.standardVolumeFlow"] for s in states]
        nonzero = [value for value in flow if value]
        opened = flow[11:31]  # Index zero is the pre-solve observation.
        signed[name] = dict(minQ=min(flow), maxQ=max(flow), signChanges=sum(a*b < 0 for a, b in pairwise(nonzero)),
                            openSamples=len(opened), openPeakAbsQ=max(map(abs, opened), default=None),
                            openAdjacentReversals=sum(a*b < 0 for a, b in pairwise(opened)))
    if not completed:
        disposition = "FAIL_RUNTIME_PREFIX"
    elif failed_screens:
        disposition = "FAIL_SELECTED_REFERENCE_OR_PROJECTION"
    else:
        disposition = "PASS_BOUNDED_SELECTED_REFERENCE_AND_PROJECTED_GROUPS"
    return dict(
        schema="ao.b10.interior-vent-inspection.v1", numericalSchedule=SCHEDULE, cycles=count,
        revision=launch["revision"], gameVersion=launch["gameVersion"], assemblyMvid=run["assemblyMvid"],
        assemblySha256=launch["assemblySha256"], baseSaveSha256=launch["baseSaveSha256"],
        numericalDisposition=disposition, failedSelectedScreens=failed_screens, selectedReferences=selected,
        physicalDisposition=("PREFIX_ONLY" if not completed else
                             "PASS_ORIGINAL_B06_SCREEN" if physical["withinOriginalScreen"] else "HOLD_ORIGINAL_B06_SCREEN"),
        physicalScreen=physical, signedFlow=signed, selectedStates={str(c): states[c] for c in expected},
        clock=dict(armTick=ticks[0], firstSyncTick=ticks[1] if count else None, lastSyncTick=ticks[-1],
                   endTick=run["endTick"], syncGapsTicks=elapsed, registrationGapsTicks=admitted,
                   nominalIntervalTicks=run["intervalTicks"], progress=progress_evidence(result, run)),
        work=dict(totals={key: sum(sample[key] for sample in samples) for key in WORK},
                  epochs=sorted({sample["epoch"] for sample in samples}), timings=timings,
                  cappedCycles=[sample["cycle"] for sample in samples if sample["micCapped"]],
                  perCycle=[{key: sample[key] for key in ("cycle", "epoch", "micRows", "frameMaxPa", "frameMaxQ", "solveMs", "solveToSyncMs", "gc0", *WORK)}
                            for sample in samples]),
        queueDrain=drain, failure=None if completed else failure_evidence(root, run),
        coverage=dict(intraSolveOperatorRows="UNVERIFIED", originalCoarseShiftWitness="NOT RUN",
                      actualSourceDt="UNVERIFIED", acceptedSpeciesContent="UNVERIFIED",
                      frameTails="UNVERIFIED", retainedMemory="UNVERIFIED"),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mvid", help="Expected loaded assembly MVID")
    parser.add_argument("--sha256", help="Expected deployment DLL SHA-256")
    args = parser.parse_args()
    try:
        report = inspect(args.root, mvid=args.mvid, sha256=args.sha256)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        # Preserve failure capture even if an incomplete export cannot be validated.
        report = dict(numericalDisposition="UNVERIFIED_EVIDENCE", error=str(error),
                      failureCapture={str(path.relative_to(args.root)): read(path).strip()
                                      for path in (args.root / "bootstrap-error.txt", args.root / "result" / "failure.txt")
                                      if path.is_file()})
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["numericalDisposition"], report.get("physicalDisposition", ""))
    return 0 if (report["numericalDisposition"].startswith("PASS") and
                 report["physicalDisposition"] == "PASS_ORIGINAL_B06_SCREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
