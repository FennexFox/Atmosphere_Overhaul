import unittest

from inspect_b10_interior_vent import BOUNDED_SCHEDULE, SCHEDULE, sample_work


def sample(bounded):
    row = dict(cycle=11, path="CoupledRhsSor", generation=11, components=[0] * 4,
               numericalSchedule=BOUNDED_SCHEDULE if bounded else SCHEDULE, seedPolicy="WorkingOnly",
               sweeps=24, windows=7, callbacks=6, coarseCorrections=0, coarseSkips=0,
               factorBuilds=2, epoch=2, gc0=0, gameTick=120,
               micRows=0 if bounded else 498, micSteps=0 if bounded else 800, micCapped=0, micReuses=0,
               rawPa=200, storedPa=170, rawQ=2, storedQ=1, frameMaxPa=180, frameMaxQ=1.5,
               solveMs=25, solveToSyncMs=30)
    if bounded:
        row.update(boundedRows=498, boundedBuilds=2, boundedNonzeros=14000, boundedWork=0,
                   triangularVisits=32000, liftVisits=9000)
    return row


class InteriorVentWork(unittest.TestCase):
    def test_schedule_is_per_inspection(self):
        sample_work(sample(False), 11)
        sample_work(sample(True), 11, bounded=True)
        sample_work(sample(False), 11)
        for bounded in (False, True):
            with self.subTest(bounded=bounded), self.assertRaisesRegex(ValueError, "numericalSchedule"):
                sample_work(sample(not bounded), 11, bounded=bounded)

    def test_bounded_requires_direct_work(self):
        for key, value in (("boundedRows", 4), ("boundedBuilds", 1), ("boundedNonzeros", 0), ("boundedWork", -1),
                           ("triangularVisits", 0), ("liftVisits", 0), ("micRows", 498), ("micSteps", 1),
                           ("micCapped", 1), ("micReuses", 1), ("liftVisits", True)):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                sample_work(dict(sample(True), **{key: value}), 11, bounded=True)
        missing = sample(True)
        del missing["triangularVisits"]
        with self.assertRaisesRegex(ValueError, "triangularVisits"):
            sample_work(missing, 11, bounded=True)

    def test_mic_rejects_mixed_work(self):
        with self.assertRaisesRegex(ValueError, "InteriorMic work bounds"):
            sample_work(dict(sample(False), boundedBuilds=2), 11)


if __name__ == "__main__":
    unittest.main()
