import unittest
from pathlib import Path

from inspect_b10_independent_fixture import IndependentFixture, validate_independent_vent_groups
from inspect_b10_interior_vent import BOUNDED_SCHEDULE, BOUNDED_WORK, SCHEDULE, request, sample_work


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

    def test_independent_bounded_mic_is_explicit(self):
        row = dict(sample(True), **dict.fromkeys(BOUNDED_WORK, 0))
        row.update(micRows=536, micSteps=1510)
        sample_work(row, 11, bounded=True, allow_bounded_mic=True)
        with self.assertRaisesRegex(ValueError, "bounded direct work"):
            sample_work(row, 11, bounded=True)
        for field, value in (("boundedNonzeros", 1), ("micRows", 4), ("micSteps", 1537)):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "bounded MIC work"):
                sample_work(dict(row, **{field: value}), 11, bounded=True, allow_bounded_mic=True)

    def test_independent_requires_pin_and_full_bounded_capture(self):
        for options in (dict(independent=True, bounded=True),
                        dict(independent=True, save_sha256="A"*64),
                        dict(independent=True, bounded=True, interval_gate=True, save_sha256="A"*64),
                        dict(independent=True, bounded=True, timing_only=True, save_sha256="A"*64),
                        dict(bounded=True, save_sha256="A"*64)):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, "requires --bounded --independent"):
                request(Path("."), {}, {}, **options)

    def test_independent_requires_exact_disjoint_group_and_sealed_rows(self):
        fixture = IndependentFixture((66, 4))
        rooms = fixture.regions
        merged = rooms["B"] | rooms["bathroom"] | {fixture.vent_cell}
        row = dict(
            ductGroups=[sorted(rooms["ductRoom"]), sorted(rooms["A"]), sorted(merged)],
            coarseGroups=[*map(sorted, rooms.values()), [fixture.vent_cell]],
            portCells=list(fixture.ports.values()),
            mask=dict.fromkeys(rooms["disjoint"], 1), beta=dict.fromkeys(rooms["disjoint"], 0),
            x=[0]*62500, z=[0]*62500)
        self.assertEqual(validate_independent_vent_groups(row, True, fixture)["unrelatedRoomCells"], 24)
        with self.assertRaisesRegex(ValueError, "exact vent-dependent duct support"):
            validate_independent_vent_groups(row, False, fixture)
        group = row["coarseGroups"][4]
        del group[0]
        with self.assertRaisesRegex(ValueError, "exact vent-dependent joint support"):
            validate_independent_vent_groups(row, True, fixture)
        row["coarseGroups"][4] = sorted(rooms["disjoint"])
        row["x"][min(rooms["disjoint"]) - 1] = .01
        with self.assertRaisesRegex(ValueError, "boundary crosses an active face"):
            validate_independent_vent_groups(row, True, fixture)


if __name__ == "__main__":
    unittest.main()
