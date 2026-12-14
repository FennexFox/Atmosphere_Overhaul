"""Corruption controls for the B10 resumed series auditor."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from audit_b10_resume_series import HEADER, audit


def fixture(root):
    launch = {"b10ResumeSeries": 40, "b10Resume": 1, "b10PartialDelivery": True,
              "b10Save": "Restore", "b10Coast": True, "b10Delivery": "CoastCheckpoint", "fixture": "BIndependent"}
    (root / "launcher.json").write_text(json.dumps(launch), encoding="utf-8")
    (root / "result").mkdir()
    (root / "b10-resumed.txt").write_text(
        "schema=ao.b10.resume.v1\ntick=901\nlaunch=906\nsync=934\nsteps=1\nrepresented=6\n"
        "sweeps=24\nmapOwner=OpenFan\nobserver=0\npending=0\nspeed=0\nspinBefore=0\nspinAfter=0\ndt=0.2\n",
        encoding="utf-8")
    for name in ("resumed", "series"):
        (root / f"b10-{name}-ledger.txt").write_text("1:0:250:250:1|2323:AO_BlindSmoke:0.5\n")
    (root / "result/b10-resumed-ports.csv").write_text(
        "port,id,cell,before,after,takeBefore,giveBefore,takeAfter,giveAfter,q\n"
        "0,1,2323,0,0,0,0,0,0.5,.01\n1,2,2341,0,0,0,0,0,0,.1022792456888691\n"
        "2,3,4829,0,0,0,0,0,0,0\n3,4,7323,0,0,0,0,0,0,.02\n")
    rows = []
    for step in range(1, 41):
        launch_tick = 906 if step == 1 else 906 + 30 + (step - 2) * 6
        elapsed = 6 if step == 1 else 30 if step == 2 else 6
        source_ticks = 5 if step == 1 else elapsed
        sync_tick = 934 if step == 1 else launch_tick + 4
        rows.append(dict(step=step, launch=launch_tick, sync=sync_tick, elapsed=elapsed,
                         represented=6, pending=0, frequency=1_000_000, start=step * 100_000,
                         workerStart=step * 100_000 + 100, workerEnd=step * 100_000 + 200,
                         finish=step * 100_000 + 300, bytes=4096, sweeps=24, dt=.2,
                         sourceLast=launch_tick, sourceTicks=source_ticks,
                         q0=.01, q1=.1022792456888691 if step == 1 else -.01, q2=0., q3=.02, g0=.5, g1=0, g2=0, g3=0))
    return rows


def write_rows(root, rows, header=HEADER):
    with (root / "result" / "b10-resume-series.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=header.split(","), extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class ResumeSeriesTests(unittest.TestCase):
    def build(self, mutate=None):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        rows = fixture(root)
        if mutate:
            mutate(root, rows)
        write_rows(root, rows)
        return tmp, root

    def test_reports_series_metrics(self):
        tmp, root = self.build()
        with tmp:
            report = audit(root)
        self.assertEqual((report["all"]["steps"], report["firstLaunch"], report["firstSync"]), (40, 906, 934))
        self.assertEqual(report["all"]["elapsedTicks"], 264)
        self.assertEqual(report["all"]["sourceTicks"], 263)
        later = report["sevenOnward"]
        self.assertEqual(later["representedTicks"], 204)
        self.assertEqual(later["sourceTicks"], 204)
        self.assertAlmostEqual(later["workerMs"]["median"], .1)
        self.assertEqual(later["workerBytes"]["median"], 4096)
        self.assertEqual(later["qRanges"][1], [-.01, -.01])

    def test_variable_startup_and_pending(self):
        def shift(root, rows):
            file = root / "b10-resumed.txt"
            file.write_text(file.read_text().replace("934", "933"))
            rows[0]["sync"] = 933
            rows[1].update(launch=933, elapsed=27, sourceLast=933, sourceTicks=27, pending=1)
            rows[2].update(elapsed=9, sourceTicks=9)
        tmp, root = self.build(shift)
        with tmp:
            self.assertEqual(audit(root)["firstSync"], 933)

    def test_rejects_corruption(self):
        cases = [
            (lambda rows: rows.pop(), "exactly 40 rows"),
            (lambda rows: rows[0].update(step=2), "step order"),
            (lambda rows: rows[0].update(sync=933), "first resumed"),
            (lambda rows: rows[1].update(sourceTicks=5), "source tick"),
            (lambda rows: rows[1].update(launch=932), "serial dispatch"),
            (lambda rows: rows[1].update(elapsed=29), "elapsed since"),
            (lambda rows: rows[1].update(start=100), "serial wall"),
            (lambda rows: rows[1].update(frequency=10), "worker counters"),
            (lambda rows: rows[0].update(q1=.1), "first port"),
            (lambda rows: rows[5].update(q0="nan"), "finite"),
            (lambda rows: rows[39].update(sync=1862), "serial dispatch"),
            (lambda rows: rows[39].update(g1=.1), "give carry mismatch"),
        ]
        for mutate, error in cases:
            with self.subTest(error=error):
                tmp, root = self.build(lambda _, rows: mutate(rows))
                with tmp, self.assertRaisesRegex(ValueError, error):
                    audit(root)

    def test_rejects_foreign_receipts(self):
        for file, old, new in (("launcher.json", "Restore", "Capture"),
                               ("b10-resumed.txt", "launch=906", "launch=905"),
                               ("b10-series-ledger.txt", "2323", "2324"),
                               ("b10-series-ledger.txt", "BlindSmoke", "Other")):
            tmp, root = self.build()
            with self.subTest(file=file), tmp:
                path = root / file
                path.write_text(path.read_text().replace(old, new))
                with self.assertRaises(ValueError):
                    audit(root)


if __name__ == "__main__":
    unittest.main()
