"""Audit the isolated R07Bridge partial-interval Scribe and one-step resume receipts."""

import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import struct

from audit_b10_bounded_delivery import CYCLES, read_rows
from audit_b10_history import history_sidecar, inspect as inspect_history, map_component, saved_cell
from audit_b10_resume import audit as audit_resume, exact_fields
from inspect_b10_cycle_fault import need, obj, read


SCHEMA = "ao.b10.partial.v1"
MAGIC = 0x31534F41
COMPACT_MAGIC = 0x32534F41
MAP_SIZE = 250
CELL = 2346
SOURCE_KEY = "b10-partial"
HEAT, MOISTURE = .125, .03125
HEAT_RATE, MOISTURE_RATE = .03125, .015625
CAPTURE_FIELDS = {"schema", "anchor", "tick", "mapId", "cell", "source", "owner", "sha256", "heat", "moisture"}
RESTORE_FIELDS = {"launch", "elapsed", "represented", "beforeHeat", "beforeMoisture", "drainedHeat",
                  "drainedMoisture", "appliedHeat", "appliedMoisture", "workerHeat", "workerMoisture"}
SOURCE_ZERO_FIELDS = ("groundTemperaturePerTick", "mistPerTick", "windEastPerTick", "windNorthPerTick",
                      "pressurePerTick", "oxygenPercentPerTick", "targetWindEast", "targetWindNorth",
                      "targetWindBlendPerTick")
HEADER = struct.Struct("<7i")
CELL_BITS = struct.Struct("<3I")
COMPACT_CELL = struct.Struct("<iiII")  # Count and the isolated fixture's single queued cell.
SOURCE = struct.Struct("<10iH")


def single(value):
    v = float(value)
    need(math.isfinite(v) and abs(v) <= 3.4028234663852886e38, "finite binary32 partial input")
    return struct.unpack("<f", struct.pack("<f", v))[0]


def integer(value, label):
    need(re.fullmatch(r"0|[1-9][0-9]{0,9}", value) and int(value) <= 2**31 - 1,
         f"canonical partial integer {label}")
    return int(value)


def receipt(text, *, restored=False):
    fields = CAPTURE_FIELDS | RESTORE_FIELDS if restored else CAPTURE_FIELDS
    data = exact_fields(text, fields, "partial interval receipt")
    for key in ("anchor", "tick", "mapId", "cell", "source", "owner"):
        data[key] = integer(data[key], key)
    for key in ("heat", "moisture"):
        data[key] = single(data[key])
    need(data["schema"] == SCHEMA and data["mapId"] == 0 and data["cell"] == CELL
         and data["anchor"] > 0 and data["anchor"] % 6 == 0 and data["tick"] == data["anchor"] + 1
         and data["source"] > 0 and data["owner"] > 0
         and (data["heat"], data["moisture"]) == (HEAT, MOISTURE)
         and re.fullmatch(r"[0-9A-F]{64}", data["sha256"]), "partial source identity and terminal interval")
    if restored:
        for key in ("launch", "elapsed", "represented"):
            data[key] = integer(data[key], key)
        for key in RESTORE_FIELDS - {"launch", "elapsed", "represented"}:
            data[key] = single(data[key])
    return data


def decode_interval(text, saved):
    slot_count = MAP_SIZE**2
    mask_size = (slot_count + 7) // 8
    dense_offset = HEADER.size + slot_count * CELL_BITS.size
    compact_offset = HEADER.size + mask_size + COMPACT_CELL.size
    key_bytes = SOURCE_KEY.encode("utf-8")
    trailer_size = SOURCE.size + len(key_bytes) + 32
    lengths = (dense_offset + trailer_size, compact_offset + trailer_size)
    need(isinstance(text, str) and len(text) in {4 * ((length + 2) // 3) for length in lengths},
         "partial interval Base64 size")
    blob = base64.b64decode(text, validate=True)
    need(len(blob) in lengths and base64.b64encode(blob).decode("ascii") == text, "canonical partial interval Base64")
    body, checksum = memoryview(blob)[:-32], blob[-32:]
    need(hashlib.sha256(body).digest() == checksum and hashlib.sha256(blob).hexdigest().upper() == saved["sha256"],
         "partial interval body checksum and receipt byte hash")
    magic, *identity = HEADER.unpack_from(body)
    offsets = {MAGIC: dense_offset, COMPACT_MAGIC: compact_offset}
    need(magic in offsets and len(blob) == offsets[magic] + trailer_size
         and identity == [saved["mapId"], MAP_SIZE, MAP_SIZE, saved["tick"], saved["anchor"], 1],
         "partial interval binary header, owner and cursor")
    source_offset = offsets[magic]
    heat_bits, moisture_bits = struct.unpack("<II", struct.pack("<ff", HEAT, MOISTURE))
    if magic == COMPACT_MAGIC:
        mask_end = HEADER.size + mask_size
        mask = body[HEADER.size:mask_end]
        if slot_count % 8:
            need(mask[-1] >> (slot_count % 8) == 0, "compact partial interval obstacle mask padding")
        count, cell, heat, moisture = COMPACT_CELL.unpack_from(body, mask_end)
        need(count == 1 and cell == CELL, "compact partial interval must have exactly one queued input at the source cell")
        target_mask = float((mask[cell // 8] >> (cell % 8)) & 1)
        need(target_mask > 0 and (heat, moisture) == (heat_bits, moisture_bits), "active cell and exact queued input bits")
    else:
        target_mask = None
        for cell, (mask, heat, moisture) in enumerate(CELL_BITS.iter_unpack(body[HEADER.size:source_offset])):
            need(mask & 0x7f800000 != 0x7f800000, "partial interval obstacle mask must be finite")
            if cell == CELL:
                target_mask, = struct.unpack("<f", struct.pack("<I", mask))
                need(target_mask > 0 and (heat, moisture) == (heat_bits, moisture_bits), "active cell and exact queued input bits")
            else:
                need(heat == moisture == 0, f"unrelated incoming heat/moisture bits at cell {cell}")
    heat_rate, moisture_rate = struct.unpack("<ii", struct.pack("<ff", HEAT_RATE, MOISTURE_RATE))
    expected = (saved["source"], saved["owner"], CELL, 0, 0, heat_rate, moisture_rate,
                saved["tick"], saved["tick"], 0, len(key_bytes))
    need(SOURCE.unpack_from(body, source_offset) == expected and body[source_offset + SOURCE.size:] == key_bytes,
         "partial binary continuous-source identity, rates and cursor")
    return dict(payloadBytes=len(blob), bodySha256=checksum.hex().upper(), obstacleMaskAtSource=target_mask,
                sourceKey=SOURCE_KEY, lastAppliedTick=saved["tick"], patchLastAppliedTick=saved["tick"],
                lastApplicationDeltaTicks=0, temperaturePerTick=HEAT_RATE, moisturePerTick=MOISTURE_RATE)


def verify_saved_source(game_map, component, saved):
    need(len(component.findall("atmosphereContinuousSources")) == 1, "one Scribe source registry")
    registry = component.find("atmosphereContinuousSources")
    need(len(registry) == 1 and registry[0].tag == "li", "exactly one Scribe continuous source")
    source = registry[0]
    need(len(source) == len({child.tag for child in source}) and all(len(child) == 0 for child in source),
         "unambiguous Scribe source fields")
    thing_id = f"AO_FloorVentGrille{saved['owner']}"
    owners = [thing for thing in game_map.findall("things/thing") if thing.findtext("id") == thing_id]
    need(len(owners) == 1 and owners[0].findtext("def") == "AO_FloorVentGrille"
         and owners[0].findtext("map") == str(saved["mapId"])
         and saved_cell(owners[0].findtext("pos"), MAP_SIZE, MAP_SIZE) == CELL
         and source.findtext("owner") == f"Thing_{thing_id}", "Scribe source owner is the first room grille")
    expected = dict(id=str(saved["source"]), cellIndex=str(CELL), sourceKey=SOURCE_KEY, lastAppliedTick=str(saved["tick"]))
    need(all(source.findtext(key) == value for key, value in expected.items())
         and source.findtext("patchLastAppliedTick", str(saved["tick"])) == str(saved["tick"])
         and source.findtext("ownerOffsetX", "0") == source.findtext("ownerOffsetZ", "0") == "0",
         "Scribe source id, cell, key, offsets and cursor")
    need(single(source.findtext("temperaturePerTick")) == HEAT_RATE
         and single(source.findtext("moisturePerTick")) == MOISTURE_RATE
         and all(single(source.findtext(key, "0")) == 0 for key in SOURCE_ZERO_FIELDS)
         and source.findtext("maintainTargetWind", "False") == "False", "Scribe source rates")


def verify_restore_receipt(saved, restored, resumed):
    need(all(restored[key] == saved[key] for key in CAPTURE_FIELDS), "same partial owner, clock and payload bytes after load")
    launch = saved["anchor"] + 6
    need(restored["launch"] == resumed["launch"] == launch and resumed["tick"] == saved["tick"]
         and restored["elapsed"] == launch - saved["tick"] == 5 and restored["represented"] == resumed["represented"] == 6,
         "resume launches exactly six ticks after the terminal launch and consumes five unrepresented source ticks")
    observed = {}
    for suffix, one_shot, rate in (("Heat", HEAT, HEAT_RATE), ("Moisture", MOISTURE, MOISTURE_RATE)):
        before, drained, applied, worker = (restored[prefix + suffix] for prefix in ("before", "drained", "applied", "worker"))
        need(drained == single(before + one_shot), f"one restored input addition: {suffix}")
        need(applied == single(drained + single(restored["elapsed"] * rate)), f"five ticks of continuous source: {suffix}")
        observed[suffix.lower()] = dict(beforeDrain=before, afterDrain=drained, afterContinuousSource=applied,
                                       workerPending=worker, workerMinusContinuousSource=worker - applied)
    return observed


def verify_idle_payment(text, release_csv, tick):
    # The standard resume audit checks the packed words, ledger and payment arithmetic.
    rows = release_csv.splitlines()
    need(len(rows) == 2, "idle payment release row")
    identity = f"40,{tick},0,2355,AO_BlindSmoke,"
    need(rows[1].startswith(identity), "idle payment release identity")
    expected = dict(schema="ao.b10.idle.v1", tick=str(tick), steps="0", pending="0", cell="2355",
                    species="AO_BlindSmoke", receiver="settled_graph", release=rows[1][len(identity):])
    actual = exact_fields(text, set(expected), "idle payment")
    need(actual == expected, "idle payment, original cell and settled graph")
    return actual


def audit(capture, restore=None, *, idle_payment=False):
    need(not idle_payment or restore is not None, "idle payment requires a restore")
    launch = obj(capture / "launcher.json")
    need(launch.get("b10PartialDelivery") is True and launch.get("b10Save") == "Capture"
         and launch.get("b10Delivery") == "R07Bridge" and "b10Resume" not in launch, "explicit partial delivery capture")
    saved = receipt(read(capture / "b10-partial.txt"))
    if restore is None:
        history, resume = inspect_history(capture), None
    else:
        restore_launch = obj(restore / "launcher.json")
        need(restore_launch.get("b10PartialDelivery") is True and restore_launch.get("b10Save") == "Restore"
             and Path(restore_launch.get("checkpointSource", "")).is_absolute()
             and Path(restore_launch["checkpointSource"]).resolve() == capture.resolve(), "explicit matched partial delivery restore")
        checkpoint_owner = f"{saved['tick']},0,250,250"
        need(read(restore / "baseline.txt").strip() == read(restore / "autoload-identity-confirmed.txt").strip()
             == checkpoint_owner, "restored paused checkpoint tick and map owner")
        resume = audit_resume(capture, restore)
        receipt_path = restore / "b10-idle-payment.txt"
        need(receipt_path.is_file() == idle_payment, "idle payment requires matching --idle-payment")
        if idle_payment:
            resume["idlePayment"] = verify_idle_payment(
                read(receipt_path), read(restore / "result/b10-delivery-release.csv"), resume["resume"]["tick"])
        history = resume["history"]
    cycles = read_rows(capture / "result/b10-delivery-cycles.csv", CYCLES, "cycle launchTick syncTick mapId", "species")
    terminal = cycles[-1]
    need(terminal["cycle"] == 40 and terminal["launchTick"] == saved["anchor"]
         and terminal["syncTick"] == saved["tick"] == history["tick"]
         and terminal["mapId"] == saved["mapId"] == history["mapId"]
         and saved["owner"] == history["grilleIds"][0], "partial checkpoint joins terminal launch and first grille")
    xml, game_map, component = map_component(capture / "Saves/ao-b10-checkpoint.rws", history_sidecar(capture)[1])
    tags = xml.findall(".//aoDuctInterval")
    need(len(tags) == 1 and tags[0] is component.find("aoDuctInterval") and len(tags[0]) == 0,
         "one partial interval byte payload in the saved map owner")
    ledger = [line[len("payload="):] for line in read(capture / "b10-checkpoint.txt").splitlines() if line.startswith("payload=")]
    tags_ledger = xml.findall(".//aoDuctDelivery")
    need(len(tags_ledger) == 1 and tags_ledger[0] is component.find("aoDuctDelivery") and len(tags_ledger[0]) == 0
         and ledger == [tags_ledger[0].text], "saved partial interval and gas ledger share the checkpoint map owner")
    source = decode_interval(tags[0].text, saved)
    verify_saved_source(game_map, component, saved)
    observed = None if restore is None else verify_restore_receipt(
        saved, receipt(read(restore / "b10-partial.txt"), restored=True), resume["resume"])
    return dict(schema="ao.b10.partial.audit.v1", capture=saved, scribe=source, history=history,
                resume=resume, pendingObservations=observed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("restore", type=Path, nargs="?")
    parser.add_argument("--idle-payment", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.capture, args.restore, idle_payment=args.idle_payment), indent=2, allow_nan=False))
