"""Synthetic controls for the powered Immediate and bounded-direct evidence reader."""
import json
import math
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from inspect_b10_independent_fixture import IndependentFixture
from inspect_b10_immediate_powered import (
    BATH, B_ROOM, DUCT_1, DUCT_2, ATMOSPHERE_CELLS, BOUNDED_SCHEDULE, SAVE, expected_open,
    powered_floor_discards, screen_flags, transitioned, validate_expected_r06_prefix_failure,
    validate_bounded_work, validate_groups, validate_independent_vent_rows, validate_map_door, validate_map_grille,
    validate_request,
    validate_transitions, inspect, inspect_ramp, f32,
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

    def test_ramp_requires_floor_and_no_topology_change(self):
        with self.assertRaisesRegex(ValueError, "requires powered floor"):
            inspect(Path("."), "FanRamp")
        for cycle in range(41):
            self.assertFalse(transitioned("FanRamp", cycle))
            self.assertEqual(expected_open("FanRamp", cycle), [1, 1, 1, 1])

    def test_ramp_checks_every_step_including_coast_down(self):
        samples = [dict(cycle=i, queueDt=f32(.2)) for i in range(1, 41)]
        fans = {}
        spin = 0.
        for i in range(1, 41):
            command = 0 if i <= 8 or i > 32 else 10 if i <= 16 else 50 if i <= 24 else 100
            target = f32(command / 100)
            spin = target + (spin - target) * math.exp(-f32(.2) / 2)
            fans[i] = dict(commandPercent=command, sampledSpeed=target, spinFraction=spin,
                           fanFlowM3s=0, chainStandardFlow=0, fanHeadPa=f32(300 * spin**2),
                           fanWatts=10 if spin else 0)
        with self.assertRaisesRegex(ValueError, "command and step"):
            inspect_ramp(fans, samples, warm_interval=True)
        checkpoints = inspect_ramp(fans, samples)
        self.assertEqual([s["cycle"] for s in checkpoints], [1, 8, 9, 16, 17, 24, 25, 32, 33, 40])
        self.assertAlmostEqual(checkpoints[-1]["spin"], .308017302)
        for i, k, v in ((7, "fanWatts", 10), (9, "commandPercent", 0), (19, "sampledSpeed", 1),
                        (28, "fanHeadPa", 0), (31, "fanWatts", 11), (33, "spinFraction", 0),
                        (37, "chainStandardFlow", float("nan"))):
            with self.subTest(cycle=i, field=k), self.assertRaises(ValueError):
                inspect_ramp({**fans, i: {**fans[i], k: v}}, samples)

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

    def test_bounded_transition_cadence_is_distinct(self):
        transitions = [dict(sweep=sweep, before=1 if i == 0 else 2, after=2, change=int(i == 0))
                       for i, sweep in enumerate((4, 8, 12, 16, 20, 23))]
        record = dict(numericalSchedule=BOUNDED_SCHEDULE, scheduleTransitions=transitions)
        self.assertEqual(validate_transitions(record, 2, bounded=True), transitions)
        with self.assertRaisesRegex(ValueError, "terminal schedule"):
            validate_transitions(record, 2)
        with self.assertRaisesRegex(ValueError, "transition chain"):
            validate_transitions(dict(record, scheduleTransitions=[dict(transitions[0], sweep=1), *transitions[1:]]),
                                 2, bounded=True)
        with self.assertRaisesRegex(ValueError, "final epoch"):
            validate_transitions(record, 1, bounded=True)

    def test_bounded_work_counts_only_actual_open_port_cells(self):
        row = dict(cycle=11, path="CoupledRhsSor", numericalSchedule=BOUNDED_SCHEDULE,
                   generation=11, components=[0]*4, seedPolicy="WorkingOnly", sweeps=24, windows=7,
                   callbacks=6, coarseCorrections=0, coarseSkips=0, factorBuilds=2, epoch=2, gc0=0, gameTick=120,
                   micRows=0, micSteps=0, micCapped=0, micReuses=0, boundedRows=500, boundedBuilds=2,
                   boundedWork=0, boundedNonzeros=497, triangularVisits=32000, liftVisits=9000,
                   rawPa=200, storedPa=170, rawQ=2, storedQ=1, frameMaxPa=180, frameMaxQ=1.5,
                   poweredMaxPa=180, poweredMaxQ=1.5, solveMs=25, solveToSyncMs=30)
        for arm in ("R05", "R06", "R07"):
            validate_bounded_work(row, arm, 11)
        fewer_diagonals = dict(row, boundedNonzeros=496)
        validate_bounded_work(fewer_diagonals, "R05", 11)
        for arm in ("R06", "R07"):
            with self.subTest(arm=arm), self.assertRaisesRegex(ValueError, "bounded direct work"):
                validate_bounded_work(fewer_diagonals, arm, 11)
        for change in (dict(coarseCorrections=1), dict(portFloorMask=0), dict(micReuses=1), dict(poweredMaxPa=181)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_bounded_work(dict(row, **change), "R06", 11)

    def test_bounded_scope_excludes_ramp_floor_and_warm_interval(self):
        for arm, options in (("FanRamp", {}), ("R05", {"powered_floor": True}),
                             ("R07", {"warm_interval": True})):
            with self.subTest(arm=arm, options=options), self.assertRaisesRegex(ValueError, "bounded powered mode"):
                inspect(Path("."), arm, bounded=True, **options)

    def test_map_door_scope_is_explicit_and_bounded_r05_only(self):
        for arm, bounded in (("R05", False), ("R06", True), ("R07", True)):
            with self.subTest(arm=arm, bounded=bounded), self.assertRaisesRegex(ValueError, "requires bounded R05"):
                inspect(Path("."), arm, bounded=bounded, map_door=True)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "result").mkdir()
            (root / "result/b10-map-door.csv").touch()
            with self.assertRaisesRegex(ValueError, "explicit --map-door"):
                inspect(root, "R05", bounded=True)

    def test_map_door_requires_paired_actual_launches_and_dirty_masks(self):
        owner = {"b10MapOwner": "FullFan"}
        samples = [{"mapOwner": "FullFan"} for _ in range(40)]
        # Ordinary service can skip slots, so an invalidation must use the actual admission tick.
        admission = [[str(6 + i*12), stage, "AffineCandidate", "FanCandidate"]
                     for i in range(40) for stage in ("registry", "graph")]
        with tempfile.TemporaryDirectory() as folder:
            result = Path(folder)
            path = result / "b10-map-door.csv"
            valid = "completed,tick,open,dirty\n10,126,1,1\n30,366,0,1\n"
            path.write_text(valid, encoding="utf-8")
            markers = validate_map_door(result, owner, owner, samples, admission)
            self.assertEqual([row["tick"] for row in markers], [126, 366])
            for tampered in (valid.replace("126", "66"), valid.replace("366,0,1", "366,0,0"),
                             valid.replace("366,0,1", "366,1,1"), valid + "31,378,0,1\n"):
                path.write_text(tampered, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "vanilla door invalidations"):
                    validate_map_door(result, owner, owner, samples, admission)
            path.write_text(valid, encoding="utf-8")
            for mark in (dict(b10Save="Capture"), dict(b10FrameClock=True), dict(b10Delivery="R07Bridge")):
                with self.subTest(mark=mark), self.assertRaisesRegex(ValueError, "checkpoint-free"):
                    validate_map_door(result, {**owner, **mark}, owner, samples, admission)
            samples[10] = {"mapOwner": "OpenFan"}
            with self.assertRaisesRegex(ValueError, "FullFan on every launch"):
                validate_map_door(result, owner, owner, samples, admission)

    def test_map_grille_scope_is_explicit_and_bounded_r06_b_v4_only(self):
        for arm, options in (("R06", {}), ("R05", {"bounded": True}), ("R07", {"bounded": True}),
                             ("R06", {"bounded": True, "independent": True, "save_sha256": "a"*64})):
            with self.subTest(arm=arm, options=options), self.assertRaisesRegex(ValueError, "requires bounded R06 on B v4"):
                inspect(Path("."), arm, map_grille=True, **options)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, "explicit --map-grille"):
                inspect(root, "R06", bounded=True, map_grille=True)
            (root / "result").mkdir()
            (root / "result/b10-inflight-grille.csv").touch()
            with self.assertRaisesRegex(ValueError, "explicit --map-grille"):
                inspect(root, "R06", bounded=True)

    def test_map_grille_joins_pinned_id_launch_openings_and_zero_closed_flow(self):
        owner = {"b10MapOwner": "FullFan"}
        samples = [{"mapOwner": "FullFan"} for _ in range(40)]
        admission = [[str(6 + i*12), stage, "AffineCandidate", "FanCandidate"]
                     for i in range(40) for stage in ("registry", "graph")]
        topology = {10: {"grilleOpen": "1"}, 11: {"grilleOpen": "0"}, 30: {"grilleOpen": "0"}, 31: {"grilleOpen": "1"}}
        flow = {(cycle, 4846): (12*cycle, q) for cycle, q in ((10, .2), (11, 0), (30, 0), (31, -.1))}
        valid = "cycle,launchTick,grilleId,port,sampledOpen,liveOpen,incomplete\n10,114,42660,4846,1,0,1\n30,354,42660,4846,0,1,1\n"
        with tempfile.TemporaryDirectory() as folder, patch("inspect_b10_immediate_powered.save_digest", return_value=SAVE) as digest:
            result = Path(folder) / "result"
            result.mkdir()
            path = result / "b10-inflight-grille.csv"
            path.write_text(valid, encoding="utf-8-sig")
            markers = validate_map_grille(result, owner, owner, samples, admission, topology, flow)
            digest.assert_called_with(result.parent / "Saves/ao-regression-base.rws")
            self.assertEqual([(m["sampledQ"], m["followingCycle"], m["followingQ"]) for m in markers],
                             [(.2, 11, 0), (0, 31, -.1)])
            for changed in (valid.replace("114", "60"), valid.replace("42660", "42659"),
                            valid.replace("4846", "2355"), valid.replace("1,0,1", "1,0,0")):
                path.write_text(changed, encoding="utf-8-sig")
                with self.subTest(row=changed.splitlines()[1]), self.assertRaisesRegex(ValueError, "original insideA grille"):
                    validate_map_grille(result, owner, owner, samples, admission, topology, flow)
            path.write_text(valid, encoding="utf-8-sig")
            digest.return_value = "0"*64
            with self.assertRaisesRegex(ValueError, "pinned B v4 replay save"):
                validate_map_grille(result, owner, owner, samples, admission, topology, flow)
            digest.return_value = SAVE
            flow[11, 4846] = (132, .001)
            with self.assertRaisesRegex(ValueError, "exact zero flow"):
                validate_map_grille(result, owner, owner, samples, admission, topology, flow)
            flow[11, 4846] = (132, 0)
            topology[11]["grilleOpen"] = "1"
            with self.assertRaisesRegex(ValueError, "changes the next launch"):
                validate_map_grille(result, owner, owner, samples, admission, topology, flow)
            for conflict in (dict(b10FrameClock=True), dict(b10Save="Capture"), dict(b10Delivery="R07Bridge")):
                with self.subTest(conflict=conflict), self.assertRaisesRegex(ValueError, "checkpoint-free operation"):
                    validate_map_grille(result, {**owner, **conflict}, owner, samples, admission, topology, flow)
            samples[29] = {"mapOwner": "OpenFan"}
            with self.assertRaisesRegex(ValueError, "FullFan on every launch"):
                validate_map_grille(result, owner, owner, samples, admission, topology, flow)

    def test_independent_requires_bounded_r06_and_an_explicit_save_pin(self):
        digest = "c" * 64
        with self.assertRaisesRegex(ValueError, "requires the bounded R06"):
            inspect(Path("."), "R05", bounded=True, independent=True, save_sha256=digest)
        with self.assertRaisesRegex(ValueError, "requires the bounded R06"):
            inspect(Path("."), "R06", independent=True, save_sha256=digest)
        with self.assertRaisesRegex(ValueError, "must be supplied together"):
            inspect(Path("."), "R06", bounded=True, independent=True)
        with self.assertRaisesRegex(ValueError, "must be supplied together"):
            inspect(Path("."), "R06", bounded=True, save_sha256=digest)

    def test_independent_support_keeps_closed_vent_and_exact_disjoint_room(self):
        fixture = IndependentFixture((48, 10))
        rooms = fixture.regions
        duct = [sorted(rooms[k]) for k in ("ductRoom", "A", "B")]
        coarse = [*duct, sorted(rooms["bathroom"]), sorted(rooms["disjoint"])]
        direct = dict(ductGroups=duct, coarseGroups=coarse, portCells=list(fixture.ports.values()),
                      mask=[0] * 62500, beta=[0] * 62500, x=[0] * 62500, z=[0] * 62500)
        for cell in rooms["disjoint"]:
            direct["mask"][cell] = 1
        report = validate_groups(direct, "R06", 11, fixture)
        self.assertEqual(report["ductGroupCells"], [48, 36, 20])
        self.assertEqual(report["unrelatedRoomCells"], 24)
        with self.assertRaisesRegex(ValueError, "unrelated room support"):
            validate_groups(dict(direct, coarseGroups=coarse[:-1]), "R06", 11, fixture)
        direct["mask"][fixture.vent_cell] = 1
        with self.assertRaisesRegex(ValueError, "sealed powered coarse support"):
            validate_groups(direct, "R06", 11, fixture)
        direct["mask"][fixture.vent_cell] = 0
        direct["x"][min(rooms["disjoint"]) - 1] = 1
        with self.assertRaisesRegex(ValueError, "boundary crosses an active face"):
            validate_groups(direct, "R06", 11, fixture)

    def test_independent_vent_must_stay_sealed_even_when_grille_changes(self):
        clocks = {0: 1, 1: 12}
        closed = dict(commandOpen="0", actualOpen="0", portCells="20", bathroomCells="20", aggregateCount="2",
                      speedLimitMps="0", ventGaugePa="0", ventWindMps="0")
        observations = [dict(closed, cycle=str(c), gameTick=str(t)) for c, t in clocks.items()]
        regions = {"B": 20, "bathroom": 20}
        validate_independent_vent_rows(observations, clocks, regions)
        for key, value in (("actualOpen", "1"), ("portCells", "41"), ("gameTick", "13")):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "sealed vent observation"):
                validate_independent_vent_rows([observations[0], dict(observations[1], **{key: value})], clocks, regions)

    def test_bounded_request_requires_identified_completed_ordinary_replay(self):
        mvid = "abcdef01-1111-2222-3333-444444444444"
        launch = dict(schema="ao.regression-launch.v1", operation="run", fixture="B", scenario="Default",
                      solver="RhsOnly", profile="Off", gameVersion="1.7.5028 rev893", geometryVersion=4,
                      warmup=0, measure=40, roomWidth=12, roomHeight=12, corridorLength=9, corridorWidth=1,
                      matrixTrace=False, runInBackground=True, b10CycleFault="OrdinaryDirectFan",
                      b10Schedule=BOUNDED_SCHEDULE, fanSchedule="0:100", ventSchedule="0:0", doorSchedule="0:0",
                      grillePort="insideA", grilleSchedule="0:1,10:0,30:1", ductSchedule="0:1",
                      ductPressurePa=200, lobePressureDifferencePa=200, baseSaveSha256=SAVE,
                      revision="a"*40, assemblyMvid=mvid, assemblySha256="b"*64)
        run = dict(schema="ao.regression-window.v1", status="completed", reason="target_reached",
                   measurementCompleted=40, measurementTarget=40, scenario="Default", solver="RhsOnly",
                   profile="Off", warmupTarget=0, warmupCompleted=0, pressureIterations=24, b10DirectAffine=True,
                   b10Schedule=BOUNDED_SCHEDULE, jacobiConfigured=False, assemblyMvid=mvid,
                   mapId=0, armTick=1, startTick=6, intervalTicks=6, endTick=290)
        trace = dict(schema="ao.b10.independent-dispatch.v1", completedSolves=40, samples=[{}]*40,
                     mapId=0, startGameTick=6, exportGameTick=290)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = root / "result"
            result.mkdir()
            (root / "isolated-ready.txt").write_text(mvid, encoding="utf-8")
            (result / "fixture.json").write_text(json.dumps(dict(geometryVersion=4, fixture="B", roomGaugePa=200,
                                                                 lobePressureDifferencePa=200)), encoding="utf-8")
            (result / "b10-ordinary-nominal.txt").write_text(
                "schema=ao.b10.ordinary-nominal.v1\ncollections=40\npendingGas=False\nlocalConsumed=True\n"
                "gasConsumed=True\nfailure=False\n", encoding="utf-8")
            validate_request(root, launch, run, trace, "R06", bounded=True)
            with self.assertRaisesRegex(ValueError, "powered launch b10Schedule"):
                validate_request(root, launch, run, trace, "R06")
            with self.assertRaisesRegex(ValueError, "clock or floor option"):
                validate_request(root, launch, dict(run, b10MicIntervalGate=True), trace, "R06", bounded=True)
            with self.assertRaisesRegex(ValueError, "completed bounded powered run"):
                validate_request(root, launch, dict(run, status="aborted", reason="ordinary_quarantined",
                                                    measurementCompleted=18), trace, "R06", bounded=True)
            digest = "c" * 64
            v5 = dict(launch, fixture="BIndependent", geometryVersion=5, repeatIndex=1, baseSaveSha256=digest)
            fixture = IndependentFixture((48, 10))
            with patch("inspect_b10_immediate_powered.validate_independent_fixture", return_value=fixture) as authenticate:
                self.assertIs(validate_request(root, v5, run, trace, "R06", bounded=True, save_sha256=digest), fixture)
                authenticate.assert_called_once_with(root, v5, run, digest)
            with self.assertRaisesRegex(ValueError, "powered launch fixture"):
                validate_request(root, v5, run, trace, "R06", bounded=True)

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
