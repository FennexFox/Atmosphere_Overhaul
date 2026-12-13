from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from audit_b10_bounded_delivery import POWERED
from audit_b10_frame_clock import CYCLE_HEADER, DUE_HEADER, FRAME_HEADER, Cycle
from audit_b10_jet_mixing import f32
import inspect_b10_coast as coast
from inspect_b10_coast import (
    CYCLES, check_owner, fan_command, fan_observations, grille_open, powered_clocks, spin_step, validate_sample,
    validate_interval_request,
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

    def fan_rows(self):
        # A model-generated fixture includes backflow while the fan spins and
        # persistent duct flow after the fan readout snaps to zero.
        dt = f32(.2)
        decay = .9048374166876467
        spin = 0.0
        fans = []
        for cycle in range(CYCLES+1):
            command = 100 if 9 <= cycle <= 40 else 0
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
