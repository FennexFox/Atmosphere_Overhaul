"""Inspect one ordinary BoundedInterior R14-C cycle against the pinned 244 capture."""

import argparse
import json
import math
from pathlib import Path
import re
from uuid import UUID

import numpy as np
from scipy.sparse.linalg import spsolve

from audit_b10_bounded_stiff_full import REGION_PA, TERMINAL_Q, WORK_PA, WORK_Q, load_control
from audit_b10_frame_clock import validate_speed_request
from audit_b10_general_convergence import assemble
from audit_b10_vent_clocks import launch_intervals
from inspect_b10_cycle_fault import need, obj, read, rows
from inspect_b10_immediate_powered import validate_transitions
from inspect_b10_immediate_vent import BATH, B_ROOM, DUCT_1, DUCT_2, PORTS, SAVE, finite, validate_groups, vent_faces
from inspect_b10_independent_fixture import save_digest
from inspect_b10_interior_vent import BOUNDED_SCHEDULE, GATE_SOLVER_DT, cost_evidence, key_values
from inspect_b10_interior_vent import mic_timing_evidence, registration_evidence, sample_work
from inspect_b10_speed import expect, observations


CONTROLS = {
    1: ("20261214_004122_456_3f6767289da3400295a418fda5bee731",
        "6a36d34d64031d4dd33a33e1b02407efae25c43ba8334944fd669b6fbc06c7b7", .0445005),
    128: ("20261214_004425_379_3bc776264b954416b758e1f7a70c45bd",
          "e9a6c0042e3c98342817f8da0fda6cd7bbaa5d69e40afccbe12f613acfa82956", 5.696066),
}
REGIONS = dict(ductRoom=DUCT_1, A=DUCT_2, B=B_ROOM, bathroom=BATH)
GRID_KEYS = ("mask", "x", "z", "alpha", "beta", "pn", "rhs")
MAP_SIZE = 250
ACTIVE_ROWS = 58047
WIND_LIMIT = .2


def validate_request(root, launch, run, *, mvid=None, sha256=None):
    validate_speed_request(launch, run, "Normal")
    expect(launch, dict(schema="ao.regression-launch.v1", operation="run", fixture="B", scenario="Default",
                        solver="RhsOnly", profile="Off", gameVersion="1.7.5028 rev893", geometryVersion=4,
                        roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1, warmup=0, measure=1,
                        repeatIndex=1, loadMethod="ExplicitGameDataSaveLoader", runInBackground=True,
                        matrixTrace=False, b10CycleFault="OrdinaryDirectFan", b10Schedule=BOUNDED_SCHEDULE,
                        ductPressurePa=1, lobePressureDifferencePa=1, fanSchedule="0:0", ventSchedule="0:0",
                        doorSchedule="0:0", grillePort="insideA", grilleSchedule="0:1", ductSchedule="0:1"), "launcher")
    expect(run, dict(schema="ao.regression-window.v1", status="completed", reason="target_reached", scenario="Default",
                     solver="RhsOnly", profile="Off", warmupTarget=0, warmupCompleted=0, measurementTarget=1,
                     measurementCompleted=1, pressureIterations=24, jacobiConfigured=False, temporalProbe=False,
                     mapId=0, armTick=1, startTick=6, intervalTicks=6, b10DirectAffine=True,
                     b10Schedule=BOUNDED_SCHEDULE), "run")
    divisor = launch.get("stiffnessDivisor")
    for receipt in (launch, run):
        need(type(receipt.get("stiffnessDivisor")) is int and receipt["stiffnessDivisor"] == divisor in CONTROLS
             and receipt.get("b10BoundedR14") is True, "explicit ordinary bounded R14-C marker and divisor")
        need(not any(receipt.get(key) for key in (
            "b10StiffCapture", "guardedPortBlock", "b10FrameClock", "b10MicTimingOnly", "b10MicIntervalGate",
            "b10PauseCollector", "b10ImmediateFault", "b10StagedNoCoarse", "b10MapOwner", "b10ElapsedVent",
            "b10Coast", "b10Delivery", "b10Save", "b10Resume", "b10PortFloor", "b05Affine", "b06VentAffine",
            "b06Projection", "b06R10ControlRows", "b07bPacing", "b07bAccounting", "temporalProbe",
            "completedMist", "jacobiSweeps",
        )) and "portFloorMask" not in receipt, "unexpected ordinary R14-C option")
    need(type(run.get("endTick")) is int and run["endTick"] > run["startTick"], "ordinary synchronization tick")
    loaded = UUID(launch["assemblyMvid"])
    digest = launch["assemblySha256"]
    need(loaded.int != 0 and loaded == UUID(run["assemblyMvid"]) == UUID(read(root / "isolated-ready.txt").strip())
         and (mvid is None or loaded == UUID(mvid)) and re.fullmatch(r"[0-9A-Fa-f]{64}", digest)
         and (sha256 is None or digest.lower() == sha256.lower())
         and re.fullmatch(r"[0-9a-f]{40}", launch["revision"]), "ordinary R14-C build identity")
    need(launch["baseSaveSha256"].upper() == save_digest(root / "Saves/ao-regression-base.rws") == SAVE
         and read(root / "baseline.txt").strip() == "1,0,250,250", "pinned R14-C fixture bytes and map identity")
    fixture = obj(root / "result/fixture.json")
    expect(fixture, dict(schema="ao.regression-fixture.v1", fixture="B", geometryVersion=4, scenario="Default",
                         originX=89, originZ=4, roomGaugePa=1, lobePressureDifferencePa=1, aGaugePa=.5, bGaugePa=-.5,
                         ductRoomCells=35, aCells=35, bCells=15, bathroomCells=15, corridorCells=0,
                         fanX=104, fanZ=9, fanDirX=1, fanDirZ=0, ventX=95, ventZ=29), "fixture")
    return divisor


def historical_capture(root, divisor):
    run_id, sha256, _ = CONTROLS[divisor]
    need(root.resolve().name == run_id, "pinned 244 historical run for the same divisor")
    identity, inputs, region, initial_flow, verified, _ = load_control(root, divisor)
    need(identity["captureSha256"] == sha256 and inputs["start"] == inputs["pn"]
         and set(region) == set().union(*REGIONS.values()), "pinned 244 full operator and exact fixture regions")
    return identity, inputs, initial_flow, verified


def binary32_grid(values, key):
    wire = np.asarray(values, dtype=float)
    represented = wire.astype(np.float32)
    need(wire.shape == (MAP_SIZE**2,) and np.isfinite(represented).all()
         and np.array_equal(wire, represented), f"terminal exact binary32 {key} field")
    return represented


def operator_evidence(direct, sample, historical, divisor):
    identity, inputs, historical_start_flow, verified = historical
    expect(direct, dict(schema="ao.b10.direct-terminal.v1", solve=1, generation=1, width=MAP_SIZE, height=MAP_SIZE,
                        portCells=list(PORTS.values()), components=[0]*4, open=[1]*4, order=list(range(4)),
                        counts=[4], starts=[0], offsets=[0], numericalSchedule=BOUNDED_SCHEDULE), "terminal")
    need(not any(key in direct for key in ("baseRhs", "protocol", "nozzlePumps", "portFloorMask"))
         and direct["ductGroups"] == inputs["coarseGroups"], "same passive port operator and enclosure support as 244")
    groups = validate_groups(direct, False)
    groups["ventFaces"] = vent_faces(direct, 1, closed=True)
    support = set(PORTS.values()).union(*direct["coarseGroups"])
    need(len(support) <= sample["boundedRows"], "bounded support covers the 244 fixture")
    transitions = validate_transitions(direct, sample["epoch"], bounded=True)
    need(all(t["change"] == 0 for t in transitions), "fixed ordinary R14-C operator across all callbacks")
    for key in (*GRID_KEYS, "omega", "paPerUnit", "fPerQ", "packedY", "f0"):
        need(direct[key] == inputs[key], f"244 represented input mismatch: {key}")

    terminal = binary32_grid(direct["pressure"], "pressure")
    start = np.asarray(direct["pn"], dtype=np.float32)
    cells, lookup, grid, op, rhs, indices, y, f0 = assemble(direct)
    diagonal = grid.diagonal()
    need(len(cells) == ACTIVE_ROWS and np.all(diagonal > 0) and np.all(np.asarray(op.sum(axis=1)) > 0)
         and not np.any(terminal[lookup < 0]) and not np.any(start[lookup < 0]), "represented active and fixed rows")
    pa, fq = direct["paPerUnit"], direct["fPerQ"]
    stiffness = float(np.max(y.diagonal() / diagonal[indices]))
    target = CONTROLS[divisor][2]
    need(abs(stiffness - target) <= .01 * target and math.isclose(stiffness, verified["stiffness"], rel_tol=1e-12),
         "historical R14-C stiffness")

    sparse_solution = spsolve(op, rhs)

    def flow(values):
        return f0 + y @ values[indices]

    def normalized_residual(values):
        return (rhs - op @ values) * pa / diagonal

    def metrics(field):
        values = field[cells].astype(float)
        residual = normalized_residual(values)
        return dict(fullMaxPa=float(max(abs(field))) * pa, maxQ=float(max(abs(flow(values)))) / fq,
                    residualRmsPa=float(np.sqrt(np.mean(residual**2))), residualMaxPa=float(max(abs(residual))),
                    regionalMaxPa={name: float(max(abs(field[sorted(region)]))) * pa
                                   for name, region in REGIONS.items()})

    need(np.isfinite(sparse_solution).all() and max(abs(normalized_residual(sparse_solution))) < 1e-8,
         "independent sparse reference residual")
    initial, final = metrics(start), metrics(terminal)
    need(np.allclose(flow(start[cells]), historical_start_flow, rtol=2e-12, atol=2e-12), "244 initial affine flow")
    native = direct["recordedFlow"]
    need(len(native) == 4 and native == direct["exactFlow"]
         and np.allclose(flow(terminal[cells]), native, rtol=2e-12, atol=2e-12), "terminal affine Record flow")
    need(all(lookup[sorted(region)].min() >= 0 for region in REGIONS.values()), "represented exact region rows")
    working_pa = max(initial["fullMaxPa"], final["fullMaxPa"], *(sample[key] for key in ("rawPa", "storedPa", "frameMaxPa")))
    working_q = max(initial["maxQ"], final["maxQ"], *(sample[key] for key in ("rawQ", "storedQ", "frameMaxQ")))
    if "poweredMaxPa" in sample or "poweredMaxQ" in sample:
        need(sample.get("poweredMaxPa") == sample["frameMaxPa"] and sample.get("poweredMaxQ") == sample["frameMaxQ"],
             "fan work maxima agree with the bounded frame observation")
    peak_region = max(final["regionalMaxPa"].values())
    expect(sample, dict(pressureLimitPa=WORK_PA, scratchLimitQ=WORK_Q, recordLimitQ=TERMINAL_Q), "pre-Record limits")
    need(type(sample.get("stiffDivisor")) is int and sample["stiffDivisor"] == divisor, "pre-Record divisor")
    for key, measured in dict(stiffness=stiffness, initialRmsPa=initial["residualRmsPa"],
                              finalRmsPa=final["residualRmsPa"], regionalPa=peak_region,
                              rawPa=initial["fullMaxPa"], storedPa=initial["fullMaxPa"],
                              rawQ=initial["maxQ"], storedQ=initial["maxQ"]).items():
        need(math.isclose(finite(sample[key], key), measured, rel_tol=1e-10, abs_tol=1e-10), f"native {key} receipt")
    need(working_pa <= WORK_PA and working_q <= WORK_Q, "R14-C working full-field Pa/Q envelope")
    need(peak_region <= REGION_PA and max(map(abs, native)) / fq <= TERMINAL_Q, "R14-C final fixture Pa/Q envelope")
    need(final["residualRmsPa"] <= initial["residualRmsPa"], "R14-C scaled residual RMS increased")

    delta = (terminal[cells] - sparse_solution) * pa
    return dict(historical=identity, activeRows=len(cells), stiffness=stiffness, initial=initial, final=final,
                workingPeakPa=working_pa, workingPeakQ=working_q, groups=groups, transitions=transitions,
                independentReference=dict(residualMaxPa=float(max(abs(normalized_residual(sparse_solution)))),
                                          pressureRmsErrorPa=float(np.sqrt(np.mean(delta**2))),
                                          pressureMaxErrorPa=float(max(abs(delta))),
                                          regionalMaxErrorPa={name: float(max(abs(delta[lookup[sorted(region)]])))
                                                              for name, region in REGIONS.items()},
                                          flowMaxErrorQ=float(max(abs(flow(sparse_solution) - native))) / fq))


def synchronized_evidence(sample, direct, states):
    pa, fq = direct["paPerUnit"], direct["fPerQ"]
    ports = sample["ports"]
    need([row["cell"] for row in ports] == list(PORTS.values()), "four ordered open ports at Record")
    flows = {}
    for i, (name, cell) in enumerate(PORTS.items()):
        initial = states[0][f"flow.{name}.standardVolumeFlow"]
        synchronized = states[1][f"flow.{name}.standardVolumeFlow"]
        q = direct["recordedFlow"][i] / fq
        need(initial == 0 and synchronized == q == ports[i]["exactQ"] == ports[i]["recordedQ"]
             and abs(q) <= TERMINAL_Q and ports[i]["initialPa"] == direct["pn"][cell] * pa
             and ports[i]["terminalPa"] == direct["pressure"][cell] * pa, f"Record and sync join: {name}")
        flows[name] = dict(cell=cell, standardVolumeFlow=q)

    regions = {}
    for state in states:
        for name in REGIONS:
            prefix = f"region.{name}."
            lo, mean, hi, wind = (state[prefix + key] for key in ("minGaugePa", "meanGaugePa", "maxGaugePa", "maxWindMps"))
            need(lo <= mean <= hi and wind >= 0, f"coherent fixture extrema: {name}")
            regions[name] = dict(minGaugePa=lo, meanGaugePa=mean, maxGaugePa=hi, maxWindMps=wind)
    need(all(max(abs(r["minGaugePa"]), abs(r["maxGaugePa"])) <= REGION_PA and r["maxWindMps"] <= WIND_LIMIT
             for r in regions.values()), "synchronized R14-C regional Pa/wind envelope")
    queue_dt = finite(sample.get("queueDt"), "queueDt")
    need(queue_dt in GATE_SOLVER_DT and type(sample.get("queueSubsteps")) is int and sample["queueSubsteps"] > 0,
         "six-tick queue dt and substeps")
    queued = sample.get("queuedQ")
    need(isinstance(queued, list) and queued == [row["standardVolumeFlow"] for row in flows.values()],
         "four ordered Record, queue and sync flows")
    for row in flows.values():
        row["queuedStandardVolume"] = row["standardVolumeFlow"] * queue_dt
    return dict(regions=regions, ports=flows, queueDt=queue_dt, queueSubsteps=sample["queueSubsteps"])


def clock_evidence(result, run, sample):
    need(sample["gameTick"] == run["endTick"] and "intervalGate" not in sample["micTiming"],
         "ordinary single synchronization at the end of the measurement")
    admissions = [line.split(",") for line in read(result / "b10-production-topology.csv").splitlines()]
    gaps = launch_intervals(admissions, [run["endTick"]], False)
    registration = registration_evidence(gaps, [run["armTick"], run["endTick"]], run, True, terminal_cycles=(1,))
    timing = mic_timing_evidence([sample], registration, run, required=True, terminal_cycles=(1,))
    timed, = timing["perCycle"]
    need(timed["sourceElapsedTicks"] == 6 and timed["solverDt"] in GATE_SOLVER_DT, "normal solver step")
    costs = cost_evidence([sample], True, terminal_cycles=(1,))
    powered_path = result / "b10-powered-cycles.csv"
    if powered_path.is_file():
        powered, = rows(powered_path)
        expect(powered, dict(cycle="1", launchTick=str(timed["launchTick"]), syncTick=str(timed["syncTick"]),
                             elapsedTicks="6", pendingDuctGasAfterSync="0"), "powered clock")
        need(finite(powered["dt"], "powered dt") in GATE_SOLVER_DT, "powered clock dt")
    return dict(registration=registration, timing=timed, costs=costs["perCycle"][0], selectedTerminalExport=True)


def inspect(root, historical_root, *, mvid=None, sha256=None):
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    divisor = validate_request(root, launch, run, mvid=mvid, sha256=sha256)
    trace = obj(result / "evidence.json")
    expect(trace, dict(schema="ao.b10.independent-dispatch.v1", mapId=0, startGameTick=run["startTick"],
                       exportGameTick=run["endTick"], completedSolves=1), "dispatch")
    sample, = trace["samples"]
    sample_work(sample, 1, bounded=True)
    need(not (root / "bootstrap-error.txt").exists() and not (result / "failure.txt").exists()
         and not list(result.glob("b10-port-block-rejected-*.csv"))
         and key_values(result / "b10-ordinary-nominal.txt") == dict(schema="ao.b10.ordinary-nominal.v1",
                collections="1", pendingGas="False", localConsumed="True", gasConsumed="True", failure="False"),
         "one ordinary collection with all work and queued gas consumed")
    clocks = clock_evidence(result, run, sample)
    states, _ = observations(result, [run["armTick"], run["endTick"]], closed_room_cells=35)
    need(all(finite(row["ventWindMps"], "vent wind") == finite(row["speedLimitMps"], "vent speed limit") == 0
             for row in rows(result / "vent.csv")), "closed vent wind and speed limit")
    need(all(finite(row["fanFlowM3s"], "fan flow") == 0
             and math.isfinite(finite(row["chainStandardFlow"], "signed chain flow")) for row in rows(result / "fan.csv")),
         "stopped fan with finite passive chain flow")
    selected = list(result.glob("b10-direct-terminal-*.json"))
    need([path.name for path in selected] == ["b10-direct-terminal-0001.json"], "single terminal receipt")
    direct = obj(selected[0])
    comparison = operator_evidence(direct, sample, historical_capture(historical_root, divisor), divisor)
    synchronized = synchronized_evidence(sample, direct, states)
    return dict(schema="ao.b10.bounded-r14-inspection.v1", disposition="PASS_ONE_ORDINARY_NATIVE_R14_CYCLE",
                stiffnessDivisor=divisor, revision=launch["revision"], assemblyMvid=run["assemblyMvid"],
                assemblySha256=launch["assemblySha256"], baseSaveSha256=SAVE, cycle=1, sweeps=24,
                work={key: sample[key] for key in ("windows", "callbacks", "boundedRows", "boundedBuilds", "boundedWork",
                                                    "boundedNonzeros", "triangularVisits", "liftVisits")},
                limits=dict(workingPressurePa=WORK_PA, workingQ=WORK_Q, finalRegionPa=REGION_PA,
                            finalQ=TERMINAL_Q, finalRegionWindMps=WIND_LIMIT),
                clock=clocks, operator=comparison, synchronized=synchronized)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="one completed ordinary bounded R14-C run")
    parser.add_argument("historical_root", type=Path, help="pinned 244 full capture root for the same divisor")
    parser.add_argument("--mvid")
    parser.add_argument("--sha256")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(inspect(args.root, args.historical_root, mvid=args.mvid, sha256=args.sha256),
                        indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
