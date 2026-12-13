"""Synthetic negative controls for the powered Immediate evidence reader."""
import unittest
import tempfile
from pathlib import Path

from inspect_b10_immediate_powered import (
    BATH, B_ROOM, DUCT_1, DUCT_2, ATMOSPHERE_CELLS, expected_open,
    powered_floor_discards, screen_flags, transitioned, validate_expected_r06_prefix_failure,
    validate_groups, validate_transitions,
)


class ImmediatePoweredTests(unittest.TestCase):
    def test_event_cycles_match_the_pinned_b04_schedules(self):
        for arm in ("R05", "R06", "R07"):
            self.assertFalse(transitioned(arm, 10))
            self.assertTrue(transitioned(arm, 11))
            self.assertTrue(transitioned(arm, 30))
            self.assertFalse(transitioned(arm, 31))
        self.assertEqual(expected_open("R05", 11), [1, 1, 1, 1])
        self.assertEqual(expected_open("R06", 11), [1, 1, 0, 1])
        self.assertEqual(expected_open("R07", 11), [1, 0, 1, 1])
        self.assertEqual(expected_open("R06", 31), [1, 1, 1, 1])

    def test_door_rebuild_has_exact_support_before_during_and_after(self):
        base = dict(ductGroups=[sorted(g) for g in (DUCT_1, DUCT_2, B_ROOM)],
                    coarseGroups=[sorted(g) for g in (DUCT_1, DUCT_2, B_ROOM,
                                                       {100000 + i for i in range(ATMOSPHERE_CELLS)}, BATH)])
        self.assertEqual(validate_groups(base, "R05", 10)["ductGroupCells"], [35, 35, 15])
        opened = dict(ductGroups=[sorted(g) for g in (DUCT_2, B_ROOM)],
                      coarseGroups=[sorted(g) for g in (DUCT_2, B_ROOM,
                                                         {100000 + i for i in range(ATMOSPHERE_CELLS)}, BATH)])
        self.assertTrue(validate_groups(opened, "R05", 11)["doorOpen"])
        with self.assertRaisesRegex(ValueError, "exact powered duct support"):
            validate_groups({**opened, "ductGroups": [sorted(g) for g in (DUCT_1, DUCT_2, B_ROOM)]},
                            "R05", 11)
        self.assertEqual(validate_groups(base, "R05", 31)["ductGroupCells"], [35, 35, 15])

    def test_grille_closed_port_identity_is_not_interchangeable(self):
        self.assertEqual(expected_open("R06", 20), [1, 1, 0, 1])
        self.assertEqual(expected_open("R07", 20), [1, 0, 1, 1])
        self.assertNotEqual(expected_open("R06", 20), expected_open("R07", 20))

    def test_powered_floor_requires_valid_mask_for_connected_three_or_four_ports(self):
        samples = [dict(cycle=1, components=[0, 0, 0, 0], portFloorMask=0),
                   dict(cycle=11, components=[0, 0, 0, 0], portFloorMask=65)]
        self.assertEqual(powered_floor_discards(samples, "R06"), {11: [1, 7]})
        self.assertEqual(powered_floor_discards(samples, "R05"), {11: [1, 7]})
        for invalid in (None, True, -1, 128, 255):
            bad = [dict(samples[0], portFloorMask=invalid)]
            with self.subTest(mask=invalid), self.assertRaisesRegex(ValueError, "floor mask"):
                powered_floor_discards(bad, "R05")
        missing = [dict(cycle=1, components=[0, 0, 0, 0])]
        with self.assertRaisesRegex(ValueError, "floor mask"):
            powered_floor_discards(missing, "R06")
        split = [dict(cycle=1, components=[0, 0, 1, 1], portFloorMask=0)]
        with self.assertRaisesRegex(ValueError, "connected three/four-port"):
            powered_floor_discards(split, "R06")
        self.assertEqual(powered_floor_discards(samples, "R07"), {11: [1, 7]})

    def test_epoch_transitions_must_follow_sweep_and_change_bits(self):
        changes = [0, 0, 1, 0, 0, 0]
        transitions = []
        epoch = 1
        for sweep, change in zip((1, 2, 3, 4, 5, 6), changes):
            after = epoch + int(change != 0)
            transitions.append(dict(sweep=sweep, before=epoch, after=after, change=change))
            epoch = after
        record = dict(numericalSchedule="ImmediateGmres", scheduleTransitions=transitions)
        validate_transitions(record, 2)
        for field, value in (("sweep", 4), ("before", 2), ("after", 1), ("change", 4)):
            altered = [dict(t) for t in transitions]
            altered[2][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_transitions({**record, "scheduleTransitions": altered}, 2)

    def test_500_pa_flags_remain_separate_from_source_envelope(self):
        samples = [dict(cycle=1, poweredMaxPa=501, poweredMaxQ=39),
                   dict(cycle=2, poweredMaxPa=450, poweredMaxQ=40)]
        trajectory = [dict(cycle="0", minGaugePa=-20, maxGaugePa=20),
                      dict(cycle="1", minGaugePa=-501, maxGaugePa=25)]
        report = screen_flags(samples, trajectory)
        self.assertTrue(report["sourceEnvelopeWithin2000Pa40Q"])
        self.assertEqual(report["solvesOverOriginal500Pa"], [1])
        self.assertEqual(report["trajectoryCyclesOverOriginal500Pa"], [1])
        samples[1]["poweredMaxPa"] = 2001
        self.assertFalse(screen_flags(samples, trajectory)["sourceEnvelopeWithin2000Pa40Q"])

    def test_only_contained_r06_energy_prefix_is_accepted_as_a_prefix_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = root / "result"
            result.mkdir()
            (result / "b10-ordinary-fault.txt").write_text(
                "schema=ao.b10.ordinary-fault.v1\nfault=None\nordinaryScheduler=True\n"
                "paced=False\nsettled=True\npaused=True\nsaveEntryRejected=True\n"
                "reentryBlocked=True\nworkerCause=True\ncompletedSteps=18\nobservedSteps=18\n"
                "launchTick=390\nlastSyncTick=372\npendingGas=False\nlocalTask=Faulted\n"
                "patchTask=null\ngasTask=null\n", encoding="utf-8")
            (result / "failure.txt").write_text(
                "stage=ordinary_collection\nmapId=0\ngameTick=402\ncompletedSteps=18\n"
                "observedSteps=18\nSystem.InvalidOperationException: "
                "GuardedPortBlock: uncertified stored block energy\n", encoding="utf-8")
            receipt = ["ao.b10.port-block.v1,250,1,3,3,0,1"]
            receipt += [f"row,{cell},1,{0.25 if i == 0 else 1},0,0,0,0,0,0,0,0,"
                        f"{1 if i == 0 else 0},0,0,0,0"
                        for i, cell in enumerate((2346, 2355, 7346))]
            receipt += [f"port,{cell},0,0,0,0" for cell in (2346, 2355, 7346)]
            receipt += ["operator,19,5,1,0,0,0,0"]
            (result / "b10-port-block-rejected-0019.csv").write_text(
                "\n".join(receipt) + "\n", encoding="utf-8")
            run = dict(measurementCompleted=18, endTick=402)
            trace = dict(exportGameTick=402)
            validate_expected_r06_prefix_failure(root, run, trace)
            (result / "failure.txt").write_text("GuardedPortBlock: another failure\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "expected strict positive"):
                validate_expected_r06_prefix_failure(root, run, trace)


if __name__ == "__main__":
    unittest.main()
