import csv
from pathlib import Path
import tempfile
import unittest

from audit_b10_mist_store import exact_store


class StoreTest(unittest.TestCase):
    def test_one_float_step_and_material_unresolved_row(self):
        cells = [500, 510, 520, 530]
        rows = [["ao.b10.port-block.v1", 250, 1, 4, 4, 0, 1]]
        for i, c in enumerate(cells):
            rows.append(["row", c, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1,
                         1 + (2**-23 if i == 0 else 0), 0, 0, 0, 0])
        rows.extend(["port", c, 0, 0, 0, 0, 0] for c in cells)
        rows.append(["operator", 35, 4, 1, 0, 0, 0, 0])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "witness.csv"

            def run():
                with path.open("w", newline="") as stream:
                    csv.writer(stream).writerows(rows)
                return exact_store(path)

            result = run()
            self.assertEqual(result["energy"], 2**-47)
            self.assertEqual(result["storeUlp"], 1)
            self.assertLess(max(result["rowFloorRatios"]), 1)
            rows[2][3] = 2
            self.assertGreater(max(run()["rowFloorRatios"]), 1)
            rows[0][-1] = 0
            with self.assertRaisesRegex(ValueError, "energy interval"):
                run()
