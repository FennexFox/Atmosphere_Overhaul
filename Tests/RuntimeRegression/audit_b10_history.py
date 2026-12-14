"""Check the retained duct history in the isolated R07Bridge checkpoint."""

import argparse
import base64
import binascii
import hashlib
import json
import math
import struct
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from audit_b10_bounded_delivery import (
    CHAINS, CYCLES, NODES, PORT_CELLS, PORT_ROWS, SPECIES,
    audit, checkpoint, ordered, read_rows,
)
from inspect_b10_accounting import need
from inspect_b10_cycle_fault import obj


TAG = "aoDuctHistory"
COMPONENT = "AtmosphereOverhaul.RimWorld.AtmosphereMapComponent"
MAX_BYTES = 1024 * 1024
NODE_FIELDS = ("temperature", "vapor", "mist", "oxygen", "pressure", "amount")
GRILLE_FIELDS = ("grilleFlow", "previousGrilleFlow", "grilleThrottle")
CHAIN_FIELDS = ("chainFlow", "previousChainFlow", "chainThrottle")
FAN = "cycle,gameTick,commandPercent,sampledSpeed,spinFraction,fanHeadPa,fanFlowM3s,chainStandardFlow,fanWatts"
ROTATIONS = ((0, 1), (1, 0), (0, -1), (-1, 0))


@dataclass(frozen=True)
class History:
    map_id: int
    tick: int
    width: int
    height: int
    nodes: tuple
    grilles: tuple
    fan: tuple
    chains: tuple
    fields: dict
    concentration: dict
    take: dict
    checksum: str
    size: int


class BinaryHistory:
    def __init__(self, body):
        self.body = body
        self.offset = 0

    def read(self, format):
        layout = struct.Struct("<" + format)
        need(self.offset + layout.size <= len(self.body), "truncated history body")
        values = layout.unpack_from(self.body, self.offset)
        self.offset += layout.size
        return values

    def integer(self):
        return self.read("i")[0]

    def doubles(self, count):
        row = self.read(f"{count}d")
        need(all(math.isfinite(value) for value in row), "nonfinite history value")
        return row

    def species(self, count):
        result = {}
        previous = b""
        records = self.integer()
        need(0 <= records <= 64, "history species count")
        for _ in range(records):
            size = self.read("B")[0]
            if size & 128:
                size = (size & 127) | (self.read("B")[0] << 7)
                need(128 <= size <= 256, "noncanonical history species length")
            need(0 < size <= 256, "history species length")
            key = self.read(f"{size}s")[0].decode("utf-8", errors="strict")
            sequence = key.encode("utf-16-be")  # StringComparer.Ordinal uses UTF-16 code units.
            need(not key.isspace() and sequence > previous, "duplicate or unordered history species")
            previous = sequence
            result[key] = self.doubles(count)
        return result


def decode_history(text):
    need(0 < len(text) <= 4 * ((MAX_BYTES + 2) // 3), "history base64 length")
    try:
        data = base64.b64decode(text, validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValueError("invalid history base64") from error
    need(32 < len(data) <= MAX_BYTES and base64.b64encode(data).decode("ascii") == text,
         "noncanonical history base64")
    body, trailer = data[:-32], data[-32:]
    need(hashlib.sha256(body).digest() == trailer, "history checksum")
    reader = BinaryHistory(body)
    version, map_id, tick, width, height, count = reader.read("6i")
    need(version == 1 and map_id >= 0 and tick >= 0 and width > 0 and height > 0
         and width * height <= 2**31 - 1 and 0 < count <= 1024, "history header")
    nodes = tuple(reader.read("iB") for _ in range(count))
    cells = {cell: layer for cell, layer in nodes}
    need(len(cells) == count and all(0 <= cell < width * height and layer in (0, 2)
                                    for cell, layer in nodes), "history node cells or layers")
    grilles = tuple(reader.read("5i") for _ in range(4))
    fan = reader.read("4i")
    ids = [grille[0] for grille in grilles] + [fan[0]]
    ports = {grille[1] for grille in grilles}
    need(len(set(ids)) == 5 and min(ids) > 0 and len(ports) == 4
         and all((duct, nx, nz) == (port, 0, 0) and cells.get(port) == 2
                 for _, port, duct, nx, nz in grilles)
         and cells.get(fan[1]) == 2 and fan[1] not in ports and fan[2:] in ROTATIONS,
         "history device identities")
    chain_count = reader.integer()
    need(1 <= chain_count <= count, "history chain count")
    chains = []
    for _ in range(chain_count):
        length = reader.integer()
        need(3 <= length <= count, "history chain length")
        chain = reader.read(f"{length}i")
        need(len(set(chain)) == length and all(0 <= node < count for node in chain),
             "history chain node indices")
        chains.append(chain)
    reference = reader.read("B")[0]
    need(reference in (0, 1), "noncanonical history amount reference flag")
    fields = {name: reader.doubles(count) for name in NODE_FIELDS}
    fields.update((name, reader.doubles(len(grilles))) for name in GRILLE_FIELDS)
    fields.update((name, reader.doubles(chain_count)) for name in CHAIN_FIELDS)
    fields["spin"] = reader.doubles(1)
    if reference:
        fields["amountReference"] = reader.doubles(count)
    concentration = reader.species(count)
    take = reader.species(len(grilles))
    amount_reference = fields.get("amountReference", fields["amount"])
    need(reader.offset == len(body), "trailing history body bytes")
    need(all(value >= 0 for value in fields["pressure"])
         and all(value > 0 for value in fields["amount"] + amount_reference), "history pressure or amount")
    need(all(0 < throttle <= 1 for throttle in fields["chainThrottle"] + fields["grilleThrottle"])
         and 0 <= fields["spin"][0] <= 1, "history throttle or fan spin")
    need(all(value >= 0 and math.isfinite(value * amount) for row in concentration.values()
             for value, amount in zip(row, amount_reference, strict=True)), "history species concentration")
    need(all(0 <= value <= 1 for row in take.values() for value in row), "history take remainder")
    return History(map_id, tick, width, height, nodes, grilles, fan, tuple(chains), fields,
                   concentration, take, trailer.hex(), len(data))


def history_sidecar(root):
    raw = (root / "b10-history.txt").read_bytes()
    return raw, raw.removesuffix(b"\n").removesuffix(b"\r").decode("ascii")


def map_component(save, text):
    xml = ET.parse(save).getroot()
    maps = xml.findall("./game/maps/li")
    need(xml.tag == "savegame" and len(maps) == 1, "history save map identity")
    game_map = maps[0]
    owners = [node for node in game_map.findall("components/li") if node.get("Class") == COMPONENT]
    need(len(owners) == 1, "history save map component")
    component = owners[0]
    tags = xml.findall(f".//{TAG}")
    need(len(tags) == 1 and tags[0] is component.find(TAG) and not len(tags[0]) and tags[0].text == text,
         "saved XML and history sidecar differ")
    return xml, game_map, component


def saved_cell(position, width, height):
    pieces = position.removeprefix("(").removesuffix(")").split(",")
    need(len(pieces) == 3 and position.startswith("(") and position.endswith(")"), "saved device position")
    x, y, z = map(int, pieces)
    need(0 <= x < width and y == 0 and 0 <= z < height, "saved device position range")
    return z * width + x


def f32(value):
    return struct.pack("<f", float(value))


def verify_saved_graph(xml, game_map, component, history, tick):
    need(game_map.findtext("uniqueID") == str(history.map_id)
         and tuple(map(int, game_map.findtext("mapInfo/size").strip("()").split(","))) == (history.width, 1, history.height)
         and int(xml.findtext("./game/tickManager/ticksGame")) == tick == history.tick, "history save owner and tick")
    devices = {"AO_FloorVentGrille": [], "AO_DuctFan": []}
    for thing in game_map.findall("things/thing"):
        name = thing.findtext("def")
        if name in devices:
            thing_id = thing.findtext("id")
            need(thing_id.startswith(name) and thing.findtext("map") == str(history.map_id), "saved device map and ID")
            devices[name].append((int(thing_id[len(name):]),
                                  saved_cell(thing.findtext("pos"), history.width, history.height), thing))
    need(len(devices["AO_FloorVentGrille"]) == 4 and
         {(i, cell) for i, cell, _ in devices["AO_FloorVentGrille"]} == {g[:2] for g in history.grilles},
         "saved grille things differ from history")
    need(len(devices["AO_DuctFan"]) == 1, "saved fan thing coverage")
    fan_id, fan_cell, fan = devices["AO_DuctFan"][0]
    rotation = int(fan.findtext("rot", "0"))
    need(0 <= rotation < len(ROTATIONS) and (fan_id, fan_cell, *ROTATIONS[rotation]) == history.fan,
         "saved fan identity or orientation differs from history")

    node_rows = component.findall("ductCells/li")
    need(tuple(int(row.findtext("c", "0")) for row in node_rows) == tuple(cell for cell, _ in history.nodes),
         "saved duct cell order differs from history")
    for index, row in enumerate(node_rows):
        for field, tag, default in (("temperature", "t", "20"), ("vapor", "e", "0"),
                                    ("mist", "m", "0"), ("oxygen", "o", "21")):
            need(f32(row.findtext(tag, default)) == f32(history.fields[field][index]),
                 f"saved {field} differs at duct node {index}")
        species = [entry.text for entry in row.findall("gas/li")]
        values = [f32(entry.text) for entry in row.findall("gasConc/li")]
        expected = {key: f32(values[index]) for key, values in history.concentration.items() if values[index] > 0}
        need(len(set(species)) == len(species) == len(values) and dict(zip(species, values)) == expected,
             f"saved species differs at duct node {index}")
    flow_ids = [int(entry.text) for entry in component.findall("ductGrilleFlows/keys/li")]
    flows = [f32(entry.text) for entry in component.findall("ductGrilleFlows/values/li")]
    need(len(set(flow_ids)) == len(flow_ids) == len(flows) == 4 and
         dict(zip(flow_ids, flows)) == {state[0]: f32(q) for state, q in zip(history.grilles, history.fields["grilleFlow"])},
         "saved grille flows differ from history")


def verify_terminal(result, history, tick):
    def last(name, schema, integers, strings="", cycles=(40,)):
        return [row for row in read_rows(result / name, schema, integers, strings) if row["cycle"] in cycles]

    cycle, = last("b10-delivery-cycles.csv", CYCLES, "cycle syncTick mapId hadAmountRef", "species")
    port_rows = last("b10-delivery-ports.csv", PORT_ROWS, "cycle port id cell open", cycles=(39, 40))
    ports = ordered([p for p in port_rows if p["cycle"] == 40], "port", 4)
    previous_ports = ordered([p for p in port_rows if p["cycle"] == 39], "port", 4)
    nodes = ordered(last("b10-delivery-nodes.csv", NODES, "cycle node cell layer key chain"), "node", 42)
    previous_chain, chain = last("b10-delivery-chains.csv", CHAINS, "cycle chain startKey endKey", cycles=(39, 40))
    fan, = last("fan.csv", FAN, "cycle gameTick commandPercent")
    fixture = json.loads((result / "fixture.json").read_text(encoding="utf-8-sig"))
    need((history.map_id, history.width, history.height) == (0, 250, 250)
         and cycle["mapId"] == history.map_id and cycle["syncTick"] == fan["gameTick"] == history.tick == tick
         and cycle["species"] == SPECIES and cycle["hadAmountRef"] == 1, "cycle-40 history owner")
    need(tuple(port["cell"] for port in ports) == PORT_CELLS
         and tuple(g[:2] for g in history.grilles) == tuple((p["id"], p["cell"]) for p in ports)
         and history.nodes == tuple((n["cell"], n["layer"]) for n in nodes), "terminal grille and node identities")
    need(all(p["open"] == 1 for p in ports + previous_ports)
         and history.fields["grilleFlow"] == tuple(p["q"] for p in ports)
         and history.fields["previousGrilleFlow"] == tuple(p["q"] for p in previous_ports), "terminal grille flow history")
    amount = tuple(n["amountAfter"] for n in nodes)
    concentration = tuple(n["concentrationAfter"] for n in nodes)
    take = tuple(p["takeCarryAfter"] for p in ports)
    need(history.fields["amount"] == history.fields.get("amountReference") == amount, "terminal duct amount reference")
    need(history.concentration.get(SPECIES) == concentration and any(concentration), "terminal tracer concentration")
    need(history.take.get(SPECIES) == take and any(take), "terminal tracer take requests")

    _, cell, dx, dz = history.fan
    need((cell, dx, dz) == (fixture["fanX"] + fixture["fanZ"] * history.width,
                            fixture["fanDirX"], fixture["fanDirZ"])
         and fan["commandPercent"] == 100 and fan["sampledSpeed"] == 1
         and 0 < fan["spinFraction"] == history.fields["spin"][0] <= 1, "terminal fan identity and spin")
    need(len(history.chains) == 1 and len(history.chains[0]) == 3, "terminal fan chain coverage")
    start, middle, end = (nodes[index] for index in history.chains[0])
    step = dx + history.width * dz
    need((start["cell"], middle["cell"], end["cell"]) == (cell - step, cell, cell + step)
         and (start["key"], middle["chain"], end["key"]) == (chain["startKey"], 0, chain["endKey"])
         and chain["chain"] == 0 and history.fields["chainFlow"] == (chain["q"],)
         and (previous_chain["cycle"], chain["cycle"], previous_chain["chain"]) == (39, 40, 0)
         and history.fields["previousChainFlow"] == (previous_chain["q"],)
         and fan["chainStandardFlow"] == chain["q"], "terminal directed fan chain")


def mapped_capture(launch, run):
    if all("b10MapOwner" not in row for row in (launch, run)):
        return False
    need(launch.get("b10PartialDelivery") is True and all(
        row.get("b10MapOwner") == "FullFan" and row.get("b10Save") == "Capture" and
        row.get("b10Delivery") == "R07Bridge" and not row.get("b10MicIntervalGate") for row in (launch, run)),
        "mapped R07 history needs unheld FullFan partial capture")
    return True


def inspect(capture, restore=None):
    mapped = mapped_capture(obj(capture / "launcher.json"), obj(capture / "result/run.json"))
    report = audit(capture, inflight_grille=mapped)
    checkpoint(capture, report, restore)
    raw, text = history_sidecar(capture)
    history = decode_history(text)
    receipt = dict(line.split("=", 1) for line in (capture / "b10-checkpoint.txt").read_text(encoding="utf-8-sig").splitlines())
    tick = int(receipt["tick"])
    xml = map_component(capture / "Saves" / "ao-b10-checkpoint.rws", text)
    verify_saved_graph(*xml, history, tick)
    verify_terminal(capture / "result", history, tick)
    if restore is not None:
        reload_raw, reload_text = history_sidecar(restore)
        need(reload_raw == raw, "restored history bytes changed")
        map_component(restore / "Saves" / "ao-regression-base.rws", reload_text)
    return {"schema": "ao.b10.duct-history-audit.v1", "mapId": history.map_id, "tick": history.tick,
            "saveSha256": receipt["sha256"], "bodySha256": history.checksum, "historyBytes": history.size,
            "nodes": len(history.nodes), "grilleIds": [g[0] for g in history.grilles],
            "fanId": history.fan[0], "fanCell": history.fan[1], "fanSpin": history.fields["spin"][0],
            "tracerTakeRequests": history.take[SPECIES], "restored": restore is not None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--restore", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.capture, args.restore), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
