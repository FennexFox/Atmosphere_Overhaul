"""Focused source guards for bounded diagnostic export failure handling."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ReplayExportOrderTests(unittest.TestCase):
    def test_frame_export_cleans_only_its_created_temporary_file(self):
        source = (ROOT / "1.6/Source/AtmosphereOverhaul/RimWorld/BoundedFrameRecorder.cs").read_text(encoding="utf-8")
        export = source.split("string path = Path.Combine(directory, \"b10-frames.csv\");", 1)[1].split("[DllImport", 1)[0]

        self.assertIn("FileMode.CreateNew", export)
        self.assertLess(export.index("ownsTemporary = true;"), export.index("File.Move(temporary, path);"))
        self.assertLess(export.index("File.Move(temporary, path);"), export.index("ownsTemporary = false;", export.index("File.Move(temporary, path);")))
        self.assertIn("if (ownsTemporary)", export)
        self.assertIn("try { File.Delete(temporary); }", export)
        self.assertLess(export.index("File.Delete(temporary);"), export.index("throw;"))

    def test_play_damage_publishes_completion_only_after_data_and_validation(self):
        source = (ROOT / "1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.PlayDamage.cs").read_text(encoding="utf-8")
        publish = source.split("private void PublishPlayDamage(", 1)[1].split("private void WritePlayDamageMeta(", 1)[0]

        self.assertLess(publish.index("WritePlayDamageMeta(metaPath, false);"), publish.index("WritePlayDamageTicks("))
        self.assertLess(publish.index("WritePlayDamageTicks("), publish.index("WritePlayDamageChanges("))
        self.assertLess(publish.index("WritePlayDamageChanges("), publish.index("incomplete structural observations"))
        self.assertLess(publish.index("incomplete structural observations"), publish.index("WritePlayDamageMeta(metaPath, true);"))
        self.assertLess(publish.index("throw;"), publish.index("finally { ClearPlayDamage(); }"))


if __name__ == "__main__":
    unittest.main()
