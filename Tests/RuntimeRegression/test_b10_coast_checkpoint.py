import base64
from dataclasses import replace
import json
from pathlib import Path
import struct
import tempfile
import unittest
from xml.etree import ElementTree as ET

from audit_b10_coast_checkpoint import CHECKPOINT_CELL, EMPTY_LEDGER, FAN_CELL, PORTS
from audit_b10_coast_checkpoint import verify_checkpoint_save, verify_no_release, verify_ports, verify_restore
from audit_b10_coast_checkpoint import verify_stopped_history
from audit_b10_history import COMPONENT, History
from audit_b10_resume import PORT_SCHEMA
from inspect_b10_coast import CYCLES
from inspect_b10_independent_fixture import save_digest


TICK = 1114


def synthetic_history():
    grilles = tuple((ordinal, cell, cell, 0, 0) for ordinal, cell in enumerate(PORTS.values(), 1))
    nodes = ((FAN_CELL - 1, 0), (FAN_CELL, 2), (CHECKPOINT_CELL, 2))
    nodes += tuple((cell, 2) for cell in PORTS.values() if cell != CHECKPOINT_CELL)
    nodes += tuple((cell, 0) for cell in range(3000, 3059))
    fields = dict(temperature=(20,) * 65, vapor=(0,) * 65, mist=(0,) * 65, oxygen=(21,) * 65,
                  amount=(.5,) * 65, amountReference=(.5,) * 65, spin=(0,),
                  grilleFlow=(-.1, .2, -.04, -.06), previousGrilleFlow=(-.11, .21, -.04, -.06),
                  chainFlow=(-.2,), previousChainFlow=(-.21,))
    return History(0, TICK, 250, 250, nodes, grilles, (5, FAN_CELL, 1, 0), ((0, 1, 2),), fields,
                   {}, {"AO_BlindSmoke": (0, 0, 0, 0)}, "digest", 1)


def write_save(path, history, *, ledger=EMPTY_LEDGER, packed=0, open_grilles=True):
    root = ET.Element("savegame")
    game = ET.SubElement(root, "game")
    ET.SubElement(ET.SubElement(game, "tickManager"), "ticksGame").text = str(TICK)
    map_node = ET.SubElement(ET.SubElement(game, "maps"), "li")
    ET.SubElement(map_node, "uniqueID").text = "0"
    ET.SubElement(ET.SubElement(map_node, "mapInfo"), "size").text = "(250,1,250)"
    things = ET.SubElement(map_node, "things")
    grille_ids = {cell: ident for ident, cell, *_ in history.grilles}
    for cell, layer in history.nodes:
        thing = ET.SubElement(things, "thing")
        kind = "AO_VentDuct" if layer == 0 else "AO_DuctFan" if cell == FAN_CELL else "AO_FloorVentGrille"
        ident = 5 if cell == FAN_CELL else grille_ids.get(cell, cell)
        for tag, value in (("def", kind), ("id", f"{kind}{ident}"), ("map", "0"),
                           ("pos", f"({cell % 250}, 0, {cell // 250})")):
            ET.SubElement(thing, tag).text = value
        if cell == FAN_CELL:
            ET.SubElement(thing, "rot").text = "1"
            ET.SubElement(thing, "ductFanSpeed").text = "0"
        if cell == PORTS["insideA"] and not open_grilles:
            ET.SubElement(thing, "switchOn").text = "False"
    data = bytearray(250**2 * 4)
    struct.pack_into("<I", data, 4 * CHECKPOINT_CELL, packed)
    ET.SubElement(ET.SubElement(map_node, "gasGrid"), "gasDensity").text = base64.b64encode(data).decode("ascii")
    owner = ET.SubElement(ET.SubElement(map_node, "components"), "li", Class=COMPONENT)
    ET.SubElement(owner, "aoDuctHistory").text = "synthetic history text"
    ET.SubElement(owner, "aoDuctDelivery").text = ledger
    duct_cells = ET.SubElement(owner, "ductCells")
    for cell, _ in history.nodes:
        ET.SubElement(ET.SubElement(duct_cells, "li"), "c").text = str(cell)
    flows = ET.SubElement(owner, "ductGrilleFlows")
    keys, values = ET.SubElement(flows, "keys"), ET.SubElement(flows, "values")
    for grille, flow in zip(history.grilles, history.fields["grilleFlow"], strict=True):
        ET.SubElement(keys, "li").text = str(grille[0])
        ET.SubElement(values, "li").text = str(flow)
    ET.ElementTree(root).write(path, encoding="utf-8")


class CoastCheckpointTests(unittest.TestCase):
    def test_saved_hardware_packed_receiver_and_owner_ledger(self):
        history = synthetic_history()
        with tempfile.TemporaryDirectory() as tmp:
            prepared, saved = (Path(tmp) / name for name in ("prepared.rws", "saved.rws"))
            write_save(prepared, history)
            write_save(saved, history)
            self.assertEqual(verify_checkpoint_save(saved, prepared, "synthetic history text", history, TICK), 0)
            for options, problem in (({"packed": 256}, "packed receiver"),
                                     ({"ledger": "1:0:250:250:1|2341:AO_BlindSmoke:1"}, "empty saved owner ledger"),
                                     ({"open_grilles": False}, "grille must be open")):
                with self.subTest(options=options), self.assertRaisesRegex(ValueError, problem):
                    write_save(saved, history, **options)
                    verify_checkpoint_save(saved, prepared, "synthetic history text", history, TICK)

    def test_history_matches_both_coast_flow_epochs_and_rejects_take(self):
        history = synthetic_history()
        fans = {cycle: dict(requestedPercent=0, appliedSpeed=0, spin=0, chainStandardFlow=chain) for cycle, chain in
                ((CYCLES - 1, -.21), (CYCLES, -.2))}
        flows = {(cycle, port): q for cycle, field in ((CYCLES - 1, "previousGrilleFlow"), (CYCLES, "grilleFlow"))
                 for port, q in zip(PORTS, history.fields[field], strict=True)}
        verify_stopped_history(history, TICK, fans, flows)
        with self.assertRaisesRegex(ValueError, "zero species balances"):
            verify_stopped_history(replace(history, take={"AO_BlindSmoke": (0, 0, 1, 0)}), TICK, fans, flows)
        flows[CYCLES - 1, "insideA"] *= -1
        with self.assertRaisesRegex(ValueError, "cycle 149"):
            verify_stopped_history(history, TICK, fans, flows)

    def test_resumed_port_order_gas_and_balances(self):
        history = synthetic_history()
        rows = [dict(port=i, id=g[0], cell=g[1], before=256, after=256, takeBefore=0, giveBefore=0,
                     takeAfter=0, giveAfter=0, q=q)
                for i, (g, q) in enumerate(zip(history.grilles, history.fields["grilleFlow"], strict=True))]
        self.assertEqual(verify_ports(rows, history), rows)
        with self.assertRaisesRegex(ValueError, "order"):
            verify_ports(rows[::-1], history)
        for options, problem in ((dict(after=0), "packed gas"), (dict(before=257, after=257), "packed gas"),
                                 (dict(giveBefore=.1), "take/give"), (dict(takeAfter=.1), "take/give"),
                                 (dict(q=4.1), "flow bound")):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, problem):
                verify_ports([{**rows[0], **options}, *rows[1:]], history)

    def test_rejects_release_artifact_even_with_no_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "result").mkdir()
            verify_no_release(root)
            (root / "result/b10-delivery-release.csv").touch()
            with self.assertRaisesRegex(ValueError, "release or failure"):
                verify_no_release(root)

    def test_restore_joins_exact_paused_bytes_and_one_ordinary_step(self):
        history = synthetic_history()
        mvid = "7c63cf0f-db26-44f4-acff-3580fa510144"
        launch = dict(gameVersion="1.7", revision="a" * 40, assemblyMvid=mvid, assemblySha256="A" * 64,
                      loadMethod="ExplicitGameDataSaveLoader")
        history_bytes, receipt_bytes = b"identical history\n", b"identical receipt\n"
        with tempfile.TemporaryDirectory() as tmp:
            capture, restore = Path(tmp) / "capture", Path(tmp) / "restore"
            capture.mkdir()
            (restore / "Saves").mkdir(parents=True)
            (restore / "result").mkdir()
            restored_save = restore / "Saves/ao-regression-base.rws"
            restored_save.write_bytes(b"matching saved bytes")
            receipt = {"sha256": save_digest(restored_save)}
            loaded = dict(**launch, schema="ao.regression-launch.v1", fixture="BIndependent", geometryVersion=5,
                          operation="reload", measure=0, b10Save="Restore", baseSaveSha256=receipt["sha256"],
                          b10Coast=True, b10Resume=1, checkpointSource=str(capture))
            (capture / "isolated-ready.txt").write_text(mvid, encoding="utf-8")
            for name, data in {"launcher.json": json.dumps(loaded), "isolated-ready.txt": mvid,
                               "baseline.txt": f"{TICK},0,250,250", "autoload-identity-confirmed.txt": f"{TICK},0,250,250",
                               "b10-resumed.txt": f"schema=ao.b10.resume.v1\ntick={TICK}\nlaunch=1116\nsync=1120\n"
                               "steps=1\nrepresented=6\nsweeps=24\nmapOwner=OpenFan\nobserver=0\npending=0\n"
                               "speed=0\nspinBefore=0\nspinAfter=0\ndt=0.2\n",
                               "b10-resumed-command.txt": "launch=1116\nfanId=5\npowerOn=False\nswitchOn=True\ntarget=0\n",
                               "b10-resumed-ledger.txt": EMPTY_LEDGER + "\n"}.items():
                (restore / name).write_text(data, encoding="utf-8")
            (restore / "b10-reloaded.txt").write_bytes(receipt_bytes)
            (restore / "b10-checkpoint.txt").write_bytes(receipt_bytes)
            (restore / "b10-history.txt").write_bytes(history_bytes)
            port_rows = [f"{i},{g[0]},{g[1]},0,0,0,0,0,0,{q}" for i, (g, q) in enumerate(
                zip(history.grilles, history.fields["grilleFlow"], strict=True))]
            (restore / "result/b10-resumed-ports.csv").write_text("\n".join([PORT_SCHEMA, *port_rows]), encoding="utf-8")

            def audit():
                return verify_restore(capture, restore, launch, receipt, receipt_bytes, history, history_bytes)

            self.assertEqual(audit()["step"]["launch"], 1116)
            (restore / "b10-resumed-ledger.txt").write_text(EMPTY_LEDGER + "\n\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "resumed empty ledger"):
                audit()
            restored_save.write_bytes(b"different")
            with self.assertRaisesRegex(ValueError, "restored checkpoint bytes"):
                audit()


if __name__ == "__main__":
    unittest.main()
