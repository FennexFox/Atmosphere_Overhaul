"""Synthetic controls for elapsed vent service and published-state comparison."""
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch

from audit_b10_elapsed_vent import (
    Arm, CELLS, DEADLINES, IDENTITY, PORTS, VentService, compare, flow_summary, load, observations, parse_service,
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
    clock = dict(identity={field: "same" for field in IDENTITY}, cycles={}, due={})
    return Arm(clock, cycles, [1, *(c.sync_tick for c in cycles)], states, tuple(edges), states[0])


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


class ElapsedVentTests(unittest.TestCase):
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

    def test_same_build_and_opt_in_are_required(self):
        old, new = arm(bounded=False), arm(bounded=True)
        new.clock["identity"]["assemblyMvid"] = "other"
        with (patch("audit_b10_elapsed_vent.load", side_effect=[old, new]),
              self.assertRaisesRegex(ValueError, "unmatched B-v4 build")):
            compare(Path("legacy"), Path("bounded"))
        with (patch("audit_b10_elapsed_vent.obj", return_value={"b10FrameClock": True}),
              self.assertRaisesRegex(ValueError, "explicit elapsed vent")):
            load(Path("archived"), bounded=True)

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
