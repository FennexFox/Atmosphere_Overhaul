import unittest
import tempfile
import base64
import hashlib
import zlib
from types import SimpleNamespace
from pathlib import Path
from xml.etree import ElementTree as ET

from audit_b10_coast_checkpoint import (PARTIAL_CELL, verify_air_fields, decode_engine_oxygen_percent, residual_cells,
                                        residual_continuity, verify_incoming_receipt,
                                        verify_partial_map_owner, verify_partial_timing)
from audit_b10_partial import COMPACT_MAGIC, HEADER, decode_interval
from test_b10_partial import encode_interval, encode_v5_oxygen_envelope


def saved_receipt():
    return encode_interval(compact=True, cell=PARTIAL_CELL, last_applied=901,
                           anchor=900, tick=901, source=3, owner=77)


class CoastPartialTests(unittest.TestCase):
    def test_combined_cut_joins_cycle_150_checkpoint_and_first_grille(self):
        _, saved = saved_receipt()
        run = {"endTick": 901}
        cycle = {"cycle": 150, "launchTick": 900, "syncTick": 901}
        history = SimpleNamespace(grilles=((77, PARTIAL_CELL, PARTIAL_CELL, 0, 0),))
        verify_partial_timing(run, cycle, saved, history)
        for bad_run, bad_cycle, reason in (
            ({"endTick": 900}, cycle, "final 150th launch"),
            (run, {**cycle, "launchTick": 894}, "final 150th launch"),
            (run, {**cycle, "syncTick": 902}, "final 150th launch"),
        ):
            with self.subTest(run=bad_run, cycle=bad_cycle), self.assertRaisesRegex(ValueError, reason):
                verify_partial_timing(bad_run, bad_cycle, saved, history)
        with self.assertRaisesRegex(ValueError, "first grille"):
            verify_partial_timing(run, cycle, {**saved, "owner": 78}, history)

    def test_compact_interval_and_delivery_ledger_share_exact_saved_owner(self):
        payload, saved = saved_receipt()
        interval = ET.Element("aoDuctInterval")
        interval.text = payload
        component = ET.Element("li")
        component.append(interval)
        ledger = ET.SubElement(component, "aoDuctDelivery")
        ledger.text = "1:0:250:250:0"
        registry = ET.SubElement(component, "atmosphereContinuousSources")
        source = ET.SubElement(registry, "li")
        for name, value in (
            ("id", "3"), ("cellIndex", str(PARTIAL_CELL)), ("sourceKey", "b10-partial"),
            ("lastAppliedTick", "901"), ("owner", "Thing_AO_FloorVentGrille77"),
            ("temperaturePerTick", "0.03125"), ("moisturePerTick", "0.015625"),
        ):
            ET.SubElement(source, name).text = value
        game_map = ET.Element("li")
        things = ET.SubElement(game_map, "things")
        thing = ET.SubElement(things, "thing")
        for name, value in (("id", "AO_FloorVentGrille77"), ("def", "AO_FloorVentGrille"),
                            ("map", "0"), ("pos", "(73, 0, 9)")):
            ET.SubElement(thing, name).text = value
        xml = ET.Element("savegame")
        xml.append(component)
        history = SimpleNamespace(grilles=((77, PARTIAL_CELL, PARTIAL_CELL, 0, 0),))
        report = verify_partial_map_owner(xml, game_map, component, history, saved, ledger.text)
        self.assertEqual((report["payloadBytes"], report["sourceKey"], report["lastAppliedTick"]),
                         (7942, "b10-partial", 901))
        self.assertEqual(decode_interval(payload, saved, cell=PARTIAL_CELL)["payloadBytes"], 7942)
        self.assertEqual(HEADER.unpack_from(__import__("base64").b64decode(payload))[0], COMPACT_MAGIC)
        with self.assertRaisesRegex(ValueError, "shares the checkpoint owner"):
            verify_partial_map_owner(xml, game_map, component, history, saved, "different ledger")

    def test_residual_observation_distinguishes_queue_drain_from_state(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "b10-oxygen.txt"
            path.write_text("residualCellsAtCut=2107\ndrainCheckedCells=0\n")
            self.assertEqual(residual_cells(root), 2107)
            with self.assertRaises(ValueError):
                residual_cells(root, restored=True)
            path.write_text("residualCellsAtCut=0\ndrainCheckedCells=62500\n")
            self.assertEqual(residual_cells(root, restored=True), 0)
            path.write_text("residualCellsAtCut=62501\ndrainCheckedCells=62500\n")
            with self.assertRaises(ValueError):
                residual_cells(root, restored=True)

    def test_aos5_counts_are_required_only_with_capsule_and_legacy_stays_unverified(self):
        self.assertEqual(residual_continuity(2107, 0, None), "COUNT_MISMATCH")
        self.assertEqual(residual_continuity(2107, 2107, None), "UNVERIFIED")
        capsule = {"nonzeroResidualCells": 1}
        self.assertEqual(residual_continuity(1, 1, capsule), "VERIFIED_BY_AOS5_AND_FULL_SAVE_HASH")
        with self.assertRaisesRegex(ValueError, "match AOS5"):
            residual_continuity(1, 0, capsule)

    def test_saved_air_grid_receipt_binds_active_coverage_and_oxygen_after_rebuild(self):
        source = dict(engineOxygenPercentSha256="A" * 64, activeCells=58967)
        text = "staleSeed=True\nlegacySeed=False\nactiveCells=58967\noxygenSha256=" + "A" * 64 + "\n"
        self.assertEqual(verify_air_fields(text, source)["staleSeed"], "True")
        for bad in (text.replace("58967", "62500"), text.replace("True", "1"), text.replace("AA", "BB")):
            with self.assertRaises(ValueError):
                verify_air_fields(bad, source)

    def test_saved_engine_oxygen_raw_deflate_is_bounded_and_hashable(self):
        raw = bytes(index % 101 for index in range(250 * 250))
        encoder = zlib.compressobj(wbits=-zlib.MAX_WBITS)
        compressed = encoder.compress(raw) + encoder.flush()
        component = ET.Element("li")
        ET.SubElement(component, "engineOxygenPercentDeflate").text = base64.b64encode(compressed).decode("ascii")
        game_map = ET.Element("li")
        oxygen = decode_engine_oxygen_percent(game_map, component)
        self.assertEqual(len(oxygen), 62500)
        self.assertEqual(hashlib.sha256(oxygen).hexdigest().upper(), hashlib.sha256(raw).hexdigest().upper())
        for data in (bytes([101]) + raw[1:], raw[:-1]):
            encoder = zlib.compressobj(wbits=-zlib.MAX_WBITS)
            payload = encoder.compress(data) + encoder.flush()
            component.find("engineOxygenPercentDeflate").text = base64.b64encode(payload).decode("ascii")
            with self.assertRaises(ValueError):
                decode_engine_oxygen_percent(game_map, component)

    def test_incoming_capture_and_restore_receipts_require_exact_counts_and_oxygen_digest(self):
        expected = dict(heatCells=2, moistureCells=2, oxygenCells=2, oxygenSha256="A" * 64)
        text = ("schema=ao.b10.incoming.v1\nheatCells=2\nmoistureCells=2\noxygenCells=2\n"
                "oxygenSha256=" + "A" * 64 + "\n")
        with tempfile.TemporaryDirectory() as folder:
            capture, restore = Path(folder) / "capture", Path(folder) / "restore"
            capture.mkdir()
            restore.mkdir()
            (capture / "b10-incoming.txt").write_text(text, encoding="utf-8")
            (restore / "b10-incoming.txt").write_text(text, encoding="utf-8")
            self.assertEqual(verify_incoming_receipt(capture, expected),
                             verify_incoming_receipt(restore, expected))
            for bad, reason in ((text.replace("heatCells=2", "heatCells=1"), "matches decoded"),
                                (text.replace("oxygenCells=2", "oxygenCells=-0"), "schema, counts"),
                                (text.replace("A" * 64, "a" * 64), "uppercase oxygen digest"),
                                (text + "extra=1\n", "row shape and count")):
                with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, reason):
                    (restore / "b10-incoming.txt").write_text(bad, encoding="utf-8")
                    verify_incoming_receipt(restore, expected)

    def test_map_owner_audits_aos5_oxygen_grid_hash_and_rejects_mismatch(self):
        oxygen = bytes(index % 101 for index in range(250 * 250))
        interval, saved, _, _ = encode_v5_oxygen_envelope([(11, 0x3e800000)], oxygen=oxygen)
        xml = ET.Element("savegame")
        component = ET.SubElement(xml, "li")
        ET.SubElement(component, "aoDuctInterval").text = interval
        ET.SubElement(component, "aoDuctDelivery").text = "1:0:250:250:0"
        registry = ET.SubElement(component, "atmosphereContinuousSources")
        source = ET.SubElement(registry, "li")
        for name, value in (("id", "3"), ("cellIndex", str(PARTIAL_CELL)), ("sourceKey", "b10-partial"),
                            ("lastAppliedTick", "901"), ("owner", "Thing_AO_FloorVentGrille77"),
                            ("temperaturePerTick", "0.03125"), ("moisturePerTick", "0.015625")):
            ET.SubElement(source, name).text = value
        game_map = ET.Element("li")
        things = ET.SubElement(game_map, "things")
        thing = ET.SubElement(things, "thing")
        for name, value in (("id", "AO_FloorVentGrille77"), ("def", "AO_FloorVentGrille"),
                            ("map", "0"), ("pos", "(73, 0, 9)")):
            ET.SubElement(thing, name).text = value
        encoder = zlib.compressobj(wbits=-zlib.MAX_WBITS)
        compressed = encoder.compress(oxygen) + encoder.flush()
        ET.SubElement(component, "engineOxygenPercentDeflate").text = base64.b64encode(compressed).decode("ascii")
        history = SimpleNamespace(grilles=((77, PARTIAL_CELL, PARTIAL_CELL, 0, 0),))
        parsed = verify_partial_map_owner(xml, game_map, component, history, saved, "1:0:250:250:0")
        capsule = parsed["oxygenCapsule"]
        self.assertEqual(parsed["engineOxygenPercentSha256"], capsule["oxygenGridSha256"])

        bad = bytearray(oxygen)
        bad[0] = (bad[0] + 1) % 101
        encoder = zlib.compressobj(wbits=-zlib.MAX_WBITS)
        compressed = encoder.compress(bytes(bad)) + encoder.flush()
        component.find("engineOxygenPercentDeflate").text = base64.b64encode(compressed).decode("ascii")
        with self.assertRaisesRegex(ValueError, "matches saved engine oxygen"):
            verify_partial_map_owner(xml, game_map, component, history, saved, "1:0:250:250:0")


if __name__ == "__main__":
    unittest.main()
