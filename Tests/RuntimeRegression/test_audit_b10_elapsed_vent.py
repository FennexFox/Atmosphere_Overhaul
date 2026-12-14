"""Synthetic controls for elapsed vent service and published-state comparison."""
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from audit_b10_elapsed_vent import (
    Arm, CELLS, CONSTRUCTED_ROOF, DAMAGE_PROBES, DAMAGE_SETTINGS, DEADLINES, Damage, IDENTITY, PORTS, VentService,
    compare, expected_damage_layout, flow_summary, inspect_held, inspect_stopped, load, observations, parse_service,
    stopped_work, validate_damage,
)
from audit_b10_frame_clock import Cycle


def arm(*, bounded):
    launches = [t for t in range(6, 270, 6) if not bounded or t not in DEADLINES][:40]
    cycles = [Cycle(i, tick, tick + (5 if bounded else 3), tick - prior, 6, 100 * tick, 100 * tick + 250, 0)
              for i, (prior, tick) in enumerate(zip([0, *launches[:-1]], launches, strict=True), 1)]
    edges = []
    for deadline, opened in zip(DEADLINES, (1, 0), strict=True):
        c = next(c for c in cycles if c.launch_tick >= deadline)
        edges.append(VentService(deadline, c.launch_tick, c.ordinal, opened))
    states = []
    for i in range(41):
        opened = edges[0].cycle <= i < edges[1].cycle
        state = {"vent.ventGaugePa": -3. if opened else 0., "vent.ventWindMps": 2. if opened else 0.}
        for region in CELLS:
            p = -i / 2 if region == "B" else 0.
            state.update({f"region.{region}.{field}": val for field, val in (
                ("meanGaugePa", p), ("minGaugePa", p - 1), ("maxGaugePa", p + 1), ("minTempC", 21 - i / 4),
                ("maxTempC", 21), ("maxWindMps", i / 20),
            )})
        for port in PORTS:
            state[f"flow.{port}.standardVolumeFlow"] = 1. if i else 0.
        states.append(state)
    clock = dict(identity={field: "same" for field in IDENTITY}, cycles={}, due={}, clock=dict(stopwatchFrequency=1000),
                 allCompletedFrames=dict(frames=20), renderEnqueuedFrames=dict(frames=18))
    return Arm(clock, cycles, [1, *(c.sync_tick for c in cycles)], states, tuple(edges), states[0],
               damage=Damage({}, {}, {}, {}))


def observation_tables(ticks, edges):
    tables = {name: [] for name in ("trajectory", "flows", "vent", "fan", "topology")}
    for cycle, tick in enumerate(ticks):
        ids = dict(cycle=str(cycle), gameTick=str(tick))
        opened = edges[0].cycle <= cycle < edges[1].cycle
        tables["vent"].append(dict(
            **ids, commandOpen=str(int(opened)), actualOpen=str(int(opened)),
            portCells="31" if opened else "15", bathroomCells="31" if opened else "15",
            aggregateCount="3" if opened else "2", speedLimitMps=10 if opened else 0,
            ventGaugePa=-3. if opened else 0., ventWindMps=2. if opened else 0.))
        tables["fan"].append(dict(**ids, commandPercent=0, sampledSpeed=0, spinFraction=0, fanHeadPa=0, fanWatts=0))
        tables["topology"].append(dict(
            **ids, doorOpen="0", roomSealed="1", roomCells="35", grillePort="insideA", grilleOpen="1",
            ductConnected="1", ductNodes="42", ductComponents="1", **{f"{p}Component": "0" for p in PORTS}))
        for region, cells in CELLS.items():
            tables["trajectory"].append(dict(
                **ids, region=region, cells=cells, meanGaugePa=0, minGaugePa=-1, maxGaugePa=1,
                minTempC=19, maxTempC=21, maxWindMps=1.))
        for port, cell in PORTS.items():
            tables["flows"].append(dict(
                **ids, port=port, x=cell % 250, z=cell // 250, standardVolumeFlow=0.5))
    return tables


def structural_fixture():
    shape, roofs = expected_damage_layout()
    end = 240
    settings = {key: "1" for key in DAMAGE_SETTINGS}
    settings.update(windDamageCheckIntervalTicks="30", windDamageChunkMin="0.2", windDamageChunkMax="0.5")
    events = []

    def event(tick, kind, cell, thing=0, definition="", **fields):
        return dict(tick=str(tick), kind=kind, cellIndex=str(cell), x=str(cell % 250), z=str(cell // 250),
                    thingId=str(thing), defName=definition, **{
                        **dict(oldHp="-1", newHp="-1", oldSpawned="", newSpawned="", oldDestroyed="", newDestroyed="",
                               oldDoorOpen="", newDoorOpen="", oldRoof="", newRoof=""),
                        **fields})

    for thing, (cell, definition) in enumerate(sorted(shape), 1):
        events.append(event(6, "building_initial", cell, thing, definition, newHp="100",
                            newSpawned="1", newDestroyed="0", newDoorOpen="0" if definition == "Door" else ""))
    for cell in sorted(roofs):
        events.append(event(6, "roof_initial", cell, newRoof=CONSTRUCTED_ROOF))
    wall = next(row for row in events if row["defName"] == "Wall")
    cell, thing = int(wall["cellIndex"]), int(wall["thingId"])
    events.extend((
        event(65, "building_change", cell, thing, "Wall", oldHp="100", newHp="70", oldSpawned="1",
              newSpawned="1", oldDestroyed="0", newDestroyed="0"),
        event(70, "roof_change", min(roofs), oldRoof=CONSTRUCTED_ROOF),
        event(80, "building_change", cell, thing, "Wall", oldHp="70", newHp="0", oldSpawned="1", newSpawned="0",
              oldDestroyed="0", newDestroyed="1"),
    ))
    meta = dict(**settings, schema="ao.b10-play-damage.v1", completed="1", fixture="B", geometryVersion="4",
                originX="89", originZ="4", startTick="6", endTick=str(end), trackedBuildings=str(len(shape)),
                trackedConstructedRoofsAtStart=str(len(roofs)), observedTicks=str(end - 6), recordedChanges=str(len(events)),
                droppedChanges="0", probeSemantics=DAMAGE_PROBES)
    ticks = []
    for tick in range(7, end + 1):
        lost = 100 if tick >= 80 else 30 if tick >= 65 else 0
        row = dict(tick=tick, trackedBuildings=len(shape), liveBuildings=len(shape) - (tick >= 80),
                   destroyedBuildings=int(tick >= 80), hpRemaining=100 * len(shape) - lost, hpLost=lost,
                   buildingChanges=int(tick in (65, 80)), destructionChanges=int(tick == 80), doorChanges=0,
                   wallLoadProbeCount=92, wallLoadMax=0, wallLoadMean=0, trackedRoofsRemaining=len(roofs) - (tick >= 70),
                   roofChanges=int(tick == 70), roofRiskProbeCount=len(roofs), roofRiskMax=0, roofRiskMean=0)
        ticks.append({k: str(v) for k, v in row.items()})
    return meta, ticks, events, end + 1


class ElapsedVentTests(unittest.TestCase):
    def test_stopped_service_joins_all_ports_by_cell(self):
        instance = arm(bounded=True)
        cells = [PORTS[name] for name in ("outside", "insideB", "inside", "insideA")]
        service = [dict(step=c.ordinal, launch=c.launch_tick, sync=c.sync_tick, elapsed=c.source_ticks,
                        represented=6, pending=0, frequency=1000, start=c.launch-1, workerStart=c.launch+1,
                        workerEnd=c.sync-2, finish=c.sync-1, bytes=4096, sweeps=24, dt=.2, substeps=1,
                        **{f"q{i}": 1. for i in range(4)}, **{f"c{i}": cell for i, cell in enumerate(cells)})
                   for c in instance.cycles]
        with TemporaryDirectory() as folder:
            result = Path(folder) / "result"
            result.mkdir()
            (result / "b10-ordinary-nominal.txt").write_text(
                "schema=ao.b10.ordinary-nominal.v1\ncollections=40\npendingGas=False\nlocalConsumed=True\n"
                "gasConsumed=True\nfailure=False\n", encoding="utf-8")
            report = stopped_work(result, {"armTick": 1}, service, instance.states)
            self.assertEqual(report["portFlowJoins"], 160)
            self.assertEqual(report["sevenOnward"]["representedTicks"], 204)
            self.assertEqual(report["all"]["qRanges"]["insideA"], [1., 1.])
            service[9]["q1"] = .25
            with self.assertRaisesRegex(ValueError, "queue and synchronized flow"):
                stopped_work(result, {"armTick": 1}, service, instance.states)
            service[9]["q1"] = 1.
            service[9]["c1"] = 15
            with self.assertRaisesRegex(ValueError, "queue order changed"):
                stopped_work(result, {"armTick": 1}, service, instance.states)
        with patch("audit_b10_elapsed_vent.load", return_value=instance):
            with self.assertRaisesRegex(ValueError, "explicit StoppedFan"):
                inspect_stopped(Path("bounded"))
            instance.clock["identity"]["stoppedService"] = True
            report = inspect_stopped(Path("bounded"))
        self.assertEqual(report["bounded"]["ventService"]["open"]["serviceDelayTicks"], 6)

    def test_each_edge_is_an_explicit_receipt_at_the_first_safe_launch(self):
        a = arm(bounded=True)
        open_edge, close_edge = a.services
        header = "requestedTick,launchTick,cycle,open\n"
        opened = f"66,72,{open_edge.cycle},1\n"
        closed = f"186,192,{close_edge.cycle},0\n"
        self.assertEqual(parse_service(StringIO(header + opened + closed), a.cycles), a.services)
        for trace in (opened, closed + opened, opened + closed + closed,
                      opened.replace("72", "78") + closed, opened + closed.replace("186", "180"),
                      opened + closed[:-2] + "1\n"):
            with self.subTest(trace=trace), self.assertRaises(ValueError):
                parse_service(StringIO(header + trace), a.cycles)

    def test_observations_join_actual_vent_edges_to_sync(self):
        ticks = [1, 9, 75, 195]
        edges = VentService(66, 72, 2, 1), VentService(186, 192, 3, 0)
        tables = observation_tables(ticks, edges)
        with patch("audit_b10_elapsed_vent.rows", side_effect=lambda path: tables[path.stem]):
            states, _ = observations(Path("."), ticks, edges)
            self.assertEqual([s["vent.ventWindMps"] for s in states], [0., 0., 2., 0.])
            tables["vent"][2]["actualOpen"] = "0"
            with self.assertRaisesRegex(ValueError, "actualOpen"):
                observations(Path("."), ticks, edges)
            tables["vent"][2]["actualOpen"] = "1"
            tables["vent"][2]["gameTick"] = "72"
            with self.assertRaisesRegex(ValueError, "vent sync clock"):
                observations(Path("."), ticks, edges)

    def test_live_vent_can_lead_its_operator_but_neither_can_move_early(self):
        ticks = [1] + [i * 6 + 15 for i in range(1, 34)]
        edges = VentService(66, 78, 11, 1), VentService(186, 198, 31, 0)
        tables = observation_tables(ticks, edges)
        served = []
        for i, tick in enumerate(ticks[1:], 1):
            observed = (tick - 1) // 6 * 6
            live = 66 <= observed < 186
            tables["vent"][i].update(actualOpen=str(int(live)), speedLimitMps=10 if live else 0)
            served.append(dict(cycle=i, tick=tick, observed=observed, committed=i*6,
                               limit=10 if 11 <= i < 31 else 0))
        with patch("audit_b10_elapsed_vent.rows", side_effect=lambda path: tables[path.stem]):
            observations(Path("."), ticks, edges, served)
            for field, bad in (("limit", 10), ("committed", 66), ("observed", 60)):
                broken = deepcopy(served)
                broken[9][field] = bad
                with self.assertRaisesRegex(ValueError, "served vent operator"):
                    observations(Path("."), ticks, edges, broken)
            tables["vent"][10]["actualOpen"] = "0"
            with self.assertRaisesRegex(ValueError, "actualOpen"):
                observations(Path("."), ticks, edges, served)

    def test_held_service_requires_exactly_one_edge_on_each_due_tick(self):
        header = "requestedTick,launchTick,cycle,open\n"
        exact = header + "66,66,11,1\n186,186,31,0\n"
        cycles = arm(bounded=False).cycles
        self.assertEqual(parse_service(StringIO(exact), cycles, interval_gate=True),
                         (VentService(66, 66, 11, 1), VentService(186, 186, 31, 0)))
        with self.assertRaisesRegex(ValueError, "both elapsed vent command receipts"):
            parse_service(StringIO(exact + "66,66,11,1\n"), cycles, interval_gate=True)
        late = arm(bounded=True)
        stream = header + "".join(f"{v.requested_tick},{v.launch_tick},{v.cycle},{v.opened}\n" for v in late.services)
        with self.assertRaisesRegex(ValueError, "held vent service at due tick 66"):
            parse_service(StringIO(stream), late.cycles, interval_gate=True)

    def test_single_held_arm_has_service_and_physical_screen_without_legacy(self):
        instance = arm(bounded=False)
        instance.clock["intervalGate"] = {"vetoAttempts": 3}
        with patch("audit_b10_elapsed_vent.load", return_value=instance) as loaded:
            report = inspect_held(Path("bounded"))
        loaded.assert_called_once_with(Path("bounded"), bounded=True, interval_gate=True)
        self.assertEqual(report["bounded"]["ventService"]["open"]["serviceDelayTicks"], 0)
        self.assertEqual(report["intervalGate"]["vetoAttempts"], 3)
        self.assertFalse(report["physicalScreen"]["withinOriginalScreen"])

    def test_same_elapsed_ticks_keep_publications_and_launches_separate(self):
        old, new = arm(bounded=False), arm(bounded=True)
        with patch("audit_b10_elapsed_vent.load", side_effect=[old, new]):
            report = compare(Path("legacy"), Path("bounded"))
        self.assertEqual(report["window"], dict(firstTick=6, lastTick=240, matchedTicks=235))
        self.assertEqual(report["bounded"]["ventService"]["open"]["serviceDelayTicks"], 6)
        self.assertEqual(report["bounded"]["ventService"]["open"]["firstObservedTick"], 77)
        matched = report["matchedPublishedStates"]
        self.assertEqual(matched["commandPhaseMismatchTicks"], 12)
        self.assertEqual(matched["publishedVentPhaseMismatchTicks"], 16)
        self.assertEqual(matched["byPublishedVentPhase"]["open"]["firstTick"], 77)
        self.assertIn("vent.ventWindMps", matched["byPublishedVentPhase"]["open"]["fields"])
        self.assertNotIn("vent.ventWindMps", matched["allTicks"]["fields"])
        self.assertNotIn(72, [row["launchTick"] for row in report["sharedLaunchSlots"]])
        self.assertIn(78, [row["launchTick"] for row in report["sharedLaunchSlots"]])
        window = report["bounded"]["matchedWindow"]
        self.assertEqual(window["published"]["cycles"], 37)
        self.assertEqual(window["published"]["sourceTicks"], 234)
        self.assertEqual(window["published"]["representedTicks"], 222)
        self.assertEqual(report["legacy"]["frames"]["renderEnqueuedFrames"]["frames"], 18)
        common = report["commonOpenIntervals"]["servicedAndPublished"]
        self.assertEqual((common["firstTick"], common["lastTick"], common["ticks"]), (77, 185, 109))
        self.assertEqual(common["bounded"]["insideBFlowQ"]["maxAbs"], 1.)

    def test_same_build_and_opt_in_are_required(self):
        old, new = arm(bounded=False), arm(bounded=True)
        new.clock["identity"]["assemblyMvid"] = "other"
        with (patch("audit_b10_elapsed_vent.load", side_effect=[old, new]),
              self.assertRaisesRegex(ValueError, "unmatched B-v4 build")):
            compare(Path("legacy"), Path("bounded"))
        with (patch("audit_b10_elapsed_vent.obj", return_value={"b10FrameClock": True}),
              self.assertRaisesRegex(ValueError, "explicit elapsed vent")):
            load(Path("archived"), bounded=True)

    def test_damage_replays_actual_state_and_independent_probe_coverage(self):
        valid = validate_damage(*structural_fixture())
        self.assertEqual((len(valid.initial_buildings), len(valid.initial_roofs)), (131, 189))
        report = valid.report
        self.assertEqual(report["initialHp"], 13100)
        self.assertEqual(report["eventTotals"], dict(buildingChanges=2, destructionChanges=1, doorChanges=0,
                                                     roofChanges=1, hpDecrease=100))
        self.assertEqual(report["observed"]["final"]["hpRemaining"], 13000)
        self.assertEqual(report["observed"]["final"]["trackedRoofsRemaining"], 188)
        self.assertEqual(report["throughMatchedWindow"]["probes"]["roofRisk"]["count"]["max"], 189)
        self.assertEqual(report["throughMatchedWindow"]["probes"]["roofRisk"]["peakReadout"], 0)

    def test_damage_rejects_missing_or_inconsistent_observations(self):
        fixture = structural_fixture()
        for name, section, line, field, value, error in (
            ("drops", 0, 0, "droppedChanges", "1", "droppedChanges"),
            ("settings", 0, 0, "roofWindDamage", "0", "roofWindDamage"),
            ("bad HP total", 1, 20, "hpRemaining", "1", "event counts"),
            ("bad clock", 1, 2, "tick", "240", "tick coverage"),
            ("missing probe", 1, 20, "wallLoadMax", "1", "probe bounds"),
            ("bad old HP", 2, -1, "oldHp", "69", "building event continuity"),
            ("unknown ID", 2, -1, "thingId", "9999", "building event continuity"),
            ("bad old roof", 2, -2, "oldRoof", "RoofRockThick", "roof event continuity"),
            ("wrong position", 2, 0, "cellIndex", "2347", "event tick or cell"),
            ("duplicate ID", 2, 1, "thingId", "1", "initial building receipt"),
        ):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, error):
                meta, ticks, events, end = deepcopy(fixture)
                parts = [meta, ticks, events]
                row = parts[section] if section == 0 else parts[section][line]
                row[field] = value
                validate_damage(meta, ticks, events, end)

    def test_pair_requires_matching_structure_and_settings(self):
        for attribute in ("initial_buildings", "initial_roofs", "settings"):
            old, new = arm(bounded=False), arm(bounded=True)
            getattr(new.damage, attribute)[1] = "different"
            with (self.subTest(attribute=attribute), patch("audit_b10_elapsed_vent.load", side_effect=[old, new]),
                  self.assertRaisesRegex(ValueError, "unmatched initial structure")):
                compare(Path("legacy"), Path("bounded"))

    def test_flow_reversals_use_publications_and_keep_zero_crossing_distinct(self):
        a = arm(bounded=False)
        for i, value in enumerate((0, 1, -1, 0, 2)):
            a.states[i]["flow.insideB.standardVolumeFlow"] = value
        result = flow_summary(a, "insideB", [0, 0, 1, 1, 1, 2, 3, 4, 4])
        self.assertEqual(result["adjacentPublishedReversals"], 1)
        self.assertEqual([flip["adjacent"] for flip in result["reversals"]], [True, False])
        self.assertEqual((result["min"], result["max"], result["maxAbs"]), (-1, 2, 2))
        self.assertEqual((result["positiveTicks"], result["negativeTicks"], result["zeroTicks"]), (5, 1, 3))


if __name__ == "__main__":
    unittest.main()
