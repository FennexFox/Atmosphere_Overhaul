"""Offline controls for bounded stopped-fan split/rejoin receipts."""
import unittest

from inspect_b10_immediate_r08 import (
    BATH, PORTS, BOUNDED_SCHEDULE, bathroom_balance, inspect_bounded_terminal, validate_bounded_sample,
    validate_migration,
)
from inspect_b10_immediate_vent import B_ROOM, DUCT_1, DUCT_2
from inspect_b10_interior_vent import TRANSITION_SWEEPS


def split_sample():
    return dict(cycle=11, generation=11, gameTick=85, numericalSchedule=BOUNDED_SCHEDULE,
                path="CoupledRhsSor", seedPolicy="WorkingOnly", components=[0, 0, 1, 1],
                factorBuilds=1, epoch=1, gc0=0, micRows=0, micSteps=0, micCapped=0, micReuses=0,
                sweeps=24, windows=7, callbacks=6, coarseCorrections=0, coarseSkips=0,
                boundedRows=264, boundedBuilds=1, boundedNonzeros=2880, boundedWork=18095,
                triangularVisits=148473, liftVisits=18792, solveMs=30, solveToSyncMs=45,
                rawPa=530, storedPa=530, rawQ=0, storedQ=0, frameMaxPa=530, frameMaxQ=0,
                queueDt=.2, queueSubsteps=1, queuedQ=[0] * 4,
                ports=[dict(cell=c, initialPa=0, terminalPa=0, exactQ=0, recordedQ=0)
                       for c in PORTS.values()])


def split_terminal():
    outside = set(range(10001, 10164))
    duct_groups = [sorted(cells) for cells in (DUCT_1, DUCT_2, B_ROOM)]
    coarse_groups = [*duct_groups, sorted(outside), sorted(BATH)]
    ports = list(PORTS.values())
    active = outside.union(DUCT_1, DUCT_2, B_ROOM, BATH, ports)
    n = 250 * 250
    return dict(schema="ao.b10.direct-terminal.v1", solve=11, generation=11,
                width=250, height=250, numericalSchedule=BOUNDED_SCHEDULE,
                portCells=ports, components=[0, 0, 1, 1], counts=[2, 2],
                starts=[0, 2], offsets=[0, 4], order=[0, 1, 2, 3], open=[1] * 4,
                paPerUnit=1, fPerQ=1, packedY=[1, -1, -1, 1] * 2, f0=[0] * 4,
                exactFlow=[0] * 4, recordedFlow=[0] * 4, ductGroups=duct_groups,
                coarseGroups=coarse_groups, x=[0] * n, z=[0] * n, beta=[0] * n,
                pressure=[-530 if c in BATH else 0 for c in range(n)],
                pn=[-520 if c in BATH else 0 for c in range(n)],
                rhs=[-10 if c in BATH else 0 for c in range(n)],
                mask=[int(c in active) for c in range(n)], alpha=[int(c in active) for c in range(n)],
                scheduleTransitions=[dict(sweep=s, before=1, after=1, change=0) for s in TRANSITION_SWEEPS])


class BoundedR08Tests(unittest.TestCase):
    def test_split_still_requires_bounded_work_and_actual_queue(self):
        sample = split_sample()
        components = [0, 0, 1, 1]
        self.assertEqual(validate_bounded_sample(sample, 11, components), [0] * 4)
        for field, value in (("components", [0] * 4), ("sweeps", 7), ("boundedBuilds", 0),
                             ("queueSubsteps", True), ("queueDt", 0), ("queuedQ", [0, 0, 0])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_bounded_sample({**sample, field: value}, 11, components)

    def test_sparse_match_and_sealed_forcing_can_coexist_with_over_500_pa(self):
        sample, direct = split_sample(), split_terminal()
        flows = {(11, c): (85, 0) for c in PORTS.values()}
        result = inspect_bounded_terminal(direct, sample, flows)
        ref = result["independentReference"]
        self.assertEqual(ref["ref_max_pa"], 530)
        self.assertEqual(ref["control_error_max_pa"], 0)
        self.assertEqual(ref["regions"]["bathroom"]["pressureErrorMaxPa"], 0)
        self.assertEqual(bathroom_balance(direct, result["projectedCoarseGroups"][4]),
                         dict(deltaPa=-10, rhsPa=-10, diagonalPa=0, residualPa=0))

    def test_terminal_checks_split_offsets_epoch_and_queue_join(self):
        sample, direct = split_sample(), split_terminal()
        flows = {(11, c): (85, 0) for c in PORTS.values()}
        for field, value, error in (("offsets", [0, 0], "offsets"),
                                    ("numericalSchedule", "ImmediateGmres", "schedule"),
                                    ("scheduleTransitions", direct["scheduleTransitions"][:-1], "transitions")):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, error):
                inspect_bounded_terminal({**direct, field: value}, sample, flows)
        with self.assertRaisesRegex(ValueError, "pressure and flow join"):
            inspect_bounded_terminal(direct, {**sample, "queuedQ": [0, 1, 0, 0]}, flows)

    def test_migration_checks_stages_and_distinguishes_removed_and_fresh_inventory(self):
        removed = "10,removed,3602,0,41,1,18,0.6,0.2,20.5,101325.2,0.51,0.52,Argon=0.04|Helium=0"
        added = "30,added,3602,0,41,1,19,0.7,0,20.9,101325,0.5,0.5,Argon=0|Helium=0"
        stages = validate_migration(f"{removed}\n{added}\n")
        self.assertEqual([s["completed"] for s in stages], [10, 30])
        self.assertEqual(stages[0]["state"]["amountReference"], 0.52)
        self.assertEqual(stages[0]["speciesMass"], {"Argon": 0.04, "Helium": 0.})
        self.assertEqual(stages[1]["speciesMass"], {"Argon": 0., "Helium": 0.})
        self.assertEqual(validate_migration(f"{removed}\n{added.rsplit(',', 1)[0]},")[1]["speciesMass"], {})

        for bad, error in ((removed, "coverage"), (f"{added}\n{removed}", "timing"),
                           (f"{removed}\n{added.replace('3602', '3603')}", "cell"),
                           (f"{removed}\n{added.replace('41,1', '41,0')}", "chain"),
                           (f"{removed}\n{added.replace('101325', '101324')}", "initialization"),
                           (f"{removed}\n{added.replace('Argon=0', 'Argon=.04')}", "initialization"),
                           (f"{removed.replace('Helium', 'Argon')}\n{added}", "species key"),
                           (f"{removed.replace('Argon=0.04', 'Argon=-0.04')}\n{added}", "species mass")):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                validate_migration(bad)


if __name__ == "__main__":
    unittest.main()
