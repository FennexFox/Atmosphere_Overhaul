"""Controls for bounded R02 receipts and the detached first-entry boundary."""

import unittest
from pathlib import Path

from inspect_b10_immediate_r02 import inspect, verify_bounded_sample, verify_bounded_terminal


def sample(cycle, port_count):
    detached = cycle == 1 and port_count == 4
    ports = [2346, 2353, 4846, 7346][:port_count]
    row = dict(cycle=cycle, generation=cycle, path="CoupledRhsSor", numericalSchedule="BoundedInterior",
               components=[0]*port_count, sweeps=24, windows=7, callbacks=6, coarseCorrections=0, coarseSkips=0,
               seedPolicy="DetachedFourPort" if detached else "WorkingOnly", rawPa=200, storedPa=200,
               rawQ=23.5 if detached else 15, storedQ=1.5, frameMaxPa=200, frameMaxQ=3,
               factorBuilds=1, epoch=1, micSteps=0, micCapped=0, micReuses=0, micRows=0, boundedBuilds=1,
               boundedRows=(port_count-1)*35 + 164, boundedNonzeros=5000, boundedWork=24000,
               triangularVisits=200000, liftVisits=12000,
               ports=[dict(cell=cell, initialPa=0, terminalPa=0, recordedQ=q)
                      for cell, q in zip(ports, [1, -1, 0, 0])])
    if detached:
        row.update(seedFactorBuilds=1, seedKrylovSteps=6, seedFullProducts=8, seedGridSolves=7, seedProjectionProducts=14)
    return row


class BoundedR02Tests(unittest.TestCase):
    def test_detached_permission_is_only_for_three_room_first_entry(self):
        for fixture, cycle, n in (("B2", 1, 3), ("B2", 2, 3), ("B", 1, 4), ("B", 2, 4)):
            row = sample(cycle, n)
            ports = [p["cell"] for p in row["ports"]]
            with self.subTest(fixture=fixture, cycle=cycle):
                verify_bounded_sample(row, cycle, fixture, ports)
                detached = fixture == "B" and cycle == 1
                with self.assertRaisesRegex(ValueError, "entry scope"):
                    verify_bounded_sample(dict(row, seedPolicy="WorkingOnly" if detached else "DetachedFourPort"),
                                          cycle, fixture, ports)
                with self.assertRaisesRegex(ValueError, "rawQ"):
                    verify_bounded_sample(dict(row, rawQ=200.01 if detached else 20.01), cycle, fixture, ports)
                with self.assertRaisesRegex(ValueError, "detached projection work"):
                    verify_bounded_sample(dict(row, seedKrylovSteps=7), cycle, fixture, ports)

    def test_detached_cap_never_reaches_working_frames_or_record(self):
        row = sample(1, 4)
        ports = [p["cell"] for p in row["ports"]]
        for field, value in (("storedQ", 20.01), ("frameMaxQ", 20.01), ("rawPa", 2000.01), ("rawQ", 20),
                             ("coarseCorrections", 1), ("coarseSkips", 1), ("portFloorMask", 0),
                             ("krylovSteps", 0), ("boundedBuilds", 0), ("boundedRows", 268)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_bounded_sample(dict(row, **{field: value}), 1, "B", ports)
        with self.assertRaisesRegex(ValueError, "port order"):
            verify_bounded_sample(dict(row, ports=list(reversed(row["ports"]))), 1, "B", ports)
        for key in ("seedFullProducts", "seedGridSolves", "seedProjectionProducts"):
            broken = dict(row)
            del broken[key]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "detached projection work"):
                verify_bounded_sample(broken, 1, "B", ports)

    def test_selected_packed_response_reconstructs_first_entry(self):
        ports = [2346, 2353, 4846]
        field = [0.] * 250**2
        pn = field.copy()
        pn[ports[0]] = 2.
        direct = dict(width=250, height=250, generation=1, portCells=ports, paPerUnit=12, fPerQ=1,
                      order=[0, 1, 2], starts=[0], counts=[3], offsets=[0],
                      pn=pn, pressure=field, x=field, z=field, alpha=field, beta=field, rhs=field,
                      exactFlow=[0, 0, 0], recordedFlow=[0, 0, 0],
                      packedY=[1., -1., 0., -1., 1., 0., 0., 0., 0.], f0=[0, 0, 0],
                      ductGroups=[[ports[0]]], coarseGroups=[[ports[0]]])
        candidate = dict(cycle=1, generation=1, epoch=1, rawQ=2)
        self.assertEqual(verify_bounded_terminal(direct, candidate)["reconstructedRawSeedQ"], 2)
        with self.assertRaisesRegex(ValueError, "raw seed flow"):
            verify_bounded_terminal(direct, dict(candidate, rawQ=3))
        with self.assertRaisesRegex(ValueError, "operator identity"):
            verify_bounded_terminal(dict(direct, numericalSchedule="ImmediateGmres"), candidate)
        with self.assertRaisesRegex(ValueError, "packed flow"):
            verify_bounded_terminal(dict(direct, exactFlow=[0, 1, 0]), candidate)

    def test_floor_mode_cannot_select_bounded(self):
        with self.assertRaisesRegex(ValueError, "strict entry"):
            inspect(Path("."), passive_floor=True, bounded=True)


if __name__ == "__main__":
    unittest.main()
