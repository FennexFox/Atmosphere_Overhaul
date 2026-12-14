import unittest
import tempfile
from types import SimpleNamespace
from pathlib import Path
from xml.etree import ElementTree as ET

from audit_b10_coast_checkpoint import (PARTIAL_CELL, residual_cells, verify_incoming_receipt, verify_partial_map_owner,
                                        verify_partial_timing)
from audit_b10_partial import COMPACT_MAGIC, HEADER, decode_interval
from test_b10_partial import encode_interval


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


if __name__ == "__main__":
    unittest.main()
