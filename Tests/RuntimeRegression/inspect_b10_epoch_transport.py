"""Audit limited Native transport on the hash-pinned #237 bounded Choke projection."""

import argparse
import hashlib
import json
from pathlib import Path
import re

from inspect_b03b_baseline import need
from inspect_b03b_observation import Reader, f32, read_header, read_state, state_equal
from inspect_b03b_transport import PORTS, before_advection, check_advection, check_flow, check_gas, final_field
from inspect_b03b_transport import marker, read_advect, region_metrics, trailer, wire
from inspect_b10_cycle_fault import obj, read, rows
from inspect_b10_speed import expect
from screen_b03b_pretransport import MAX_STANDARD_Q, PROPOSED_PORT_FRACTION, mixing_certificate, port_demand
from screen_b03b_pretransport import raw_face_jets, scalar_gradient


PROJECTION_PREFIX = (0x42303633, 0x42303344, 2)
PROJECTION_SHA = "87b6e51dcdc4fdc5e2eba1d589e45fe320793f1a1442c4b4098d6bdccda26240"
PROJECTION_NAME = "b06-choke-0001.bin"
CHOKE_BOUNDARIES = (4, 4, 8, 12, 16, 20, 23, 24)
PORT_NAMES = dict(zip(("inside", "outside"), PORTS, strict=True))
REGIONS = dict(ductRoom=35, A=144, B=144, corridor=9)
TRANSPORT_FILES = {"authorized.json", "before.bin", "advect.bin", "final.bin", "gas.bin", "sync.json"}


def canonical_projection(data, run_id, mvid):
    need(12 < len(data) <= 128 * 1024 * 1024, "bounded Choke projection byte count")
    reader = Reader(data)
    need(tuple(reader.i32() for _ in PROJECTION_PREFIX) == PROJECTION_PREFIX, "bounded Choke projection wire")
    need(reader.string().lower() == mvid.lower() and reader.string() == run_id, "bounded Choke projection identity")
    # Keep both magic values and the wire version. Exclude only the two string encodings.
    offset = reader.f.tell()
    digest = hashlib.sha256(data[:12])
    digest.update(memoryview(data)[offset:])
    return digest.hexdigest()


def pinned_projection(root, record):
    path = root / "result" / PROJECTION_NAME
    need(path.is_file() and 12 < path.stat().st_size <= 128 * 1024 * 1024, "bounded Choke projection file")
    data = path.read_bytes()
    need(canonical_projection(data, root.name, record["assemblyMvid"]) == PROJECTION_SHA,
         "bounded transport must match the pinned #237 projection bytes")
    return data


def screen_projection(root):
    """Apply the historical envelope and pretransport estimators to the old stopped projection."""
    root = Path(root)
    record = obj(root / "result/b06-record-0001.json")
    data = pinned_projection(root, record)
    reader = Reader(data[4:])
    header = read_header(reader, candidate=True)
    n = header["n"]
    need(record["runId"] == root.name == header["runId"] and header["ports"] == list(PORTS)
         and header["ambient"] == 2000 and header["dt"] == f32(.2) and header["sweeps"] == 24
         and reader.i32() == 3, "pinned pretransport scope")
    for _ in range(3):
        reader.ints(4096)
    state = read_state(reader, n)
    reader.vec("f", n)
    reader.vec("d", 2)
    for index, sweep in enumerate(CHOKE_BOUNDARIES):
        terminal = index == len(CHOKE_BOUNDARIES) - 1
        need(reader.u8() == 2 and reader.i32() == sweep and reader.flag() is terminal,
             "bounded Choke event cadence")
        pressure, vx, vz, temperature = (reader.vec("f", n) for _ in range(4))
        current = read_state(reader, n)
        need(state_equal(state, current), "continuous represented Choke state")
        reader.f32()
        after = read_state(reader, n)
        if not terminal:
            state = after
    need(state_equal(read_state(reader, n), state) and pressure == reader.vec("f", n), "restored terminal Choke state")
    exact, working = reader.vec("d", 2), reader.vec("d", 2)
    need(reader.flag() and exact == working == reader.vec("d", 2) and list(exact) == record["recordedFlow"]
         == record["exactFlow"] and list(reader.vec("d", 2)) == record["recordedPressure"]
         == [pressure[c] for c in PORTS] and list(pressure) == record["pressure"], "pinned terminal Record")
    trailer(reader)

    gauge = [p * header["pa"] for p in pressure]
    active_abs = [header["ambient"] + p for p, mask in zip(gauge, header["mask"], strict=True) if mask > 0]
    signed_q = [q / header["fq"] for q in exact]
    demand = [dict(cell=cell, **port_demand(q, header["dt"], header["ambient"] + gauge[cell], temperature[cell]))
              for cell, q in zip(PORTS, signed_q, strict=True)]
    peak_fraction = max(port["modelCellExchangeFraction"] for port in demand)
    need(max(map(abs, gauge)) <= 2000 and min(active_abs) >= 1000 and max(map(abs, signed_q)) <= MAX_STANDARD_Q
         and peak_fraction <= PROPOSED_PORT_FRACTION, "pinned projection pretransport pressure or exchange envelope")
    mixing = mixing_certificate(1, list(zip([0, 0], signed_q)), [], header["dt"])
    jets = raw_face_jets(header, state, pressure, vx, vz)
    return dict(runId=root.name, projectionSha256=PROJECTION_SHA, ports=demand, maxCellExchangeFraction=peak_fraction,
                minProjectedMixingPivot=mixing["minPivot"], maxGaugePa=max(map(abs, gauge)), minAbsPa=min(active_abs),
                scalarPreCancelGradient=scalar_gradient(header, state, pressure, vx, vz),
                rawFaceJets=jets, maxRawJetTargetMps=max((jet["rawJetTargetMps"] for jet in jets), default=0),
                transportAuthorized=False)


def verify_record(record):
    need(record["portCells"] == list(PORTS) and len(record["portIds"]) == len(set(record["portIds"])) == 2
         and record["open"] == [1, 1] and record["components"] == [0, 0]
         and record["order"] == [0, 1] and record["counts"] == [2] and record["starts"] == record["offsets"] == [0]
         and record["recordedPressure"] == [record["pressure"][c] for c in PORTS]
         and record["recordedFlow"] == record["exactFlow"] and len(record["recordedFlow"]) == 2,
         "terminal Record records both ordered passive port values")
    found = record["recordedFlow"]
    need(found[0] > 0 and found[0] == -found[1]
         and all(abs(q / record["fPerQ"]) <= MAX_STANDARD_Q for q in found), "matched two-port signed Record")


def verify_authorization(auth, rid, mid):
    expected = dict(schema="ao.b10-epoch-transport-authorized.v1", runId=rid, solver="RhsOnly",
                    projectionSha256=PROJECTION_SHA, sweeps=24, transportAuthorized=True)
    need(set(auth) == set(expected) | {"assemblyMvid"} and auth["assemblyMvid"].lower() == mid
         and auth["transportAuthorized"] is True and type(auth["sweeps"]) is int,
         "distinct epoch transport authorization identity")
    expect(auth, expected, "bounded transport authorization")


def verify_trajectory(result, run, q, final):
    clocks = {0: run["armTick"], 1: run["endTick"]}
    flows = rows(result / "flows.csv")
    need(len(flows) == 4 and {(int(row["cycle"]), row["port"]) for row in flows}
         == {(cycle, port) for cycle in clocks for port in PORT_NAMES}, "transport flow cadence")
    signed = dict(zip(PORT_NAMES, q, strict=True))
    for row in flows:
        cycle, port = int(row["cycle"]), row["port"]
        need(int(row["gameTick"]) == clocks[cycle] and int(row["z"]) * 250 + int(row["x"]) == PORT_NAMES[port]
             and float(row["standardVolumeFlow"]) == (signed[port] if cycle == 1 else 0),
             f"exact signed synchronized flow at the original {port} grille")

    trajectory = rows(result / "trajectory.csv")
    need(len(trajectory) == 8 and {(int(row["cycle"]), row["region"]) for row in trajectory}
         == {(cycle, region) for cycle in clocks for region in REGIONS}, "transport regional cadence")
    settled = {}
    for row in trajectory:
        cycle, region = int(row["cycle"]), row["region"]
        need(int(row["gameTick"]) == clocks[cycle] and int(row["cells"]) == REGIONS[region], "fixed regional support and clock")
        if cycle == 1:
            region_values = region_metrics(row, final)
            need(region_values["minGaugePa"] <= region_values["meanGaugePa"] <= region_values["maxGaugePa"]
                 and region_values["minTempC"] <= region_values["maxTempC"], "ordered regional extrema")
            settled[region] = region_values
    return settled


def inspect_transport(root, record):
    root = Path(root)
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    rid, mid = root.name, record["assemblyMvid"].lower()
    for receipt in (launch, run):
        need(receipt.get("b10EpochTransport") is True and not receipt.get("b03bTransport")
             and receipt.get("b06Projection") is True and receipt.get("b10Schedule") == "BoundedInterior"
             and receipt.get("assemblyMvid", "").lower() == mid, "distinct bounded-epoch transport selector and build")
    need(re.fullmatch(r"[0-9a-fA-F]{64}", launch.get("assemblySha256", ""))
         and read(root / "isolated-ready.txt").strip().lower() == mid, "loaded ordinary transport build")
    expect(run, dict(status="completed", reason="target_reached", measurementCompleted=1, measurementTarget=1,
                     warmupTarget=0, warmupCompleted=0, pressureIterations=24, solver="RhsOnly", armTick=1, startTick=6),
           "bounded transport run")
    need(type(run.get("endTick")) is int and run["endTick"] > run["startTick"] and record["runId"] == rid
         and record["generation"] == record["solve"] == 1 and record["sweeps"] == 24
         and record["width"] == record["height"] == 250 and record["ambientPa"] == 2000,
         "single bounded transport clock and terminal Record identity")
    need({p.name.removeprefix("b03b-transport-") for p in result.glob("b03b-transport-*")} == TRANSPORT_FILES
         and not (result / "b03b-live-stop.json").exists() and not (result / "b03b-live-quarantine.json").exists()
         and not (result / "b03b-live-rejection.txt").exists()
         and not (result / "failure.txt").exists() and not (root / "bootstrap-error.txt").exists()
         and not list(result.glob("b06-stop-*")) and not list(result.glob("b06-rejection-*")),
         "complete transport receipts without stop, quarantine or rejection")
    pinned_projection(root, record)
    verify_authorization(obj(result / "b03b-transport-authorized.json"), rid, mid)
    verify_record(record)

    def read_bytes(relative):
        return (root / relative).read_bytes()

    d = before_advection(read_bytes("result/b03b-transport-before.bin"), rid, mid)
    need(d["fq"] == record["fPerQ"] and d["keys"] == 1 and d["chains"] == 0
         and d["nodeKey"] == [0]*8 and d["grilleKey"] == [0, 0], "actual passive C single mixing key and units")
    certificate, fractions = check_flow(d, record["recordedFlow"], record["recordedPressure"])
    nodes, outlet = read_advect(read_bytes("result/b03b-transport-advect.bin"), d, rid, mid)
    error = check_advection(d, certificate, nodes, outlet)
    check_gas(read_bytes("result/b03b-transport-gas.bin"), d, rid, mid)
    field = read_bytes("result/b03b-transport-final.bin")
    final = final_field(field, d, nodes, rid, mid)
    reader = wire(field, 3, rid, mid)
    size = reader.i32()
    reader.f32()
    reader.f32()
    reader.vec("f", size)
    need(list(reader.vec("f", size)) == record["mask"], "final atmospheric grid retains the projection mask")
    sync = marker(read_bytes, "transport-sync", rid, mid)
    need(type(sync.get("completedCycles")) is int and sync["completedCycles"] == 1
         and type(sync.get("pendingGas")) is int and sync["pendingGas"] == 0
         and sync.get("normalSynchronization") is True and sync.get("gasAmountRef") == d["amount"]
         and type(sync.get("gasConcentrationFields")) is int and sync["gasConcentrationFields"] >= 0,
         "normal collection consumed the original gas step and retained its amount reference")
    regions = verify_trajectory(result, run, d["grilleQ"], final)
    exceeded = [name for name, values in regions.items() if values["legacyWindGuardExceeded"]]
    return dict(runId=rid, completedCycles=1, projectionSha256=PROJECTION_SHA, projectionMatched=True,
                actualGrilleQ=d["grilleQ"], actualChainQ=d["chainQ"], modelCellExchangeFraction=fractions,
                minMixingPivot=certificate["minPivot"], maxRawAdvectError=error, final=final, regions=regions,
                gasStepConsumed=True, gasConcentrationFields=sync["gasConcentrationFields"], transportCompatible=True,
                productionAuthorized=False, legacyRegionalWindGuardExceeded=bool(exceeded), regionsOver50Mps=exceeded)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--preflight", action="store_true", help="estimate transport demands on the stopped #237 record")
    args = parser.parse_args()
    report = (screen_projection(args.root) if args.preflight else
              inspect_transport(args.root, obj(args.root / "result/b06-record-0001.json")))
    print(json.dumps(report, indent=2, allow_nan=False))
