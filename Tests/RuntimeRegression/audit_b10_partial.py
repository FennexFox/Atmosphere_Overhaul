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
OXYGEN_COMPACT_MAGIC = 0x33534F41
STEAM_POINT_COMPACT_MAGIC = 0x34534F41
OXYGEN_ENVELOPE_MAGIC = 0x35534F41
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
COMPACT_INPUT = struct.Struct("<iII")
COMPACT_OXYGEN_CELL = struct.Struct("<iIII")  # Cell and raw heat/moisture/oxygen float bits.
COMPACT_POINT_CELL = struct.Struct("<iI")
RESIDUAL_CELL = struct.Struct("<iI")
SOURCE = struct.Struct("<10iH")
MAX_INTERVAL_BYTES = 750113


def single(value):
    v = float(value)
    need(math.isfinite(v) and abs(v) <= 3.4028234663852886e38, "finite binary32 partial input")
    return struct.unpack("<f", struct.pack("<f", v))[0]


def integer(value, label):
    need(re.fullmatch(r"0|[1-9][0-9]{0,9}", value) and int(value) <= 2**31 - 1,
         f"canonical partial integer {label}")
    return int(value)


def receipt(text, *, restored=False, cell=CELL):
    fields = CAPTURE_FIELDS | RESTORE_FIELDS if restored else CAPTURE_FIELDS
    data = exact_fields(text, fields, "partial interval receipt")
    for key in ("anchor", "tick", "mapId", "cell", "source", "owner"):
        data[key] = integer(data[key], key)
    for key in ("heat", "moisture"):
        data[key] = single(data[key])
    need(data["schema"] == SCHEMA and data["mapId"] == 0 and data["cell"] == cell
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


def decode_interval(text, saved, *, cell=CELL, v5=False):
    need(cell == saved["cell"], "partial interval expected source cell")
    slot_count = MAP_SIZE**2
    mask_size = (slot_count + 7) // 8
    dense_offset = HEADER.size + slot_count * CELL_BITS.size
    key_bytes = SOURCE_KEY.encode("utf-8")
    trailer_size = SOURCE.size + len(key_bytes) + 32
    need(isinstance(text, str) and 0 < len(text) <= 4 * ((MAX_INTERVAL_BYTES + 2) // 3),
         "partial interval Base64 size")
    blob = base64.b64decode(text, validate=True)
    need(base64.b64encode(blob).decode("ascii") == text, "canonical partial interval Base64")
    need(len(blob) <= MAX_INTERVAL_BYTES, "partial interval exceeds the 750113-byte cap")
    need(len(blob) >= HEADER.size + trailer_size, "partial interval Base64 size")
    body, checksum = memoryview(blob)[:-32], blob[-32:]
    need(hashlib.sha256(body).digest() == checksum and hashlib.sha256(blob).hexdigest().upper() == saved["sha256"],
         "partial interval body checksum and receipt byte hash")
    magic32, = struct.unpack_from("<I", blob)
    if magic32 == OXYGEN_ENVELOPE_MAGIC:
        need(v5, "oxygen residual envelope is branch-v5 only")
        return decode_oxygen_envelope(blob, saved, cell=cell)
    magic, *identity = HEADER.unpack_from(body)
    valid_magics = ({MAGIC, COMPACT_MAGIC, OXYGEN_COMPACT_MAGIC, STEAM_POINT_COMPACT_MAGIC}
                    if v5 else {MAGIC, COMPACT_MAGIC})
    need(magic in valid_magics
         and identity == [saved["mapId"], MAP_SIZE, MAP_SIZE, saved["tick"], saved["anchor"], 1],
         "partial interval binary header, owner and cursor")
    mask_end = HEADER.size + mask_size
    count_offset = mask_end
    count = None
    steam_count = point_count = None
    if magic == MAGIC:
        source_offset = dense_offset
        need(len(blob) == source_offset + trailer_size,
             "partial interval binary header, owner and cursor" if not v5 else "partial interval Base64 size")
    else:
        need(len(blob) >= count_offset + 4 + trailer_size, "partial interval Base64 size")
        count, = struct.unpack_from("<i", body, count_offset)
        if magic == COMPACT_MAGIC and not v5:
            need(count == 1, "compact partial interval must have exactly one queued input at the source cell")
        need(0 < count <= slot_count, "partial interval compact count and size")
        record_size = COMPACT_OXYGEN_CELL.size if magic in (OXYGEN_COMPACT_MAGIC, STEAM_POINT_COMPACT_MAGIC) else COMPACT_INPUT.size
        cells_end = count_offset + 4 + count * record_size
        need(len(blob) >= cells_end + trailer_size, "partial interval compact count and size")
        if magic == COMPACT_MAGIC and not v5:
            source_offset = cells_end
            need(source_offset == count_offset + COMPACT_CELL.size
                 and len(blob) == source_offset + trailer_size,
                 "partial interval Base64 size")
        elif magic == STEAM_POINT_COMPACT_MAGIC:
            need(v5, "steam and point compact interval is branch-v5 only")
            need(len(blob) >= cells_end + 8 + trailer_size, "steam and point compact count and size")
            steam_count, = struct.unpack_from("<i", body, cells_end)
            steam_end = cells_end + 4 + steam_count * COMPACT_OXYGEN_CELL.size
            need(0 <= steam_count <= slot_count and len(blob) >= steam_end + 4 + trailer_size,
                 "steam compact count and size")
            point_count, = struct.unpack_from("<i", body, steam_end)
            source_offset = steam_end + 4 + point_count * COMPACT_POINT_CELL.size
            need(0 <= point_count <= slot_count and len(blob) == source_offset + trailer_size,
                 "point compact count and size")
            need(steam_count + point_count > 0, "steam and point compact payload requires a record")
        else:
            source_offset = cells_end
            need(len(blob) == source_offset + trailer_size, "partial interval compact count and size")
        if magic in (OXYGEN_COMPACT_MAGIC, STEAM_POINT_COMPACT_MAGIC):
            record_region = mask_size + 4 + count * COMPACT_OXYGEN_CELL.size
            if magic == STEAM_POINT_COMPACT_MAGIC:
                record_region += 4 + steam_count * COMPACT_OXYGEN_CELL.size + 4 + point_count * COMPACT_POINT_CELL.size
            need(record_region < slot_count * CELL_BITS.size,
                 "compact record region plus mask must be smaller than dense interval")
    heat_bits, moisture_bits = struct.unpack("<II", struct.pack("<ff", HEAT, MOISTURE))
    oxygen_bits = bytearray(slot_count * 4)
    channel_counts = dict(heatCells=0, moistureCells=0, oxygenCells=0)
    target_mask = None
    has_oxygen = False
    if magic == COMPACT_MAGIC:
        mask = body[HEADER.size:mask_end]
        if slot_count % 8:
            need(mask[-1] >> (slot_count % 8) == 0, "compact partial interval obstacle mask padding")
        records = ((count, *COMPACT_INPUT.unpack_from(body, mask_end + 4 + index * COMPACT_INPUT.size))
                   for index in range(count))
        previous = -1
        for row_count, active_cell, heat, moisture in records:
            need(row_count == count and 0 <= active_cell < slot_count and active_cell > previous,
                 "compact partial cells must be sorted and unique")
            previous = active_cell
            need(v5 or active_cell == saved["cell"], "compact partial source cell")
            mask_value = (mask[active_cell // 8] >> (active_cell % 8)) & 1
            need(mask_value, "compact partial active cell")
            if v5:
                need(all(bits & 0x7f800000 != 0x7f800000 for bits in (heat, moisture)),
                     "compact partial finite heat/moisture bits")
            need((heat | moisture) != 0, "compact partial record must contain a nonzero input bit")
            if active_cell == saved["cell"]:
                target_mask = float(mask_value)
                need((heat, moisture) == (heat_bits, moisture_bits), "exact queued input bits: one-shot heat and moisture")
            else:
                need(v5, f"unrelated incoming heat/moisture bits at cell {active_cell}")
            channel_counts["heatCells"] += int(heat != 0)
            channel_counts["moistureCells"] += int(moisture != 0)
        need(target_mask is not None, "compact interval lacks the one-shot source cell")
    elif magic in (OXYGEN_COMPACT_MAGIC, STEAM_POINT_COMPACT_MAGIC):
        mask = body[HEADER.size:mask_end]
        if slot_count % 8:
            need(mask[-1] >> (slot_count % 8) == 0, "compact obstacle mask padding")
        previous = -1
        for index in range(count):
            active_cell, heat, moisture, oxygen = COMPACT_OXYGEN_CELL.unpack_from(
                body, mask_end + 4 + index * COMPACT_OXYGEN_CELL.size)
            need(0 <= active_cell < slot_count and active_cell > previous,
                 "compact cells must be sorted and unique")
            previous = active_cell
            mask_value = (mask[active_cell // 8] >> (active_cell % 8)) & 1
            need(mask_value and all(bits & 0x7f800000 != 0x7f800000 for bits in (heat, moisture, oxygen))
                 and (heat | moisture | oxygen) != 0,
                 "compact active cell has finite nonzero bit triple")
            if active_cell == saved["cell"]:
                target_mask = float(mask_value)
                need((heat, moisture) == (heat_bits, moisture_bits),
                     "exact queued input bits: one-shot heat and moisture")
            channel_counts["heatCells"] += int(heat != 0)
            channel_counts["moistureCells"] += int(moisture != 0)
            channel_counts["oxygenCells"] += int(oxygen != 0)
            if oxygen != 0:
                has_oxygen = True
            struct.pack_into("<I", oxygen_bits, 4 * active_cell, oxygen)
        need(target_mask is not None, "compact interval lacks the one-shot source cell")
        if magic == OXYGEN_COMPACT_MAGIC:
            need(has_oxygen, "oxygen compact interval requires at least one nonzero oxygen bit pattern")
        else:
            steam_start = cells_end + 4
            previous = -1
            for index in range(steam_count):
                active_cell, mist, weight, heat = COMPACT_OXYGEN_CELL.unpack_from(
                    body, steam_start + index * COMPACT_OXYGEN_CELL.size)
                need(0 <= active_cell < slot_count and active_cell > previous,
                     "steam cells must be sorted and unique")
                previous = active_cell
                need((mask[active_cell // 8] >> (active_cell % 8)) & 1
                     and all(bits & 0x7f800000 != 0x7f800000 for bits in (mist, weight, heat))
                     and (mist | weight | heat) != 0,
                     "steam record must be active, finite and nonzero")
                mist_value, weight_value, heat_value = (struct.unpack("<f", struct.pack("<I", bits))[0]
                                                        for bits in (mist, weight, heat))
                need(weight_value >= 0 and (weight_value != 0 or heat_value == 0),
                     "steam mix weight and heat relation")
                if weight_value > 0:
                    single(heat_value / weight_value)
            point_start = steam_end + 4
            seen_points = set()
            for index in range(point_count):
                active_cell, volume = COMPACT_POINT_CELL.unpack_from(
                    body, point_start + index * COMPACT_POINT_CELL.size)
                need(0 <= active_cell < slot_count and active_cell not in seen_points,
                     "point cells must be unique in original order")
                seen_points.add(active_cell)
                need((mask[active_cell // 8] >> (active_cell % 8)) & 1
                     and volume & 0x7f800000 != 0x7f800000,
                     "point record must be active and finite")
    else:
        target_mask = None
        for cell, (mask, heat, moisture) in enumerate(CELL_BITS.iter_unpack(body[HEADER.size:source_offset])):
            need(mask & 0x7f800000 != 0x7f800000, "partial interval obstacle mask must be finite")
            if cell == saved["cell"]:
                target_mask, = struct.unpack("<f", struct.pack("<I", mask))
                need(target_mask > 0 and (heat, moisture) == (heat_bits, moisture_bits),
                     "active cell and exact one-shot heat/moisture bits")
            else:
                need(heat == moisture == 0, f"unrelated incoming heat/moisture bits at cell {cell}")
            channel_counts["heatCells"] += int(heat != 0)
            channel_counts["moistureCells"] += int(moisture != 0)
        need(target_mask is not None, "dense partial interval lacks the one-shot source cell")
    heat_rate, moisture_rate = struct.unpack("<ii", struct.pack("<ff", HEAT_RATE, MOISTURE_RATE))
    expected = (saved["source"], saved["owner"], saved["cell"], 0, 0, heat_rate, moisture_rate,
                saved["tick"], saved["tick"], 0, len(key_bytes))
    need(SOURCE.unpack_from(body, source_offset) == expected and body[source_offset + SOURCE.size:] == key_bytes,
         "partial binary continuous-source identity, rates and cursor")
    channel_counts["oxygenSha256"] = hashlib.sha256(oxygen_bits).hexdigest().upper()
    report = dict(payloadBytes=len(blob), bodySha256=checksum.hex().upper(), obstacleMaskAtSource=target_mask,
                sourceKey=SOURCE_KEY, lastAppliedTick=saved["tick"], patchLastAppliedTick=saved["tick"],
                lastApplicationDeltaTicks=0, temperaturePerTick=HEAT_RATE, moisturePerTick=MOISTURE_RATE,
                incoming=channel_counts)
    if v5 and magic != MAGIC:
        report["activeCells"] = sum(byte.bit_count() for byte in mask)
    if steam_count is not None:
        report.update(steamCount=steam_count, pointCount=point_count)
    return report


def decode_oxygen_envelope(blob, saved, *, cell):
    need(len(blob) <= MAX_INTERVAL_BYTES and len(blob) >= 8 + 4 + 32 + 4 + 4 + 32,
         "oxygen residual envelope size")
    body, checksum = memoryview(blob)[:-32], blob[-32:]
    need(hashlib.sha256(body).digest() == checksum,
         "oxygen residual envelope body SHA-256")
    magic, inner_length = struct.unpack_from("<Ii", body, 0)
    need(magic == OXYGEN_ENVELOPE_MAGIC and inner_length >= 4
         and 8 + inner_length + 32 + 4 + 4 <= len(body),
         "oxygen residual envelope header and inner length")
    offset = 8
    inner = bytes(body[offset:offset + inner_length])
    offset += inner_length
    oxygen_digest = bytes(body[offset:offset + 32])
    need(len(oxygen_digest) == 32, "oxygen residual grid digest width")
    offset += 32
    committed_count, = struct.unpack_from("<i", body, offset)
    offset += 4
    slot_count = MAP_SIZE**2
    need(0 <= committed_count <= slot_count and offset + committed_count * RESIDUAL_CELL.size + 4 <= len(body),
         "committed residual count and envelope bounds")
    previous = -1
    nonzero_committed = 0
    for _ in range(committed_count):
        active_cell, bits = RESIDUAL_CELL.unpack_from(body, offset)
        offset += RESIDUAL_CELL.size
        value, = struct.unpack("<f", struct.pack("<I", bits))
        need(0 <= active_cell < slot_count and active_cell > previous,
             "committed residual cells must be sorted and unique")
        previous = active_cell
        need(bits != 0 and math.isfinite(value) and abs(value) <= .5,
             "committed residual bits must be finite, nonzero and within 0.5")
        nonzero_committed += int(value != 0.0)
    scratch_count, = struct.unpack_from("<i", body, offset)
    offset += 4
    need(0 <= scratch_count <= slot_count and offset + scratch_count * RESIDUAL_CELL.size == len(body),
         "scratch residual count and envelope bounds")
    previous = -1
    for _ in range(scratch_count):
        active_cell, bits = RESIDUAL_CELL.unpack_from(body, offset)
        offset += RESIDUAL_CELL.size
        value, = struct.unpack("<f", struct.pack("<I", bits))
        need(0 <= active_cell < slot_count and active_cell > previous,
             "scratch residual cells must be sorted and unique")
        previous = active_cell
        need(active_cell % MAP_SIZE in (0, MAP_SIZE - 1)
             or active_cell // MAP_SIZE in (0, MAP_SIZE - 1),
             "scratch residual entries must be on the map boundary")
        need(bits != 0 and math.isfinite(value) and abs(value) <= .5,
             "scratch residual bits must be finite, nonzero and within 0.5")

    need(len(inner) >= 4 and struct.unpack_from("<I", inner, 0)[0]
         in (COMPACT_MAGIC, OXYGEN_COMPACT_MAGIC, STEAM_POINT_COMPACT_MAGIC),
         "oxygen residual envelope must contain one sealed compact AOS2/AOS3/AOS4 interval")
    inner_saved = dict(saved, sha256=hashlib.sha256(inner).hexdigest().upper())
    inner_text = base64.b64encode(inner).decode("ascii")
    report = decode_interval(inner_text, inner_saved, cell=cell, v5=True)
    report.update(payloadBytes=len(blob), bodySha256=checksum.hex().upper(), innerPayloadBytes=len(inner),
                  oxygenGridSha256=oxygen_digest.hex().upper(),
                  oxygenCapsule=dict(oxygenGridSha256=oxygen_digest.hex().upper(),
                                     residualCellsAtCut=committed_count,
                                     nonzeroResidualCells=nonzero_committed,
                                     scratchBoundaryResidualCells=scratch_count))
    return report


def verify_saved_source(game_map, component, saved, *, cell=CELL):
    need(cell == saved["cell"], "partial saved source expected cell")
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
         and saved_cell(owners[0].findtext("pos"), MAP_SIZE, MAP_SIZE) == saved["cell"]
         and source.findtext("owner") == f"Thing_{thing_id}", "Scribe source owner is the first room grille")
    expected = dict(id=str(saved["source"]), cellIndex=str(saved["cell"]), sourceKey=SOURCE_KEY, lastAppliedTick=str(saved["tick"]))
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
