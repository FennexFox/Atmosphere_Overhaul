"""Inspect powered B-v4 Native replays and the bounded BIndependent R06 replay.

Numerical reference acceptance, execution limits, and original B04 trajectory
screens are reported as separate dispositions. The three historical B04 R05,
R06, and R07 controls are pinned by their request schedules and shared save;
they are not used as substitutes for each run's represented rows.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path
from uuid import UUID

from audit_b04d_reference import LIMITS as REFERENCE_LIMITS, reference
from audit_b10_mist_store import exact_store
from audit_b10_jet_mixing import f32
from audit_b10_vent_clocks import launch_intervals
from inspect_b06_vent_candidate import (
    ARMS, PHYSICAL_LIMITS, PROJECTED_LIMIT, REFERENCE_LIMITS as VENT_LIMITS, projected,
)
from inspect_b10_accounting import need
from inspect_b10_cycle_fault import obj, read
from audit_b10_powered import RUNS
from inspect_b04_candidate import LIMITS
from inspect_b10_immediate_vent import (
    SAVE, SELECTED, PORTS, WORK, TRANSITION_SWEEPS,
    DUCT_1, DUCT_2, B_ROOM, BATH, rows, finite,
)
from inspect_b10_interior_vent import (
    BOUNDED_SCHEDULE, BOUNDED_TOTALS, BOUNDED_WORK, TRANSITION_SWEEPS as INTERIOR_TRANSITION_SWEEPS,
    WORK as INTERIOR_WORK, cost_evidence, distribution, mic_timing_evidence, registration_evidence,
    sample_work as interior_sample_work,
)
from inspect_b10_independent_fixture import (
    NAME as INDEPENDENT_NAME, IndependentFixture, group_sets,
    disjoint_balance, save_digest, validate_disjoint_support, validate_independent_fixture,
)

ATMOSPHERE_CELLS = 163
POWERED_TRANSITIONS = ("R05", "R06", "R07")
CONTROL_RUNS = {arm: RUNS[arm] for arm in POWERED_TRANSITIONS}
IMMEDIATE_SCHEDULE = "ImmediateGmres"
RAMP = "FanRamp"
FAN_LONG = "FanLong"
R07_REPLACE = "R07Replace"
RAMP_SELECTED = (1, 8, 9, 16, 17, 24, 25, 32, 33, 40)
CONTROL_RUNS[RAMP] = "20261210_191919_870_8cc57cce99f0488d803196171022952e"
DOOR_SCHEDULE = {RAMP: "0:0", "R05": "0:0,10:1,30:0", "R06": "0:0", "R07": "0:0"}
GRILLE_PORT = {RAMP: "insideA", "R05": "insideA", "R06": "insideA", "R07": "outside"}
GRILLE_SCHEDULE = {RAMP: "0:1", "R05": "0:1", "R06": "0:1,10:0,30:1", "R07": "0:1,10:0,30:1"}
# AO_FloorVentGrille42660 at (96, 0, 19) in the byte-pinned B v4 save (SAVE).
MAP_GRILLE_ID = 42660
MAP_GRILLE_HEADER = ("cycle", "launchTick", "grilleId", "port", "sampledOpen", "liveOpen", "incomplete")


def transitioned(arm: str, cycle: int) -> bool:
    """Whether the requested door/grille is in its changed state this cycle."""
    need(arm in CONTROL_RUNS and type(cycle) is int and 0 <= cycle <= 40,
         "powered arm/cycle")
    return arm != RAMP and 11 <= cycle <= 30


def expected_open(arm: str, cycle: int) -> list[int]:
    if arm == FAN_LONG:
        need(type(cycle) is int and 0 <= cycle <= 350, "FanLong cycle")
        return [1, 1, 1, 1]
    closed = None
    if transitioned(arm, cycle):
        closed = {"R05": None, "R06": "insideA", "R07": "outside"}[arm]
    return [int(name != closed) for name in PORTS] if closed else [1, 1, 1, 1]


def powered_floor_discards(samples: list[dict], arm: str) -> dict[int, list[int]]:
    """Validate opt-in powered retention receipts and list discarded windows."""
    need(arm in CONTROL_RUNS, "powered floor arm")
    discarded = {}
    for sample in samples:
        cycle = sample.get("cycle")
        need(type(cycle) is int and 1 <= cycle <= 40, "powered floor sample cycle")
        opened = expected_open(arm, cycle)
        need(sum(opened) in (3, 4)
             and sample.get("components") == [0] * len(PORTS),
             "powered floor connected three/four-port topology")
        mask = sample.get("portFloorMask")
        need(type(mask) is int and 0 <= mask < 128,
             "missing or invalid seven-window powered floor mask")
        if mask:
            discarded[cycle] = [window + 1 for window in range(7) if mask & (1 << window)]
    return discarded


def validate_transitions(record: dict, final_epoch: int, *, bounded: bool = False) -> list[dict]:
    schedule = BOUNDED_SCHEDULE if bounded else IMMEDIATE_SCHEDULE
    sweeps = INTERIOR_TRANSITION_SWEEPS if bounded else TRANSITION_SWEEPS
    need(record.get("numericalSchedule") == schedule, "selected terminal schedule")
    transitions = record.get("scheduleTransitions")
    need(isinstance(transitions, list) and len(transitions) == 6,
         f"six {schedule} epoch transitions")
    epoch = 1
    for index, transition in enumerate(transitions):
        change = transition.get("change")
        need(transition.get("sweep") == sweeps[index]
             and transition.get("before") == epoch
             and type(transition.get("after")) is int
             and transition["after"] == epoch + int(change != 0)
             and type(change) is int and change >= 0 and not (change & ~3),
             f"{schedule} transition chain")
        epoch = transition["after"]
    need(epoch == final_epoch, "sample/terminal final epoch")
    return transitions


def _group_sets(value, label: str) -> list[set[int]]:
    need(isinstance(value, list), "missing " + label)
    result = []
    for cells in value:
        need(isinstance(cells, list) and cells and all(type(c) is int for c in cells)
             and len(cells) == len(set(cells)), "invalid " + label + " membership")
        result.append(set(cells))
    need(sum(map(len, result)) == len(set.union(*result)) if result else not value,
         "overlapping " + label)
    return result


def validate_groups(direct: dict, arm: str, cycle: int, fixture: IndependentFixture | None = None) -> dict:
    if fixture is not None:
        rooms = fixture.regions
        port_cells = set(fixture.ports.values())
        duct = group_sets(direct.get("ductGroups"), "duct")
        coarse = group_sets(direct.get("coarseGroups"), "coarse")
        need(arm == "R06" and duct == [rooms["ductRoom"], rooms["A"], rooms["B"]],
             "BIndependent exact powered duct support")
        need(coarse[:len(duct)] == duct and rooms["bathroom"] in coarse
             and not any(fixture.vent_cell in g for g in coarse) and direct["mask"][fixture.vent_cell] <= 0
             and all(port_cells.isdisjoint(g) for g in coarse[len(duct):]),
             "BIndependent exact sealed powered coarse support")
        return dict(ductGroupCells=list(map(len, duct)), coarseGroupCells=list(map(len, coarse)),
                    doorOpen=False, unrelatedRoomCells=validate_disjoint_support(direct, fixture))

    door_open = arm == "R05" and transitioned(arm, cycle)
    duct = _group_sets(direct.get("ductGroups"), "duct")
    coarse = _group_sets(direct.get("coarseGroups"), "coarse")
    expected_duct = [DUCT_2, B_ROOM] if door_open else [DUCT_1, DUCT_2, B_ROOM]
    need(duct == expected_duct, "fresh exact powered duct support")
    need(len(coarse) == len(expected_duct) + 2 and coarse[:len(expected_duct)] == expected_duct,
         "fresh powered coarse support order")
    remainder = coarse[len(expected_duct):]
    need(sorted(map(len, remainder)) == [15, ATMOSPHERE_CELLS]
         and BATH in remainder and not any(c in PORTS.values() for g in remainder for c in g),
         "independent atmospheric support")
    return {"ductGroupCells": [len(g) for g in duct],
            "coarseGroupCells": [len(g) for g in coarse],
            "doorOpen": door_open}


def screen_flags(samples: list[dict], trajectory: list[dict]) -> dict:
    """Retain the original 500 Pa diagnostic separately from the 2000 Pa cap."""
    over_500 = [s["cycle"] for s in samples if s["poweredMaxPa"] > 500]
    trajectory_over_500 = sorted({int(row["cycle"]) for row in trajectory
                                  if max(abs(float(row["minGaugePa"])),
                                         abs(float(row["maxGaugePa"]))) > 500})
    return dict(
        sourceEnvelopeWithin2000Pa40Q=all(s["poweredMaxPa"] <= 2000 and s["poweredMaxQ"] <= 40
                                          for s in samples),
        maximumPoweredWorkingPa=max(s["poweredMaxPa"] for s in samples),
        maximumPoweredWorkingQ=max(s["poweredMaxQ"] for s in samples),
        solvesOverOriginal500Pa=over_500,
        trajectoryCyclesOverOriginal500Pa=trajectory_over_500,
    )


def validate_bounded_work(sample: dict, arm: str, cycle: int, ports: dict = PORTS) -> None:
    opened = expected_open(arm, cycle)
    port_rows = len({cell for cell, active in zip(ports.values(), opened, strict=True) if active})
    need(type(sample.get("cycle")) is int and type(sample.get("generation")) is int,
         "bounded powered cycle and generation types")
    interior_sample_work(sample, cycle, bounded=True, port_rows=port_rows)
    need(finite(sample.get("poweredMaxPa"), "poweredMaxPa") == sample["frameMaxPa"]
         and finite(sample.get("poweredMaxQ"), "poweredMaxQ") == sample["frameMaxQ"],
         "bounded powered working maxima disagree with guarded frames")


def inspect_terminal(result: Path, sample: dict, flow_by_cycle: dict,
                     arm: str, *, bounded: bool = False, fixture: IndependentFixture | None = None) -> dict:
    need(arm != FAN_LONG or (bounded and fixture is None), "FanLong terminal requires bounded B v4")
    cycle = sample.get("cycle")
    direct = obj(result / f"b10-direct-terminal-{cycle:04d}.json")
    need(direct.get("schema") == "ao.b10.direct-terminal.v1"
         and direct.get("solve") == cycle and direct.get("generation") == cycle
         and direct.get("width") == direct.get("height") == 250,
         "selected direct terminal identity/generation")
    ports = fixture.ports if fixture is not None else PORTS
    opened = expected_open(arm, cycle)
    need(direct.get("portCells") == list(ports.values()) and direct.get("open") == opened
         and not direct.get("nozzlePumps")
         and "portFloorMask" not in direct
         and direct.get("recordedFlow") == direct.get("exactFlow")
         and direct.get("fPerQ", 0) > 0 and direct.get("paPerUnit", 0) > 0,
         "selected port order/open state and passive affine scales")
    topology = validate_groups(direct, arm, cycle, fixture)
    need(direct["components"] == [0]*4 and direct["order"] == list(range(4)) and
         direct["counts"] == [4] and direct["starts"] == direct["offsets"] == [0]
         and len(direct["packedY"]) == 16, "single connected packed response")
    if bounded:
        port_rows = {p for p, active in zip(direct["portCells"], opened, strict=True) if active}
        support = port_rows.union(*direct["coarseGroups"])
        need(len(support) <= sample["boundedRows"], "bounded terminal support")
    for j, active in enumerate(opened):
        y = direct["packedY"][4*j:4*j+4]
        if not active:
            need(direct["f0"][j] == 0 and not any(y) and not any(direct["packedY"][j::4]),
                 "closed grille must have zero intercept, row and column")
        flow = direct["f0"][j]
        for coefficient, cell in zip(y, direct["portCells"], strict=True):
            flow += coefficient * direct["pressure"][cell]
        need(math.isclose(flow, direct["exactFlow"][j], rel_tol=1e-12, abs_tol=1e-12),
             "terminal affine response")
    transitions = validate_transitions(direct, sample.get("epoch"), bounded=bounded)
    need(len(direct.get("omega", [])) == 250 * 250
         and all(math.isfinite(float(v)) and float(v) > 0 for v in direct["omega"]),
         "selected finite relaxation snapshot")
    need(len(sample.get("ports", [])) == len(ports)
         and {p.get("cell") for p in sample["ports"]} == set(ports.values()),
         "powered selected port coverage")
    by_cell = {p["cell"]: p for p in sample["ports"]}
    flow_report = {}
    for index, (name, cell) in enumerate(ports.items()):
        item = by_cell[cell]
        initial = finite(item.get("initialPa"), name + " initialPa")
        terminal = finite(item.get("terminalPa"), name + " terminalPa")
        exact_q = finite(item.get("exactQ"), name + " exactQ")
        recorded_q = finite(item.get("recordedQ"), name + " recordedQ")
        queued_q = finite(sample["queuedQ"][index], name + " queuedQ")
        direct_initial = direct["pn"][cell] * direct["paPerUnit"]
        direct_terminal = direct["pressure"][cell] * direct["paPerUnit"]
        direct_q = direct["recordedFlow"][index] / direct["fPerQ"]
        synced_tick, synced_q = flow_by_cycle[cycle, cell]
        need(initial == direct_initial and terminal == direct_terminal
             and exact_q == recorded_q == queued_q == direct_q == synced_q
             and synced_tick == sample.get("gameTick"),
             "selected pressure/Record/queue/synchronized flow join " + name)
        need(abs(initial) <= 2000 and abs(terminal) <= 2000 and abs(recorded_q) <= 4,
             "powered working/Record envelope " + name)
        flow_report[name] = dict(cell=cell, initialPa=initial, terminalPa=terminal,
                                 exactQ=exact_q, queuedQ=queued_q,
                                 synchronizedQ=synced_q)

    reference_result = reference(direct, direct, 250, 250, regions=fixture.regions if fixture is not None else None)
    duct_projected = projected(direct, direct["ductGroups"])
    coarse_projected = projected(direct, direct["coarseGroups"])
    need(all(math.isfinite(v) for v in duct_projected + coarse_projected),
         "projected duct/coarse-group residual coverage")
    metric_names = ("control_error_rms_pa", "control_error_max_pa", "control_res_rms_pa",
                    "control_res_max_pa", "control_flow_error_q")
    # The door stays closed on FanRamp. Preserve the B06 gates as well as
    # the four-open R05 limits used for the powered transition comparison.
    if arm == FAN_LONG:
        limits = tuple(VENT_LIMITS[k] for k in metric_names)
    elif arm == RAMP:
        limits = tuple(min(VENT_LIMITS[k], cap) for k, cap in zip(metric_names, REFERENCE_LIMITS["R05"], strict=True))
    else:
        limits = REFERENCE_LIMITS[arm]
    ref_gate = all(math.isfinite(reference_result[k]) and 0 <= reference_result[k] <= limit
                   for k, limit in zip(metric_names, limits))
    projection_gate = (len(duct_projected) == len(direct["ductGroups"])
                       and len(coarse_projected) == len(direct["coarseGroups"])
                       and all(abs(v) <= PROJECTED_LIMIT for v in duct_projected + coarse_projected))
    if fixture is not None:
        topology["disjointBalance"] = disjoint_balance(direct, fixture, coarse_projected)
    return dict(solve=cycle, gameTick=sample["gameTick"], epoch=sample["epoch"],
                ports=flow_report, groups=topology, transitions=transitions,
                independentReference=reference_result, referenceWithinOriginalLimits=ref_gate,
                referenceLimits=dict(zip(metric_names, limits)),
                projectedDuctGroups=duct_projected, projectedCoarseGroups=coarse_projected,
                projectedWithinLimit=projection_gate)


def validate_request(root: Path, launch: dict, run: dict, trace: dict, arm: str, *, bounded: bool = False,
                     save_sha256: str | None = None) -> IndependentFixture | None:
    result = root / "result"
    schedule = BOUNDED_SCHEDULE if bounded else IMMEDIATE_SCHEDULE
    need(arm in (POWERED_TRANSITIONS if bounded else CONTROL_RUNS), "powered arm")
    independent = save_sha256 is not None
    need(not independent or (bounded and arm == "R06"), "BIndependent requires the bounded R06 arm")
    if R07_REPLACE in (launch.get("b10Delivery"), run.get("b10Delivery")):
        need(launch.get("b10Delivery") == run.get("b10Delivery") == R07_REPLACE
             and bounded and arm == "R07" and not independent, "R07Replace requires bounded R07 on B v4")
        need(launch.get("b10MapOwner") == run.get("b10MapOwner") == "FullFan"
             and len(trace.get("samples", [])) == 40
             and all(sample.get("mapOwner") == "FullFan" for sample in trace["samples"]),
             "R07Replace requires FullFan on every launch")
        need(not any(receipt.get(key) for receipt in (launch, run) for key in (
            "b10Save", "b10Resume", "checkpointSource", "b10FrameClock", "b10FrameSpeed", "b10PauseCollector",
            "b10ElapsedVent", "b07bPacing", "b09Tracer", "b10MapFault",
        )) and not any((root / path).exists() for path in (
            "b10-checkpoint.txt", "b10-reloaded.txt", "Saves/ao-b10-checkpoint.rws",
        )), "R07Replace requires ordinary checkpoint-free operation")
        need((result / "b10-replaced-grille.csv").is_file() and not (result / "b10-retired-grille.csv").exists(),
             "R07Replace requires a replacement receipt without a retired-grille receipt")
        need(save_digest(root / "Saves/ao-regression-base.rws") == SAVE, "R07Replace pinned B v4 replay save bytes")
    for key, value in {
        "operation": "run", "fixture": INDEPENDENT_NAME if independent else "B", "scenario": "Default", "solver": "RhsOnly",
        "profile": "Off", "gameVersion": "1.7.5028 rev893", "geometryVersion": 5 if independent else 4,
        "warmup": 0, "measure": 40, "roomWidth": 12, "roomHeight": 12,
        "corridorLength": 9, "corridorWidth": 1, "matrixTrace": False,
        "b10CycleFault": "OrdinaryDirectFan", "b10Schedule": schedule,
        "fanSchedule": ARMS[RAMP][1] if arm == RAMP else "0:100", "ventSchedule": "0:0",
        "doorSchedule": DOOR_SCHEDULE[arm], "grillePort": GRILLE_PORT[arm],
        "grilleSchedule": GRILLE_SCHEDULE[arm], "ductSchedule": "0:1",
    }.items():
        need(launch.get(key) == value, "powered launch " + key)
    need(launch.get("ductPressurePa") == 200
         and launch.get("lobePressureDifferencePa") == 200, "nominal powered seeds")
    if not independent:
        need(launch.get("baseSaveSha256", "").upper() == SAVE, "pinned B-v4 prepared save")
    need(isinstance(launch.get("revision"), str) and bool(launch["revision"])
         and isinstance(launch.get("assemblyMvid"), str) and bool(launch["assemblyMvid"])
         and isinstance(launch.get("assemblySha256"), str)
         and len(launch["assemblySha256"]) == 64
         and all(c in "0123456789abcdefABCDEF" for c in launch["assemblySha256"]),
         "source revision and loaded assembly identity")
    need("portFloorMask" not in launch
         and not launch.get("b10PortFloor")
         and not any(launch.get(key) for key in (
        "b05Affine", "b06VentAffine", "b06Projection", "b06R10ControlRows", "b07bPacing",
        "b07bAccounting", "b10ImmediateFault", "b10StagedNoCoarse", "temporalProbe",
    )), "unexpected powered launch option")
    completed = run.get("status") == "completed"
    n = run.get("measurementCompleted")
    need(run.get("schema") == "ao.regression-window.v1"
         and (completed and n == 40 and run.get("reason") == "target_reached"
              or not bounded and not completed and arm == "R06" and run.get("status") == "aborted"
              and run.get("reason") == "ordinary_quarantined" and n == 18)
         and run.get("scenario") == "Default"
         and run.get("solver") == "RhsOnly" and run.get("profile") == "Off"
         and run.get("measurementTarget") == 40 and type(n) is int and 0 < n <= 40
         and run.get("warmupTarget") == run.get("warmupCompleted") == 0
         and run.get("pressureIterations") == 24 and run.get("b10DirectAffine") is True
         and run.get("b10Schedule") == schedule and not run.get("jacobiConfigured"),
         "completed bounded powered run" if bounded else "completed Immediate powered run or authorized R06 prefix rejection")
    need(launch.get("assemblyMvid", "").lower() == run.get("assemblyMvid", "").lower()
         and trace.get("schema") == "ao.b10.independent-dispatch.v1"
         and trace.get("completedSolves") == n and len(trace.get("samples", [])) == n,
         "powered run identity/coverage")
    if bounded:
        loaded = UUID(launch["assemblyMvid"])
        need(launch.get("schema") == "ao.regression-launch.v1" and launch.get("runInBackground") is True
             and loaded.int != 0 and loaded == UUID(read(root / "isolated-ready.txt").strip()),
             "bounded launcher and loaded assembly identity")
        need(type(run.get("mapId")) is int and type(run.get("endTick")) is int and run["endTick"] > 6
             and run.get("armTick") == 1 and run.get("startTick") == run.get("intervalTicks") == 6
             and trace.get("startGameTick") == run["startTick"] and trace.get("exportGameTick") == run.get("endTick")
             and trace.get("mapId") == run.get("mapId"), "bounded ordinary run clocks")
        for receipt in (launch, run):
            need(not any(receipt.get(k) for k in ("b10MicIntervalGate", "b10MicTimingOnly", "speedProbe", "completedMist",
                                                "b10PortFloor", "portFloorMask", "temporalProbe")),
                 "unexpected bounded clock or floor option")
    independent_fixture = None
    if independent:
        need(type(launch.get("repeatIndex")) is int and launch["repeatIndex"] == 1
             and run.get("jacobiConfigured") is False, "BIndependent repeat and solver identity")
        independent_fixture = validate_independent_fixture(root, launch, run, save_sha256)
    else:
        fixture = obj(result / "fixture.json")
        need(fixture.get("geometryVersion") == 4 and fixture.get("fixture") == "B"
             and fixture.get("roomGaugePa") == fixture.get("lobePressureDifferencePa") == 200,
             "actual powered B-v4 fixture")
    if completed:
        nominal = dict(line.split("=", 1) for line in read(result / "b10-ordinary-nominal.txt").splitlines())
        need(nominal == {"schema": "ao.b10.ordinary-nominal.v1", "collections": "40",
                         "pendingGas": "False", "localConsumed": "True", "gasConsumed": "True",
                         "failure": "False"}, "ordinary queue/drain completion")
        need(not list(result.glob("b10-port-block-rejected-*.csv")), "unexpected port-block rejection")
    else:
        validate_expected_r06_prefix_failure(root, run, trace)
    return independent_fixture


def validate_expected_r06_prefix_failure(root: Path, run: dict, trace: dict) -> None:
    result = root / "result"
    fault = dict(line.split("=", 1) for line in read(result / "b10-ordinary-fault.txt").splitlines())
    need(run.get("measurementCompleted") == 18 and run.get("endTick") == 402
         and trace.get("exportGameTick") == 402
         and fault.get("schema") == "ao.b10.ordinary-fault.v1"
         and fault.get("fault") == "None" and fault.get("ordinaryScheduler") == "True"
         and fault.get("paced") == "False"
         and all(fault.get(k) == "True" for k in
                 ("settled", "paused", "saveEntryRejected", "reentryBlocked", "workerCause"))
         and fault.get("completedSteps") == fault.get("observedSteps") == "18"
         and fault.get("launchTick") == "390" and fault.get("lastSyncTick") == "372"
         and fault.get("pendingGas") == "False" and fault.get("localTask") == "Faulted"
         and fault.get("patchTask") == fault.get("gasTask") == "null",
         "contained R06 completed-prefix failure record")
    failure = read(result / "failure.txt")
    need("stage=ordinary_collection" in failure and "gameTick=402" in failure
         and "completedSteps=18" in failure and "observedSteps=18" in failure
         and "GuardedPortBlock: uncertified stored block energy" in failure,
         "expected strict positive port energy rejection")
    rejected_files = list(result.glob("b10-port-block-rejected-*.csv"))
    need([p.name for p in rejected_files] == ["b10-port-block-rejected-0019.csv"],
         "single R06 rejected block receipt")
    witness = exact_store(rejected_files[0])
    need(witness["positive"] and witness["generation"] == 19 and witness["sweep"] == 1
         and witness["window"] == 5 and witness["epoch"] == 1,
         "exact positive R06 rejected block witness")


def inspect_ramp(fans: dict, samples: list[dict], warm_interval: bool = False) -> list[dict]:
    """Reconstruct DuctNetwork spin and fan readouts from each accepted step."""
    need([s["cycle"] for s in samples] == list(range(1, 41)), "FanRamp cycle order")
    checkpoints = []
    spin = 0.0
    for sample in samples:
        cycle = sample["cycle"]
        fan = fans[cycle]
        command = (0, 10, 50, 100, 0)[(cycle - 1) // 8]
        speed = finite(fan["sampledSpeed"], "sampledSpeed")
        dt = finite(sample["queueDt"], "queueDt")
        need(int(fan["commandPercent"]) == command and speed == f32(command / 100)
             and dt == f32(.4 if warm_interval and cycle>1 else .2), "FanRamp command and step")
        spin += (speed - spin) * (1 - math.exp(-dt / 2))
        actual = finite(fan["spinFraction"], "spinFraction")
        need(math.isclose(actual, spin, rel_tol=1e-12), "FanRamp spin recurrence")
        flow = finite(fan["fanFlowM3s"], "fanFlowM3s")
        chain = finite(fan["chainStandardFlow"], "chainStandardFlow")
        head = finite(fan["fanHeadPa"], "fanHeadPa")
        watts = finite(fan["fanWatts"], "fanWatts")
        if spin == 0:
            need(flow == head == watts == 0, "FanRamp initial rest")
        else:
            # Readouts are rounded independently to binary32 at publication.
            expected_head = max(0.0, 300 * spin * (spin - flow / 1.5))
            expected_watts = 10 + max(0.0, expected_head * flow) / 0.4
            need(head >= 0 and math.isclose(head, expected_head, rel_tol=3e-7, abs_tol=1e-6)
                 and math.isclose(watts, expected_watts, rel_tol=3e-7), "FanRamp head and watts")
        if cycle in RAMP_SELECTED:
            checkpoints.append(dict(cycle=cycle, commandPercent=command, spin=actual, headPa=head,
                                    watts=watts, fanFlowM3s=flow, chainStandardFlow=chain))
    return checkpoints


def validate_independent_vent_rows(vent_rows: list[dict], clocks: dict, region_sizes: dict) -> None:
    need([int(row["cycle"]) for row in vent_rows] == list(range(len(clocks))),
         "BIndependent vent cycle coverage")
    for row in vent_rows:
        cycle = int(row["cycle"])
        need(int(row["gameTick"]) == clocks[cycle]
             and row["commandOpen"] == row["actualOpen"] == "0"
             and int(row["portCells"]) == region_sizes["B"]
             and int(row["bathroomCells"]) == region_sizes["bathroom"]
             and int(row["aggregateCount"]) == 2
             and all(finite(row[k], k) == 0 for k in ("speedLimitMps", "ventGaugePa", "ventWindMps")),
             "BIndependent sealed vent observation")


def validate_map_edit_owner(result: Path, launch: dict, run: dict, samples: list[dict], *, label: str) -> None:
    need(launch.get("b10MapOwner") == run.get("b10MapOwner") == "FullFan" and len(samples) == 40
         and all(sample.get("mapOwner") == "FullFan" for sample in samples), f"{label} requires FullFan on every launch")
    conflicts = ("b10Save", "b10Resume", "checkpointSource", "b10PartialDelivery",
                 "b10FrameClock", "b10FrameSpeed", "speedProbe", "b10MicIntervalGate", "b10MicTimingOnly",
                 "b10PauseCollector", "b10ElapsedVent", "b07bPacing", "b10Delivery", "b09Tracer", "b10MapFault")
    need(not any(receipt.get(key) for receipt in (launch, run) for key in conflicts)
         and not any((result / name).exists() for name in ("b10-frames.csv", "b10-due.csv", "b10-clock-cycles.csv"))
         and not list(result.glob("b10-delivery-*.csv"))
         and not (result.parent / "b10-checkpoint.txt").exists(), f"{label} requires ordinary checkpoint-free operation")


def validate_map_door(result: Path, launch: dict, run: dict, samples: list[dict], admission: list[list[str]]) -> list[dict]:
    validate_map_edit_owner(result, launch, run, samples, label="map door")
    markers = [dict(completed=completed, tick=int(admission[2*completed][0]), open=opened, dirty=1)
               for completed, opened in ((10, 1), (30, 0))]
    expected = [["completed", "tick", "open", "dirty"], *[list(map(str, marker.values())) for marker in markers]]
    with (result / "b10-map-door.csv").open(encoding="utf-8-sig", newline="") as stream:
        need(list(csv.reader(stream, strict=True)) == expected, "vanilla door invalidations at launches 11 and 31")
    return markers


def validate_map_grille(result: Path, launch: dict, run: dict, samples: list[dict], admission: list[list[str]],
                        topology: dict[int, dict], by_flow: dict) -> list[dict]:
    validate_map_edit_owner(result, launch, run, samples, label="map grille")
    need(save_digest(result.parent / "Saves/ao-regression-base.rws") == SAVE, "map grille pinned B v4 replay save bytes")
    port = PORTS["insideA"]
    expected = [(cycle, int(admission[2*(cycle-1)][0]), MAP_GRILLE_ID, port, sampled, live, 1)
                for cycle, sampled, live in ((10, 1, 0), (30, 0, 1))]
    with (result / "b10-inflight-grille.csv").open(encoding="utf-8-sig", newline="") as stream:
        table = list(csv.reader(stream, strict=True))
    need(table == [list(MAP_GRILLE_HEADER), *[list(map(str, row)) for row in expected]],
         "in-flight edits at actual launches 10 and 30 on the original insideA grille with an incomplete worker")
    markers = []
    for row in expected:
        cycle, _, _, _, sampled, live, _ = row
        need(int(topology[cycle]["grilleOpen"]) == sampled and int(topology[cycle+1]["grilleOpen"]) == live,
             "in-flight insideA edit preserves the sampled opening and changes the next launch")
        sampled_q, next_q = by_flow[cycle, port][1], by_flow[cycle+1, port][1]
        need((sampled_q if not sampled else next_q) == 0, "closed insideA grille has exact zero flow")
        markers.append(dict(zip(MAP_GRILLE_HEADER, row, strict=True), sampledQ=sampled_q,
                            followingCycle=cycle+1, followingQ=next_q))
    return markers


def inspect(root: Path, arm: str, powered_floor: bool = False, *, warm_interval: bool = False,
            bounded: bool = False, independent: bool = False, save_sha256: str | None = None,
            map_door: bool = False, map_grille: bool = False) -> dict:
    need(not bounded or (arm in POWERED_TRANSITIONS and not powered_floor and not warm_interval),
         "bounded powered mode requires R05-R07 without floor retention or a clock trial")
    need(not independent or (bounded and arm == "R06"), "BIndependent requires the bounded R06 arm")
    need(independent == (save_sha256 is not None), "--independent and --save-sha256 must be supplied together")
    need(not map_door or (bounded and arm == "R05"), "--map-door requires bounded R05")
    need(not map_grille or (bounded and arm == "R06" and not independent and not map_door),
         "--map-grille requires bounded R06 on B v4")
    need(arm != RAMP or powered_floor, "FanRamp requires powered floor receipts")
    result = root / "result"
    need((result / "b10-map-door.csv").is_file() == map_door, "map door receipt requires explicit --map-door")
    if arm == "R06":
        need((result / "b10-inflight-grille.csv").is_file() == map_grille,
             "R06 in-flight grille receipt requires explicit --map-grille")
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    trace = obj(result / "evidence.json")
    tracer = launch.get("b10Delivery")
    need(tracer == run.get("b10Delivery") and (tracer is None or
         tracer in ("R07Bridge", "R07Release", R07_REPLACE)
         and bounded and arm == "R07" and not independent), "unexpected tracer arm")
    fixture = validate_request(root, launch, run, trace, arm, bounded=bounded, save_sha256=save_sha256)
    ports = fixture.ports if fixture is not None else PORTS
    port_by_cell = {cell: name for name, cell in ports.items()}
    region_sizes = ({name: len(cells) for name, cells in fixture.regions.items()} if fixture is not None
                    else {"ductRoom": 35, "A": 35, "B": 15, "bathroom": 15})
    samples = trace["samples"]
    timing_only = run["assemblyMvid"].lower() == "25db1647-fa51-4bcc-9f3a-ee2080a71272"
    if timing_only:
        need(warm_interval and arm == RAMP and
             launch["assemblySha256"].upper() == "F95F903C6B59B24BD00A37D8A8BD8CCD01219477FB856E05C9534FA2EF0EC4CD"
             and sorted(p.name for p in result.glob("b10-direct-terminal-*.json")) == ["b10-direct-terminal-0040.json"],
             "timing-only endpoint")
    need(not warm_interval or timing_only or (arm == RAMP and run["assemblyMvid"].lower() in
         ("46d47456-29f1-4e3a-92a6-7e6998ece8fb", "e7441bb1-aea8-44a0-9103-0e06cebc7c1a")), "warm interval probe identity")
    n = run["measurementCompleted"]
    prefix_failure = run["status"] == "aborted"
    admission = [line.split(",") for line in read(result / "b10-production-topology.csv").splitlines()]
    need(len(admission) == 2*(n+int(prefix_failure)) and
         all(r[1:] == [("registry","graph")[i%2], "AffineCandidate", "FanCandidate"]
             and r[0] == admission[i-i%2][0] for i,r in enumerate(admission)), "powered admission")
    # A completed worker can be collected just before a new launch in the same tick.
    need(all(int(admission[2*i][0]) < sample["gameTick"] and
             (i == 0 or int(admission[2*i][0]) >= samples[i-1]["gameTick"])
             for i,sample in enumerate(samples)), "powered launch and synchronization")
    door_invalidations = validate_map_door(result, launch, run, samples, admission) if map_door else None
    selected_ordinals = (1, 10, 11) if prefix_failure else (RAMP_SELECTED if arm == RAMP else SELECTED)
    if timing_only:
        selected_ordinals = (40,)
    selected = [s for s in samples if s.get("cycle") in selected_ordinals]
    need([s.get("cycle") for s in selected] == list(selected_ordinals), "selected checkpoint coverage")
    if bounded:
        need({p.name for p in result.glob("b10-direct-terminal-*.json")} ==
             {f"b10-direct-terminal-{cycle:04d}.json" for cycle in selected_ordinals}, "bounded terminal file coverage")
    flow_rows = rows(result / "flows.csv")
    trajectory = rows(result / "trajectory.csv")
    topology_rows = rows(result / "topology.csv")
    fan_rows = rows(result / "fan.csv")
    need(len(flow_rows) == len(ports) * (n + 1) and len(trajectory) == len(region_sizes) * (n + 1)
         and len(topology_rows) == len(fan_rows) == n + 1,
         "completed-prefix observations plus initial state")

    clocks = {0: int(trajectory[0]["gameTick"])}
    need(len({int(r["gameTick"]) for r in trajectory if r["cycle"] == "0"}) == 1,
         "initial observation clock")
    by_flow = {}
    for row in flow_rows:
        cycle, cell = int(row["cycle"]), int(row["z"]) * 250 + int(row["x"])
        need(cycle in range(n + 1) and row["port"] == port_by_cell.get(cell, "")
             and (cycle, cell) not in by_flow, "flow port identity/uniqueness")
        by_flow[cycle, cell] = (int(row["gameTick"]), finite(row["standardVolumeFlow"], "standardVolumeFlow"))
    need(set(by_flow) == {(cycle, cell) for cycle in range(n + 1) for cell in port_by_cell},
         "complete synchronized port flows")

    for ordinal, sample in enumerate(samples, 1):
        cycle = sample.get("cycle")
        if bounded:
            validate_bounded_work(sample, arm, ordinal, ports)
        else:
            need(type(cycle) is int and 1 <= cycle <= 40 and sample.get("path") == "CoupledRhsSor"
                 and sample.get("numericalSchedule") == IMMEDIATE_SCHEDULE and sample.get("sweeps") == 7,
                 "Immediate cycle/schedule")
        need(sample.get("generation") == cycle and sample.get("components") == [0, 0, 0, 0]
             and ("portFloorMask" in sample if powered_floor else "portFloorMask" not in sample),
             "fresh single-component generation and floor mode")
        clocks[cycle] = sample.get("gameTick")
        need(sample.get("seedPolicy") == "WorkingOnly"
             and 0 <= finite(sample.get("rawPa"), "rawPa") <= 2000
             and 0 <= finite(sample.get("storedPa"), "storedPa") <= 2000
             and 0 <= finite(sample.get("rawQ"), "rawQ") <= 40
             and 0 <= finite(sample.get("storedQ"), "storedQ") <= 40,
             "B-v4 working seed envelope")
        need(0 <= finite(sample.get("poweredMaxPa"), "poweredMaxPa") <= 2000
             and 0 <= finite(sample.get("poweredMaxQ"), "poweredMaxQ") <= 40,
             "powered working maxima")
        if not bounded:
            for key in WORK:
                need(type(sample.get(key)) is int and sample[key] >= 0, "work counter " + key)
            need(1 <= sample["factorBuilds"] <= 7 and sample["krylovSteps"] <= 36
                 and 0 <= sample.get("coarseSkips", 0) <= 3 and type(sample.get("epoch")) is int,
                 "bounded Immediate work receipt")
        for key in ("solveMs", "solveToSyncMs"):
            need(finite(sample.get(key), key) >= 0, "nonnegative " + key)
        need(type(sample.get("gc0")) is int and sample["gc0"] >= 0, "GC0 collection count")
        need(len(sample.get("ports", [])) == 4
             and {p["cell"] for p in sample["ports"]} == set(port_by_cell)
             and (not independent or [p["cell"] for p in sample["ports"]] == list(ports.values())),
             "four distinct powered sampled ports")
        need(isinstance(sample.get("queuedQ"), list) and len(sample["queuedQ"]) == 4
             and finite(sample.get("queueDt"), "queueDt") > 0
             and type(sample.get("queueSubsteps")) is int and sample["queueSubsteps"] > 0,
             "queued flow/dt/substeps telemetry")
        queued_by_cell = dict(zip((p["cell"] for p in sample["ports"]), sample["queuedQ"]))
        for item in sample["ports"]:
            cell = item.get("cell")
            need(cell in port_by_cell and item.get("exactQ") == item.get("recordedQ")
                 == queued_by_cell[cell]
                 == by_flow[cycle, cell][1] and abs(item["recordedQ"]) <= 4,
                 "Record, queue and synchronized flow envelope")
            finite(queued_by_cell[cell], "queuedQ")
            port_index = list(ports.values()).index(cell)
            if expected_open(arm, cycle)[port_index] == 0:
                need(item["exactQ"] == item["recordedQ"] == queued_by_cell[cell] == 0,
                     "closed grille has exactly zero Record/queued flow")
    need(set(clocks) == set(range(n + 1)), "complete solve clocks")
    floor_discards = powered_floor_discards(samples, arm) if powered_floor else None

    traj_by_key = {}
    for row in trajectory:
        cycle = int(row["cycle"])
        need(cycle in clocks and row["region"] in region_sizes
             and int(row["cells"]) == region_sizes[row["region"]]
             and int(row["gameTick"]) == clocks[cycle], "trajectory region/cycle clock")
        for field in ("meanGaugePa", "minGaugePa", "maxGaugePa", "minTempC", "maxTempC", "maxWindMps"):
            finite(row[field], field)
        need(finite(row["minGaugePa"], "minGaugePa") <= finite(row["meanGaugePa"], "meanGaugePa")
             <= finite(row["maxGaugePa"], "maxGaugePa"), "trajectory gauge extrema")
        traj_by_key[cycle, row["region"]] = row
    need(set(traj_by_key) == {(c, r) for c in range(n + 1) for r in region_sizes},
         "complete room trajectory")

    if independent:
        validate_independent_vent_rows(rows(result / "vent.csv"), clocks, region_sizes)

    topology_by_cycle = {int(row["cycle"]): row for row in topology_rows}
    fan_by_cycle = {int(row["cycle"]): row for row in fan_rows}
    need(set(topology_by_cycle) == set(fan_by_cycle) == set(range(n + 1)), "topology/fan cycle coverage")
    saw_powered_head = False
    for cycle in range(n + 1):
        changed = transitioned(arm, cycle)
        top = topology_by_cycle[cycle]
        need(int(top["gameTick"]) == clocks[cycle]
             and int(top["doorOpen"]) == int(arm == "R05" and changed)
             and int(top["roomSealed"]) == int(not (arm == "R05" and changed))
             and top["grillePort"] == GRILLE_PORT[arm]
             and int(top["grilleOpen"]) == int(not (arm in ("R06", "R07") and changed))
             and int(top["ductConnected"]) == 1 and int(top["ductNodes"]) == (65 if independent else 42)
             and int(top["ductComponents"]) == 1
             and all(int(top[p + "Component"]) == 0 for p in ports)
             and (not independent or int(top["roomCells"]) == region_sizes["ductRoom"]),
             "powered door/grille transition and connected duct topology")
        fan = fan_by_cycle[cycle]
        need(int(fan["gameTick"]) == clocks[cycle], "fan clock")
        head = finite(fan["fanHeadPa"], "fanHeadPa")
        watts = finite(fan["fanWatts"], "fanWatts")
        if cycle == 0:
            need(int(fan["commandPercent"]) == 0
                 and all(finite(fan[k], k) == 0 for k in
                         ("sampledSpeed", "spinFraction", "fanHeadPa", "fanWatts")),
                 "initial unpowered fan state")
        elif arm != RAMP:
            need(int(fan["commandPercent"]) == 100
                 and finite(fan["sampledSpeed"], "sampledSpeed") > 0
                 and 0 < finite(fan["spinFraction"], "spinFraction") <= 1
                 and head >= 0 and watts > 0, "powered fan command/state")
            saw_powered_head = saw_powered_head or head > 0
    if arm == RAMP:
        need(run["intervalTicks"] == 6, "FanRamp initial clock")
        checkpoints = inspect_ramp(fan_by_cycle, samples, warm_interval)
    else:
        need(saw_powered_head, "nonzero powered fan head witness")

    for cycle, sample in zip(range(1, n + 1), samples):
        need(all(by_flow[cycle, cell][0] == sample["gameTick"] for cell in ports.values()),
             "flow/dispatch synchronization")
    grille_edits = (validate_map_grille(result, launch, run, samples, admission, topology_by_cycle, by_flow)
                    if map_grille else None)
    references = [inspect_terminal(result, sample, by_flow, arm, bounded=bounded, fixture=fixture)
                  for sample in selected]
    need(all(item["referenceWithinOriginalLimits"] and item["projectedWithinLimit"]
             for item in references), "original selected independent-reference/projected gates")

    metrics = dict(
        maxGaugePa=max(max(abs(float(row[k])) for k in ("minGaugePa", "maxGaugePa")) for row in trajectory),
        maxWindMps=max(float(row["maxWindMps"]) for row in trajectory),
        minTempC=min(float(row["minTempC"]) for row in trajectory),
        maxTempC=max(float(row["maxTempC"]) for row in trajectory),
        maxGrilleQ=max(abs(q) for _, q in by_flow.values()),
    )
    limits = PHYSICAL_LIMITS.copy() if arm == RAMP else dict(zip(metrics, LIMITS[arm], strict=True))
    physical_pass = all((metrics[k] >= limit if k == "minTempC" else metrics[k] <= limit)
                        for k, limit in limits.items())
    flags = screen_flags(samples, trajectory)
    totals = (*INTERIOR_WORK, *BOUNDED_TOTALS) if bounded else WORK
    work = {key: sum(s[key] for s in samples) for key in totals}
    solve_ms = [finite(s["solveMs"], "solveMs") for s in samples]
    sync_ms = [finite(s["solveToSyncMs"], "solveToSyncMs") for s in samples]
    report = dict(
        arm=arm, historicalControlRun=CONTROL_RUNS[arm], fixture=launch["fixture"], geometryVersion=launch["geometryVersion"],
        baseSaveSha256=launch["baseSaveSha256"], assemblyMvid=run["assemblyMvid"],
        revision=launch.get("revision"), numericalSchedule=BOUNDED_SCHEDULE if bounded else IMMEDIATE_SCHEDULE, cycles=n,
        doorSchedule=launch["doorSchedule"], grillePort=launch["grillePort"],
        grilleSchedule=launch["grilleSchedule"], selectedReferences=references,
        work=dict(totals=work, solveMs=dict(total=sum(solve_ms), median=statistics.median(solve_ms),
                                            maximum=max(solve_ms)),
                  solveToSyncMs=dict(total=sum(sync_ms), median=statistics.median(sync_ms),
                                     maximum=max(sync_ms))),
        physicalScreen=dict(withinOriginalScreen=physical_pass, metrics=metrics, limits=limits),
        pressureScreens=flags,
        executionDisposition="HOLD_CONTAINED_ENERGY_REJECTION" if prefix_failure else "COMPLETED",
        numericalDisposition=("PASS_BOUNDED_PREFIX_REFERENCE_AND_PROJECTED_GROUPS" if prefix_failure
                              else "PASS_BOUNDED_SELECTED_REFERENCE_AND_PROJECTED_GROUPS"),
        physicalDisposition=("NOT_FULL_WINDOW_PREFIX_ONLY" if prefix_failure else
                             "PASS_ORIGINAL_B04_SCREEN" if physical_pass else "HOLD_ORIGINAL_B04_SCREEN"),
    )
    if tracer:
        report["b10Delivery"] = tracer
        report["physicalScreen"]["diagnosticOnly"] = True
        report["physicalDisposition"] = "DIAGNOSTIC_B04_SCREEN_TRACER"
    if map_door:
        report.update(mapOwner="FullFan", mapDoorInvalidations=door_invalidations)
    if map_grille:
        report.update(mapOwner="FullFan", inflightGrille=grille_edits)
    if independent:
        report["fixtureOrigin"] = fixture.origin
        report["sameLayoutControl"] = False
        report["physicalScreen"]["diagnosticOnly"] = True
        report["physicalDisposition"] = "DIAGNOSTIC_B04_SCREEN_DIFFERENT_LAYOUT"
    if arm == RAMP:
        if timing_only:
            report["numericalDisposition"] = "TIMING_ONLY_ONE_ENDPOINT"
        report["intervalTicks"] = [6, 12] if warm_interval else [6]
        report["fanCheckpoints"] = checkpoints
        report["physicalDisposition"] = "PASS_ORIGINAL_B06_SCREEN" if physical_pass else "HOLD_ORIGINAL_B06_SCREEN"
    report["queuedVolume"] = dict(
        signedByCell={cell: math.fsum(p["recordedQ"] * s["queueDt"] for s in samples
                                      for p in s["ports"] if p["cell"] == cell)
                      for cell in ports.values()},
        maxAbsNetPerCycle=max(abs(math.fsum(q * s["queueDt"] for q in s["queuedQ"]))
                              for s in samples),
    )
    if powered_floor:
        report["poweredFloorDiscards"] = floor_discards
    if bounded:
        ticks = [clocks[cycle] for cycle in range(n+1)]
        need(ticks[0] == run["armTick"] and ticks[-1] == run["endTick"] and
             all(a < b for a, b in zip(ticks, ticks[1:])), "bounded synchronization clock order")
        need(all(isinstance(s.get("micTiming"), dict) and "intervalGate" not in s["micTiming"] for s in samples),
             "bounded ordinary timing receipts")
        gaps = launch_intervals(admission, ticks[1:], False)
        registrations = registration_evidence(gaps, ticks, run, True)
        report["assemblySha256"] = launch["assemblySha256"]
        report["clock"] = registrations
        report["work"].update(
            boundedDistributions={k: distribution([s[k] for s in samples]) for k in BOUNDED_WORK},
            perCycle=[{k: s[k] for k in ("cycle", "epoch", "frameMaxPa", "frameMaxQ", *INTERIOR_WORK, *BOUNDED_WORK)}
                      for s in samples],
            retainedCosts=cost_evidence(samples, True),
            micTiming=mic_timing_evidence(samples, registrations, run, required=True),
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("arm", choices=tuple(CONTROL_RUNS))
    parser.add_argument("--output", type=Path, required=True)
    solver = parser.add_mutually_exclusive_group()
    solver.add_argument("--powered-floor", action="store_true",
                        help="require and report the opt-in seven-window powered port-floor receipt")
    solver.add_argument("--bounded", action="store_true",
                        help="require BoundedInterior with the direct factor on each R05-R07 solve")
    map_edit = parser.add_mutually_exclusive_group()
    map_edit.add_argument("--map-door", action="store_true", help="require FullFan and vanilla R05 door invalidations")
    map_edit.add_argument("--map-grille", action="store_true", help="require FullFan and R06 in-flight insideA grille edits")
    parser.add_argument("--independent", action="store_true", help="require the BIndependent v5 bounded R06 replay")
    parser.add_argument("--save-sha256", help="pinned SHA-256 of the prepared BIndependent v5 save")
    args = parser.parse_args()
    report = inspect(args.root, args.arm, powered_floor=args.powered_floor, bounded=args.bounded,
                     independent=args.independent, save_sha256=args.save_sha256, map_door=args.map_door,
                     map_grille=args.map_grille)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["arm"], report["numericalDisposition"], report["physicalDisposition"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
