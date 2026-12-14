"""Audit a stopped-fan B-v4 R08 split/rejoin execution."""
import argparse
import csv
import json
import math
from pathlib import Path
from uuid import UUID

import numpy as np

from audit_b04d_reference import reference
from inspect_b04_candidate import LIMITS, packed_flow
from inspect_b06_vent_candidate import projected
from inspect_b10_immediate_powered import validate_transitions
from inspect_b10_immediate_vent import (BATH, SAVE, PORTS, REGIONS, SELECTED, finite, inspect_terminal,
                                        need, obj, read, rows, PROJECTED_LIMIT, REFERENCE_LIMITS,
                                        validate_groups, vent_faces)
from inspect_b10_interior_vent import BOUNDED_SCHEDULE, sample_work


# The split segment lies on B v4's vertical trunk, away from the sole fan chain.
SPLIT_X, SPLIT_Z = 102, 14


def bathroom_balance(a, projected, *, group_index=4):
    return sealed_balance(a, projected, BATH, group_index)


def sealed_balance(a, projected, support, group_index):
    """Sum the sealed rows in Pa, preserving the production float32 diagonal."""
    cells = sorted(support)
    w = a["width"]
    need(set(a["coarseGroups"][group_index]) == support and not support.intersection(a["portCells"]),
         "unported sealed group")
    alpha = a["alpha"][cells[0]]
    need(alpha > 0 and all(a["mask"][c] and a["alpha"][c] == alpha and a["beta"][c] == 0
                           for c in cells), "uniform sealed storage")
    rounding = []
    for c in cells:
        faces = (a["x"][c-1], a["x"][c], a["z"][c-w], a["z"][c])
        need(all(f == 0 or c+j in support for j, f in zip((-1, 1, -w, w), faces)),
             "sealed boundary flux")
        diagonal = sum(map(np.float32, (*faces, alpha)), np.float32(0))
        rounding.append((math.fsum((*faces, alpha)) - float(diagonal)) * a["pressure"][c])
    scale = a["paPerUnit"] / (len(cells) * alpha)
    delta = scale * alpha * math.fsum(a["pressure"][c] - a["pn"][c] for c in cells)
    forcing = scale * math.fsum(a["rhs"][c] for c in cells)
    correction = scale * math.fsum(rounding)
    residual = scale * projected
    need(math.isclose(delta, forcing + correction - residual, abs_tol=1e-8),
         "sealed aggregate identity")
    return dict(deltaPa=delta, rhsPa=forcing, diagonalPa=correction, residualPa=residual)


def validate_bounded_identity(root, launch, run, trace):
    need(launch.get("schema") == "ao.regression-launch.v1" and launch.get("operation") == "run"
         and launch.get("gameVersion") == "1.7.5028 rev893"
         and launch.get("loadMethod") == "ExplicitGameDataSaveLoader"
         and launch.get("runInBackground") is True and launch.get("matrixTrace") is False
         and launch.get("warmup") == 0 and launch.get("measure") == 40 and launch.get("repeatIndex") == 1
         and (launch.get("roomWidth"), launch.get("roomHeight"), launch.get("corridorLength"),
              launch.get("corridorWidth")) == (12, 12, 9, 1)
         and launch.get("grillePort") == "insideA"
         and launch.get("ductPressurePa") == launch.get("lobePressureDifferencePa") == 200,
         "bounded R08 launcher and exact seed identity")
    sha256 = launch.get("assemblySha256", "")
    loaded = UUID(launch["assemblyMvid"])
    need(isinstance(launch.get("revision"), str) and bool(launch["revision"])
         and isinstance(sha256, str) and len(sha256) == 64
         and all(c in "0123456789abcdefABCDEF" for c in sha256)
         and loaded.int != 0 and loaded == UUID(read(root / "isolated-ready.txt").strip()),
         "bounded R08 loaded assembly identity")
    for receipt in (launch, run):
        need(receipt.get("solver") == "RhsOnly" and receipt.get("scenario") == "Default"
             and receipt.get("profile") == "Off"
             and "portFloorMask" not in receipt
             and not any(receipt.get(k) for k in (
                 "b10MicIntervalGate", "b10MicTimingOnly", "speedProbe", "completedMist", "b10PortFloor",
                 "temporalProbe", "b05Affine", "b06VentAffine", "b06Projection", "b06R10ControlRows",
                 "b07bPacing", "b07bAccounting", "b10ImmediateFault", "b10StagedNoCoarse")),
             "unexpected bounded R08 method or experimental option")
    need(run.get("schema") == "ao.regression-window.v1"
         and type(run.get("mapId")) is int and type(run.get("endTick")) is int
         and run.get("armTick") == 1 and run.get("startTick") == run.get("intervalTicks") == 6
         and trace.get("schema") == "ao.b10.independent-dispatch.v1"
         and trace.get("startGameTick") == run["startTick"]
         and trace.get("exportGameTick") == run["endTick"]
         and trace.get("mapId") == run["mapId"], "bounded ordinary run clocks")
    fixture = obj(root / "result" / "fixture.json")
    need(fixture.get("geometryVersion") == 4 and fixture.get("fixture") == "B"
         and fixture.get("roomGaugePa") == fixture.get("lobePressureDifferencePa") == 200
         and (fixture.get("splitX"), fixture.get("splitZ")) == (SPLIT_X, SPLIT_Z),
         "actual bounded R08 fixture")


def validate_migration(text):
    staged = list(csv.reader(text.splitlines(), strict=True))
    need(len(staged) == 2, "bounded R08 migration stage coverage")
    split_cell = SPLIT_Z * 250 + SPLIT_X
    records = []
    for row, (completed, action) in zip(staged, ((10, "removed"), (30, "added")), strict=True):
        need(len(row) == 14 and row[:6] == [str(completed), action, str(split_cell), "0", "41", "1"],
             "bounded R08 migration timing, cell, layer, surviving nodes and chain")
        fields = ("temperatureC", "vapor", "mist", "oxygen", "pressureAbsPa", "amount", "amountReference")
        state = {name: finite(value, name) for name, value in zip(fields, row[6:13], strict=True)}
        need(state["pressureAbsPa"] >= 0 and state["amount"] > 0 and state["amountReference"] > 0,
             "bounded R08 migration node pressure and amounts")
        species = {}
        if row[13]:
            for entry in row[13].split("|"):
                key, sep, raw_mass = entry.partition("=")
                need(sep and key and key not in species, "bounded R08 migration species key")
                mass = finite(raw_mass, "migration species mass")
                need(mass >= 0, "bounded R08 migration species mass")
                species[key] = mass
        if action == "added":
            need(state["pressureAbsPa"] == 101325 and state["amount"] == state["amountReference"] == 0.5
                 and state["mist"] == 0 and not any(species.values())
                 and state["vapor"] >= 0 and 0 <= state["oxygen"] <= 100,
                 "bounded R08 added-node initialization")
        records.append(dict(completed=completed, action=action, cell=split_cell, layer=0,
                            survivingNodes=41, survivingChains=1, state=state, speciesMass=species))
    return records


def validate_bounded_sample(sample, cycle, components):
    need(type(sample.get("cycle")) is int and type(sample.get("generation")) is int,
         "bounded R08 sample cycle and generation")
    sample_work(sample, cycle, bounded=True, expected_components=components)
    queued = sample.get("queuedQ")
    need(isinstance(queued, list) and len(queued) == 4
         and finite(sample.get("queueDt"), "queueDt") > 0
         and type(sample.get("queueSubsteps")) is int and sample["queueSubsteps"] > 0,
         "bounded R08 actual queue")
    return [finite(q, "queuedQ") for q in queued]


def inspect_bounded_terminal(direct, sample, flow_by_cycle):
    cycle = sample["cycle"]
    ports = list(PORTS.values())
    need(direct.get("schema") == "ao.b10.direct-terminal.v1"
         and direct.get("solve") == direct.get("generation") == cycle
         and direct.get("width") == direct.get("height") == 250
         and direct.get("portCells") == ports and direct.get("open") == [1] * 4
         and not any(k in direct for k in ("nozzlePumps", "baseRhs", "protocol", "portFloorMask")),
         "bounded R08 terminal identity and passive source")
    groups = validate_groups(direct, False)
    groups["ventFaces"] = vent_faces(direct, cycle, closed=True)
    support = set(ports).union(*direct["coarseGroups"])
    need(len(support) <= sample["boundedRows"], "bounded R08 terminal support")
    transitions = validate_transitions(direct, sample["epoch"], bounded=True)
    pa, fq = (finite(direct.get(k), k) for k in ("paPerUnit", "fPerQ"))
    need(pa > 0 and fq > 0 and direct.get("exactFlow") == direct.get("recordedFlow")
         and isinstance(direct.get("exactFlow"), list) and len(direct["exactFlow"]) == 4,
         "bounded R08 affine scale and flow")
    affine = packed_flow({**direct, "recordedPressure": [direct["pressure"][c] for c in ports]})
    flow_report = {}
    for j, (name, cell) in enumerate(PORTS.items()):
        p = sample["ports"][j]
        initial, terminal = (finite(p.get(k), name + " " + k) for k in ("initialPa", "terminalPa"))
        native = finite(direct["exactFlow"][j], name + " exactFlow")
        synced_tick, synced_q = flow_by_cycle[cycle, cell]
        need(math.isclose(affine[j], native, rel_tol=1e-12, abs_tol=1e-12)
             and abs(initial) <= 2000 and abs(terminal) <= 2000
             and initial == direct["pn"][cell] * pa and terminal == direct["pressure"][cell] * pa
             and native / fq == p["exactQ"] == p["recordedQ"] == sample["queuedQ"][j] == synced_q
             and synced_tick == sample["gameTick"], "bounded R08 selected pressure and flow join " + name)
        flow_report[name] = dict(cell=cell, initialPa=initial, terminalPa=terminal, exactQ=p["exactQ"],
                                 queuedQ=sample["queuedQ"][j], synchronizedQ=synced_q)
    return dict(solve=cycle, gameTick=sample["gameTick"], epoch=sample["epoch"], ports=flow_report,
                groups=groups, transitions=transitions,
                # Stopped-fan terminals supply the represented operator without omega.
                independentReference=reference(direct, direct, 250, 250, regions={"bathroom": BATH}),
                projectedDuctGroups=projected(direct, direct["ductGroups"]),
                projectedCoarseGroups=projected(direct, direct["coarseGroups"]))


def inspect(root, *, bounded=False):
    r = root / "result"
    launch, run = obj(root / "launcher.json"), obj(r / "run.json")
    schedule = BOUNDED_SCHEDULE if bounded else "ImmediateGmres"
    need(launch["baseSaveSha256"].upper() == SAVE and launch["fixture"] == "B"
         and launch["geometryVersion"] == 4 and launch["b10CycleFault"] == "OrdinaryDirectFan"
         and launch["b10Schedule"] == run["b10Schedule"] == schedule
         and launch["fanSchedule"] == launch["ventSchedule"] == launch["doorSchedule"] == "0:0"
         and launch["ductSchedule"] == "0:1,10:0,30:1" and launch["grilleSchedule"] == "0:1"
         and launch["assemblyMvid"] == run["assemblyMvid"], "R08 identity")
    n = run["measurementCompleted"]
    complete = run["status"] == "completed"
    if bounded:
        need(complete, "bounded R08 requires a complete execution")
    if complete:
        need(run["reason"] == "target_reached" and n == run["measurementTarget"] == 40
             and run["warmupTarget"] == run["warmupCompleted"] == 0
             and run["pressureIterations"] == 24 and run["b10DirectAffine"] is True
             and run["jacobiConfigured"] is False, "completed R08 method")
        nominal = dict(line.split("=", 1) for line in read(r / "b10-ordinary-nominal.txt").splitlines())
        need(nominal == dict(schema="ao.b10.ordinary-nominal.v1", collections="40",
                             pendingGas="False", localConsumed="True", gasConsumed="True", failure="False")
             and not any(r.glob("b10-port-block-rejected-*.csv")), "nominal collection")
    else:
        fault = dict(line.split("=", 1) for line in read(r / "b10-ordinary-fault.txt").splitlines())
        need(run["status"] == "aborted" and run["reason"] == "ordinary_quarantined"
             and 0 < n < run["measurementTarget"] == 40 and fault["fault"] == "None"
             and fault["completedSteps"] == fault["observedSteps"] == str(n)
             and fault["pendingGas"] == "False" and fault["localTask"] == "Faulted"
             and all(fault[k] == "True" for k in ("settled", "paused", "reentryBlocked", "saveEntryRejected"))
             and "GuardedPortBlock: uncertified stored block energy" in read(r / "failure.txt"),
             "expected contained energy rejection")
    trace = obj(r / "evidence.json")
    if bounded:
        validate_bounded_identity(root, launch, run, trace)
        migration = validate_migration(read(r / "b10-split-stage.csv"))
        need({p.name for p in r.glob("b10-direct-terminal-*.json")} ==
             {f"b10-direct-terminal-{i:04d}.json" for i in SELECTED}, "bounded R08 terminal coverage")
    samples = trace["samples"]
    need(len(samples) == trace["completedSolves"] == n, "completed prefix")
    clocks = [run["armTick"]] + [s["gameTick"] for s in samples]
    flows, tr = rows(r / "flows.csv"), rows(r / "trajectory.csv")
    by_flow = {(int(x["cycle"]), int(x["z"])*250+int(x["x"])):
               (int(x["gameTick"]), finite(x["standardVolumeFlow"], "flow")) for x in flows}
    need(len(by_flow) == len(flows) == len(tr) == 4*(n+1) and
         {(int(x["cycle"]), x["region"]) for x in tr} ==
         {(i, name) for i in range(n+1) for name in REGIONS}, "flow and room coverage")
    for x in tr + flows:
        need(int(x["gameTick"]) == clocks[int(x["cycle"])], "synchronized clock")
    top, fans, vents = (rows(r / name) for name in ("topology.csv", "fan.csv", "vent.csv"))
    need(len(top) == len(fans) == len(vents) == n+1, "state coverage")
    refs = []
    for i, s in enumerate(samples, 1):
        split = 11 <= i <= 30
        components = [0, 0, 1, 1] if split else [0]*4
        t = top[i]
        need(all(int(x["cycle"]) == i and int(x["gameTick"]) == clocks[i] for x in (t, fans[i], vents[i]))
             and all(finite(fans[i][k], k) == 0 for k in
                     ("commandPercent", "sampledSpeed", "spinFraction", "fanHeadPa", "fanWatts"))
             and vents[i]["commandOpen"] == "0" and float(vents[i]["ventWindMps"]) == 0
             and vents[i]["portCells"] == vents[i]["bathroomCells"] == "15"
             and vents[i]["actualOpen"] == t["doorOpen"] == "0" and t["grilleOpen"] == "1"
             and int(t["ductConnected"]) == int(not split) and int(t["ductNodes"]) == 42-split
             and int(t["ductComponents"]) == 1+split
             and [int(t[p+"Component"]) for p in PORTS] == s["components"] == components, "network ownership")
        need(s["cycle"] == s["generation"] == i and s["seedPolicy"] == "WorkingOnly"
             and s["numericalSchedule"] == schedule and s["sweeps"] == (24 if bounded else 7)
             and max(s["rawQ"], s["storedQ"]) <= 40 and max(s["rawPa"], s["storedPa"]) <= 2000
             and [p["cell"] for p in s["ports"]] == list(PORTS.values()), "working state")
        queued = validate_bounded_sample(s, i, components) if bounded else None
        for j, p in enumerate(s["ports"]):
            need(p["exactQ"] == p["recordedQ"] == by_flow[i, p["cell"]][1]
                 and abs(p["recordedQ"]) <= 4, "Record and synchronization")
            if bounded:
                need(queued[j] == p["recordedQ"], "bounded R08 Record and queue")
        if i in SELECTED:
            a = obj(r / f"b10-direct-terminal-{i:04d}.json")
            need(a["components"] == components and a["counts"] == ([2, 2] if split else [4])
                 and a["order"] == [0, 1, 2, 3], "packed response")
            ref = (inspect_bounded_terminal(a, s, by_flow) if bounded
                   else inspect_terminal(r, s, by_flow, closed=True))
            ref["bathroom"] = bathroom_balance(a, ref["projectedCoarseGroups"][4])
            refs.append(ref)
    for ref in refs:
        need(len(ref["projectedDuctGroups"]) == 3
             and len(ref["projectedCoarseGroups"]) == len(ref["groups"]["coarseGroupCells"])
             and all(abs(v) <= PROJECTED_LIMIT for v in
                     ref["projectedDuctGroups"] + ref["projectedCoarseGroups"]), "projected residual")
    metrics = [max(abs(finite(x[k], k)) for x in tr for k in ("minGaugePa", "maxGaugePa")),
               max(finite(x["maxWindMps"], "wind") for x in tr),
               min(finite(x["minTempC"], "temperature") for x in tr),
               max(finite(x["maxTempC"], "temperature") for x in tr),
               max(abs(v) for _, v in by_flow.values())]
    if complete:
        need(clocks[-1] == run["endTick"] and all(a < b for a, b in zip(clocks, clocks[1:])),
             "full measurement window")
    cap, wind, low, high, flow = LIMITS["R08"]
    physical = (metrics[0] <= cap and metrics[1] <= wind and metrics[2] >= low
                and metrics[3] <= high and metrics[4] <= flow)
    report = dict(disposition="COMPLETED_REPLAY" if complete else "HOLD_ENERGY_REJECTION",
                  physicalScreenPass=complete and physical, completed=n, assembly=run["assemblyMvid"],
                  prefixMetrics=metrics, prefixLimits=LIMITS["R08"], references=refs,
                  prefixReferencePass=bool(refs) and all(0 <= x["independentReference"][k] <= limit
                      for x in refs for k, limit in REFERENCE_LIMITS.items()))
    if bounded:
        report["numericalSchedule"] = schedule
        report["migrationStages"] = migration
        report["originalPressureScreen"] = dict(limitPa=cap, passed=metrics[0] <= cap, exceedances=[
            dict(solve=int(x["cycle"]), tick=int(x["gameTick"]), region=x["region"],
                 minGaugePa=float(x["minGaugePa"]), maxGaugePa=float(x["maxGaugePa"]))
            for x in tr if max(abs(float(x[k])) for k in ("minGaugePa", "maxGaugePa")) > cap])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--bounded", action="store_true", help="Inspect the pinned B-v4 BoundedInterior run")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = inspect(args.root, bounded=args.bounded)
    args.output.write_text(json.dumps(report, allow_nan=False, indent=2), encoding="utf8")
    print(report["disposition"], report["completed"], report["prefixMetrics"], report["prefixReferencePass"], report["physicalScreenPass"])
