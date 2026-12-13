"""Audit a stopped BIndependent coast checkpoint and its first ordinary resumed step."""

import argparse
import json
from pathlib import Path
from uuid import UUID
from xml.etree import ElementTree as ET

from audit_b10_bounded_delivery import read_rows
from audit_b10_history import decode_history, history_sidecar, map_component, saved_cell, verify_saved_graph
from audit_b10_resume import PORT_SCHEMA, SIBLING_BYTES, SMOKE_BYTE, exact_fields, verify_command, verify_launch, verify_receipt
from audit_b10_resume_smoke import grid_data
from inspect_b10_coast import CYCLES, inspect as inspect_coast
from inspect_b10_cycle_fault import need, obj, read, rows
from inspect_b10_independent_fixture import NAME, save_digest


EMPTY_LEDGER = "1:0:250:250:0"
PORTS = dict(inside=2323, outside=2341, insideA=4829, insideB=7323)
CHECKPOINT_CELL = PORTS["outside"]
FAN_CELL = 2340
CHECKPOINT_FIELDS = {"tick", "mapId", "mvid", "packed", "payload", "sha256"}
CHECKPOINT_SAVE = Path("Saves/ao-b10-checkpoint.rws")
INPUT_SAVE = Path("Saves/ao-regression-base.rws")
HARDWARE = {"AO_VentDuct": 0, "AO_FloorVentGrille": 2, "AO_DuctFan": 2}


def stopped_hardware(game_map):
    hardware = {}
    for thing in game_map.findall("things/thing"):
        kind = thing.findtext("def")
        if kind not in HARDWARE:
            continue
        cell = saved_cell(thing.findtext("pos"), 250, 250)
        need(cell not in hardware and thing.findtext("map") == "0"
             and thing.findtext("ductGrid", "0") == "0", "coast hardware cell, owner or layer")
        if kind == "AO_FloorVentGrille":
            need(thing.findtext("switchOn", "True") == "True", "coast saved grille must be open")
        elif kind == "AO_DuctFan":
            need(cell == FAN_CELL and thing.findtext("rot") == "1"
                 and thing.findtext("switchOn", "True") == "True"
                 and float(thing.findtext("ductFanSpeed", "1")) == 0, "coast saved fan command and orientation")
        hardware[cell] = (kind, thing.findtext("id"), thing.findtext("rot", "0"))
    need(len(hardware) == 65 and set(PORTS.values()) == {
        cell for cell, (kind, _, _) in hardware.items() if kind == "AO_FloorVentGrille"
    } and [cell for cell, (kind, _, _) in hardware.items() if kind == "AO_DuctFan"] == [FAN_CELL],
        "coast hardware coverage")
    return hardware


def verify_checkpoint_save(save, prepared_save, history_text, history, tick):
    xml, game_map, component = map_component(save, history_text)
    verify_saved_graph(xml, game_map, component, history, tick)
    tags = xml.findall(".//aoDuctDelivery")
    need(len(tags) == 1 and tags[0] is component.find("aoDuctDelivery")
         and len(tags[0]) == 0 and tags[0].text == EMPTY_LEDGER, "coast empty saved owner ledger")
    grid = grid_data(game_map.find("gasGrid"), "gasDensity", "<I", 250**2)
    need(grid[CHECKPOINT_CELL] == 0, "coast saved packed receiver is not empty")
    hardware = stopped_hardware(game_map)
    prepared_map = ET.parse(prepared_save).find("./game/maps/li")
    need(hardware == stopped_hardware(prepared_map), "coast checkpoint hardware differs from the pinned fixture")
    need(set(history.nodes) == {(cell, HARDWARE[kind]) for cell, (kind, _, _) in hardware.items()},
         "coast history nodes differ from saved hardware")
    return grid[CHECKPOINT_CELL]


def verify_stopped_history(history, tick, fans, flows):
    need((history.map_id, history.tick, history.width, history.height) == (0, tick, 250, 250)
         and len(history.nodes) == 65 and tuple(g[1] for g in history.grilles) == tuple(PORTS.values())
         and history.fan[1:] == (FAN_CELL, 1, 0), "coast history owner, clock and ordered ports")
    chain_cells = tuple(tuple(history.nodes[i][0] for i in chain) for chain in history.chains)
    need(chain_cells == ((FAN_CELL - 1, FAN_CELL, FAN_CELL + 1),), "coast history fan chain")
    need(history.fields["spin"] == (0,) and all(not any(values) for values in history.take.values())
         and all(not any(values) for values in history.concentration.values()),
         "coast history must have settled spin and zero species balances")
    for cycle, q_field, chain_field in ((CYCLES - 1, "previousGrilleFlow", "previousChainFlow"),
                                        (CYCLES, "grilleFlow", "chainFlow")):
        fan = fans[cycle]
        need(fan["requestedPercent"] == fan["appliedSpeed"] == fan["spin"] == 0
             and tuple(flows[cycle, port] for port in PORTS) == history.fields[q_field]
             and (fan["chainStandardFlow"],) == history.fields[chain_field],
             f"coast saved flow and fan state at cycle {cycle}")


def verify_ports(port_rows, history):
    need([row["port"] for row in port_rows] == list(range(len(PORTS)))
         and [(row["id"], row["cell"]) for row in port_rows] == [grille[:2] for grille in history.grilles],
         "coast resumed grille IDs, cells and order")
    for row in port_rows:
        before, after = row["before"], row["after"]
        need(all(0 <= value <= 0xffffffff and (value & SMOKE_BYTE) == 0 for value in (before, after))
             and (before & SIBLING_BYTES) == (after & SIBLING_BYTES), "coast resumed packed gas readback")
        need(all(row[field] == 0 for field in ("takeBefore", "giveBefore", "takeAfter", "giveAfter")),
             "coast resumed take/give balance")
        need(abs(row["q"]) <= 4, "coast resumed standard flow bound")
    need(any(row["q"] != 0 for row in port_rows), "coast resume has no nonzero standard flow")
    return port_rows


def verify_no_release(root):
    need(not (root / "result/b10-delivery-release.csv").exists()
         and not (root / "bootstrap-error.txt").exists() and not (root / "result/failure.txt").exists(),
         "coast checkpoint release or failure artifact")


def verify_restore(capture, restore, launch, receipt, receipt_bytes, history, history_bytes):
    loaded = obj(restore / "launcher.json")
    expected = dict(schema="ao.regression-launch.v1", fixture=NAME, geometryVersion=5, operation="reload",
                    measure=0, b10Save="Restore", gameVersion=launch["gameVersion"],
                    revision=launch["revision"], assemblySha256=launch["assemblySha256"],
                    baseSaveSha256=receipt["sha256"], loadMethod=launch["loadMethod"])
    need(all(loaded.get(key) == value for key, value in expected.items())
         and loaded.get("b10Coast") is True and "b10Delivery" not in loaded
         and Path(loaded["checkpointSource"]).is_absolute()
         and Path(loaded["checkpointSource"]).resolve() == capture.resolve(), "coast restore provenance")
    verify_launch(launch, loaded, read(capture / "isolated-ready.txt"), read(restore / "isolated-ready.txt"))
    verify_no_release(restore)
    need(not (restore / "result/run.json").exists() and not (restore / "result/evidence.json").exists()
         and (restore / "b10-reloaded.txt").read_bytes() ==
         (restore / "b10-checkpoint.txt").read_bytes() == receipt_bytes
         and (restore / "b10-history.txt").read_bytes() == history_bytes
         and save_digest(restore / INPUT_SAVE) == receipt["sha256"], "coast restored checkpoint bytes")
    identity = f"{history.tick},0,250,250"
    need(read(restore / "baseline.txt").strip() == read(restore / "autoload-identity-confirmed.txt").strip() == identity,
         "coast paused load identity")
    source = dict(tick=history.tick, fanSpin=history.fields["spin"][0], fanId=history.fan[0])
    resumed = verify_receipt(read(restore / "b10-resumed.txt"), source)
    command = verify_command(read(restore / "b10-resumed-command.txt"), resumed, source)
    need(resumed["speed"] == resumed["spinBefore"] == resumed["spinAfter"] == command["target"] == 0
         and command["switchOn"], "coast resumed fan must remain stopped")
    port_rows = read_rows(restore / "result/b10-resumed-ports.csv", PORT_SCHEMA, "port id cell before after")
    ports = verify_ports(port_rows, history)
    need(read(restore / "b10-resumed-ledger.txt").splitlines() == [EMPTY_LEDGER], "coast resumed empty ledger")
    return dict(step=resumed, command=command, ports=ports, ledger=EMPTY_LEDGER)


def inspect(capture, restore=None):
    launch = obj(capture / "launcher.json")
    run = obj(capture / "result/run.json")
    need(launch.get("b10Save") == run.get("b10Save") == "Capture" and "b10Resume" not in launch
         and all("b10Delivery" not in item for item in (launch, run)), "explicit clean coast capture")
    verify_no_release(capture)
    coast = inspect_coast(capture)
    path = capture / "b10-checkpoint.txt"
    receipt_bytes = path.read_bytes()
    receipt = exact_fields(receipt_bytes.decode("utf-8-sig"), CHECKPOINT_FIELDS, "coast checkpoint receipt")
    tick = run["endTick"]
    need(receipt["tick"] == str(tick) and receipt["mapId"] == "0" and receipt["packed"] == "0"
         and receipt["payload"] == EMPTY_LEDGER and UUID(receipt["mvid"]) == UUID(coast["assemblyMvid"])
         and receipt["sha256"] == save_digest(capture / CHECKPOINT_SAVE), "coast checkpoint producer identity")
    history_bytes, history_text = history_sidecar(capture)
    history = decode_history(history_text)
    flows = {(int(row["cycle"]), row["port"]): float(row["standardVolumeFlow"])
             for row in rows(capture / "result/flows.csv")}
    verify_stopped_history(history, tick, coast["fan"]["history"], flows)
    packed = verify_checkpoint_save(capture / CHECKPOINT_SAVE, capture / INPUT_SAVE, history_text, history, tick)
    resumed = (None if restore is None else
               verify_restore(capture, restore, launch, receipt, receipt_bytes, history, history_bytes))
    return dict(schema="ao.b10.coast-checkpoint-audit.v1", cycles=CYCLES, tick=tick, mapId=history.map_id,
                numericalDisposition=coast["numericalDisposition"], selectedReferences=coast["selectedReferences"],
                firstSnappedCycle=coast["fan"]["firstSnappedCycle"], assemblyMvid=coast["assemblyMvid"],
                assemblySha256=coast["assemblySha256"], baseSaveSha256=coast["baseSaveSha256"],
                checkpointSha256=receipt["sha256"], checkpointCell=CHECKPOINT_CELL, packed=packed,
                ledger=EMPTY_LEDGER, historySha256=history.checksum, historyBytes=history.size,
                nodes=len(history.nodes), fanId=history.fan[0], spin=history.fields["spin"][0],
                ports=[dict(port=name, id=grille[0], cell=grille[1], q=q)
                       for name, grille, q in zip(PORTS, history.grilles, history.fields["grilleFlow"], strict=True)],
                resumed=resumed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("restore", type=Path, nargs="?")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(inspect(args.capture, args.restore), indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
