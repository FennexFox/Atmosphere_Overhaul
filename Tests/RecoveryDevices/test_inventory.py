import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.UnsupportedDevices.cs"
SUPPORTED = {
    "AirCompressor", "PsaSeparationUnit", "GasReleaseSpot",
    "Humidifier", "Dehumidifier",
    "HiddenVentDuct", "WallVentGrille", "VentDuct", "FloorVentGrille", "DuctFan",
    "RoofVentCowl", "VentilationShaft",
    "IndustrialBlower", "HouseholdFan", "WindUpFan", "ArchotechWindProducer", "WallFan",
    "Turbojet",
}
NO_INPUT = {"DopplerWeatherRadar", "RainCollector", "WaterFetchSpot", "Irrigator"}
BLOCKED = {
    "HeatedFloorMat",
}


def definitions():
    buildings = {}
    for path in (ROOT / "1.7/Defs").glob("*.xml"):
        for d in ET.parse(path).getroot():
            if d.tag != "ThingDef":
                continue
            name = d.findtext("defName")
            if name and name.startswith("AO_") and (d.findtext("category") == "Building"
                    or d.find("designationCategory") is not None or d.find("building") is not None):
                buildings[name[3:]] = d.find("designationCategory") is not None and d.find("designationCategory").get("IsNull") != "True"
    return buildings


class InventoryTests(unittest.TestCase):
    def test_reviewed_buildings(self):
        buildings = definitions()
        self.assertEqual(set(buildings), SUPPORTED | NO_INPUT | BLOCKED)
        self.assertEqual({n for n, designated in buildings.items() if not designated},
                         {"ArchotechWindProducer"})

    def test_fan_indicators(self):
        defs = ET.parse(ROOT / "1.7/Defs/Buildings_Fans.xml")
        seen = set()
        for thing in defs.findall("ThingDef"):
            comps = thing.findall("comps/li")
            if not any(c.get("Class", "").endswith(".CompProperties_SingleFieldFan") for c in comps):
                continue
            name = thing.findtext("defName")[3:]
            seen.add(name)
            self.assertEqual(sum(c.findtext("compClass") == "AtmosphereOverhaul.Buildings.CompFanIndicator"
                                 for c in comps), 1, name)
        self.assertEqual(seen, {"IndustrialBlower", "HouseholdFan", "WindUpFan", "ArchotechWindProducer", "WallFan"})

    def test_block_list(self):
        text = SOURCE.read_text(encoding="utf8")
        body = text.split("DefNames = new HashSet<string>", 1)[1].split("};", 1)[0]
        self.assertEqual(set(re.findall(r'"AO_(\w+)"', body)), BLOCKED)
        self.assertIn("HasComp(typeof(CompGasPump))", text)

    def test_oxygen_pump_scope(self):
        folders = ET.parse(ROOT / "LoadFolders.xml")
        own = next(n for n in folders.iter("li") if n.text == "1.7/Compat/OxygenPumpOwn")
        self.assertEqual(own.get("IfModNotActive"), "vanillaexpanded.gravship")
        patch = ET.parse(ROOT / own.text / "Patches/OxygenPump.xml")
        self.assertIsNotNone(patch.find(".//li[@Class='AtmosphereOverhaul.Buildings.CompProperties_GasPump']"))
        self.assertEqual(patch.findtext(".//tickerType"), "Normal")
        guard = SOURCE.read_text(encoding="utf8")
        self.assertIn('thing.defName != "OxygenPump"', guard)
        self.assertIn('ModsConfig.IsActive("vanillaexpanded.gravship")', guard)

    def test_placement_and_pending(self):
        text = SOURCE.read_text(encoding="utf8")
        self.assertIn("GenConstruct.CanPlaceBlueprintAt", text)
        self.assertIn("RecoveryOwnsDucts", text)
        self.assertIn("ThingRequestGroup.Blueprint, ThingRequestGroup.BuildingFrame", text)
        self.assertIn("thing.def.entityDefToBuild", text)
        recovery = SOURCE.with_name("AtmosphereMapComponent.NormalRecovery.cs").read_text(encoding="utf8")
        consume = recovery.split("private void ConsumeMapRecoveryRequest()", 1)[1]
        self.assertLess(consume.index("PendingUnsupportedConstruction()"), consume.index("RecoveryOrigin(CurrentGameTick)"))
        keyed = (ROOT / "1.7/Languages/English/Keyed/Ducts.xml").read_text(encoding="utf8")
        self.assertIn("<AO_RecoveryUnsupportedDevice>", keyed)


if __name__ == "__main__":
    unittest.main()
