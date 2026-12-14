import base64
import hashlib
import struct
import unittest
from xml.etree import ElementTree as ET

from audit_b10_partial import CELL, CELL_BITS, HEADER, MAGIC, MAP_SIZE, SCHEMA, SOURCE, SOURCE_KEY
from audit_b10_partial import (COMPACT_CELL, COMPACT_INPUT, COMPACT_MAGIC, OXYGEN_COMPACT_MAGIC,
                               STEAM_POINT_COMPACT_MAGIC, COMPACT_OXYGEN_CELL, COMPACT_POINT_CELL)
from audit_b10_partial import OXYGEN_ENVELOPE_MAGIC, RESIDUAL_CELL
from audit_b10_partial import decode_interval, receipt, verify_restore_receipt, verify_saved_source


def saved_fields(cell=CELL):
    return dict(schema=SCHEMA, anchor=390, tick=391, mapId=0, cell=cell, source=1, owner=42658,
                sha256="A" * 64, heat=.125, moisture=.03125)


def encode_interval(*, foreign_bits=0, key=SOURCE_KEY.encode("utf-8"), last_applied=391, compact=False,
                    cell=CELL, anchor=390, tick=391, source=1, owner=42658):
    fields = saved_fields(cell)
    fields.update(anchor=anchor, tick=tick, source=source, owner=owner)
    body = bytearray(HEADER.pack(COMPACT_MAGIC if compact else MAGIC, 0, MAP_SIZE, MAP_SIZE, tick, anchor, 1))
    if compact:
        mask = bytearray((MAP_SIZE**2 + 7) // 8)
        mask[cell // 8] = 1 << (cell % 8)
        heat_bits, moisture_bits = struct.unpack("<II", struct.pack("<ff", .125, .03125))
        body.extend(mask)
        body.extend(COMPACT_CELL.pack(1, cell, heat_bits, moisture_bits))
    else:
        body.extend(bytes(MAP_SIZE**2 * CELL_BITS.size))
        struct.pack_into("<fff", body, HEADER.size + cell * CELL_BITS.size, 1, .125, .03125)
        struct.pack_into("<I", body, HEADER.size + (cell + 1) * CELL_BITS.size + 4, foreign_bits)
    heat, moisture = struct.unpack("<ii", struct.pack("<ff", .03125, .015625))
    body.extend(SOURCE.pack(source, owner, cell, 0, 0, heat, moisture, last_applied, tick, 0, len(key)))
    body.extend(key)
    return seal_interval(body, fields)


def encode_v5_compact(records, *, magic=OXYGEN_COMPACT_MAGIC, key=SOURCE_KEY.encode("utf-8"),
                      anchor=900, tick=901, cell=2323, source=3, owner=77):
    fields = saved_fields(cell)
    fields.update(anchor=anchor, tick=tick, source=source, owner=owner)
    body = bytearray(HEADER.pack(magic, 0, MAP_SIZE, MAP_SIZE, tick, anchor, 1))
    mask = bytearray((MAP_SIZE**2 + 7) // 8)
    for active_cell, *_ in records:
        mask[active_cell // 8] |= 1 << (active_cell % 8)
    body.extend(mask)
    body.extend(struct.pack("<i", len(records)))
    if magic in (OXYGEN_COMPACT_MAGIC, STEAM_POINT_COMPACT_MAGIC):
        for active_cell, heat, moisture, oxygen in records:
            body.extend(COMPACT_OXYGEN_CELL.pack(active_cell, heat, moisture, oxygen))
    else:
        for active_cell, heat, moisture in records:
            body.extend(COMPACT_INPUT.pack(active_cell, heat, moisture))
    heat_rate, moisture_rate = struct.unpack("<ii", struct.pack("<ff", .03125, .015625))
    body.extend(SOURCE.pack(source, owner, cell, 0, 0, heat_rate, moisture_rate, tick, tick, 0, len(key)))
    body.extend(key)
    return seal_interval(body, fields)


def encode_v5_steam_point(records, steam, points, *, cell=2323, anchor=900, tick=901, source=3, owner=77):
    fields = saved_fields(cell)
    fields.update(anchor=anchor, tick=tick, source=source, owner=owner)
    body = bytearray(HEADER.pack(STEAM_POINT_COMPACT_MAGIC, 0, MAP_SIZE, MAP_SIZE, tick, anchor, 1))
    mask = bytearray((MAP_SIZE**2 + 7) // 8)
    for active_cell, *_ in (*records, *steam, *points):
        mask[active_cell // 8] |= 1 << (active_cell % 8)
    body.extend(mask)
    body.extend(struct.pack("<i", len(records)))
    for row in records:
        body.extend(COMPACT_OXYGEN_CELL.pack(*row))
    body.extend(struct.pack("<i", len(steam)))
    for row in steam:
        body.extend(COMPACT_OXYGEN_CELL.pack(*row))
    body.extend(struct.pack("<i", len(points)))
    for row in points:
        body.extend(COMPACT_POINT_CELL.pack(*row))
    heat_rate, moisture_rate = struct.unpack("<ii", struct.pack("<ff", .03125, .015625))
    body.extend(SOURCE.pack(source, owner, cell, 0, 0, heat_rate, moisture_rate, tick, tick, 0, len(SOURCE_KEY)))
    body.extend(SOURCE_KEY.encode("utf-8"))
    return seal_interval(body, fields)


def encode_v5_oxygen_envelope(committed=(), scratch=(), *, oxygen=None):
    trial_heat, trial_moisture = struct.unpack("<II", struct.pack("<ff", .125, .03125))
    inner_text, saved = encode_v5_compact([(2323, trial_heat, trial_moisture, 0x3f800000)])
    inner = base64.b64decode(inner_text)
    oxygen = bytes([0]) * (MAP_SIZE**2) if oxygen is None else bytes(oxygen)
    if len(oxygen) != MAP_SIZE**2:
        raise ValueError("oxygen byte fixture must be 62500 bytes")
    body = bytearray(struct.pack("<Ii", OXYGEN_ENVELOPE_MAGIC, len(inner)))
    body.extend(inner)
    body.extend(hashlib.sha256(oxygen).digest())
    body.extend(struct.pack("<i", len(committed)))
    for cell, bits in committed:
        body.extend(RESIDUAL_CELL.pack(cell, bits))
    body.extend(struct.pack("<i", len(scratch)))
    for cell, bits in scratch:
        body.extend(RESIDUAL_CELL.pack(cell, bits))
    payload = bytes(body) + hashlib.sha256(body).digest()
    saved["sha256"] = hashlib.sha256(payload).hexdigest().upper()
    return base64.b64encode(payload).decode("ascii"), saved, oxygen, payload


def seal_interval(body, fields):
    payload = bytes(body) + hashlib.sha256(body).digest()
    return base64.b64encode(payload).decode("ascii"), {**fields, "sha256": hashlib.sha256(payload).hexdigest().upper()}


def key_value_text(fields):
    return "".join(f"{key}={value}\n" for key, value in fields.items())


class PartialTests(unittest.TestCase):
    def test_idle_payment_requires_same_receiver_and_result_before_any_step(self):
        from audit_b10_partial import verify_idle_payment
        result = "255,250,254,254,4.5,4,0.5,0,0,0"
        csv = f"header\n40,391,0,2355,AO_BlindSmoke,{result}\n"
        text = ("schema=ao.b10.idle.v1\ntick=391\nsteps=0\ncell=2355\nspecies=AO_BlindSmoke\n"
                f"receiver=settled_graph\npending=0\nrelease={result}\n")
        self.assertEqual(verify_idle_payment(text, csv, 391)["release"], result)
        for before, after in (("steps=0", "steps=1"), ("pending=0", "pending=1"),
                              ("2355", "2356"), ("4.5", "4.6"), ("settled_graph", "ledger")):
            with self.subTest(before=before), self.assertRaises(ValueError):
                verify_idle_payment(text.replace(before, after), csv, 391)

    def test_byte_payload_matches_scope_checksum_and_cursor(self):
        text, fields = encode_interval()
        self.assertEqual(decode_interval(text, fields)["lastAppliedTick"], 391)
        for change, problem in ((dict(foreign_bits=0x80000000), "unrelated incoming"),
                                (dict(last_applied=390), "binary continuous-source"),
                                (dict(key=b"b11-partial"), "binary continuous-source")):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, problem):
                wrong, rehashed = encode_interval(**change)
                decode_interval(wrong, rehashed)
        with self.assertRaisesRegex(ValueError, "byte hash"):
            decode_interval(text, {**fields, "sha256": "A" * 64})
        data = bytearray(base64.b64decode(text))
        data[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "body checksum"):
            decode_interval(base64.b64encode(data).decode("ascii"), fields)

    def test_compact_payload_preserves_dense_fixture_semantics(self):
        dense = decode_interval(*encode_interval())
        compact = decode_interval(*encode_interval(compact=True))
        self.assertNotIn("oxygenCapsule", compact)
        self.assertEqual((dense.pop("payloadBytes"), compact.pop("payloadBytes")), (750113, 7942))
        self.assertNotEqual(dense.pop("bodySha256"), compact.pop("bodySha256"))
        self.assertEqual(dense, compact)
        for change in (dict(last_applied=390), dict(key=b"b11-partial")):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "binary continuous-source"):
                decode_interval(*encode_interval(compact=True, **change))

    def test_compact_payload_can_join_the_coast_first_grille_cell(self):
        from audit_b10_coast_checkpoint import PARTIAL_CELL
        text, fields = encode_interval(compact=True, cell=PARTIAL_CELL, last_applied=901,
                                       anchor=900, tick=901)
        self.assertEqual(decode_interval(text, fields, cell=PARTIAL_CELL)["lastAppliedTick"], 901)
        self.assertEqual(fields["cell"], 2323)

    def test_v5_oxygen_compact_counts_raw_nonzero_bits_and_hashes_dense_channel(self):
        from audit_b10_partial import decode_interval
        trial_heat, trial_moisture = struct.unpack("<II", struct.pack("<ff", .125, .03125))
        one = struct.unpack("<I", struct.pack("<f", 1.0))[0]
        negative_zero = 0x80000000
        text, saved = encode_v5_compact([
            (100, negative_zero, 0, one),
            (200, 0, negative_zero, negative_zero),
            (2323, trial_heat, trial_moisture, 0),
        ])
        report = decode_interval(text, saved, cell=2323, v5=True)
        oxygen = bytearray(MAP_SIZE**2 * 4)
        struct.pack_into("<I", oxygen, 4 * 100, one)
        struct.pack_into("<I", oxygen, 4 * 200, negative_zero)
        self.assertEqual(report["incoming"], dict(heatCells=2, moistureCells=2, oxygenCells=2,
                                                  oxygenSha256=hashlib.sha256(oxygen).hexdigest().upper()))
        self.assertEqual(report["payloadBytes"], len(base64.b64decode(text)))
        with self.assertRaisesRegex(ValueError, "binary header"):
            decode_interval(text, saved, cell=2323)

    def test_v5_accepts_prior_aos2_extra_finite_inputs_but_v4_stays_one_cell_strict(self):
        trial_heat, trial_moisture = struct.unpack("<II", struct.pack("<ff", .125, .03125))
        text, saved = encode_v5_compact([(100, 0x80000000, 0), (2323, trial_heat, trial_moisture)],
                                        magic=COMPACT_MAGIC)
        report = decode_interval(text, saved, cell=2323, v5=True)
        self.assertEqual(report["incoming"]["heatCells"], 2)
        self.assertEqual(report["incoming"]["moistureCells"], 1)
        with self.assertRaisesRegex(ValueError, "exactly one queued input"):
            decode_interval(text, saved, cell=2323)

    def test_v5_oxygen_compact_rejects_missing_oxygen_and_bad_trial_or_order(self):
        trial_heat, trial_moisture = struct.unpack("<II", struct.pack("<ff", .125, .03125))
        for records, reason in (
            ([(2323, trial_heat, trial_moisture, 0)], "at least one nonzero oxygen"),
            ([(2323, trial_heat ^ 1, trial_moisture, 1)], "exact queued input bits"),
            ([(2323, trial_heat, trial_moisture, 1), (100, 0, 0, 1)], "sorted and unique"),
            ([(100, 0, 0, 0x7f800000), (2323, trial_heat, trial_moisture, 1)], "finite nonzero bit triple"),
        ):
            with self.subTest(records=records), self.assertRaisesRegex(ValueError, reason):
                text, saved = encode_v5_compact(records)
                decode_interval(text, saved, cell=2323, v5=True)

    def test_v5_steam_point_compact_reports_counts_and_accepts_zero_oxygen(self):
        from audit_b10_partial import decode_interval
        trial_heat, trial_moisture = struct.unpack("<II", struct.pack("<ff", .125, .03125))
        fbits = lambda value: struct.unpack("<I", struct.pack("<f", value))[0]
        text, saved = encode_v5_steam_point(
            [(2323, trial_heat, trial_moisture, 0)],
            [(20, fbits(.25), fbits(.5), fbits(1.0)), (40, fbits(.125), 0, 0)],
            [(80, fbits(0.0)), (50, fbits(1.5))],
        )
        report = decode_interval(text, saved, cell=2323, v5=True)
        self.assertEqual((report["steamCount"], report["pointCount"]), (2, 2))
        self.assertEqual(report["incoming"]["oxygenCells"], 0)
        self.assertEqual(report["incoming"]["oxygenSha256"], hashlib.sha256(bytes(MAP_SIZE**2 * 4)).hexdigest().upper())

    def test_v5_steam_point_compact_rejects_bad_counts_channels_and_unique_points(self):
        trial_heat, trial_moisture = struct.unpack("<II", struct.pack("<ff", .125, .03125))
        fbits = lambda value: struct.unpack("<I", struct.pack("<f", value))[0]
        records = [(2323, trial_heat, trial_moisture, 0)]
        cases = (
            ([], [], "requires a record"),
            ([(20, 0, 0, 0)], [], "steam record must be active, finite and nonzero"),
            ([(20, fbits(.1), fbits(-1), fbits(1))], [], "steam mix weight and heat relation"),
            ([(20, fbits(.1), 0, fbits(1))], [], "steam mix weight and heat relation"),
            ([(20, fbits(.1), fbits(1e-45), fbits(3.4028234e38))], [], "finite binary32"),
            ([], [(80, fbits(1.0)), (80, fbits(0.0))], "point cells must be unique"),
        )
        for steam, points, reason in cases:
            with self.subTest(steam=steam, points=points), self.assertRaisesRegex(ValueError, reason):
                text, saved = encode_v5_steam_point(records, steam, points)
                decode_interval(text, saved, cell=2323, v5=True)

    def test_v5_oxygen_envelope_validates_inner_grid_hash_and_signed_zero_counts(self):
        from audit_b10_partial import decode_interval
        oxygen = bytes(index % 101 for index in range(MAP_SIZE**2))
        committed = [(11, struct.unpack("<I", struct.pack("<f", .25))[0]), (20, 0x80000000)]
        scratch = [(0, struct.unpack("<I", struct.pack("<f", .5))[0]), (249, 0x80000000)]
        text, saved, _, payload = encode_v5_oxygen_envelope(committed, scratch, oxygen=oxygen)
        report = decode_interval(text, saved, cell=2323, v5=True)
        capsule = report["oxygenCapsule"]
        self.assertEqual((capsule["residualCellsAtCut"], capsule["nonzeroResidualCells"],
                          capsule["scratchBoundaryResidualCells"]), (2, 1, 2))
        self.assertEqual(capsule["oxygenGridSha256"], hashlib.sha256(oxygen).hexdigest().upper())
        self.assertEqual(report["payloadBytes"], len(payload))
        with self.assertRaisesRegex(ValueError, "branch-v5 only"):
            decode_interval(text, saved, cell=2323, v5=False)

    def test_v5_oxygen_envelope_allows_empty_residual_lists(self):
        from audit_b10_partial import decode_interval
        text, saved, _, _ = encode_v5_oxygen_envelope()
        capsule = decode_interval(text, saved, cell=2323, v5=True)["oxygenCapsule"]
        self.assertEqual((capsule["residualCellsAtCut"], capsule["nonzeroResidualCells"],
                          capsule["scratchBoundaryResidualCells"]), (0, 0, 0))

    def test_v5_oxygen_envelope_rejects_bad_digest_framing_residuals_and_nested_wrap(self):
        from audit_b10_partial import decode_interval

        def reseal(body, saved):
            payload = bytes(body) + hashlib.sha256(body).digest()
            return base64.b64encode(payload).decode("ascii"), {**saved, "sha256": hashlib.sha256(payload).hexdigest().upper()}

        text, saved, _, payload = encode_v5_oxygen_envelope(
            [(1, 0x3e800000), (2, 0x3e000000)], [(0, 0x3f000000)])
        body = bytearray(payload[:-32])
        body[8 + 12] ^= 1
        broken, broken_saved = reseal(body, saved)
        with self.assertRaisesRegex(ValueError, "body checksum"):
            decode_interval(broken, broken_saved, cell=2323, v5=True)
        body = bytearray(payload[:-32])
        struct.pack_into("<i", body, 4, len(payload))
        broken, broken_saved = reseal(body, saved)
        with self.assertRaisesRegex(ValueError, "inner length"):
            decode_interval(broken, broken_saved, cell=2323, v5=True)
        corrupted = bytearray(base64.b64decode(text))
        corrupted[-1] ^= 1
        broken_saved = {**saved, "sha256": hashlib.sha256(corrupted).hexdigest().upper()}
        with self.assertRaisesRegex(ValueError, "body checksum"):
            decode_interval(base64.b64encode(corrupted).decode("ascii"), broken_saved, cell=2323, v5=True)
        body = bytearray(payload[:-32])
        # First committed cell value begins after outer header, inner bytes, oxygen hash and count.
        inner_length, = struct.unpack_from("<i", body, 4)
        residual_offset = 8 + inner_length + 32 + 4
        struct.pack_into("<I", body, residual_offset + 4, 0)
        broken, broken_saved = reseal(body, saved)
        with self.assertRaisesRegex(ValueError, "nonzero and within"):
            decode_interval(broken, broken_saved, cell=2323, v5=True)
        body = bytearray(payload[:-32])
        inner_length, = struct.unpack_from("<i", body, 4)
        residual_offset = 8 + inner_length + 32 + 4
        struct.pack_into("<i", body, residual_offset + RESIDUAL_CELL.size, 1)
        broken, broken_saved = reseal(body, saved)
        with self.assertRaisesRegex(ValueError, "sorted and unique"):
            decode_interval(broken, broken_saved, cell=2323, v5=True)
        nested, nested_saved, _, _ = encode_v5_oxygen_envelope()
        nested_bytes = base64.b64decode(nested)
        body = bytearray(struct.pack("<Ii", OXYGEN_ENVELOPE_MAGIC, len(nested_bytes)))
        body.extend(nested_bytes)
        body.extend(bytes(32))
        body.extend(struct.pack("<ii", 0, 0))
        nested_outer = bytes(body) + hashlib.sha256(body).digest()
        nested_saved["sha256"] = hashlib.sha256(nested_outer).hexdigest().upper()
        with self.assertRaisesRegex(ValueError, "one sealed compact"):
            decode_interval(base64.b64encode(nested_outer).decode("ascii"), nested_saved, cell=2323, v5=True)

    def test_compact_payload_rejects_malformed_body_even_when_resealed(self):
        text, fields = encode_interval(compact=True)
        body = base64.b64decode(text)[:-32]
        mask_end = HEADER.size + (MAP_SIZE**2 + 7) // 8
        for offset, fmt, value, problem in (
            (0, "<I", MAGIC, "binary header"),
            (mask_end - 1, "<B", 0x80, "mask padding"),
            (HEADER.size + CELL // 8, "<B", 0, "active cell"),
            (mask_end, "<i", -1, "exactly one queued input"),
            (mask_end, "<i", 2, "exactly one queued input"),
            (mask_end + 4, "<i", CELL + 1, "source cell"),
            (mask_end + 8, "<I", 0x7fc00000, "exact queued input bits"),
            (mask_end + 12, "<I", 0x80000000, "exact queued input bits"),
        ):
            with self.subTest(offset=offset, value=value), self.assertRaisesRegex(ValueError, problem):
                broken = bytearray(body)
                struct.pack_into(fmt, broken, offset, value)
                decode_interval(*seal_interval(broken, fields))
        with self.assertRaisesRegex(ValueError, "partial interval Base64 size"):
            decode_interval(*seal_interval(body + bytes(4), fields))

    def test_scribe_source_allows_defaulted_fields_but_joins_real_owner(self):
        game_map = ET.fromstring("""<li><things><thing>
            <id>AO_FloorVentGrille42658</id><def>AO_FloorVentGrille</def><map>0</map><pos>(96, 0, 9)</pos>
            </thing></things></li>""")
        component = ET.fromstring("""<li><atmosphereContinuousSources><li>
            <id>1</id><cellIndex>2346</cellIndex><sourceKey>b10-partial</sourceKey><lastAppliedTick>391</lastAppliedTick>
            <owner>Thing_AO_FloorVentGrille42658</owner><temperaturePerTick>0.03125</temperaturePerTick>
            <moisturePerTick>0.015625</moisturePerTick></li></atmosphereContinuousSources></li>""")
        fields = saved_fields()
        verify_saved_source(game_map, component, fields)
        game_map.find("things/thing/pos").text = "(97,0,9)"
        with self.assertRaisesRegex(ValueError, "first room grille"):
            verify_saved_source(game_map, component, fields)

    def test_restored_merges_use_binary32_and_keep_worker_deltas_separate(self):
        saved = saved_fields()
        base = .0312500037252903
        restore = dict(saved, launch=396, elapsed=5, represented=6, beforeHeat=base, beforeMoisture=0,
                       drainedHeat=.15625, drainedMoisture=.03125, appliedHeat=.3125, appliedMoisture=.109375,
                       workerHeat=.296875, workerMoisture=.109375)
        resumed = dict(tick=391, launch=396, represented=6)
        parsed = receipt(key_value_text(restore), restored=True)
        evidence = verify_restore_receipt(saved, parsed, resumed)
        self.assertEqual(evidence["heat"]["workerMinusContinuousSource"], -.015625)
        with self.assertRaisesRegex(ValueError, "five ticks"):
            verify_restore_receipt(saved, {**parsed, "appliedMoisture": .125}, resumed)
        with self.assertRaisesRegex(ValueError, "one restored input"):
            verify_restore_receipt(saved, {**parsed, "drainedHeat": .28125}, resumed)
        with self.assertRaisesRegex(ValueError, "exactly six ticks"):
            verify_restore_receipt(saved, {**parsed, "launch": 402}, {**resumed, "launch": 402})
        with self.assertRaisesRegex(ValueError, "same partial owner"):
            verify_restore_receipt(saved, {**parsed, "source": 2}, resumed)

    def test_receipt_requires_exact_partial_scope(self):
        fields = saved_fields()
        self.assertEqual(receipt(key_value_text(fields)), fields)
        with self.assertRaisesRegex(ValueError, "terminal interval"):
            receipt(key_value_text({**fields, "tick": 401}))
        with self.assertRaisesRegex(ValueError, "exact unique fields"):
            receipt(key_value_text(fields).replace("owner=", "source="))
        with self.assertRaisesRegex(ValueError, "finite binary32"):
            receipt(key_value_text({**fields, "heat": "nan"}))


if __name__ == "__main__":
    unittest.main()
