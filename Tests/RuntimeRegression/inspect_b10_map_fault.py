"""Inspect first-cycle FullFan R07Bridge quarantine against the pinned #260 nominal run."""

import argparse
import json
from pathlib import Path
import re
from uuid import UUID

from audit_b10_bounded_delivery import CHAINS, CYCLES, NODES, PORT_ROWS, POWERED, SPECIES
from audit_b10_bounded_delivery import audit as audit_delivery, ordered, read_rows
from audit_b10_resume import exact_fields
from inspect_b10_cycle_fault import need, obj, read, rows
from inspect_b10_immediate_vent import PORTS, SAVE
from inspect_b10_independent_fixture import save_digest
from inspect_b10_speed import expect


NOMINAL_ID = "20261214_024843_625_8d201bcb498a4fc58dc15c9a16ea1e7a"
NOMINAL_BUILD = dict(revision="df0df8bb67a6478b3353eba374b46822c275f879",
                     assemblyMvid="2a18f758-0e84-432b-af62-641635fef7f5",
                     assemblySha256="3AB732D551B2C13A736A9E423CAA30AAE189B6829821605001AEF5C9364BCB7C")
FAULTS = ("AfterQueue", "AfterDrain")
WITNESS = ("phase,cycle,launchTick,port,id,cell,q,portAbs,dt,substeps,pending,priorAmount,installed,drained,"
           "packed,smoke,take,give,takeCarry,giveCarry,nodeMass")
WITNESS_INTS = "cycle launchTick port id cell substeps pending priorAmount installed drained packed smoke take give"
WINDOW = dict(schema="ao.regression-window.v1", solver="RhsOnly", scenario="Default", profile="Off",
              mapId=0, armTick=1, startTick=6, warmupTarget=0, warmupCompleted=0, measurementTarget=40,
              pressureIterations=24, jacobiConfigured=False, temporalProbe=False, intervalTicks=6,
              lastCompletedIntervalAtStart=0, b10DirectAffine=True, b10Schedule="BoundedInterior",
              b10MapOwner="FullFan", b10Delivery="R07Bridge")
LAUNCH_SCOPE = (
    "schema", "operation", "gameVersion", "loadMethod", "baseSaveSha256", "fixture", "scenario", "solver", "profile",
    "geometryVersion", "roomWidth", "roomHeight", "corridorLength", "corridorWidth", "warmup", "measure",
    "ductPressurePa", "lobePressureDifferencePa", "fanSchedule", "doorSchedule", "ventSchedule", "ductSchedule",
    "grillePort", "grilleSchedule", "repeatIndex", "runInBackground", "matrixTrace", "b10CycleFault",
    "b10Schedule", "b10MapOwner", "b10Delivery",
)
CONFLICTS = (
    "b10Save", "b10Resume", "b10StagedNoCoarse", "b10PauseCollector", "b10StiffCapture", "b10BoundedR14",
    "b10ImmediateFault", "b10FrameClock", "speedProbe", "b10FrameSpeed", "b10ElapsedVent", "b10Coast",
    "b10MicTimingOnly", "b10MicIntervalGate", "b10PortFloor", "b07bPacing", "b07bAccounting", "portFloorMask",
    "b05Affine", "b06Projection", "b06VentAffine", "b06R10ControlRows", "completedMist", "jacobiSweeps",
)


def validate_identity(root, launch, run, mvid, sha256):
    loaded = UUID(launch["assemblyMvid"])
    need(loaded.int != 0 and loaded == UUID(run["assemblyMvid"]) == UUID(mvid)
         == UUID(read(root / "isolated-ready.txt").strip())
         and re.fullmatch(r"[0-9a-fA-F]{64}", sha256) and launch["assemblySha256"].lower() == sha256.lower()
         and re.fullmatch(r"[0-9a-f]{40}", launch["revision"]), "fault or nominal loaded assembly identity")
    need(read(root / "ao-regression.marker").strip() == "ao-regression-v1"
         and read(root / "baseline.txt").strip() == read(root / "autoload-identity-confirmed.txt").strip()
         == "1,0,250,250" and launch["baseSaveSha256"].upper() == SAVE
         == save_digest(root / "Saves/ao-regression-base.rws"), "isolated v4 save bytes and replay owner")
    need(not any(receipt.get(key) for receipt in (launch, run) for key in CONFLICTS), "conflicting fault/nominal option")
    expect(run, WINDOW, "run")


def first_nominal(root):
    need(root.resolve().name == NOMINAL_ID, "expected #260 FullFan nominal root")
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    expect(launch, NOMINAL_BUILD, "#260 nominal build")
    validate_identity(root, launch, run, NOMINAL_BUILD["assemblyMvid"], NOMINAL_BUILD["assemblySha256"])
    need("b10MapFault" not in launch and "b10MapFault" not in run, "nominal has a fault marker")
    expect(run, dict(status="completed", reason="target_reached", measurementCompleted=40), "nominal completion")
    need(audit_delivery(root)["cycles"] == 40, "#260 independently audited nominal delivery")
    cycle = read_rows(result / "b10-delivery-cycles.csv", CYCLES,
                      "cycle launchTick syncTick mapId substeps hadAmountRef seedInside seedOutside mapBeforeSeed", "species")[0]
    ports = ordered([row for row in read_rows(result / "b10-delivery-ports.csv", PORT_ROWS,
                      "cycle port id cell open roomAfter take give") if row["cycle"] == 1], "port", 4)
    expect(cycle, dict(cycle=1, launchTick=6, species=SPECIES, hadAmountRef=0, seedInside=100, seedOutside=255,
                       mapBeforeSeed=0, nodeMassBefore=0), "#260 first drain")
    need([port["cell"] for port in ports] == list(PORTS.values()) and all(port["open"] == 1 for port in ports)
         and sum(port["take"] for port in ports) > 0 and sum(port["give"] for port in ports) > 0
         and cycle["nodeMassAfter"] > 0, "#260 traced first-drain transfers")
    return launch, cycle, ports


def verify_ordinary(result, run, fault):
    queue = fault == "AfterQueue"
    stage = "ordinary_collection"
    failure = read(result / "failure.txt")
    cause = "System.InvalidOperationException: B10 cycle fault: " + fault
    need(failure.startswith("stage=" + stage + "\n") and cause in failure.splitlines(),
         "ordinary retained first exception and fault stage")
    expected = dict(schema="ao.b10.ordinary-fault.v1", fault=fault, ordinaryScheduler="True", paced="False",
                    settled="True", paused="True", saveEntryRejected="True", reentryBlocked="True",
                    workerCause=str(queue), completedSteps="0", observedSteps="0", launchTick=str(run["startTick"]),
                    lastSyncTick="-1", pendingGas=str(queue), localTask="Faulted" if queue else "RanToCompletion",
                    patchTask="null")
    receipt = exact_fields(read(result / "b10-ordinary-fault.txt"), set(expected) | {"gasTask"}, "ordinary fault receipt")
    expect(receipt, expected, "ordinary fault receipt")
    need(receipt["gasTask"] in ("null", "RanToCompletion"), "settled independent gas worker")
    need(type(run["endTick"]) is int and run["endTick"] >= run["startTick"], "ordinary abort clock")
    return receipt


def verify_fault_rows(witness, nominal, ports, fault):
    need([row["phase"] for row in witness] == ["before"] * 4 + ["after"] * 4, "before and after reentry coverage")
    before = [{key: value for key, value in row.items() if key != "phase"} for row in witness[:4]]
    after = [{key: value for key, value in row.items() if key != "phase"} for row in witness[4:]]
    need(before == after, "actual map reentry modified fault transport state")
    need([row["port"] for row in before] == list(range(4)), "ordered four-port fault witness")
    queue = fault == "AfterQueue"
    for row, port in zip(before, ports, strict=True):
        expect(row, dict(cycle=1, launchTick=nominal["launchTick"], port=port["port"], id=port["id"], cell=port["cell"],
                         q=port["q"], portAbs=port["portAbs"], dt=nominal["dt"], substeps=nominal["substeps"],
                         pending=int(queue), priorAmount=int(queue), installed=int(not queue), drained=int(not queue)),
               f"fault port {row['port']} payload and drain state")
        need(0 <= row["packed"] <= 0xffffffff and (row["packed"] & 255) == row["smoke"],
             f"fault port {row['port']} packed smoke readback")
        want = dict(smoke=0, take=0, give=0, takeCarry=0, giveCarry=0, nodeMass=nominal["nodeMassBefore"]) if queue else dict(
            smoke=port["roomAfter"], take=port["take"], give=port["give"], takeCarry=port["takeCarryAfter"],
            giveCarry=port["giveCarryAfter"], nodeMass=nominal["nodeMassAfter"])
        expect(row, want, f"fault port {row['port']} transfer observations")
    return before


def inspect(root, nominal_root, *, mvid, sha256):
    baseline_launch, nominal, nominal_ports = first_nominal(nominal_root)
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    validate_identity(root, launch, run, mvid, sha256)
    expect(launch, {key: baseline_launch[key] for key in LAUNCH_SCOPE}, "matched fault launch")
    fault = launch.get("b10MapFault")
    need(fault in FAULTS and "b10MapFault" not in run, "explicit launcher-only fault selector")
    expect(run, dict(status="aborted", reason="ordinary_quarantined", measurementCompleted=0), "fault run")
    need(not (root / "bootstrap-error.txt").exists() and not list(result.glob("b07b-*"))
         and not (result / "b10-ordinary-nominal.txt").exists(), "no bootstrap, paced or nominal completion artifacts")
    receipt = verify_ordinary(result, run, fault)
    admission = read(result / "b10-production-topology.csv").splitlines()
    need(admission == [f"6,{stage},AffineCandidate,FanCandidate" for stage in ("registry", "graph")],
         "one admitted FullFan attempt")
    for name, count in (("trajectory", 4), ("flows", 4), ("topology", 1), ("vent", 1), ("fan", 1)):
        published = rows(result / f"{name}.csv")
        need(len(published) == count and all(row["cycle"] == "0" and row["gameTick"] == "1" for row in published),
             f"zero synchronized cycles in {name}")
    trace = obj(result / "evidence.json")
    expect(trace, dict(schema="ao.b10.independent-dispatch.v1", mapId=0, startGameTick=6,
                       exportGameTick=run["endTick"], completedSolves=0, samples=[]), "no synchronized dispatch")
    need(not list(result.glob("b10-direct-terminal-*.json")), "no synchronized terminal capture")
    for name, schema in (("b10-delivery-cycles", CYCLES), ("b10-delivery-ports", PORT_ROWS),
                         ("b10-delivery-nodes", NODES), ("b10-delivery-chains", CHAINS), ("b10-powered-cycles", POWERED)):
        need(not read_rows(result / f"{name}.csv", schema), f"no synchronized rows in {name}")
    need(not (result / "b10-delivery-release.csv").exists(), "the fault receipt excludes delivery release")
    ports = verify_fault_rows(read_rows(result / "b10-map-fault.csv", WITNESS, WITNESS_INTS, "phase"),
                              nominal, nominal_ports, fault)
    return dict(schema="ao.b10.map-fault-inspection.v1", disposition="PASS_FIRST_CYCLE_CONTAINMENT",
                fault=fault, runId=root.name, nominalRunId=NOMINAL_ID, revision=launch["revision"],
                assemblyMvid=run["assemblyMvid"], assemblySha256=launch["assemblySha256"],
                baseSaveSha256=SAVE, attemptedCycles=1, synchronizedCycles=0, launchTick=run["startTick"],
                endTick=run["endTick"], reentryUnchanged=True, receipt=receipt,
                pendingDuctGas=fault == "AfterQueue", actualTakes=sum(row["take"] for row in ports),
                actualGives=sum(row["give"] for row in ports), ports=ports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("nominal", type=Path)
    parser.add_argument("--mvid", required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(inspect(args.root, args.nominal, mvid=args.mvid, sha256=args.sha256), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
