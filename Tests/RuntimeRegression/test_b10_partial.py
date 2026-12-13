import base64
import hashlib
import struct
import unittest
from xml.etree import ElementTree as ET

from audit_b10_partial import CELL, CELL_BITS, HEADER, MAGIC, MAP_SIZE, SCHEMA, SOURCE, SOURCE_KEY
from audit_b10_partial import COMPACT_CELL, COMPACT_MAGIC
from audit_b10_partial import decode_interval, receipt, verify_restore_receipt, verify_saved_source


def saved_fields():
    return dict(schema=SCHEMA, anchor=390, tick=391, mapId=0, cell=CELL, source=1, owner=42658,
                sha256="A" * 64, heat=.125, moisture=.03125)


def encode_interval(*, foreign_bits=0, key=SOURCE_KEY.encode("utf-8"), last_applied=391, compact=False):
    fields = saved_fields()
    body = bytearray(HEADER.pack(COMPACT_MAGIC if compact else MAGIC, 0, MAP_SIZE, MAP_SIZE, 391, 390, 1))
    if compact:
        mask = bytearray((MAP_SIZE**2 + 7) // 8)
        mask[CELL // 8] = 1 << (CELL % 8)
        heat_bits, moisture_bits = struct.unpack("<II", struct.pack("<ff", .125, .03125))
        body.extend(mask)
        body.extend(COMPACT_CELL.pack(1, CELL, heat_bits, moisture_bits))
    else:
        body.extend(bytes(MAP_SIZE**2 * CELL_BITS.size))
        struct.pack_into("<fff", body, HEADER.size + CELL * CELL_BITS.size, 1, .125, .03125)
        struct.pack_into("<I", body, HEADER.size + (CELL + 1) * CELL_BITS.size + 4, foreign_bits)
    heat, moisture = struct.unpack("<ii", struct.pack("<ff", .03125, .015625))
    body.extend(SOURCE.pack(1, 42658, CELL, 0, 0, heat, moisture, last_applied, 391, 0, len(key)))
    body.extend(key)
    return seal_interval(body, fields)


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
        self.assertEqual((dense.pop("payloadBytes"), compact.pop("payloadBytes")), (750113, 7942))
        self.assertNotEqual(dense.pop("bodySha256"), compact.pop("bodySha256"))
        self.assertEqual(dense, compact)
        for change in (dict(last_applied=390), dict(key=b"b11-partial")):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "binary continuous-source"):
                decode_interval(*encode_interval(compact=True, **change))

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
