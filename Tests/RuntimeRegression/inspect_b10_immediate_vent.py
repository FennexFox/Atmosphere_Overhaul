"""Inspect the approved B-v4 ImmediateGmres VentCycle replay offline.

The six selected Record receipts reuse the B10-0025 VentCycle checkpoints and
the original B06 independent-reference, projected-group, and physical screens.
Numerical acceptance and physical response are reported separately.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path

from audit_b04d_reference import reference
from inspect_b06_vent_candidate import (PHYSICAL_LIMITS, PROJECTED_LIMIT,
                                        REFERENCE_LIMITS, projected)
from inspect_b10_accounting import need
from inspect_b10_cycle_fault import obj, read


SAVE = "989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD"
SELECTED = (1, 10, 11, 30, 31, 40)
OPEN = set(range(11, 31))
PORTS = {"inside": 2346, "outside": 2355, "insideA": 4846, "insideB": 7346}
WORK = ("factorBuilds", "krylovSteps", "fullProducts", "gridSolves",
        "projectionProducts", "sweeps")
TRANSITION_SWEEPS = (1, 2, 3, 4, 5, 6)
REGIONS = ("ductRoom", "A", "B", "bathroom")
PORT_BY_CELL = {cell: name for name, cell in PORTS.items()}
VENT_CELL = 7345
BATH = {z * 250 + x for z in range(27, 32) for x in range(92, 95)}
B_ROOM = {z * 250 + x for z in range(27, 32) for x in range(96, 99)}
DUCT_1 = {z * 250 + x for z in range(7, 12) for x in range(92, 99)}
DUCT_2 = {z * 250 + x for z in range(17, 22) for x in range(92, 99)}


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def finite(value, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid numeric {label}: {value!r}") from exc
    need(math.isfinite(result), "nonfinite " + label)
    return result


def vent_is_open(cycle: int) -> bool:
    return cycle in OPEN


def validate_request(root: Path, launch: dict, run: dict, trace: dict) -> None:
    for key, value in {
        "operation": "run", "fixture": "B", "scenario": "Default", "solver": "RhsOnly",
        "profile": "Off", "gameVersion": "1.7.5028 rev893", "geometryVersion": 4,
        "warmup": 0, "measure": 40, "roomWidth": 12, "roomHeight": 12,
        "corridorLength": 9, "corridorWidth": 1, "matrixTrace": False,
        "b10CycleFault": "OrdinaryDirectFan", "b10Schedule": "ImmediateGmres",
        "fanSchedule": "0:0", "ventSchedule": "0:0,10:1,30:0",
        "doorSchedule": "0:0", "grillePort": "insideA", "grilleSchedule": "0:1",
        "ductSchedule": "0:1",
    }.items():
        need(launch.get(key) == value, "VentCycle launch " + key)
    need(launch.get("ductPressurePa", 200) == 200
         and launch.get("lobePressureDifferencePa", 200) == 200,
         "VentCycle nominal seed levels")
    need(launch.get("baseSaveSha256", "").upper() == SAVE, "pinned B-v4 prepared save")
    need(not any(launch.get(key) for key in (
        "b05Affine", "b06VentAffine", "b06Projection", "b06R10ControlRows", "b07bPacing",
        "b07bAccounting", "b10ImmediateFault", "b10StagedNoCoarse", "temporalProbe",
    )), "unexpected VentCycle launch option")
    need(run.get("schema") == "ao.regression-window.v1" and run.get("status") == "completed"
         and run.get("reason") == "target_reached" and run.get("scenario") == "Default"
         and run.get("solver") == "RhsOnly" and run.get("profile") == "Off"
         and run.get("measurementTarget") == run.get("measurementCompleted") == 40
         and run.get("warmupTarget") == run.get("warmupCompleted") == 0
         and run.get("pressureIterations") == 24 and run.get("b10DirectAffine") is True
         and run.get("b10Schedule") == "ImmediateGmres" and not run.get("jacobiConfigured"),
         "completed Immediate VentCycle run")
    need(launch.get("assemblyMvid", "").lower() == run.get("assemblyMvid", "").lower()
         and trace.get("schema") == "ao.b10.independent-dispatch.v1"
         and trace.get("completedSolves") == 40 and len(trace.get("samples", [])) == 40,
         "Immediate run identity and coverage")
    fixture = obj(root / "result" / "fixture.json")
    need(fixture["geometryVersion"] == 4 and fixture["fixture"] == "B"
         and fixture["roomGaugePa"] == fixture["lobePressureDifferencePa"] == 200
         and fixture["ventOpenSpeedMps"] == 10 and (fixture["ventX"], fixture["ventZ"]) == (95, 29),
         "actual VentCycle fixture")


def validate_transitions(record: dict, final_epoch: int) -> list[dict]:
    need(record.get("numericalSchedule") == "ImmediateGmres", "selected terminal schedule")
    transitions = record.get("scheduleTransitions")
    need(isinstance(transitions, list) and len(transitions) == 6,
         "six Immediate epoch transitions")
    epoch = 1
    for index, transition in enumerate(transitions):
        change = transition.get("change")
        need(transition.get("sweep") == TRANSITION_SWEEPS[index]
             and transition.get("before") == epoch
             and type(transition.get("after")) is int
             and transition["after"] == epoch + int(change != 0)
             and type(change) is int and change >= 0 and not (change & ~3),
             "Immediate transition chain")
        epoch = transition["after"]
    need(epoch == final_epoch, "sample/terminal final epoch")
    return transitions


def validate_groups(direct: dict, is_open: bool) -> dict:
    duct = direct.get("ductGroups")
    coarse = direct.get("coarseGroups")
    need(isinstance(duct, list) and len(duct) == 3 and isinstance(coarse, list),
         "selected actual group arrays")

    def groups(value, label):
        result = []
        for cells in value:
            need(isinstance(cells, list) and cells and all(type(c) is int for c in cells)
                 and len(cells) == len(set(cells)), "invalid " + label + " membership")
            result.append(set(cells))
        need(sum(map(len, result)) == len(set.union(*result)), "overlapping " + label)
        return result

    duct_sets = groups(duct, "duct")
    coarse_sets = groups(coarse, "coarse")
    target = B_ROOM | BATH | {VENT_CELL} if is_open else B_ROOM
    need(duct_sets == [DUCT_1, DUCT_2, target], "exact changed duct support")
    need(len(coarse_sets) == (6 if is_open else 5)
         and coarse_sets[:2] == [DUCT_1, DUCT_2], "before/change/recovery coarse count/order")
    if is_open:
        need(coarse_sets[2:5] == [BATH, B_ROOM, {VENT_CELL}], "open vent coarse partition")
        atmosphere = coarse_sets[5]
    else:
        need(coarse_sets[2] == B_ROOM and coarse_sets[4] == BATH,
             "closed vent coarse membership")
        atmosphere = coarse_sets[3]
    need(len(atmosphere) == 163 and not any(c in PORTS.values() for c in atmosphere),
         "remaining atmospheric group")
    return {"ductGroupCells": [len(g) for g in duct_sets],
            "coarseGroupCells": [len(g) for g in coarse_sets],
            "remainingAtmosphereCells": len(atmosphere)}


def vent_faces(direct: dict, cycle: int, *, closed=False, vent_cell=VENT_CELL) -> list[float]:
    faces = [direct["x"][i] for i in (vent_cell - 1, vent_cell)]
    active = not closed and vent_is_open(cycle)
    need(direct["mask"][vent_cell] == int(active), "vent active row")
    if active:
        need(all(0 < v <= 1 for v in faces), "open vent conductance")
        if cycle == 11:
            need(all(math.isclose(v, 0.01, rel_tol=1e-7) for v in faces), "opening conductance")
    else:
        need(faces == [0, 0], "closed vent conductance")
    return faces


def inspect_terminal(result: Path, sample: dict, flow_by_cycle: dict, *, closed=False) -> dict:
    cycle = sample.get("cycle")
    direct = obj(result / f"b10-direct-terminal-{cycle:04d}.json")
    need(direct.get("schema") == "ao.b10.direct-terminal.v1"
         and direct.get("solve") == cycle and direct.get("generation") == cycle
         and direct.get("width") == direct.get("height") == 250,
         "selected direct terminal identity")
    topology = validate_groups(direct, not closed and vent_is_open(cycle))
    topology["ventFaces"] = vent_faces(direct, cycle, closed=closed)
    need(direct.get("portCells") == list(PORTS.values())
         and direct.get("open") == [1, 1, 1, 1]
         and not direct.get("nozzlePumps")
         and direct.get("recordedFlow") == direct.get("exactFlow")
         and direct.get("fPerQ", 0) > 0 and direct.get("paPerUnit", 0) > 0,
         "selected port order and passive affine scales")
    transitions = validate_transitions(direct, sample.get("epoch"))
    need(len(sample.get("ports", [])) == len(PORTS)
         and {p.get("cell") for p in sample["ports"]} == set(PORTS.values()),
         "Immediate selected port coverage")
    by_cell = {p["cell"]: p for p in sample["ports"]}
    flow_report = {}
    for index, (name, cell) in enumerate(PORTS.items()):
        item = by_cell[cell]
        initial = finite(item.get("initialPa"), name + " initialPa")
        terminal = finite(item.get("terminalPa"), name + " terminalPa")
        exact_q = finite(item.get("exactQ"), name + " exactQ")
        recorded_q = finite(item.get("recordedQ"), name + " recordedQ")
        direct_initial = direct["pn"][cell] * direct["paPerUnit"]
        direct_terminal = direct["pressure"][cell] * direct["paPerUnit"]
        direct_q = direct["recordedFlow"][index] / direct["fPerQ"]
        synced_tick, synced_q = flow_by_cycle[cycle, cell]
        need(initial == direct_initial and terminal == direct_terminal
             and exact_q == recorded_q == direct_q == synced_q
             and synced_tick == sample.get("gameTick"),
             "selected independent pressure/flow/clock join " + name)
        need(abs(initial) <= 2000 and abs(terminal) <= 2000
             and abs(recorded_q) <= 4, "original B-v4 working/Record envelope " + name)
        flow_report[name] = dict(cell=cell, initialPa=initial, terminalPa=terminal,
                                 exactQ=exact_q, synchronizedQ=synced_q)

    reference_result = reference(direct, direct, 250, 250)
    projected_result = projected(direct, direct["ductGroups"])
    aggregate_projected = projected(direct, direct["coarseGroups"])
    need(len(projected_result) == 3 and all(math.isfinite(v) for v in projected_result)
         and len(aggregate_projected) == len(direct["coarseGroups"])
         and all(math.isfinite(v) for v in aggregate_projected),
         "projected duct/coarse-group residual coverage")
    return dict(solve=cycle, gameTick=sample["gameTick"], epoch=sample["epoch"],
                ports=flow_report, groups=topology, transitions=transitions,
                independentReference=reference_result, projectedDuctGroups=projected_result,
                projectedCoarseGroups=aggregate_projected)


def inspect(root: Path) -> dict:
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    trace = obj(result / "evidence.json")
    validate_request(root, launch, run, trace)
    nominal = dict(line.split("=", 1) for line in read(result / "b10-ordinary-nominal.txt").splitlines())
    need(nominal == {"schema": "ao.b10.ordinary-nominal.v1", "collections": "40",
                     "pendingGas": "False", "localConsumed": "True", "gasConsumed": "True",
                     "failure": "False"}, "ordinary queue/drain completion")

    admission = [line.split(",") for line in read(result / "b10-production-topology.csv").splitlines()]
    need(len(admission) == 80 and all(row[1:] == [("registry", "graph")[i % 2], "AffineCandidate",
         "FanCandidate"] for i, row in enumerate(admission)), "registry and graph admission")
    samples = trace["samples"]
    selected = [s for s in samples if s.get("cycle") in SELECTED]
    need([s.get("cycle") for s in selected] == list(SELECTED), "selected checkpoint coverage")
    flow_rows = rows(result / "flows.csv")
    trajectory = rows(result / "trajectory.csv")
    vent_rows = rows(result / "vent.csv")
    fan_rows = rows(result / "fan.csv")
    need(len(flow_rows) == len(trajectory) == 4 * 41
         and len(vent_rows) == len(fan_rows) == 41,
         "40-cycle observations plus initial state")

    clocks = {0: int(trajectory[0]["gameTick"])}
    need(len({int(r["gameTick"]) for r in trajectory if r["cycle"] == "0"}) == 1,
         "initial observation clock")
    by_flow = {}
    for row in flow_rows:
        cycle, cell = int(row["cycle"]), int(row["z"]) * 250 + int(row["x"])
        need(cycle in range(41) and row["port"] == PORT_BY_CELL.get(cell, "")
             and (cycle, cell) not in by_flow, "flow port identity/uniqueness")
        q = finite(row["standardVolumeFlow"], "standardVolumeFlow")
        by_flow[cycle, cell] = (int(row["gameTick"]), q)
    need(set(by_flow) == {(cycle, cell) for cycle in range(41) for cell in PORT_BY_CELL},
         "complete synchronized port flows")
    for sample in samples:
        cycle = sample.get("cycle")
        need(type(cycle) is int and 1 <= cycle <= 40 and sample.get("path") == "CoupledRhsSor"
             and sample.get("numericalSchedule") == "ImmediateGmres" and sample.get("sweeps") == 7,
             "Immediate cycle/schedule")
        clocks[cycle] = sample.get("gameTick")
        need(sample.get("seedPolicy") == "WorkingOnly"
             and 0 <= finite(sample.get("rawPa"), "rawPa") <= 2000
             and 0 <= finite(sample.get("storedPa"), "storedPa") <= 2000
             and 0 <= finite(sample.get("rawQ"), "rawQ") <= 40
             and 0 <= finite(sample.get("storedQ"), "storedQ") <= 40,
             "B-v4 working seed envelope")
        for key in WORK:
            need(type(sample.get(key)) is int and sample[key] >= 0, "work counter " + key)
        need(1 <= sample["factorBuilds"] <= 7 and sample["krylovSteps"] <= 36
             and 0 <= sample.get("coarseSkips", 0) <= 3 and type(sample.get("epoch")) is int,
             "bounded Immediate work receipt")
        for key in ("solveMs", "solveToSyncMs"):
            need(finite(sample.get(key), key) >= 0, "nonnegative " + key)
        need(type(sample.get("gc0")) is int and sample["gc0"] >= 0,
             "GC0 collection count")
        need(len(sample.get("ports", [])) == 4 and {p["cell"] for p in sample["ports"]} == set(PORT_BY_CELL),
             "four distinct Immediate sampled ports")
        for item in sample["ports"]:
            cell = item.get("cell")
            need(cell in PORT_BY_CELL and item.get("exactQ") == item.get("recordedQ")
                 == by_flow[cycle, cell][1] and abs(item["recordedQ"]) <= 4,
                 "Record and synchronized flow envelope")
    need(set(clocks) == set(range(41)), "complete solve clocks")

    traj_by_key = {}
    for row in trajectory:
        cycle = int(row["cycle"])
        need(cycle in clocks and row["region"] in REGIONS
             and int(row["cells"]) == {"ductRoom": 35, "A": 35, "B": 15, "bathroom": 15}[row["region"]]
             and int(row["gameTick"]) == clocks[cycle], "trajectory region/cycle clock")
        for field in ("meanGaugePa", "minGaugePa", "maxGaugePa", "minTempC", "maxTempC", "maxWindMps"):
            finite(row[field], field)
        need(finite(row["minGaugePa"], "minGaugePa") <= finite(row["meanGaugePa"], "meanGaugePa")
             <= finite(row["maxGaugePa"], "maxGaugePa"), "trajectory gauge extrema")
        traj_by_key[cycle, row["region"]] = row
    need(set(traj_by_key) == {(c, r) for c in range(41) for r in REGIONS},
         "complete room trajectory")

    topology = rows(result / "topology.csv")
    need(len(topology) == 41 and all(int(t["cycle"]) == i and int(t["gameTick"]) == clocks[i]
         and t["doorOpen"] == "0" and t["grilleOpen"] == t["ductConnected"] == t["ductComponents"] == "1"
         and t["ductNodes"] == "42" and all(t[p+"Component"] == "0" for p in PORTS)
         for i, t in enumerate(topology)), "stationary connected duct network")
    vent_by_cycle = {int(row["cycle"]): row for row in vent_rows}
    fan_by_cycle = {int(row["cycle"]): row for row in fan_rows}
    need(set(vent_by_cycle) == set(fan_by_cycle) == set(range(41)), "vent/fan cycle coverage")
    for cycle in range(41):
        is_open = vent_is_open(cycle)
        vent = vent_by_cycle[cycle]
        need(int(vent["gameTick"]) == clocks[cycle]
             and int(vent["commandOpen"]) == int(is_open)
             and int(vent["actualOpen"]) == int(is_open)
             and int(vent["portCells"]) == int(vent["bathroomCells"]) == (31 if is_open else 15)
             and int(vent["aggregateCount"]) == (3 if is_open else 2)
             and 0 <= float(vent["ventWindMps"]) <= float(vent["speedLimitMps"]) == (10 if is_open else 0),
             "vent transition command/state/support")
        fan = fan_by_cycle[cycle]
        need(int(fan["gameTick"]) == clocks[cycle]
             and int(fan["commandPercent"]) == 0
             and all(finite(fan[k], k) == 0 for k in ("sampledSpeed", "spinFraction", "fanHeadPa", "fanWatts")),
             "stopped fan witness")
    for cycle, sample in zip(range(1, 41), samples):
        need(all(by_flow[cycle, cell][0] == sample["gameTick"] for cell in PORTS.values()),
             "flow/dispatch synchronization")

    references = [inspect_terminal(result, sample, by_flow) for sample in selected]
    need(all(all(math.isfinite(item["independentReference"][key])
                 and 0 <= item["independentReference"][key] <= limit
                 for key, limit in REFERENCE_LIMITS.items()) for item in references),
         "original independent sparse-reference gate")
    need(all(len(item["projectedDuctGroups"]) == 3
             and all(abs(value) <= PROJECTED_LIMIT for value in item["projectedDuctGroups"])
             for item in references), "original projected duct-group gate")
    need(all(len(item["projectedCoarseGroups"]) == len(item["groups"]["coarseGroupCells"])
             and all(abs(value) <= PROJECTED_LIMIT for value in item["projectedCoarseGroups"])
             for item in references), "original refined aggregate projected-group gate")

    metrics = dict(
        maxGaugePa=max(max(abs(float(row[k])) for k in ("minGaugePa", "maxGaugePa")) for row in trajectory),
        maxWindMps=max(float(row["maxWindMps"]) for row in trajectory),
        minTempC=min(float(row["minTempC"]) for row in trajectory),
        maxTempC=max(float(row["maxTempC"]) for row in trajectory),
        maxGrilleQ=max(abs(q) for _, q in by_flow.values()),
    )
    physical = {
        "withinOriginalScreen": all(
            (metrics[k] >= limit if k == "minTempC" else metrics[k] <= limit)
            for k, limit in PHYSICAL_LIMITS.items()
        ),
        "metrics": metrics,
        "limits": PHYSICAL_LIMITS,
    }
    state_report = {}
    for cycle in SELECTED:
        state_report[str(cycle)] = dict(
            ventOpen=vent_is_open(cycle),
            ventWindMps=float(vent_by_cycle[cycle]["ventWindMps"]),
            portFlows={name: by_flow[cycle, cell][1] for name, cell in PORTS.items()},
            roomMeanGaugePa={region: float(traj_by_key[cycle, region]["meanGaugePa"]) for region in REGIONS},
        )

    work = {key: sum(s[key] for s in samples) for key in WORK}
    solve_ms = [float(s["solveMs"]) for s in samples]
    sync_ms = [float(s["solveToSyncMs"]) for s in samples]
    gc0 = [s["gc0"] for s in samples]
    resources = dict(
        cycles=40, epochs=sorted({s["epoch"] for s in samples}),
        workTotals=work,
        solveMs=dict(total=sum(solve_ms), median=statistics.median(solve_ms), maximum=max(solve_ms)),
        solveToSyncMs=dict(total=sum(sync_ms), median=statistics.median(sync_ms), maximum=max(sync_ms),
                           note="includes transport and synchronization"),
        gc0Collections=dict(total=sum(gc0), maximum=max(gc0)),
    )
    return dict(
        fixture="B", geometryVersion=4, baseSaveSha256=launch["baseSaveSha256"],
        assemblyMvid=run["assemblyMvid"], revision=launch.get("revision"),
        numericalSchedule="ImmediateGmres", ventSchedule=launch["ventSchedule"],
        cycles=40, selectedReferences=references, transitions=state_report,
        work=resources, physicalScreen=physical,
        numericalDisposition="PASS_BOUNDED_SELECTED_REFERENCE_AND_PROJECTED_GROUPS",
        physicalDisposition="PASS_ORIGINAL_B06_SCREEN" if physical["withinOriginalScreen"] else "HOLD_ORIGINAL_B06_SCREEN",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = inspect(args.root)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["numericalDisposition"], report["physicalDisposition"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
