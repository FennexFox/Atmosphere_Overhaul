"""TR-0008a: the Recovery placement block list names real AO buildables and has its message."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.UnsupportedDevices.cs"
SUPPORTED = {"AO_VentDuct", "AO_FloorVentGrille", "AO_DuctFan"}
# Buildables without an atmosphere input (scope decision, upstream stages 1-3).
NO_INPUT = {"AO_DopplerWeatherRadar", "AO_RainCollector", "AO_WaterFetchSpot", "AO_Irrigator"}


def block_list():
    text = SOURCE.read_text(encoding="utf-8-sig")
    body = text[text.index("DefNames = new HashSet<string>"):]
    body = body[:body.index("};")]
    return set(re.findall(r'"(AO_\w+)"', body))


def thing_defs(version, designated):
    names = set()
    for path in (ROOT / version / "Defs").glob("*.xml"):
        for block in re.findall(r"<ThingDef\b.*?</ThingDef>", path.read_text(encoding="utf-8-sig"), re.S):
            name = re.search(r"<defName>(\w+)</defName>", block)
            if name and (not designated or "<designationCategory>" in block):
                names.add(name.group(1))
    return names


class UnsupportedDeviceTests(unittest.TestCase):
    def test_names_are_buildable_and_not_supported(self):
        names = block_list()
        self.assertEqual(len(names), 16)
        for version in ("1.6", "1.7"):
            with self.subTest(version=version):
                self.assertLessEqual(names, thing_defs(version, False))
                # Every other designated AO building is supported or has no input.
                self.assertEqual(thing_defs(version, True) - names, SUPPORTED | NO_INPUT)

    def test_placement_hook_and_message(self):
        text = SOURCE.read_text(encoding="utf-8-sig")
        self.assertIn("[HarmonyPatch(typeof(GenConstruct), nameof(GenConstruct.CanPlaceBlueprintAt))]", text)
        self.assertIn("HasComp(typeof(CompGasPump))", text)
        for version in ("1.6", "1.7"):
            keyed = (ROOT / version / "Languages/English/Keyed/Ducts.xml").read_text(encoding="utf-8-sig")
            self.assertIn("<AO_RecoveryUnsupportedDevice>{0} ", keyed)

    def test_pending_construction_refuses_request_first(self):
        text = SOURCE.read_text(encoding="utf-8-sig")
        self.assertIn("ThingRequestGroup.Blueprint, ThingRequestGroup.BuildingFrame", text)
        self.assertIn("thing.def.entityDefToBuild", text)
        recovery = (SOURCE.parent / "AtmosphereMapComponent.NormalRecovery.cs").read_text(encoding="utf-8-sig")
        consume = recovery[recovery.index("private void ConsumeMapRecoveryRequest()"):]
        # Read-only refusal before the boundary probe, the seed check and activation.
        self.assertLess(consume.index("PendingUnsupportedConstruction()"), consume.index("RecoveryOrigin(CurrentGameTick)"))
        self.assertLess(consume.index("PendingUnsupportedConstruction()"), consume.index("StartMapRecovery("))



if __name__ == "__main__":
    unittest.main()
