"""Audit a stopped BIndependent coast checkpoint and its first ordinary resumed step."""

import argparse
import base64
import hashlib
import json
import math
import re
from pathlib import Path
import zlib
from uuid import UUID
from xml.etree import ElementTree as ET

from audit_b10_bounded_delivery import (CHAINS, CYCLES as DELIVERY_CYCLES, NODES, PORT_ROWS, SPECIES,
                                        audit as audit_delivery, check_mix, give_readback, ordered,
                                        read_rows, take_readback)
from audit_b10_history import decode_history, history_sidecar, map_component, saved_cell, verify_saved_graph
from audit_b10_resume import PORT_SCHEMA, SIBLING_BYTES, SMOKE_BYTE, exact_fields, verify_command, verify_launch, verify_receipt
from audit_b10_resume_smoke import grid_data
from audit_b10_partial import (COMPACT_MAGIC, HEAT, MOISTURE, OXYGEN_COMPACT_MAGIC,
                               OXYGEN_ENVELOPE_MAGIC, SOURCE_KEY, STEAM_POINT_COMPACT_MAGIC,
                               decode_interval, receipt as partial_receipt, verify_restore_receipt,
                               verify_saved_source)
from inspect_b10_coast import CYCLES, inspect as inspect_coast
from inspect_b10_cycle_fault import need, obj, read, rows
from inspect_b10_independent_fixture import NAME, save_digest


EMPTY_LEDGER = "1:0:250:250:0"
DELIVERY_MODE = "CoastCheckpoint"
PORTS = dict(inside=2323, outside=2341, insideA=4829, insideB=7323)
PARTIAL_CELL = PORTS["inside"]
CHECKPOINT_CELL = PORTS["outside"]
FAN_CELL = 2340
CHECKPOINT_FIELDS = {"tick", "mapId", "mvid", "packed", "payload", "sha256"}
CHECKPOINT_SAVE = Path("Saves/ao-b10-checkpoint.rws")
INPUT_SAVE = Path("Saves/ao-regression-base.rws")
HARDWARE = {"AO_VentDuct": 0, "AO_FloorVentGrille": 2, "AO_DuctFan": 2}
RESTORED_GRID = "port,id,cell,packed"
RESUMED_GAS = "port,portAbs,chainQ,dt,substeps"
RESUMED_NODES = "node,cell,layer,amount,smoke"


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


def verify_checkpoint_save(save, prepared_save, history_text, history, tick, *, delivery=None):
    xml, game_map, component = map_component(save, history_text)
    verify_saved_graph(xml, game_map, component, history, tick)
    tags = xml.findall(".//aoDuctDelivery")
    need(len(tags) == 1 and tags[0] is component.find("aoDuctDelivery") and len(tags[0]) == 0
         and tags[0].text == (EMPTY_LEDGER if delivery is None else delivery["ledger"]),
         "coast empty saved owner ledger" if delivery is None else "coast saved smoke owner ledger")
    grid = grid_data(game_map.find("gasGrid"), "gasDensity", "<I", 250**2)
    packed = {cell: grid[cell] for cell in PORTS.values()}
    if delivery is None:
        need(packed[CHECKPOINT_CELL] == 0, "coast saved packed receiver is not empty")
    else:
        need(all((packed[row["cell"]] & SMOKE_BYTE) == row["giveAfter"] for row in delivery["ports"]),
             "coast saved smoke at all four original ports matches terminal delivery")
    hardware = stopped_hardware(game_map)
    prepared_map = ET.parse(prepared_save).find("./game/maps/li")
    need(hardware == stopped_hardware(prepared_map), "coast checkpoint hardware differs from the pinned fixture")
    need(set(history.nodes) == {(cell, HARDWARE[kind]) for cell, (kind, _, _) in hardware.items()},
         "coast history nodes differ from saved hardware")
    return packed[CHECKPOINT_CELL] if delivery is None else packed


def verify_stopped_history(history, tick, fans, flows, *, delivery_checkpoint=False):
    need((history.map_id, history.tick, history.width, history.height) == (0, tick, 250, 250)
         and len(history.nodes) == 65 and tuple(g[1] for g in history.grilles) == tuple(PORTS.values())
         and history.fan[1:] == (FAN_CELL, 1, 0), "coast history owner, clock and ordered ports")
    chain_cells = tuple(tuple(history.nodes[i][0] for i in chain) for chain in history.chains)
    need(chain_cells == ((FAN_CELL - 1, FAN_CELL, FAN_CELL + 1),), "coast history fan chain")
    need(history.fields["spin"] == (0,), "coast history must have settled fan spin")
    if not delivery_checkpoint:
        need(all(not any(values) for values in history.take.values())
             and all(not any(values) for values in history.concentration.values()),
             "coast history must have zero species balances")
    for cycle, q_field, chain_field in ((CYCLES - 1, "previousGrilleFlow", "previousChainFlow"),
                                        (CYCLES, "grilleFlow", "chainFlow")):
        fan = fans[cycle]
        need(fan["requestedPercent"] == fan["appliedSpeed"] == fan["spin"] == 0
             and tuple(flows[cycle, port] for port in PORTS) == history.fields[q_field]
             and (fan["chainStandardFlow"],) == history.fields[chain_field],
             f"coast saved flow and fan state at cycle {cycle}")


def verify_smoke_ledger(text, history, expected, label):
    header, *records = text.split("|")
    need(header == f"1:{history.map_id}:{history.width}:{history.height}:{len(records)}", f"{label} owner and count")
    balances = {}
    previous = -1
    cells = {str(grille[1]) for grille in history.grilles}
    for record in records:
        fields = record.split(":")
        need(len(fields) == 3 and fields[0] in cells and fields[1] == SPECIES
             and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", fields[2]),
             f"{label} smoke-only original-cell row")
        cell, amount = int(fields[0]), float(fields[2])
        need(cell > previous and math.isfinite(amount) and amount > 0, f"{label} ordered positive balances")
        balances[cell] = amount
        previous = cell
    need(balances == expected, f"{label} give carry mismatch")
    return balances


def verify_delivery_terminal(result, history, fans, ledger):
    def terminal(name, schema, integers, strings="", cycles=(CYCLES,)):
        return [row for row in read_rows(result / name, schema, integers, strings) if row["cycle"] in cycles]

    cycle, = terminal("b10-delivery-cycles.csv", DELIVERY_CYCLES,
                      "cycle launchTick syncTick mapId advected hadAmountRef substeps", "species")
    ports = ordered(terminal("b10-delivery-ports.csv", PORT_ROWS,
                             "cycle port id cell key component open takeBefore take takeAfter giveBefore give giveAfter"), "port", 4)
    nodes = ordered(terminal("b10-delivery-nodes.csv", NODES, "cycle node cell layer key keyOwner chain"), "node", 65)
    chain_rows = terminal("b10-delivery-chains.csv", CHAINS, "cycle chain startKey endKey", cycles=(CYCLES - 1, CYCLES))
    need(len(chain_rows) == 2, "coast terminal and previous chain coverage")
    previous, chain = sorted(chain_rows, key=lambda row: row["cycle"])
    need(cycle["syncTick"] == history.tick and cycle["mapId"] == history.map_id
         and cycle["species"] == SPECIES and cycle["hadAmountRef"] == 1, "coast terminal delivery owner and amount reference")
    need([(p["id"], p["cell"]) for p in ports] == [g[:2] for g in history.grilles]
         and history.nodes == tuple((n["cell"], n["layer"]) for n in nodes)
         and all(p["open"] == 1 for p in ports)
         and history.fields["grilleFlow"] == tuple(p["q"] for p in ports), "coast terminal port, node and flow joins")
    amount = tuple(n["amountAfter"] for n in nodes)
    smoke = tuple(n["concentrationAfter"] for n in nodes)
    take = tuple(p["takeCarryAfter"] for p in ports)
    need(history.fields["amount"] == history.fields.get("amountReference") == amount, "coast terminal node amounts")
    need(history.concentration.get(SPECIES) == smoke and any(smoke)
         and all(not any(values) for key, values in history.concentration.items() if key != SPECIES),
         "coast terminal smoke concentrations")
    need(history.take.get(SPECIES) == take
         and all(not any(values) for key, values in history.take.items() if key != SPECIES), "coast terminal take carries")
    start, middle, end = (nodes[index] for index in history.chains[0])
    need((previous["cycle"], chain["cycle"]) == (CYCLES - 1, CYCLES)
         and all(row["chain"] == 0 and (row["startKey"], row["endKey"]) == (start["key"], end["key"])
                 for row in chain_rows) and middle["chain"] == 0
         and history.fields["chainFlow"] == (chain["q"],) and history.fields["previousChainFlow"] == (previous["q"],)
         and chain["q"] == fans[CYCLES]["chainStandardFlow"] and previous["q"] == fans[CYCLES - 1]["chainStandardFlow"],
         "coast terminal directed chain history")
    gives = {p["cell"]: p["giveCarryAfter"] for p in ports if p["giveCarryAfter"] > 0}
    need(gives, "coast capture must retain a positive smoke balance")
    return dict(ledger=ledger, balances=verify_smoke_ledger(ledger, history, gives, "coast checkpoint ledger"),
                ports=ports, nodes=nodes, chain=chain)


def verify_ports(port_rows, history, *, delivery=None):
    need([row["port"] for row in port_rows] == list(range(len(PORTS)))
         and [(row["id"], row["cell"]) for row in port_rows] == [grille[:2] for grille in history.grilles],
         "coast resumed grille IDs, cells and order")
    for row in port_rows:
        before, after = row["before"], row["after"]
        need(all(type(value) is int and 0 <= value <= 0xffffffff
                 and (delivery is not None or (value & SMOKE_BYTE) == 0) for value in (before, after))
             and (before & SIBLING_BYTES) == (after & SIBLING_BYTES), "coast resumed packed gas readback")
        if delivery is None:
            need(all(row[field] == 0 for field in ("takeBefore", "giveBefore", "takeAfter", "giveAfter")),
                 "coast resumed take/give balance")
        else:
            saved = delivery["ports"][row["port"]]
            need(row["takeBefore"] == saved["takeCarryAfter"] and row["giveBefore"] == saved["giveCarryAfter"],
                 "coast resumed pre-drain carry matches capture")
            need(0 <= row["takeAfter"] <= 1 and math.isfinite(row["giveAfter"]) and row["giveAfter"] >= 0,
                 "coast resumed next-cycle carry bounds")
        need(math.isfinite(row["q"]) and abs(row["q"]) <= 4, "coast resumed standard flow bound")
    need(any(row["q"] != 0 for row in port_rows), "coast resume has no nonzero standard flow")
    return port_rows


def verify_paused_grid(rows, history, packed):
    rows = ordered(rows, "port", 4)
    need([(row["id"], row["cell"]) for row in rows] == [grille[:2] for grille in history.grilles]
         and all(row["packed"] == packed[row["cell"]] for row in rows), "coast paused reload packed port identity")
    return rows


def verify_resumed_mixer(ports, gas_rows, node_rows, delivery, resumed):
    gas = ordered(gas_rows, "port", 4)
    new_nodes = ordered(node_rows, "node", 65)
    node_by_cell = {(row["cell"], row["layer"]): row for row in new_nodes}
    need(len(node_by_cell) == 65 and set(node_by_cell) == {(n["cell"], n["layer"]) for n in delivery["nodes"]},
         "coast resumed node cell/layer coverage")
    dt, substeps, chain_q = gas[0]["dt"], gas[0]["substeps"], gas[0]["chainQ"]
    need(dt == resumed["dt"] and substeps == 1
         and all((r["dt"], r["substeps"], r["chainQ"]) == (dt, substeps, chain_q) and r["portAbs"] >= 1000 for r in gas),
         "coast resumed queued gas settings and chain identity")
    nodes = []
    for old in delivery["nodes"]:
        new = node_by_cell[old["cell"], old["layer"]]
        nodes.append(dict(old, amountBefore=old["amountAfter"], concentrationBefore=old["concentrationAfter"],
                          amountAfter=new["amount"], concentrationAfter=new["smoke"]))
    after_keys = {row["key"]: row["concentrationAfter"] for row in nodes if row["keyOwner"]}
    mixer_ports = []
    takes = []
    for port, saved, step in zip(ports, delivery["ports"], gas, strict=True):
        before, after = (port[key] & SMOKE_BYTE for key in ("before", "after"))
        volume = port["q"] * dt
        demand = before * volume / 5 * 101325 / max(1000., step["portAbs"]) if volume > 0 and before else 0.
        taken = min(math.floor(demand + port["takeBefore"]), before) if volume > 0 and before else 0
        row = dict(key=saved["key"], q=port["q"], portAbs=step["portAbs"], takeRequested=demand, take=taken,
                   takeBefore=before, takeAfter=before - taken, takeCarryBefore=port["takeBefore"],
                   takeCarryAfter=port["takeAfter"], source=taken / volume if taken else 0.,
                   giveBefore=before - taken, give=after - before + taken, giveAfter=after,
                   giveCarryBefore=port["giveBefore"], giveCarryAfter=port["giveAfter"])
        takes.append(take_readback(row, dt))
        mixer_ports.append(row)
    active = int(any(takes) or any(row["concentrationBefore"] > 0 for row in nodes))
    for row in mixer_ports:
        row["offered"] = max(0., -row["q"] * dt) * after_keys[row["key"]] if active else 0.
    chain = dict(delivery["chain"], q=chain_q)
    hold, imbalance, _ = check_mix(mixer_ports, nodes, [chain], dt, active, takes, True)
    gives = [give_readback(row, active)[0] for row in mixer_ports]
    return dict(chainQ=chain_q, dt=dt, substeps=substeps, nodes=len(nodes), actualTake=takes, actualGive=gives,
                newOffer=[row["offered"] for row in mixer_ports], keyHoldDelta=hold,
                modeledSignedVolumeCorrection=imbalance)


def verify_no_release(root):
    need(not (root / "result/b10-delivery-release.csv").exists()
         and not (root / "bootstrap-error.txt").exists() and not (root / "result/failure.txt").exists(),
         "coast checkpoint release or failure artifact")


def verify_restore(capture, restore, launch, receipt, receipt_bytes, history, history_bytes, *, delivery=None,
                   packed=None, partial_delivery=False):
    loaded = obj(restore / "launcher.json")
    expected = dict(schema="ao.regression-launch.v1", fixture=NAME, geometryVersion=5, operation="reload",
                    measure=0, b10Save="Restore", gameVersion=launch["gameVersion"],
                    revision=launch["revision"], assemblySha256=launch["assemblySha256"],
                    baseSaveSha256=receipt["sha256"], loadMethod=launch["loadMethod"])
    need(all(loaded.get(key) == value for key, value in expected.items())
         and loaded.get("b10Coast") is True
         and ("b10Delivery" not in loaded if delivery is None else loaded.get("b10Delivery") == DELIVERY_MODE)
         and Path(loaded["checkpointSource"]).is_absolute()
         and Path(loaded["checkpointSource"]).resolve() == capture.resolve(), "coast restore provenance")
    if delivery is not None:
        need(loaded.get("b10Battery", False) is False and loaded.get("b10MicIntervalGate", False) is False
             and (loaded.get("b10PartialDelivery") is True if partial_delivery
                  else "b10PartialDelivery" not in loaded), "coast delivery restore uses the paused ordinary step")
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
    ports = verify_ports(port_rows, history, delivery=delivery)
    ledger_lines = read(restore / "b10-resumed-ledger.txt").splitlines()
    if delivery is None:
        need(ledger_lines == [EMPTY_LEDGER], "coast resumed empty ledger")
        return dict(step=resumed, command=command, ports=ports, ledger=EMPTY_LEDGER)
    result = restore / "result"
    paused = verify_paused_grid(read_rows(result / "b10-restored-grid.csv", RESTORED_GRID, "port id cell packed"), history, packed)
    mixer = verify_resumed_mixer(ports, read_rows(result / "b10-resumed-gas.csv", RESUMED_GAS, "port substeps"),
                                 read_rows(result / "b10-resumed-nodes.csv", RESUMED_NODES, "node cell layer"), delivery, resumed)
    need(len(ledger_lines) == 1, "coast resumed smoke ledger single line")
    balances = verify_smoke_ledger(ledger_lines[0], history,
                                  {row["cell"]: row["giveAfter"] for row in ports if row["giveAfter"] > 0},
                                  "coast resumed ledger")
    return dict(step=resumed, command=command, ports=ports, ledger=ledger_lines[0], balances=balances,
                pausedPorts=paused, resumedMixer=mixer,
                pausedToPreDrainSmokeDelta=[(row["before"] & SMOKE_BYTE) - (saved["packed"] & SMOKE_BYTE)
                                             for row, saved in zip(ports, paused, strict=True)],
                accountingScope="Resumed drain only. Paused-to-drain vanilla gas changes are separate observations.")


def verify_partial_timing(run, terminal_cycle, saved, history):
    need(saved["anchor"] == 900 and saved["tick"] == 901 and saved["cell"] == PARTIAL_CELL
         and saved["owner"] == history.grilles[0][0] and saved["heat"] == HEAT and saved["moisture"] == MOISTURE,
         "coast partial source joins the final launch, first grille and one-shot inputs")
    need(run["endTick"] == saved["tick"] and terminal_cycle["cycle"] == CYCLES
         and terminal_cycle["launchTick"] == saved["anchor"] and terminal_cycle["syncTick"] == saved["tick"],
         "coast partial final 150th launch and synchronization tick")


def verify_partial_map_owner(xml, game_map, component, history, saved, delivery_ledger):
    need(saved["owner"] == history.grilles[0][0] and saved["cell"] == history.grilles[0][1],
         "coast partial owner resolves to the first saved grille")
    interval_tags = xml.findall(".//aoDuctInterval")
    need(len(interval_tags) == 1 and interval_tags[0] is component.find("aoDuctInterval")
         and len(interval_tags[0]) == 0 and interval_tags[0].text,
         "coast partial checkpoint has one compact interval in the map owner")
    need(delivery_ledger == component.findtext("aoDuctDelivery")
         and len(component.findall("aoDuctDelivery")) == 1,
         "coast partial interval shares the checkpoint owner with the delivery ledger")
    source = decode_interval(interval_tags[0].text, saved, cell=PARTIAL_CELL, v5=True)
    need(base64_magic(interval_tags[0].text) in {COMPACT_MAGIC, OXYGEN_COMPACT_MAGIC,
                                                 STEAM_POINT_COMPACT_MAGIC, OXYGEN_ENVELOPE_MAGIC}
         and source["sourceKey"] == SOURCE_KEY and source["lastAppliedTick"] == 901,
         "coast partial payload is a supported compact R07 source at tick 901")
    capsule = source.get("oxygenCapsule")
    if capsule is not None:
        oxygen = decode_engine_oxygen_percent(game_map, component)
        need(hashlib.sha256(oxygen).hexdigest().upper() == capsule["oxygenGridSha256"],
             "oxygen residual envelope matches saved engine oxygen byte grid")
        source["engineOxygenPercentSha256"] = capsule["oxygenGridSha256"]
    verify_saved_source(game_map, component, saved, cell=PARTIAL_CELL)
    return source


def decode_engine_oxygen_percent(game_map, component):
    grids = [node for parent in (game_map, component)
             for tag in ("engineOxygenPercent", "engineOxygenPercentDeflate") for node in parent.findall(tag)]
    need(len(grids) == 1 and grids[0] is component.find("engineOxygenPercentDeflate") and len(grids[0]) == 0,
         "one stored engine oxygen percent deflate field")
    text = "".join((grids[0].text or "").split())
    maximum_compressed = 250 * 250 + 1024
    need(0 < len(text) <= 4 * ((maximum_compressed + 2) // 3),
         "bounded engine oxygen deflate Base64 length")
    compressed = base64.b64decode(text, validate=True)
    need(base64.b64encode(compressed).decode("ascii") == text,
         "canonical engine oxygen deflate Base64")
    decoder = zlib.decompressobj(-zlib.MAX_WBITS)
    oxygen = decoder.decompress(compressed, 250 * 250 + 1)
    need(len(oxygen) == 250 * 250 and decoder.eof and not decoder.unconsumed_tail and not decoder.unused_data
         and all(value <= 100 for value in oxygen),
         "engine oxygen deflate expands to 62500 byte percentages in range 0..100")
    return oxygen


def verify_incoming_receipt(root, incoming):
    fields = {"schema", "heatCells", "moistureCells", "oxygenCells", "oxygenSha256"}
    actual = exact_fields(read(root / "b10-incoming.txt"), fields, "incoming fields receipt")
    need(actual["schema"] == "ao.b10.incoming.v1"
         and all(actual[key].isascii() and actual[key].isdecimal() for key in
                 ("heatCells", "moistureCells", "oxygenCells"))
         and re.fullmatch(r"[0-9A-F]{64}", actual["oxygenSha256"]),
         "incoming receipt schema, counts and uppercase oxygen digest")
    expected = {"schema": "ao.b10.incoming.v1", **{
        key: str(incoming[key]) for key in ("heatCells", "moistureCells", "oxygenCells")
    }, "oxygenSha256": incoming["oxygenSha256"]}
    need(actual == expected, "incoming receipt matches decoded compact interval")
    return dict(schema=actual["schema"], heatCells=int(actual["heatCells"]),
                moistureCells=int(actual["moistureCells"]), oxygenCells=int(actual["oxygenCells"]),
                oxygenSha256=actual["oxygenSha256"])


def residual_cells(root, *, restored=False, expected=None):
    fields = exact_fields(read(root / "b10-oxygen.txt"), {"residualCellsAtCut", "drainCheckedCells"},
                          "oxygen residual observation")
    count = fields["residualCellsAtCut"]
    need(re.fullmatch(r"0|[1-9][0-9]{0,4}", count) and int(count) <= 62500
         and fields["drainCheckedCells"] == ("62500" if restored else "0"),
         "oxygen residual count and drain coverage")
    if expected is not None:
        need(int(count) == expected, "oxygen residual count matches AOS5 committed residual values")
    return int(count)


def residual_continuity(capture_count, restore_count, capsule):
    if capsule is None:
        return "COUNT_MISMATCH" if capture_count != restore_count else "UNVERIFIED"
    need(capture_count == restore_count == capsule["nonzeroResidualCells"],
         "capture and restore residual counts match AOS5 committed residual values")
    return "VERIFIED_BY_AOS5_AND_FULL_SAVE_HASH"


def verify_air_fields(text, source):
    fields = exact_fields(text, {"staleSeed", "legacySeed", "activeCells", "oxygenSha256"}, "loaded air fields")
    need(fields["oxygenSha256"] == source["engineOxygenPercentSha256"]
         and fields["activeCells"] == str(source["activeCells"])
         and all(fields[key] in ("True", "False") for key in ("staleSeed", "legacySeed")),
         "air field ownership, active temperature coverage and oxygen grid")
    return fields


def verify_partial_checkpoint(capture, history, saved, delivery_ledger, *, restore=None, resumed=None):
    verify_partial_timing(obj(capture / "result/run.json"),
                          read_rows(capture / "result/b10-delivery-cycles.csv", DELIVERY_CYCLES,
                                    "cycle launchTick syncTick mapId", "species")[-1], saved, history)
    xml, game_map, component = map_component(capture / CHECKPOINT_SAVE, history_sidecar(capture)[1])
    source = verify_partial_map_owner(xml, game_map, component, history, saved, delivery_ledger)
    incoming = verify_incoming_receipt(capture, source["incoming"])
    capsule = source.get("oxygenCapsule")
    expected_residual_count = None if capsule is None else capsule["nonzeroResidualCells"]
    residuals = {"captureCells": residual_cells(capture, expected=expected_residual_count),
                 "capsulePresent": capsule is not None}
    if restore is not None:
        restored = partial_receipt(read(restore / "b10-partial.txt"), restored=True, cell=PARTIAL_CELL)
        need(restored["launch"] == 906 and resumed is not None,
             "coast partial restore begins at the first launch after the paused cut")
        if capsule is not None:
            residuals["rebuild"] = verify_air_fields(read(restore / "b10-air-fields.txt"), source)
        observed = verify_restore_receipt(saved, restored, resumed)
        restored_incoming = verify_incoming_receipt(restore, source["incoming"])
        residuals["restoreCells"] = residual_cells(restore, restored=True, expected=expected_residual_count)
        residuals["continuity"] = residual_continuity(residuals["captureCells"], residuals["restoreCells"], capsule)
        return dict(capture=saved, scribe=source, incoming=incoming, residuals=residuals,
                    restoredIncoming=restored_incoming, resumed=observed)
    return dict(capture=saved, scribe=source, incoming=incoming, residuals=residuals)


def base64_magic(payload):
    import base64
    import struct
    blob = base64.b64decode(payload, validate=True)
    return struct.unpack_from("<I", blob)[0]


def inspect(capture, restore=None, *, delivery_checkpoint=False, partial_delivery=False):
    need(not partial_delivery or delivery_checkpoint, "--partial-delivery requires --delivery-checkpoint")
    launch = obj(capture / "launcher.json")
    run = obj(capture / "result/run.json")
    need(launch.get("b10Save") == run.get("b10Save") == "Capture" and "b10Resume" not in launch
         and all(item.get("b10Delivery") == DELIVERY_MODE if delivery_checkpoint else "b10Delivery" not in item
                 for item in (launch, run))
         and (launch.get("b10PartialDelivery") is True if partial_delivery
              else "b10PartialDelivery" not in launch)
         and "b10PartialDelivery" not in run,
         "explicit coast delivery capture" if delivery_checkpoint else "explicit clean coast capture")
    verify_no_release(capture)
    coast = (inspect_coast(capture, map_owner=True, interval_gate=True, delivery_checkpoint=True,
                           **({"partial_delivery": True} if partial_delivery else {}))
             if delivery_checkpoint else inspect_coast(capture))
    if delivery_checkpoint:
        delivery_audit = audit_delivery(capture, coast=True, delivery_checkpoint=True,
                                        **({"partial_delivery": True} if partial_delivery else {}))
        need(delivery_audit["deliveryMode"] == DELIVERY_MODE, "explicit audited coast delivery checkpoint")
    path = capture / "b10-checkpoint.txt"
    receipt_bytes = path.read_bytes()
    receipt = exact_fields(receipt_bytes.decode("utf-8-sig"), CHECKPOINT_FIELDS, "coast checkpoint receipt")
    tick = run["endTick"]
    need(receipt["tick"] == str(tick) and receipt["mapId"] == "0"
         and (delivery_checkpoint or receipt["packed"] == "0" and receipt["payload"] == EMPTY_LEDGER)
         and UUID(receipt["mvid"]) == UUID(coast["assemblyMvid"])
         and receipt["sha256"] == save_digest(capture / CHECKPOINT_SAVE), "coast checkpoint producer identity")
    history_bytes, history_text = history_sidecar(capture)
    history = decode_history(history_text)
    flows = {(int(row["cycle"]), row["port"]): float(row["standardVolumeFlow"])
             for row in rows(capture / "result/flows.csv")}
    fans = coast["fan"]["history"]
    verify_stopped_history(history, tick, fans, flows, delivery_checkpoint=delivery_checkpoint)
    delivery = (verify_delivery_terminal(capture / "result", history, fans, receipt["payload"])
                if delivery_checkpoint else None)
    packed = verify_checkpoint_save(capture / CHECKPOINT_SAVE, capture / INPUT_SAVE, history_text, history, tick,
                                     delivery=delivery)
    receiver = packed[CHECKPOINT_CELL] if delivery_checkpoint else packed
    need(receipt["packed"] == str(receiver), "coast checkpoint receipt packed receiver")
    partial = None
    if partial_delivery:
        partial_saved = partial_receipt(read(capture / "b10-partial.txt"), cell=PARTIAL_CELL)
        need(partial_saved["tick"] == run["endTick"] == int(receipt["tick"]),
             "coast partial receipt and checkpoint tick")
    resumed = (None if restore is None else
               verify_restore(capture, restore, launch, receipt, receipt_bytes, history, history_bytes,
                              delivery=delivery, packed=packed, partial_delivery=partial_delivery))
    if partial_delivery:
        partial = verify_partial_checkpoint(capture, history, partial_saved, receipt["payload"], restore=restore,
                                            resumed=None if resumed is None else resumed["step"])
    report = dict(schema="ao.b10.coast-checkpoint-audit.v1", cycles=CYCLES, tick=tick, mapId=history.map_id,
                numericalDisposition=coast["numericalDisposition"], selectedReferences=coast["selectedReferences"],
                firstSnappedCycle=coast["fan"]["firstSnappedCycle"], assemblyMvid=coast["assemblyMvid"],
                assemblySha256=coast["assemblySha256"], baseSaveSha256=coast["baseSaveSha256"],
                checkpointSha256=receipt["sha256"], checkpointCell=CHECKPOINT_CELL, packed=receiver,
                ledger=receipt["payload"], historySha256=history.checksum, historyBytes=history.size,
                nodes=len(history.nodes), fanId=history.fan[0], spin=history.fields["spin"][0],
                ports=[dict(port=name, id=grille[0], cell=grille[1], q=q)
                       for name, grille, q in zip(PORTS, history.grilles, history.fields["grilleFlow"], strict=True)],
                resumed=resumed)
    if delivery_checkpoint:
        report.update(deliveryMode=DELIVERY_MODE, packedPorts=packed, balances=delivery["balances"])
    if partial_delivery:
        report["partialDelivery"] = partial
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("restore", type=Path, nargs="?")
    parser.add_argument("--delivery-checkpoint", action="store_true")
    parser.add_argument("--partial-delivery", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(inspect(args.capture, args.restore, delivery_checkpoint=args.delivery_checkpoint,
                                partial_delivery=args.partial_delivery),
                        indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
