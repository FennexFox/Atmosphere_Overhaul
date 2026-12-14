from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from audit_b10_bounded_delivery import POWERED
from audit_b10_frame_clock import CYCLE_HEADER, DUE_HEADER, FRAME_HEADER, Cycle
from audit_b10_jet_mixing import f32
import inspect_b10_coast as coast
from inspect_b10_coast import (
    CYCLES, battery_fan_observations, battery_timeline, check_owner, fan_command, fan_observations, grille_open,
    powered_clocks, spin_step, validate_battery_request, validate_interval_request, validate_sample,
)


class CoastTests(unittest.TestCase):
    def test_map_owner_joins_every_worker_and_excludes_capture(self):
        arm = {"b10MapOwner": "EndpointFan"}
        work = [{"mapOwner": "EndpointFan"} for _ in range(CYCLES)]
        self.assertEqual(check_owner(arm, arm, work, True), "EndpointFan")
        for launch, run in ((arm, {}), ({}, arm), (arm, dict(arm, b10Save="Capture"))):
            with self.assertRaisesRegex(ValueError, "map owner"):
                check_owner(launch, run, work, True)
        with self.assertRaisesRegex(ValueError, "map owner"):
            check_owner(arm, arm, work, False)
        work[16]["mapOwner"] = "FullFan"
        with self.assertRaisesRegex(ValueError, "map owner"):
            check_owner(arm, arm, work, True)
        self.assertIsNone(check_owner({}, {}, [{}] * CYCLES, False))

    def test_interval_mode_requires_explicit_normal_endpoint_without_checkpoint(self):
        launch = {"b10MapOwner": "EndpointFan", "b10MicIntervalGate": True}
        run = dict(launch, micFrameTicks=[1000, 2000])
        validate_interval_request(launch, run, map_owner=True, interval_gate=True)
        validate_interval_request({}, {}, map_owner=False, interval_gate=False)
        for requested, observed, owner, held, problem in (
            (launch, run, False, True, "explicit EndpointFan"),
            (launch, run, True, False, "gate launcher/run markers"),
            (launch, dict(run, b10MicIntervalGate=1), True, True, "gate launcher/run markers"),
            (dict(launch, b10PartialDelivery=True), run, True, True, "excludes checkpoint"),
            (dict(launch, b10Save="Capture"), run, True, True, "excludes checkpoint"),
            (dict(launch, b10FrameSpeed="Fast"), run, True, True, "Normal"),
            (launch, dict(run, b10MapOwner="FullFan"), True, True, "requires EndpointFan"),
            (launch, dict(run, micFrameTicks=[True]), True, True, "map frame interval"),
        ):
            with self.subTest(problem=problem), self.assertRaisesRegex(ValueError, problem):
                validate_interval_request(requested, observed, map_owner=owner, interval_gate=held)

    def test_held_clock_joins_due_rechecks_and_preserves_unheld_veto_rejection(self):
        records = {
            "b10-clock-cycles.csv": [",".join(CYCLE_HEADER), "1,6,12,6,6,100,260,0", "2,12,14,6,6,261,350,0"],
            "b10-due.csv": [",".join(DUE_HEADER), "12,185,1,0,0,1", "12,210,2,0,0,0", "12,221,2,0,0,0"],
            "b10-frames.csv": [",".join(FRAME_HEADER), "0,5,6,14,101,349,1000,100,0,0,0,1"],
            "b10-powered-cycles.csv": [POWERED, "1,6,12,6,0.2,2,0.5,0,0,0", "2,12,14,6,0.2,2,0.5,0,0,0"],
        }
        owner = "EndpointFan"
        one = dict(launchTick=6, syncTick=12, launch=101, taskEnd=208, sync=259, sourceElapsedTicks=6,
                   solverDt=.2, frequency=1000, intervalGate=dict(polls=3, held=1, rechecks=1, holdTicks=26))
        two = dict(one, launchTick=12, syncTick=14, launch=262, taskEnd=340, sync=349,
                   intervalGate=dict(polls=0, held=0, rechecks=0, holdTicks=0))
        work = [dict(cycle=i, generation=i, gameTick=timing["syncTick"], mapOwner=owner,
                     numericalSchedule="BoundedInterior", path="CoupledRhsSor", sweeps=24, queueDt=f32(.2),
                     micTiming=timing) for i, timing in enumerate((one, two), 1)]
        with tempfile.TemporaryDirectory() as tmp, patch.object(coast, "CYCLES", 2):
            result = Path(tmp)
            for filename, lines in records.items():
                (result / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")
            _, _, _, joined = coast.coast_clocks(result, {"endTick": 14}, work, interval_gate=True, owner=owner)
            self.assertEqual((joined["deadlinesHeld"], joined["settledRechecks"], joined["vetoAttempts"]), (1, 1, 1))
            with self.assertRaisesRegex(ValueError, "worker state or veto"):
                coast.coast_clocks(result, {"endTick": 14}, work, interval_gate=False, owner=owner)
            work[0]["micTiming"]["intervalGate"]["polls"] = 2
            with self.assertRaisesRegex(ValueError, "repeated settlement"):
                coast.coast_clocks(result, {"endTick": 14}, work, interval_gate=True, owner=owner)

    def test_commands_apply_after_completed_cycle(self):
        self.assertEqual([fan_command(c) for c in (0, 8, 9, 40, 41, 150)], [0, 0, 100, 100, 0, 0])
        self.assertEqual([grille_open(c) for c in (0, 16, 17, 32, 33, 150)],
                         [True, True, False, False, True, True])

    def test_battery_is_explicit_and_prohibits_grille_edits(self):
        battery = {"b10Battery": True}
        validate_battery_request(battery, battery, map_owner=True, interval_gate=True, battery=True)
        self.assertTrue(all(grille_open(cycle, battery=True) for cycle in range(151)))
        for launch, run, owner, held, battery_mode in ((battery, {}, True, True, True),
                (battery, battery, False, True, True), (battery, battery, True, False, True),
                (battery, battery, True, True, False), (battery, {"b10Battery": 1}, True, True, True)):
            with self.subTest(owner=owner, held=held, battery=battery_mode), self.assertRaisesRegex(ValueError, "battery"):
                validate_battery_request(launch, run, map_owner=owner, interval_gate=held, battery=battery_mode)

    def test_delivery_requires_exact_markers_and_explicit_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bridge = {"b10Delivery": "CoastBridge"}
            scope = dict(map_owner=True, interval_gate=True, battery=False, delivery=True)
            coast.validate_delivery_request(root, bridge, bridge, **scope)
            for overrides in (dict(map_owner=False), dict(interval_gate=False), dict(battery=True)):
                with self.subTest(overrides=overrides), self.assertRaisesRegex(ValueError, "CoastBridge requires --map-owner"):
                    coast.validate_delivery_request(root, bridge, bridge, **(scope | overrides))
            for bad in ({}, {"b10Delivery": "R07Bridge"}, {"b10Delivery": "coastbridge"}, {"b10Delivery": True}):
                with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "exact launcher/run delivery markers"):
                    coast.validate_delivery_request(root, bridge, bad, **scope)
            (root / "b10-checkpoint.txt").touch()
            with self.assertRaisesRegex(ValueError, "excludes checkpoint artifacts"):
                coast.validate_delivery_request(root, bridge, bridge, **scope)
            (root / "b10-checkpoint.txt").unlink()

            scope["delivery"] = False
            coast.validate_delivery_request(root, {}, {}, **scope)
            for marker in ("CoastBridge", "R07Bridge", False, None):
                with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, "require explicit --delivery"):
                    coast.validate_delivery_request(root, {}, {"b10Delivery": marker}, **scope)
            (root / "result").mkdir()
            (root / "result" / "b10-delivery-ports.csv").touch()
            with self.assertRaisesRegex(ValueError, "require explicit --delivery"):
                coast.validate_delivery_request(root, {}, {}, **scope)

    def test_delivery_reuses_held_coast_checkpoint_and_owner_rejections(self):
        root = Path("unused")
        launch = {"b10Delivery": "CoastBridge", "b10MapOwner": "EndpointFan", "b10MicIntervalGate": True}
        run = dict(launch, micFrameTicks=[1000])
        for patch, problem in (
            ({"b10Save": "Capture"}, "excludes checkpoint"),
            ({"b10Resume": "Delivery"}, "excludes checkpoint"),
            ({"b10PartialDelivery": True}, "excludes checkpoint"),
            ({"b10MapOwner": "FullFan"}, "requires EndpointFan"),
            ({"b10Battery": True}, "explicit battery"),
        ):
            with self.subTest(problem=problem), self.assertRaisesRegex(ValueError, problem):
                coast.validate_request(root, launch, run | patch, {}, map_owner=True, interval_gate=True, delivery=True)

    def test_delivery_checkpoint_requires_exact_held_capture_on_both_receipts(self):
        root = Path("unused")
        launch = {"b10Delivery": "CoastCheckpoint", "b10Save": "Capture",
                  "b10MapOwner": "EndpointFan", "b10MicIntervalGate": True}
        run = dict(launch, micFrameTicks=[1000])
        scope = dict(map_owner=True, interval_gate=True, battery=False, delivery=False, delivery_checkpoint=True)
        coast.validate_delivery_request(root, launch, run, **scope)
        validate_interval_request(launch, run, map_owner=True, interval_gate=True, delivery_checkpoint=True)
        partial_launch = dict(launch, b10PartialDelivery=True)
        coast.validate_delivery_request(root, partial_launch, run, **scope, partial_delivery=True)
        validate_interval_request(partial_launch, run, map_owner=True, interval_gate=True,
                                  delivery_checkpoint=True, partial_delivery=True)
        with self.assertRaisesRegex(ValueError, "exact launcher/run Capture"):
            coast.validate_delivery_request(root, partial_launch, dict(run, b10PartialDelivery=True),
                                            **scope, partial_delivery=True)
        work = [{"mapOwner": "EndpointFan"} for _ in range(CYCLES)]
        self.assertEqual(check_owner(launch, run, work, True, delivery_checkpoint=True), "EndpointFan")
        for candidate in ({"b10Save": "Restore"}, {"b10Save": None}, {"b10Delivery": "CoastBridge"},
                          {"b10Delivery": "coastcheckpoint"}, {"b10Delivery": None}):
            with self.subTest(candidate=candidate), self.assertRaisesRegex(ValueError, "exact launcher/run Capture"):
                coast.validate_delivery_request(root, launch, run | candidate, **scope)
        for candidate, problem in (
            (dict(map_owner=False), "requires --map-owner"), (dict(interval_gate=False), "requires --map-owner"),
            (dict(battery=True), "without --battery"), (dict(delivery=True), "mutually exclusive"),
            (dict(delivery_checkpoint=False), "require explicit --delivery"),
            (dict(delivery_checkpoint=False, delivery=True), "exact launcher/run delivery markers"),
        ):
            with self.subTest(candidate=candidate), self.assertRaisesRegex(ValueError, problem):
                coast.validate_delivery_request(root, launch, run, **(scope | candidate))

        for candidate, problem in (({"b10Resume": "Delivery"}, "held CoastCheckpoint"),
                                   ({"b10PartialDelivery": True}, "exact launcher/run Capture"),
                                   ({"b10MapOwner": "FullFan"}, "held CoastCheckpoint")):
            with self.subTest(candidate=candidate), self.assertRaisesRegex(ValueError, problem):
                coast.validate_request(root, launch, run | candidate, {}, map_owner=True, interval_gate=True,
                                       delivery_checkpoint=True)
        work[0]["mapOwner"] = "FullFan"
        with self.assertRaisesRegex(ValueError, "coast map owner"):
            check_owner(launch, run, work, True, delivery_checkpoint=True)

    def battery_rows(self, loss=54, restart=68):
        battery, cycles = [], []
        for cycle in range(1, CYCLES + 1):
            tick = cycle * 6
            cycles.append(Cycle(cycle, tick, tick+3, 6, 6, tick*100, (tick+3)*100, 0))
            powered = 2 <= cycle < loss or cycle >= restart
            if cycle <= 51:
                before = 200 - cycle / 10
            elif cycle <= 61:
                before = 0
            else:
                before = 200 - (cycle-61) / 10
            battery.append(dict(cycle=cycle, gameTick=tick, fanId=42719, batteryId=50000, batteryX=95, batteryZ=14,
                                powerNet=1, linkIntact="True", storedEnergyBefore=before,
                                storedEnergyAfter=0 if cycle == 51 else 200 if cycle == 61 else before,
                                powerOn=str(powered), switchOn="True", requestedSpeed=1, effectiveSpeed=int(powered),
                                drawWatts=50 if powered else 0, intervention="Cut" if cycle == 51 else
                                "Restore" if cycle == 61 else "None"))
        return battery, cycles

    def test_battery_separates_delay_from_source_only_intervention(self):
        rows, cycles = self.battery_rows()
        evidence = battery_timeline(rows, cycles, fan_id=42719)
        self.assertEqual((evidence["firstPoweredCycle"], evidence["firstLostCycle"], evidence["firstRestoredCycle"]), (2, 54, 68))
        self.assertEqual((evidence["observedLossDelayTicks"], evidence["observedRestartDelayTicks"]), (18, 42))
        for loss, restart in ((56, 68), (54, 96)):
            delayed, ticks = self.battery_rows(loss=loss, restart=restart)
            with self.subTest(loss=loss, restart=restart), self.assertRaisesRegex(ValueError, "response bounds"):
                battery_timeline(delayed, ticks, fan_id=42719)
        for cycle, mutate, message in ((51, dict(storedEnergyAfter=.5), "removes stored energy"),
                                       (61, dict(storedEnergyAfter=199), "200 Wd"),
                                       (52, dict(powerNet=2), "same battery"),
                                       (60, dict(drawWatts=1), "fan draw"),
                                       (18, dict(storedEnergyBefore=200), "energy between")):
            tampered = rows.copy()
            tampered[cycle-1] = {**rows[cycle-1], **mutate}
            with self.subTest(cycle=cycle), self.assertRaisesRegex(ValueError, message):
                battery_timeline(tampered, cycles, fan_id=42719)

    def fan_rows(self, command_at=fan_command):
        # A model-generated fixture includes backflow while the fan spins and
        # persistent duct flow after the fan readout snaps to zero.
        dt = f32(.2)
        decay = .9048374166876467
        spin = 0.0
        fans = []
        for cycle in range(CYCLES+1):
            command = command_at(cycle)
            spin = spin*decay + (1-decay)*command/100
            if command == 0 and spin < .0001:
                spin = 0.0
            flow = -.02 if spin else 0
            head = max(0, 300*spin*(spin-flow/1.5))
            watts = 10.0 if spin else 0
            fans.append(dict(cycle=cycle, gameTick=cycle*6+1, commandPercent=command, sampledSpeed=command/100,
                             spinFraction=spin, fanHeadPa=f32(head), fanFlowM3s=f32(flow),
                             chainStandardFlow=-.03 if cycle else 0, fanWatts=watts))
        return fans, [dt]*CYCLES, [row["gameTick"] for row in fans]

    def test_battery_fan_coasts_and_restarts_without_needing_zero_spin(self):
        rows, cycles = self.battery_rows()
        battery = battery_timeline(rows, cycles, fan_id=42719)
        effective = lambda cycle: 100 * rows[cycle-1]["effectiveSpeed"] if cycle else 0
        fans, queue, clocks = self.fan_rows(effective)
        for row in rows[1:]:
            row["drawWatts"] = max(10, fans[row["cycle"]-1]["fanWatts"]) if row["effectiveSpeed"] else 0
        joined = battery_fan_observations(fans, queue, clocks, battery)
        self.assertGreater(joined[67]["spin"], 0)
        self.assertGreater(joined[68]["spin"], joined[67]["spin"])
        self.assertEqual((joined[54]["requestedPercent"], joined[54]["effectiveCommandPercent"]), (100, 0))
        rows[1]["drawWatts"] = 0
        with self.assertRaisesRegex(ValueError, "previously published fan load"):
            battery_fan_observations(fans, queue, clocks, battery)
        rows[1]["drawWatts"] = 10
        fans[54] = {**fans[54], "commandPercent": 100}
        with self.assertRaisesRegex(ValueError, "fan request and clock"):
            battery_fan_observations(fans, queue, clocks, battery)

    def test_spin_snap_and_signed_backflow(self):
        history = fan_observations(*self.fan_rows())
        self.assertGreater(history[130]["spin"], 0)
        self.assertEqual(history[140]["spin"], 0)
        self.assertEqual(history[140]["flowM3s"], 0)
        self.assertLess(history[140]["chainStandardFlow"], 0)
        self.assertLess(history[41]["flowM3s"], 0)
        self.assertGreater(history[41]["headPa"], 0)
        self.assertEqual(history[41]["modelWatts"], 10)
        self.assertEqual(spin_step(.00011, 0, .2), 0)
        self.assertGreater(spin_step(.00011, 0, .1), 0)

    def test_reject_bad_request_application_spin_and_model_power(self):
        for cycle, field, value, message in (
            (8, "commandPercent", 100, "request"), (9, "sampledSpeed", 0, "applied command"),
            (41, "spinFraction", 0, "spin recurrence"), (41, "chainStandardFlow", .03, "signed fan flow"),
            (41, "fanHeadPa", .5, "signed fan flow"), (41, "fanWatts", 0, "model watts"),
            (140, "fanWatts", 10, "resting fan"), (140, "spinFraction", 1e-10, "snap"),
        ):
            with self.subTest(cycle=cycle, field=field):
                fans, dts, ticks = self.fan_rows()
                fans[cycle][field] = value
                with self.assertRaisesRegex(ValueError, message):
                    fan_observations(fans, dts, ticks)

    def test_powered_clock_join_rejects_stale_or_different_dt(self):
        cycles = [Cycle(1, 6, 9, 6, 6, 100, 190, 0)]
        prepared = [dict(cycle="1", launchTick="6", syncTick="9", elapsedTicks="6", dt="0.2",
                         pendingDuctGasAfterSync="0", ambientTempC="2", ambientHumidity=".5",
                         ambientWindX="0", ambientWindZ="0")]
        work = [dict(queueDt=f32(.2), micTiming=dict(launch=101, sync=188, frequency=1000, launchTick=6,
                                                    solverDt=.2, syncTick=9, sourceElapsedTicks=6))]
        powered_clocks(cycles, prepared, work, 1000)
        prepared[0]["syncTick"] = "8"
        with self.assertRaisesRegex(ValueError, "syncTick"):
            powered_clocks(cycles, prepared, work, 1000)
        prepared[0]["syncTick"] = "9"
        work[0]["queueDt"] = f32(.4)
        with self.assertRaisesRegex(ValueError, "coherent"):
            powered_clocks(cycles, prepared, work, 1000)

    def work_receipt(self):
        ports = dict(inside=2323, outside=2341, insideA=4829, insideB=7323)
        flows = dict(zip(ports.values(), (1., -2., 0., 1.)))
        sample = dict(cycle=17, gameTick=140, path="CoupledRhsSor", numericalSchedule="BoundedInterior",
                      generation=17, components=[0]*4, seedPolicy="WorkingOnly", sweeps=24, windows=7,
                      callbacks=6, coarseCorrections=0, coarseSkips=0, factorBuilds=1, epoch=1, gc0=0,
                      boundedRows=300, boundedBuilds=1, boundedNonzeros=2000, boundedWork=10000,
                      triangularVisits=100, liftVisits=100, micRows=0, micSteps=0, micCapped=0, micReuses=0,
                      rawPa=200, storedPa=200, frameMaxPa=200, poweredMaxPa=200,
                      rawQ=25, storedQ=25, frameMaxQ=25, poweredMaxQ=25, solveMs=50, solveToSyncMs=5,
                      queuedQ=list(flows.values()), queueSubsteps=1,
                      ports=[dict(cell=cell, initialPa=0., terminalPa=0., exactQ=q, recordedQ=q)
                             for cell, q in flows.items()])
        return sample, ports, {(17, cell): (140, q) for cell, q in flows.items()}

    def test_closed_port_has_exact_zero_delivery_and_no_floor(self):
        sample, ports, by_flow = self.work_receipt()
        validate_sample(sample, 17, 140, False, ports, by_flow)
        sample["ports"][2].update(exactQ=.1, recordedQ=.1)
        sample["queuedQ"][2] = .1
        by_flow[17, ports["insideA"]] = (140, .1)
        with self.assertRaisesRegex(ValueError, "Record/queue/sync"):
            validate_sample(sample, 17, 140, False, ports, by_flow)
        sample, ports, by_flow = self.work_receipt()
        sample["portFloorMask"] = 0
        with self.assertRaisesRegex(ValueError, "port-floor"):
            validate_sample(sample, 17, 140, False, ports, by_flow)


if __name__ == "__main__":
    unittest.main()
