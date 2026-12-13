"""Inspect a pinned fan-absent B2/B v1 Immediate R02 replay offline.

This checks fixture identity, represented room/port membership, synchronized
trajectory and flow receipts, and selected independent sparse references. It
reports bounded numerical and work observations; it is not physical approval.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path

from audit_b04d_reference import reference
from inspect_b10_accounting import need, port_floor_windows
from inspect_b10_cycle_fault import obj, read


BASE_SHA = {
    "B2": "EB3B805BE4F9889ACB9996D81194DCD68B35518E9B6D9DA9B2FBC0C2A67D158C",
    "B": "82DC17A332FDEFC785F0BE09B3E6D1426C1325719671126A0389CF4F4BFBE385",
}
SELECTED = (1, 20, 40, 100)
WORK = ("factorBuilds", "krylovSteps", "fullProducts", "gridSolves", "projectionProducts", "sweeps")
PORT_OFFSETS = {
    "inside": (7, 5),
    "outside": (14, 5),
    "insideA": (7, 15),
    "insideB": (7, 25),
}
REGIONS = ("ductRoom", "A", "B")


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def finite(value, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid numeric {label}: {value!r}") from exc
    need(math.isfinite(result), f"nonfinite {label}")
    return result


def fixture_cells(origin_x: int, origin_z: int, x0: int, z0: int) -> set[int]:
    return {(origin_z + z0 + dz) * 250 + origin_x + x0 + dx
            for dz in range(5) for dx in range(7)}


def validate_fixture(root: Path, launch: dict, fixture: str) -> dict[str, set[int]]:
    manifest = read(root / "fixture-base.txt").strip().split(",")
    need(len(manifest) == 13 and manifest[:12] ==
         ["ao.fixture-base.v1", fixture, "12", "12", "9", "1", "89", "4", "1", "0", "250", "250"],
         "pinned passive v1 fixture manifest")
    need(manifest[12].upper() == BASE_SHA[fixture] and launch.get("baseSaveSha256", "").upper() == BASE_SHA[fixture],
         "historical prepared save identity")
    need(launch.get("geometryVersion") == 1, "fixture geometry version")
    expected = {
        "ductRoom": fixture_cells(89, 4, 3, 3),
        "A": fixture_cells(89, 4, 3, 13),
    }
    if fixture == "B":
        expected["B"] = fixture_cells(89, 4, 3, 23)
    return expected


def validate_launch(root: Path, launch: dict, run: dict, rejected=False) -> dict[str, set[int]]:
    fixture = launch.get("fixture")
    need(fixture in ("B2", "B"), "R02 fixture must be B2 or B")
    expected = validate_fixture(root, launch, fixture)
    actual = obj(root / "result" / "fixture.json")
    need(actual["fixture"] == fixture and actual["geometryVersion"] == 1 and
         (actual["originX"], actual["originZ"]) == (89, 4) and
         actual["roomGaugePa"] == actual["lobePressureDifferencePa"] == 200, "fixture seed and geometry")
    need((actual["ductRoomCells"], actual["aCells"], actual["bCells"], actual["corridorCells"]) ==
         (35, 35, 35 if fixture == "B" else 0, 0), "fixture room counts")
    for key, value in {
        "operation": "run", "scenario": "Default", "solver": "RhsOnly", "profile": "Off",
        "warmup": 0, "measure": 100,
        "roomWidth": 12, "roomHeight": 12, "corridorLength": 9, "corridorWidth": 1,
        "matrixTrace": False, "b10CycleFault": "OrdinaryDirect", "b10Schedule": "ImmediateGmres",
    }.items():
        need(launch.get(key) == value, "R02 launch " + key)
    need(not any(launch.get(key) for key in (
        "b05Affine", "b06R10Affine", "b06R10Aggregate", "b07bPacing", "b07bAccounting",
        "temporalProbe", "matrixTrace", "fanSchedule", "b10ImmediateFault", "b10StagedNoCoarse",
    )), "unexpected R02 option")
    # The first B receipt included dormant v4 schedule defaults in launcher metadata.
    for key, default in (("ventSchedule", "0:0"), ("doorSchedule", "0:0"),
                         ("grilleSchedule", "0:1"), ("ductSchedule", "0:1")):
        need(launch.get(key) in (None, default), "unexpected topology change")
    status, reason = ("aborted", "ordinary_quarantined") if rejected else ("completed", "target_reached")
    need(run.get("schema") == "ao.regression-window.v1" and run.get("status") == status
         and run.get("reason") == reason and run.get("scenario") == "Default"
         and run.get("solver") == "RhsOnly" and run.get("profile") == "Off"
         and run.get("measurementTarget") == 100 and run.get("measurementCompleted") == (0 if rejected else 100)
         and run.get("warmupTarget") == run.get("warmupCompleted") == 0
         and run.get("pressureIterations") == 24 and not run.get("jacobiConfigured")
         and run.get("b10DirectAffine") is True and run.get("b10Schedule") == "ImmediateGmres",
         "completed Immediate R02 run")
    need(launch["assemblyMvid"] and launch["assemblyMvid"].lower() == run["assemblyMvid"].lower(), "assembly MVID join")
    return expected


def room_and_port_membership(expected: dict[str, set[int]], direct: dict, fixture: str) -> dict[str, int]:
    port_names = ("inside", "outside", "insideA") + (("insideB",) if fixture == "B" else ())
    expected_ports = {name: (89 + PORT_OFFSETS[name][0], 4 + PORT_OFFSETS[name][1]) for name in port_names}
    cells = [z * 250 + x for x, z in expected_ports.values()]
    need(direct.get("portCells") == cells and direct.get("open") == [1] * len(cells),
         "exact open port cells and order")
    need(not direct.get("nozzlePumps") and direct.get("width") == direct.get("height") == 250,
         "passive port reference geometry")

    def group_sets(field: str) -> list[set[int]]:
        groups = direct.get(field)
        need(isinstance(groups, list) and groups, "missing " + field)
        converted = []
        for group in groups:
            need(isinstance(group, list) and group and all(type(cell) is int for cell in group),
                 "invalid " + field + " membership")
            need(len(group) == len(set(group)), "duplicate " + field + " cell")
            converted.append(set(group))
        return converted

    wanted = [expected[name] for name in REGIONS if name in expected]
    duct = group_sets("ductGroups")
    need(len(duct) == len(wanted) and all(room in duct for room in wanted), "duct room membership")
    # The joint basis can also contain unported atmospheric enclosures.
    joint = group_sets("coarseGroups")
    need(all(room in joint for room in duct) and sum(map(len, joint)) == len(set.union(*joint))
         and all(cells[1] not in group for group in joint), "joint support membership")
    return {name: cell for name, cell in zip(port_names, cells)}


def validate_trajectory_and_flows(root: Path, fixture: str, expected: dict[str, set[int]]) -> tuple[dict, dict]:
    result = root / "result"
    regions = [name for name in REGIONS if name in expected]
    trajectory = rows(result / "trajectory.csv")
    need(len(trajectory) == len(regions) * 101, "trajectory row count")
    per_cycle: dict[int, dict[str, float]] = {cycle: {} for cycle in range(101)}
    peak_abs_gauge = 0.0
    for row in trajectory:
        cycle, region = int(row["cycle"]), row["region"]
        need(cycle in per_cycle and region in expected and region not in per_cycle[cycle]
             and int(row["cells"]) == len(expected[region]) == 35, "trajectory region/cycle membership")
        mean = finite(row["meanGaugePa"], "meanGaugePa")
        minimum, maximum = finite(row["minGaugePa"], "minGaugePa"), finite(row["maxGaugePa"], "maxGaugePa")
        need(minimum <= mean <= maximum, "trajectory mean outside pressure extrema")
        for key in ("minTempC", "maxTempC", "maxWindMps"):
            finite(row[key], key)
        per_cycle[cycle][region] = mean
        peak_abs_gauge = max(peak_abs_gauge, abs(minimum), abs(maximum))
    need(all(set(values) == set(regions) for values in per_cycle.values()), "complete room trajectory")

    port_names = ("inside", "outside", "insideA") + (("insideB",) if fixture == "B" else ())
    coords = {name: (89 + PORT_OFFSETS[name][0], 4 + PORT_OFFSETS[name][1]) for name in port_names}
    flows = rows(result / "flows.csv")
    need(len(flows) == len(coords) * 101, "flow row count")
    by_flow = {}
    for row in flows:
        cycle, port = int(row["cycle"]), row["port"]
        need(cycle in range(101) and port in coords and (cycle, port) not in by_flow
             and (int(row["x"]), int(row["z"])) == coords[port], "exact flow port/cycle/coordinate")
        by_flow[cycle, port] = finite(row["standardVolumeFlow"], "standardVolumeFlow")
    need(set(by_flow) == {(cycle, name) for cycle in range(101) for name in coords}, "complete flow coverage")
    means = {region: per_cycle[100][region] for region in regions}
    spreads = [max(v.values()) - min(v.values()) for v in per_cycle.values()]
    final_flows = {name: by_flow[100, name] for name in coords}
    return (
        dict(cycles=100, rooms=regions, maxAbsGaugePa=peak_abs_gauge,
             maxRoomMeanSpreadPa=max(spreads), finalRoomMeanGaugePa=means,
             finalStandardVolumeFlow=final_flows,
             maxAbsStandardVolumeFlow=max(abs(value) for value in by_flow.values())),
        by_flow,
    )


def inspect_terminal(result: Path, sample: dict, flow_by_cycle: dict, expected: dict[str, set[int]],
                     fixture: str) -> dict:
    cycle = sample.get("cycle")
    direct = obj(result / f"b10-direct-terminal-{cycle:04d}.json")
    need(direct.get("schema") == "ao.b10.direct-terminal.v1" and direct.get("solve") == cycle,
         "selected direct reference identity")
    port_cells = room_and_port_membership(expected, direct, fixture)
    need(direct.get("recordedFlow") == direct.get("exactFlow") and direct.get("fPerQ", 0) > 0
         and direct.get("paPerUnit", 0) > 0, "terminal actual flow/scale")
    ports = sample.get("ports")
    need(isinstance(ports, list) and len(ports) == len(port_cells), "Immediate terminal port count")
    sample_ports = {p.get("cell"): p for p in ports}
    need(set(sample_ports) == set(port_cells.values()), "Immediate port cells")
    flow_report = {}
    for index, (name, cell) in enumerate(port_cells.items()):
        p = sample_ports[cell]
        initial = finite(p["initialPa"], name + " initial pressure")
        terminal = finite(p["terminalPa"], name + " terminal pressure")
        exact_q = finite(p["exactQ"], name + " exact flow")
        recorded_q = finite(p["recordedQ"], name + " Record flow")
        independent_initial = float(direct["pn"][cell]) * direct["paPerUnit"]
        independent_terminal = float(direct["pressure"][cell]) * direct["paPerUnit"]
        independent_q = direct["recordedFlow"][index] / direct["fPerQ"]
        synced_q = flow_by_cycle[cycle, name]
        need(initial == independent_initial and terminal == independent_terminal
             and exact_q == recorded_q == independent_q == synced_q,
             "independent pressure/flow and synchronized receipt join for " + name)
        need(abs(initial) <= 2000 and abs(terminal) <= 2000 and abs(recorded_q) <= 6,
             "R02 working/Record envelope for " + name)
        flow_report[name] = dict(cell=cell, initialPa=initial, terminalPa=terminal,
                                 exactQ=exact_q, synchronizedQ=synced_q)
    ref = reference(direct, direct, 250, 250)
    return dict(solve=cycle, gameTick=sample.get("gameTick"), ports=flow_report, independentReference=ref)


def inspect_rejection(root: Path) -> dict:
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    validate_launch(root, launch, run, rejected=True)
    trace = obj(result / "evidence.json")
    fault = dict(line.split("=", 1) for line in read(result / "b10-ordinary-fault.txt").splitlines())
    need(launch["fixture"] == "B" and trace["completedSolves"] == 0 and trace["samples"] == []
         and fault["completedSteps"] == fault["observedSteps"] == "0" and fault["lastSyncTick"] == "-1"
         and fault["pendingGas"] == "False" and fault["localTask"] == "Faulted"
         and all(fault[k] == "True" for k in ("settled", "paused", "saveEntryRejected", "reentryBlocked")),
         "unconfirmed containment")
    failure = read(result / "failure.txt")
    marker = "SeedEnvelopeException: Affine initial working flow envelope port=0 actual="
    need(marker in failure, "unexpected failure cause")
    value, limit = failure.split(marker, 1)[1].splitlines()[0].split(" limit=")
    need(finite(value, "seed") > finite(limit, "limit") == 20, "unexpected seed guard")
    return dict(disposition="HOLD_INITIAL_WORKING_FLOW", seedQ=float(value), limitQ=float(limit),
                assemblyMvid=run["assemblyMvid"], completed=0)


def inspect(root: Path, *, passive_floor=False) -> dict:
    result = root / "result"
    launch, run, trace = obj(root / "launcher.json"), obj(result / "run.json"), obj(result / "evidence.json")
    expected = validate_launch(root, launch, run)
    need(trace.get("schema") == "ao.b10.independent-dispatch.v1" and trace.get("completedSolves") == 100
         and len(trace.get("samples", [])) == 100, "Immediate solve trace coverage")
    nominal = dict(line.split("=", 1) for line in read(result / "b10-ordinary-nominal.txt").splitlines())
    need(nominal == {"schema": "ao.b10.ordinary-nominal.v1", "collections": "100", "pendingGas": "False",
                     "localConsumed": "True", "gasConsumed": "True", "failure": "False"},
         "ordinary queue/drain completion")
    trajectory, flow_by_cycle = validate_trajectory_and_flows(root, launch["fixture"], expected)

    samples = trace["samples"]
    ticks = [run["armTick"]] + [sample["gameTick"] for sample in samples]
    need(all(int(row["gameTick"]) == ticks[int(row["cycle"])]
             for name in ("flows.csv", "trajectory.csv") for row in rows(result / name)), "clock join")
    topology = [line.split(",") for line in read(result / "b10-production-topology.csv").splitlines()]
    need(len(topology) == 200 and all(row[1:] == [("registry", "graph")[i % 2], "AffineCandidate",
         "PassiveCandidate"] for i, row in enumerate(topology)), "passive admission coverage")
    ports = {(4 + z) * 250 + 89 + x: name for name, (x, z) in PORT_OFFSETS.items()
             if name != "insideB" or launch["fixture"] == "B"}
    if launch["fixture"] == "B":
        for i, sample in enumerate(samples):
            need(sample["seedPolicy"] == ("DetachedFourPort" if i == 0 else "WorkingOnly"),
                 "four-port entry scope")
            need(0 <= sample["rawPa"] <= 2000 and 0 <= sample["storedPa"] <= 2000 and
                 0 <= sample["storedQ"] <= 20 and 0 <= sample["rawQ"] <= (200 if i == 0 else 20),
                 "seed or stored checkpoint out of bounds")
        need(samples[0]["rawQ"] > 20, "nominal B seed did not exercise the detached entry")
    discarded = {}
    for cycle, sample in enumerate(samples, 1):
        if passive_floor and not (cycle == 1 and launch["fixture"] == "B"):
            windows = port_floor_windows(sample)
            if windows:
                discarded[cycle] = windows
        else:
            need("portFloorMask" not in sample, "unexpected R02 retention policy")
        need(len(sample["ports"]) == len(ports) and {p["cell"] for p in sample["ports"]} == set(ports),
             "port coverage")
        for p in sample["ports"]:
            need(p["exactQ"] == p["recordedQ"] == flow_by_cycle[cycle, ports[p["cell"]]]
                 and abs(p["recordedQ"]) <= 6, "Record and synchronized flow mismatch")
        need(sample.get("cycle") == cycle and sample.get("path") == "CoupledRhsSor"
             and sample.get("numericalSchedule") == "ImmediateGmres" and sample.get("sweeps") == 7,
             "Immediate cycle/schedule")
        for key in WORK:
            need(type(sample.get(key)) is int and sample[key] >= 0, "work counter " + key)
        need(1 <= sample["factorBuilds"] <= 7 and sample["krylovSteps"] <= 36
             and 0 <= sample.get("coarseSkips", 0) <= 3 and type(sample.get("epoch")) is int,
             "bounded Immediate work receipt")
        for key in ("solveMs", "solveToSyncMs"):
            need(math.isfinite(float(sample[key])) and float(sample[key]) >= 0, "nonnegative " + key)
        need(type(sample.get("gc0")) is int and sample["gc0"] >= 0, "GC0 count")
    selected = [s for s in samples if s["cycle"] in SELECTED]
    need([s["cycle"] for s in selected] == list(SELECTED), "selected R02 snapshot coverage")
    references = [inspect_terminal(result, sample, flow_by_cycle, expected, launch["fixture"]) for sample in selected]
    totals = {key: sum(sample[key] for sample in samples) for key in WORK}
    solve_ms = [float(sample["solveMs"]) for sample in samples]
    sync_ms = [float(sample["solveToSyncMs"]) for sample in samples]
    gc0 = [sample["gc0"] for sample in samples]
    resource = dict(
        cycles=100,
        epochs=sorted({s["epoch"] for s in samples}),
        coarseSkips=sum(s["coarseSkips"] for s in samples),
        ticksPerCycle=(run["endTick"]-run["startTick"])/100,
        workTotals=totals,
        solveMs=dict(total=sum(solve_ms), median=statistics.median(solve_ms), maximum=max(solve_ms)),
        solveToSyncMs=dict(total=sum(sync_ms), median=statistics.median(sync_ms), maximum=max(sync_ms),
                           note="includes transport and synchronization"),
        gc0Collections=dict(total=sum(gc0), maximum=max(gc0)),
    )
    starts = [int(row[0]) for row in topology[::2]]
    need(all(start <= t and (i == 99 or t <= starts[i+1])
             for i, (start, t) in enumerate(zip(starts, ticks[1:]))), "launch and sync order")
    # Descriptive attribution only. Exclude startup, snapshot cycles and solve
    # spans with observed GC0 activity. Keep all cycles in the totals above.
    indices = [i for i in range(10, 99) if i+1 not in SELECTED and gc0[i] == 0]
    if indices:
        resource["ordinarySpans"] = dict(
            count=len(indices), minimumSolveMs=min(solve_ms[i] for i in indices),
            medianSolveMs=statistics.median(solve_ms[i] for i in indices),
            medianLaunchSpacingTicks=statistics.median(starts[i+1]-starts[i] for i in indices),
            medianLaunchToSyncTicks=statistics.median(ticks[i+1]-starts[i] for i in indices),
            medianSyncToNextTicks=statistics.median(starts[i+1]-ticks[i+1] for i in indices))
    if launch["fixture"] == "B":
        resource["seed"] = dict(firstRawQ=samples[0]["rawQ"], firstStoredQ=samples[0]["storedQ"],
                                maxLaterRawQ=max(s["rawQ"] for s in samples[1:]),
                                maxStoredQ=max(s["storedQ"] for s in samples))
    return dict(
        fixture=launch["fixture"], geometryVersion=launch["geometryVersion"],
        baseSaveSha256=launch["baseSaveSha256"], assemblyMvid=run["assemblyMvid"],
        revision=launch.get("revision"), trajectory=trajectory, work=resource,
        passiveFloor=passive_floor, discardedWindows=discarded,
        selectedReferences=references,
        observedMaxReferencePressureErrorPa=max(r["independentReference"]["control_error_max_pa"] for r in references),
        observedMaxReferenceFlowErrorQ=max(r["independentReference"]["control_flow_error_q"] for r in references),
        disposition="BOUNDED_NUMERICAL_AND_EXECUTION_OBSERVATION; PHYSICAL_HOLD",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--expect-seed-rejection", action="store_true")
    mode.add_argument("--passive-floor", action="store_true")
    args = parser.parse_args()
    report = inspect_rejection(args.root) if args.expect_seed_rejection else inspect(args.root, passive_floor=args.passive_floor)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["disposition"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
