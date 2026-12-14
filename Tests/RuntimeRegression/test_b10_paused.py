"""Negative and same-tick controls for the isolated paused collector receipt."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from inspect_b10_interior_vent import PAUSED_HEADER, cost_evidence, inspect, paused_collector_receipt, request


class PausedCollectorTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "b10-paused.csv"
        self.row = dict(zip(PAUSED_HEADER, (1, 6, 6, 6, 10, 10, 11, 520, 575, 603, 1, 1, 0, 1, 6), strict=True))
        self.first = dict(launchTick=6, syncTick=6, sourceElapsedTicks=6, frequency=1000,
                          taskQueued=505, taskEnd=510, sync=578,
                          intervalGate=dict(polls=0, held=0, rechecks=0, holdTicks=0))
        self.second = dict(launchTick=12, sourceElapsedTicks=6, launch=700)
        self.samples = [dict(cycle=1, gameTick=6, micTiming=self.first), dict(cycle=2, micTiming=self.second)]

    def write(self, *, mutations=None, times=1, header=PAUSED_HEADER):
        row = dict(self.row, **(mutations or {}))
        with self.path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows([[row[key] for key in PAUSED_HEADER]] * times)

    def test_accepts_same_frame_collection_after_earlier_task_body_end(self):
        self.write()
        receipt = paused_collector_receipt(self.path, self.samples)
        self.assertEqual(receipt["syncTick"], 6)
        self.assertEqual(receipt["pauseToCollectMs"], 55)
        self.assertEqual(receipt["collectToSyncMs"], 3)
        self.assertEqual(receipt["resumeToNextLaunchMs"], 97)
        self.first["taskEnd"] = 570
        self.assertEqual(paused_collector_receipt(self.path, self.samples), receipt)

    def test_paused_collector_and_ordinary_poll_are_exclusive(self):
        self.write()
        receipt = paused_collector_receipt(self.path, self.samples)
        raw = dict(frequency=1000, solve=15, collectCalls=0, collectTotal=0, collectPeak=0, gen0=0)
        sample = dict(cycle=1, cost=raw, solveMs=10, solveToSyncMs=5, gc0=0)
        cost_evidence([sample], True, pause_receipt=receipt)
        with self.assertRaisesRegex(ValueError, "ordinary collection"):
            cost_evidence([sample], True)
        with self.assertRaisesRegex(ValueError, "ordinary collection"):
            cost_evidence([dict(sample, cycle=2)], True, pause_receipt=receipt)
        for key in ("collectCalls", "collectTotal", "collectPeak"):
            with self.assertRaisesRegex(ValueError, "must bypass"):
                cost_evidence([dict(sample, cost=dict(raw, **{key: 1}))], True, pause_receipt=receipt)

    def test_exact_file_shape(self):
        for count in (0, 2):
            self.write(times=count)
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "row coverage"):
                paused_collector_receipt(self.path, self.samples)
        self.write(header=PAUSED_HEADER[:-1])
        with self.assertRaisesRegex(ValueError, "CSV header"):
            paused_collector_receipt(self.path, self.samples)

    def test_rejects_tick_queue_and_frame_discrepancies(self):
        for key, value in (("cycle", 2), ("launchTick", 7), ("syncTick", 7), ("resumeTick", 7), ("liveAtPause", 0),
                           ("queuedBefore", 0), ("queuedAfter", 1), ("collections", 2), ("sourceTicks", 12),
                           ("collectFrame", 9), ("resumeFrame", 10)):
            self.write(mutations={key: value})
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "paused collector"):
                paused_collector_receipt(self.path, self.samples)

    def test_rejects_collection_before_task_end_or_resume_before_sync(self):
        for key, value in (("pauseStamp", 504), ("collectStamp", 509), ("collectStamp", 579),
                           ("resumeStamp", 577), ("resumeStamp", 700)):
            self.write(mutations={key: value})
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Stopwatch order"):
                paused_collector_receipt(self.path, self.samples)

    def test_joins_runtime_clocks_sources_and_first_gate(self):
        self.write()
        for timing, key, value in ((self.first, "syncTick", 7), (self.first, "sourceElapsedTicks", 12),
                                   (self.second, "launchTick", 18), (self.second, "sourceElapsedTicks", 12)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "source join"):
                samples = [dict(sample, micTiming=dict(sample["micTiming"])) for sample in self.samples]
                samples[0 if timing is self.first else 1]["micTiming"][key] = value
                paused_collector_receipt(self.path, samples)
        self.first["intervalGate"]["polls"] = 1
        with self.assertRaisesRegex(ValueError, "gate polled"):
            paused_collector_receipt(self.path, self.samples)

    def test_paused_mode_is_explicit_and_limited_to_full_gated_b_v4(self):
        marked = dict(b10PauseCollector=True)
        with self.assertRaisesRegex(ValueError, "requires --require-timing"):
            inspect(self.path.parent, paused=True)
        for launch, run, paused in ((marked, {}, True), ({}, marked, True), (marked, marked, False)):
            with self.subTest(launch=launch, run=run, paused=paused), self.assertRaisesRegex(ValueError, "markers"):
                request(self.path.parent, launch, run, paused=paused, bounded=True, interval_gate=True)
        scope = dict(paused=True, bounded=True, interval_gate=True)
        for change in (dict(bounded=False), dict(interval_gate=False), dict(timing_only=True), dict(independent=True)):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "paused collector scope"):
                request(self.path.parent, marked, marked, **(scope | change))
        with self.assertRaisesRegex(ValueError, "paused collector scope"):
            request(self.path.parent, dict(marked, b10FrameClock=True), marked, **scope)
        with self.assertRaisesRegex(ValueError, "paused collector scope"):
            request(self.path.parent, dict(marked, b10FrameClock=True, speedProbe="Fast"),
                    dict(marked, b10FrameClock=True, b10FrameSpeed="Fast"), **scope, speed="Fast", timing_only=True)


if __name__ == "__main__":
    unittest.main()
