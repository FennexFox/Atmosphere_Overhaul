"""Compare published VentCycle observations on the same game ticks."""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import pairwise
import json
import math
from pathlib import Path

from audit_b10_frame_clock import CYCLES, audit as audit_clock
from audit_b10_frame_clock import csv_rows, nearest_ranks, parse_cycles, stopped_service_rows, unsigned_fields
from inspect_b10_cycle_fault import obj, read, rows
from inspect_b10_interior_vent import (
    BOUNDED_TOTALS, WORK, cost_evidence, key_values, mic_timing_evidence, registration_evidence, sample_work,
    worker_stages,
)
from inspect_b10_speed import VENT_FIELDS, changes, expect, matched_ticks, physical_screen
from review_observation_checks import B_REGIONS, TRAJECTORY, need, port_cells, samples, window


FIRST_TICK, LAST_TICK = 6, 240
DEADLINES = (66, 186)
SERVICE_HEADER = ("requestedTick", "launchTick", "cycle", "open")
PORTS = {"inside": 2346, "outside": 2355, "insideA": 4846, "insideB": 7346}
CELLS = dict(ductRoom=35, A=35, B=15, bathroom=15)
IDENTITY = ("revision", "gameVersion", "assemblyMvid", "assemblySha256", "baseSaveSha256", "mapId", "timeSpeed")
PHASES = ("closedBeforeOpen", "open", "closedAfterOpen")
DAMAGE_PROBES = "Nonnegative manager readouts only. Zero does not establish a recent check or eligible member."
DAMAGE_TICK_FIELDS = (
    "tick", "trackedBuildings", "liveBuildings", "destroyedBuildings", "hpRemaining", "hpLost", "buildingChanges",
    "destructionChanges", "doorChanges", "wallLoadProbeCount", "wallLoadMax", "wallLoadMean",
    "trackedRoofsRemaining", "roofChanges", "roofRiskProbeCount", "roofRiskMax", "roofRiskMean",
)
DAMAGE_CHANGE_FIELDS = (
    "tick", "kind", "cellIndex", "x", "z", "thingId", "defName", "oldHp", "newHp",
    "oldSpawned", "newSpawned", "oldDestroyed", "newDestroyed", "oldDoorOpen", "newDoorOpen", "oldRoof", "newRoof",
)
DAMAGE_SETTINGS = (
    "windDamageEnabled", "windDamageCheckIntervalTicks", "windDamageMinCapacity", "windDamageStormStartSweeps",
    "windDamageShareBeta", "windDamageDoorShare", "windDamageCapacityExponent", "windDamageChunkMin",
    "windDamageChunkMax", "windDamageRatePerHour", "windDamageGustLoad", "windDamageGustFactor",
    "windDamageGlancingFactor", "windDamageBaseSpeed", "windDamageSpeedPerHitPoint", "windDamageWallPressureScale",
    "wallWindScale", "wallPressureScale", "windDamageMaxEventsPerCheck", "windDamageRoofsEnabled",
    "roofWindDamage", "roofPressureDamage", "roofWindScale", "roofPressureScale", "windDamageRoofRatingSpeed",
    "windDamageRoofUnderCoefficient", "windDamageRoofEdgeCoefficient", "windDamageRoofCornerCoefficient",
    "windDamageRoofMinSupport", "windDamageRoofDeadLoadPa", "windDamageRoofRatePerHour", "windDamageRoofPressureScale",
    "windDamageRoofGustFactor", "windDamageMaxRoofEventsPerCheck",
)
CONSTRUCTED_ROOF = "RoofConstructed"
DAMAGE_EVENT_COUNTS = ("buildingChanges", "destructionChanges", "doorChanges", "roofChanges", "hpDecrease")


@dataclass(frozen=True)
class Damage:
    initial_buildings: dict
    initial_roofs: dict
    settings: dict
    report: dict


@dataclass(frozen=True)
class VentService:
    requested_tick: int
    launch_tick: int
    cycle: int
    opened: int


@dataclass(frozen=True)
class Arm:
    clock: dict
    cycles: list
    ticks: list
    states: list
    services: tuple
    initial: dict
    work: dict | None = None
    damage: Damage | None = None


def parse_service(stream, cycles, *, interval_gate=False, input_ends=None):
    service = [VentService(*unsigned_fields(row, len(SERVICE_HEADER), "vent service"))
               for row in csv_rows(stream, SERVICE_HEADER)]
    need(len(service) == len(DEADLINES), "both elapsed vent command receipts")
    if input_ends is not None:
        need(not interval_gate and len(input_ends) == len(cycles) and all(
            end == cycle.ordinal * 6 <= cycle.launch_tick for cycle, end in zip(cycles, input_ends, strict=True)),
            "vent recovery requires a complete ordered input history")
    for edge, deadline, opened in zip(service, DEADLINES, (1, 0), strict=True):
        first_safe = next((cycle for cycle in cycles if cycle.launch_tick >= deadline and
                           (input_ends is None or input_ends[cycle.ordinal - 1] >= deadline)), None)
        need(first_safe is not None and edge.requested_tick == deadline and edge.opened == opened
             and edge.cycle == first_safe.ordinal and edge.launch_tick == first_safe.launch_tick,
             f"elapsed vent service at first safe launch for tick {deadline}")
        need(not interval_gate or edge.launch_tick == deadline, f"held vent service at due tick {deadline}")
    need(service[0].cycle < service[1].cycle, "elapsed vent must apply both edges on distinct solves")
    return tuple(service)


def observations(result, ticks, services, served=None):
    tables = {name: rows(result / f"{name}.csv") for name in ("trajectory", "flows", "vent", "fan", "topology")}
    for name, label, labels, fields in (
        ("trajectory", "region", CELLS, TRAJECTORY),
        ("flows", "port", PORTS, ("standardVolumeFlow",)),
        ("vent", None, (None,), (*VENT_FIELDS, "speedLimitMps")),
        ("fan", None, (None,), ("commandPercent", "sampledSpeed", "spinFraction", "fanHeadPa", "fanWatts")),
        ("topology", None, (None,), ()),
    ):
        need(samples(tables[name], len(ticks) - 1, label, labels, fields) == ticks, f"{name} sync clock")
    port_cells(tables["flows"], PORTS)
    states = [{} for _ in ticks]
    for row in tables["trajectory"]:
        cycle, region = int(row["cycle"]), row["region"]
        values = {field: float(row[field]) for field in TRAJECTORY}
        need(int(row["cells"]) == CELLS[region]
             and values["minGaugePa"] <= values["meanGaugePa"] <= values["maxGaugePa"]
             and values["minTempC"] <= values["maxTempC"] and values["maxWindMps"] >= 0,
             f"trajectory bounds at cycle {cycle}, {region}")
        states[cycle].update({f"region.{region}.{key}": value for key, value in values.items()})
    for row in tables["flows"]:
        states[int(row["cycle"])][f"flow.{row['port']}.standardVolumeFlow"] = float(row["standardVolumeFlow"])
    for row in tables["vent"]:
        cycle = int(row["cycle"])
        opened = services[0].cycle <= cycle < services[1].cycle
        flag, count = str(int(opened)), "31" if opened else "15"
        # Live player settings may have moved ahead of this solve.
        # Check both clocks independently, including the actual engine limit.
        live = opened
        if served is not None and cycle:
            state = served[cycle - 1]
            observed = 6 * ((ticks[cycle] - 1) // 6)
            need((int(state["cycle"]), int(state["tick"]), int(state["observed"]), int(state["committed"])) ==
                 (cycle, ticks[cycle], observed, cycle * 6) and float(state["limit"]) == (10 if opened else 0),
                 f"served vent operator at cycle {cycle}")
            live = DEADLINES[0] <= observed < DEADLINES[1]
        expect(row, {"commandOpen": flag, "actualOpen": str(int(live)), "portCells": count, "bathroomCells": count,
                     "aggregateCount": "3" if opened else "2"}, f"observed vent cycle {cycle}")
        need(float(row["speedLimitMps"]) == (10 if live else 0)
             and float(row["ventWindMps"]) >= 0
             and (opened or all(float(row[field]) == 0 for field in VENT_FIELDS)),
             f"observed vent state at cycle {cycle}")
        states[cycle].update({f"vent.{field}": float(row[field]) for field in VENT_FIELDS})
    for row in tables["topology"]:
        expect(row, {"doorOpen": "0", "roomSealed": "1", "roomCells": "35", "grillePort": "insideA",
                     "grilleOpen": "1", "ductConnected": "1", "ductNodes": "42", "ductComponents": "1",
                     **{f"{port}Component": "0" for port in PORTS}}, "B-v4 topology")
    for row in tables["fan"]:
        need(all(float(row[field]) == 0 for field in
                 ("commandPercent", "sampledSpeed", "spinFraction", "fanHeadPa", "fanWatts")),
             "fan must stay stopped")
    initial = {name: {row.get("port", row.get("region")): row for row in table if row["cycle"] == "0"}
               for name, table in tables.items()}
    return states, initial


def bounded_work(result, run, cycles, ticks, states, frequency, *, interval_gate=False):
    count = len(cycles)
    drain = key_values(result / "b10-ordinary-nominal.txt")
    need(drain == dict(schema="ao.b10.ordinary-nominal.v1", collections=str(count), pendingGas="False",
                       localConsumed="True", gasConsumed="True", failure="False")
         and not (result / "failure.txt").exists() and not (result.parent / "bootstrap-error.txt").exists()
         and not any(result.glob("b10-direct-terminal-*.json"))
         and not any(result.glob("b10-port-block-rejected-*.csv")), "bounded timing-only completion receipt")
    trace = obj(result / "evidence.json")
    expect(trace, {"schema": "ao.b10.independent-dispatch.v1", "completedSolves": count, "mapId": run["mapId"],
                   "startGameTick": run["startTick"], "exportGameTick": run["endTick"]}, "bounded dispatch")
    measured = trace["samples"]
    need(len(measured) == len(cycles), "bounded synchronized pressure work coverage")
    admission = read(result / "b10-production-topology.csv").splitlines()
    need(admission == [f"{c.launch_tick},{stage},AffineCandidate,FanCandidate"
                       for c in cycles for stage in ("registry", "graph")], "bounded launch admissions")
    for c, sample in zip(cycles, measured, strict=True):
        sample_work(sample, c.ordinal, bounded=True)
        need(sample["gameTick"] == c.sync_tick, "bounded pressure work synchronization clock")
        ports = sample.get("ports", [])
        need([p.get("cell") for p in ports] == list(PORTS.values()), "bounded sampled port layout")
        for port, item in zip(PORTS, ports, strict=True):
            q = states[c.ordinal][f"flow.{port}.standardVolumeFlow"]
            need(item["exactQ"] == item["recordedQ"] == q and abs(q) <= 4
                 and all(type(item.get(k)) in (int, float) and abs(item[k]) <= 2000
                         for k in ("initialPa", "terminalPa")), "bounded Record and synchronized flow")
    costs = cost_evidence(measured, True, terminal_cycles=())
    registration = registration_evidence([c.source_ticks for c in cycles], ticks, run, True, terminal_cycles=())
    timing = mic_timing_evidence(measured, registration, run, required=True, terminal_cycles=(), interval_gate=interval_gate)
    need(timing["stopwatchFrequency"] == costs["stopwatchFrequency"] == frequency, "shared frame and worker clock")
    for c, sample in zip(cycles, measured, strict=True):
        raw = sample["micTiming"]
        need(raw["sourceElapsedTicks"] == c.source_ticks and c.launch <= raw["launch"] <= raw["sync"] <= c.sync,
             "worker clock inside its measured launch and synchronization")
    return dict(totals={key: sum(sample[key] for sample in measured) for key in (*WORK, *BOUNDED_TOTALS)},
                costs=costs, timing=timing, workerStages=worker_stages(measured),
                queueDrain=drain, referenceAgreement="NOT_RUN_TIMING_ONLY")


def stopped_work(result, run, data, states):
    from audit_b10_powered_service import timing

    count = len(data)
    drain = key_values(result / "b10-ordinary-nominal.txt")
    need(drain == dict(schema="ao.b10.ordinary-nominal.v1", collections=str(count), pendingGas="False",
                       localConsumed="True", gasConsumed="True", failure="False")
         and not any(path.exists() for path in (result / "failure.txt", result.parent / "bootstrap-error.txt",
                                                result / "b10-preflight-rejected.txt"))
         and not any(result.glob("b10-port-block-rejected-*.csv")), "StoppedFan ordinary completion receipt")
    order = tuple(data[0][f"c{i}"] for i in range(4))
    need(set(order) == set(PORTS.values()), "StoppedFan queue cell identity")
    ports = {cell: name for name, cell in PORTS.items()}
    for row in data:
        need(tuple(row[f"c{i}"] for i in range(4)) == order, "StoppedFan queue order changed")
        need(all(row[f"q{i}"] == states[row['step']][f"flow.{ports[cell]}.standardVolumeFlow"] and
                 abs(row[f"q{i}"]) <= 4 for i, cell in enumerate(order)), "StoppedFan queue and synchronized flow")
    return dict(queueDrain=drain, portFlowJoins=4*len(data), sweeps=sum(row["sweeps"] for row in data),
                all=timing(data, 0, run["armTick"], order, PORTS),
                sevenOnward=timing(data[6:], data[5]["launch"], data[5]["sync"], order, PORTS),
                referenceAgreement="NOT_RUN_SERVICE_ONLY")


def expected_damage_layout():
    """Reconstruct the B-v4 floor, walls and devices at the pinned origin."""
    def rectangle(x, z, w, h):
        return {(i, j) for i in range(x, x + w) for j in range(z, z + h)}

    def cell(x, z):
        return (4 + z) * 250 + 89 + x

    air = (rectangle(3, 3, 7, 5) | rectangle(3, 13, 7, 5) | rectangle(3, 23, 3, 5)
           | rectangle(7, 23, 3, 5) | {(6, 25)})
    walls = {(x + dx, z + dz) for x, z in air for dx in (-1, 0, 1) for dz in (-1, 0, 1)} - air
    ducts = ({(x, 5) for x in range(8, 15)} | {(13, z) for z in range(6, 26)}
             | {(x, z) for x in range(8, 13) for z in (15, 25)})
    buildings = {(cell(x, z), "Door" if (x, z) == (2, 5) else "Wall") for x, z in walls}
    buildings.update((cell(x, z), "AO_VentDuct") for x, z in ducts)
    buildings.update((port, "AO_FloorVentGrille") for port in PORTS.values())
    buildings.update(((cell(6, 25), "Vent"), (cell(15, 5), "AO_DuctFan")))
    return buildings, {cell(x, z) for x, z in air | walls}


def checked_int(value, label):
    return unsigned_fields((value,), 1, label)[0]


def damage_settings(meta):
    toggles = ("windDamageEnabled", "windDamageRoofsEnabled", "roofWindDamage", "roofPressureDamage")
    counters = ("windDamageCheckIntervalTicks", "windDamageStormStartSweeps",
                "windDamageMaxEventsPerCheck", "windDamageMaxRoofEventsPerCheck")
    settings = {k: float(meta[k]) for k in DAMAGE_SETTINGS if k not in (*toggles, *counters)}
    need(all(math.isfinite(v) and v >= 0 for v in settings.values())
         and 0 < settings["windDamageChunkMin"] <= settings["windDamageChunkMax"] <= 1
         and all(settings[k] > 0 for k in ("wallWindScale", "wallPressureScale", "roofWindScale", "roofPressureScale",
                                           "windDamageRatePerHour", "windDamageRoofRatePerHour")),
         "damage settings domain")
    for k in counters:
        settings[k] = checked_int(meta[k], k)
        need(settings[k] > 0, f"damage setting {k} must be active")
    for k in toggles:
        need(meta[k] == "1", f"damage setting {k} must be enabled")
        settings[k] = True
    return settings


def building_state(row, prefix):
    hp = checked_int(row[prefix + "Hp"], "building HP")
    spawned, destroyed, door = (row[prefix + suffix] for suffix in ("Spawned", "Destroyed", "DoorOpen"))
    need(spawned in ("0", "1") and destroyed in ("0", "1")
         and (door in ("0", "1") if row["defName"] == "Door" else door == "")
         and (destroyed == "0" or (hp == 0 and spawned == "0")), "building observation state")
    return hp, spawned, destroyed, door


def damage_probe(row, prefix, tracked):
    count = checked_int(row[prefix + "ProbeCount"], f"{prefix} probe count")
    maximum, mean = (float(row[prefix + k]) for k in ("Max", "Mean"))
    need(count <= tracked and math.isfinite(maximum) and math.isfinite(mean) and min(maximum, mean) >= 0
         and (count > 0 or maximum == mean == 0)
         and (mean <= maximum or math.isclose(mean, maximum, rel_tol=1e-5))
         and (maximum <= count * mean or math.isclose(maximum, count * mean, rel_tol=1e-5)),
         f"{prefix} probe bounds")
    return dict(count=count, max=maximum, mean=mean)


def validate_damage(meta, ticks, changes_rows, final_sync_tick):
    shape, expected_roofs = expected_damage_layout()
    end = final_sync_tick - 1
    expected = dict(schema="ao.b10-play-damage.v1", completed="1", fixture="B", geometryVersion="4",
                    originX="89", originZ="4", startTick=str(FIRST_TICK), endTick=str(end),
                    trackedBuildings=str(len(shape)), trackedConstructedRoofsAtStart=str(len(expected_roofs)),
                    observedTicks=str(end - FIRST_TICK), recordedChanges=str(len(changes_rows)),
                    droppedChanges="0", probeSemantics=DAMAGE_PROBES)
    need(set(meta) == set(expected).union(DAMAGE_SETTINGS), "damage metadata keys")
    expect(meta, expected, "damage metadata")
    settings = damage_settings(meta)
    need(LAST_TICK <= end and len(ticks) <= 2048 and len(changes_rows) <= 4096
         and [int(row["tick"]) for row in ticks] == list(range(FIRST_TICK + 1, end + 1)), "damage tick coverage")
    buildings, roofs, events = {}, {}, defaultdict(list)
    prior_tick = FIRST_TICK
    for row in changes_rows:
        tick, cell, x, z, thing = (checked_int(row[k], k) for k in ("tick", "cellIndex", "x", "z", "thingId"))
        need(prior_tick <= tick <= end and x < 250 and z < 250 and cell == z * 250 + x, "damage event tick or cell")
        prior_tick = tick
        kind, definition = row["kind"], row["defName"]
        initial = kind in ("building_initial", "roof_initial")
        need(initial == (tick == FIRST_TICK), "damage initial and subsequent tick separation")
        if kind in ("building_initial", "building_change"):
            need(thing > 0 and (cell, definition) in shape and row["oldRoof"] == row["newRoof"] == "",
                 "damage building identity")
            if initial:
                need(thing not in buildings and row["oldHp"] == "-1"
                     and all(row[k] == "" for k in ("oldSpawned", "oldDestroyed", "oldDoorOpen")),
                     "damage initial building receipt")
                state = building_state(row, "new")
                need(state[0] > 0 and state[1:] == ("1", "0", "0" if definition == "Door" else ""),
                     "damage initial building HP or state")
                buildings[thing] = (cell, definition, state)
        elif kind in ("roof_initial", "roof_change"):
            need(thing == 0 and definition == "" and cell in expected_roofs
                 and row["oldHp"] == row["newHp"] == "-1"
                 and all(row[k] == "" for k in ("oldSpawned", "newSpawned", "oldDestroyed", "newDestroyed",
                                               "oldDoorOpen", "newDoorOpen")), "damage roof identity")
            if initial:
                need(cell not in roofs and row["oldRoof"] == "" and row["newRoof"] == CONSTRUCTED_ROOF,
                     "damage initial constructed roof receipt")
                roofs[cell] = row["newRoof"]
        else:
            raise ValueError("unknown damage event kind")
        if not initial:
            events[tick].append(row)
    need(len(buildings) == len(shape) and {(cell, definition) for cell, definition, _ in buildings.values()} == shape
         and set(roofs) == expected_roofs, "damage initial structure coverage")
    initial_buildings, initial_roofs = buildings.copy(), roofs.copy()
    initial_hp = sum(s[0] for _, _, s in buildings.values())
    totals = Counter()
    measured = []
    for row in ticks:
        tick = int(row["tick"])
        changed, roof_cells = set(), set()
        deltas = Counter()
        for event in events[tick]:
            cell = int(event["cellIndex"])
            if event["kind"] == "building_change":
                thing = int(event["thingId"])
                old, new = building_state(event, "old"), building_state(event, "new")
                state = (cell, event["defName"], old)
                need(thing not in changed and buildings.get(thing) == state and old != new
                     and (old[2] == "0" or new[2] == "1"), "building event continuity")
                buildings[thing] = (*state[:2], new)
                changed.add(thing)
                deltas["destructionChanges"] += old[2] != new[2]
                deltas["doorChanges"] += old[3] != new[3]
                deltas["hpDecrease"] += max(0, old[0] - new[0])
            else:
                new_roof = event["newRoof"]
                need(cell not in roof_cells and roofs.get(cell) == event["oldRoof"] != new_roof
                     and new_roof in ("", CONSTRUCTED_ROOF, "RoofRockThin", "RoofRockThick"), "roof event continuity")
                roofs[cell] = new_roof
                roof_cells.add(cell)
        deltas.update(buildingChanges=len(changed), roofChanges=len(roof_cells))
        actual = dict(trackedBuildings=len(buildings), liveBuildings=sum(s[1] == "1" for _, _, s in buildings.values()),
                      destroyedBuildings=sum(s[2] == "1" for _, _, s in buildings.values()),
                      hpRemaining=sum(s[0] for _, _, s in buildings.values()),
                      hpLost=sum(max(0, initial_buildings[thing][2][0] - s[0])
                                 for thing, (_, _, s) in buildings.items()),
                      trackedRoofsRemaining=sum(roof == CONSTRUCTED_ROOF for roof in roofs.values()),
                      **{k: deltas[k] for k in ("buildingChanges", "destructionChanges", "doorChanges", "roofChanges")})
        need(all(checked_int(row[k], k) == v for k, v in actual.items()), f"damage event counts or state at tick {tick}")
        totals.update(deltas)
        measured.append(dict(tick=tick, **actual, hpDecrease=deltas["hpDecrease"],
                             wallLoad=damage_probe(row, "wallLoad", len(buildings)),
                             roofRisk=damage_probe(row, "roofRisk", len(roofs))))

    def summarize(selection):
        return dict(firstTick=selection[0]["tick"], lastTick=selection[-1]["tick"], ticks=len(selection),
                    final=selection[-1], peakHpLost=max(s["hpLost"] for s in selection),
                    smallestRoofsRemaining=min(s["trackedRoofsRemaining"] for s in selection),
                    eventTotals={k: sum(s[k] for s in selection) for k in DAMAGE_EVENT_COUNTS},
                    probes={k: dict(count=nearest_ranks(s[k]["count"] for s in selection),
                                    peakReadout=max(s[k]["max"] for s in selection),
                                    peakMeanReadout=max(s[k]["mean"] for s in selection))
                            for k in ("wallLoad", "roofRisk")})

    report = dict(initialTick=FIRST_TICK, initialHp=initial_hp, initialBuildingTypes=dict(Counter(d for _, d, _ in buildings.values())),
                  trackedConstructedRoofs=len(initial_roofs), settings=settings, droppedChanges=0,
                  observed=summarize(measured),
                  throughMatchedWindow=summarize([s for s in measured if s["tick"] <= LAST_TICK]),
                  eventTotals={k: totals[k] for k in DAMAGE_EVENT_COUNTS},
                  events=[row for row in changes_rows if int(row["tick"]) > FIRST_TICK],
                  probeLimits=DAMAGE_PROBES + " The sampled counters do not identify the cause of an HP or roof change.")
    return Damage(initial_buildings, initial_roofs, settings, report)


def audit_damage(result, final_sync_tick):
    def table(suffix, header):
        with (result / f"b10-play-damage-{suffix}.csv").open(encoding="utf-8-sig", newline="") as stream:
            parsed = list(csv_rows(stream, header))
        need(all(len(row) == len(header) for row in parsed), f"damage {suffix} row width")
        return parsed

    raw_meta = table("meta", ("key", "value"))
    meta = dict(raw_meta)
    need(len(raw_meta) == len(meta), "duplicate damage metadata")
    ticks = [dict(zip(DAMAGE_TICK_FIELDS, row, strict=True)) for row in table("ticks", DAMAGE_TICK_FIELDS)]
    events = [dict(zip(DAMAGE_CHANGE_FIELDS, row, strict=True)) for row in table("changes", DAMAGE_CHANGE_FIELDS)]
    return validate_damage(meta, ticks, events, final_sync_tick)


def load(root, *, bounded, interval_gate=False):
    result = root / "result"
    need(bounded or not interval_gate, "held elapsed vent requires the bounded arm")
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    need(launch.get("b10ElapsedVent") is True and run.get("b10ElapsedVent") is True,
         "explicit elapsed vent launcher and run markers")
    clock = audit_clock(root, elapsed=True, interval_gate=interval_gate)
    expected_solver = "BoundedInterior" if bounded else "Legacy"
    expect(clock["identity"], {"numericalSchedule": expected_solver, "clockMode": "held" if interval_gate else "ordinary"},
           "elapsed arm")
    need(not clock["cycles"]["pendingCycles"], "elapsed comparison requires no pending duct gas at synchronization")
    stopped = clock["identity"].get("stoppedService", False)
    count = clock["identity"].get("measurementCount", CYCLES)
    service = stopped_service_rows(result, run, count) if stopped else None
    pending_launches = {row["launch"] for row in service if row["pending"]} if stopped else None
    fixture = obj(result / "fixture.json")
    expect(fixture, {"fixture": "B", "geometryVersion": 4, "roomGaugePa": 200, "lobePressureDifferencePa": 200,
                     "originX": 89, "originZ": 4, "ventX": 95, "ventZ": 29, "ventOpenSpeedMps": 10}, "fixture")
    with (result / "b10-clock-cycles.csv").open(encoding="utf-8-sig", newline="") as stream:
        cycles = parse_cycles(stream, end_tick=run["endTick"], bounded=bounded, expected_count=count,
                              pending_launches=pending_launches)
    input_ends = None
    if stopped and run.get("b10NormalRecovery") is True:
        receipts = rows(result / "b10-recovery.csv")
        need(len(receipts) == len(cycles) and all(
            (int(row["launch"]), int(row["sync"])) == (cycle.launch_tick, cycle.sync_tick)
            for row, cycle in zip(receipts, cycles, strict=True)), "vent recovery service clock")
        input_ends = [int(row["end"]) for row in receipts]
    with (result / "b10-vent-service.csv").open(encoding="utf-8-sig", newline="") as stream:
        services = parse_service(stream, cycles, interval_gate=interval_gate, input_ends=input_ends)
    ticks = [run["armTick"], *(cycle.sync_tick for cycle in cycles)]
    window(ticks, run)
    need(ticks[0] <= FIRST_TICK and ticks[-1] >= LAST_TICK, "full matched elapsed tick coverage")
    served = None
    if run.get("b10VentInputClock") is True:
        served = rows(result / "b10-served-vent.csv")
        need(input_ends is not None and len(served) == len(cycles), "missing vent operator history")
    states, initial = observations(result, ticks, services, served)
    work = None
    if stopped:
        work = stopped_work(result, run, service, states)
    elif bounded:
        work = bounded_work(result, run, cycles, ticks, states, clock["clock"]["stopwatchFrequency"],
                            interval_gate=interval_gate)
    return Arm(clock, cycles, ticks, states, services, initial, work, audit_damage(result, run["endTick"]))


def published_phase(arm, cycle):
    return PHASES[bisect_right([edge.cycle for edge in arm.services], cycle)]


def command_phase(arm, tick):
    return PHASES[bisect_right([edge.launch_tick for edge in arm.services], tick)]


def sample_identity(arm, cycle, tick):
    source_tick = arm.cycles[cycle - 1].launch_tick if cycle else None
    return dict(cycle=cycle, syncTick=arm.ticks[cycle], publishAgeTicks=tick - arm.ticks[cycle],
                launchTick=source_tick, launchAgeTicks=tick - source_tick if source_tick is not None else None,
                commandPhase=command_phase(arm, tick), publishedVentPhase=published_phase(arm, cycle))


def signed_envelope(values):
    return dict(min=min(values), max=max(values), maxAbs=max(map(abs, values)))


def flow_summary(arm, port, published_cycles):
    field = f"flow.{port}.standardVolumeFlow"
    def flow(cycle):
        return arm.states[cycle][field]

    latest = list(dict.fromkeys(published_cycles))
    nonzero = [c for c in latest if flow(c) != 0]
    flips = [
        dict(fromTick=arm.ticks[a], toTick=arm.ticks[b], fromQ=flow(a), toQ=flow(b),
             adjacent=b == a + 1, fromPhase=published_phase(arm, a), toPhase=published_phase(arm, b))
        for a, b in pairwise(nonzero) if (flow(a) < 0) != (flow(b) < 0)
    ]
    values = [flow(c) for c in published_cycles]
    values_while_open = [flow(c) for c in published_cycles if published_phase(arm, c) == "open"]
    return dict(**signed_envelope(values), positiveTicks=sum(v > 0 for v in values),
                negativeTicks=sum(v < 0 for v in values), zeroTicks=sum(v == 0 for v in values),
                whilePublishedOpen=signed_envelope(values_while_open) if values_while_open else None,
                adjacentPublishedReversals=sum(flip["adjacent"] for flip in flips),
                adjacentOpenReversals=sum(flip["adjacent"] and flip["fromPhase"] == flip["toPhase"] == "open"
                                          for flip in flips),
                reversals=flips)


def room_summary(arm, region, published_cycles):
    def peak(field, select):
        return select(arm.states[c][f"region.{region}.{field}"] for c in published_cycles)

    low, high = peak("minGaugePa", min), peak("maxGaugePa", max)
    minimum = peak("minTempC", min)
    return dict(meanGaugePa=signed_envelope([arm.states[c][f"region.{region}.meanGaugePa"] for c in published_cycles]),
                minGaugePa=low, maxGaugePa=high, maxAbsGaugePa=max(abs(low), abs(high)), minTempC=minimum,
                coolingFromSeedC=arm.states[0][f"region.{region}.minTempC"] - minimum,
                maxTempC=peak("maxTempC", max), maxWindMps=peak("maxWindMps", max))


def cycle_work(cycles):
    return dict(cycles=len(cycles), sourceTicks=sum(c.source_ticks for c in cycles),
                representedTicks=sum(c.represented_ticks for c in cycles),
                pendingCycles=[c.ordinal for c in cycles if c.pending])


def arm_report(arm, root, matches, cycle_column):
    published = [match[cycle_column] for match in matches]
    states = [sample_identity(arm, c, match[0]) for c, match in zip(published, matches, strict=True)]
    open_vent_cycles = [c for c in published if published_phase(arm, c) == "open"]
    within_launch = [c for c in arm.cycles if FIRST_TICK <= c.launch_tick <= LAST_TICK]
    through_sync = [c for c in within_launch if c.sync_tick <= LAST_TICK]
    edges = {}
    for edge, name in zip(arm.services, ("open", "close"), strict=True):
        observed_tick = arm.ticks[edge.cycle]
        first = next(c for c in arm.cycles if c.launch_tick >= edge.requested_tick)
        edges[name] = dict(requestedTick=edge.requested_tick, launchTick=edge.launch_tick, cycle=edge.cycle,
                           firstPhysicalLaunch=first.launch_tick, servedAtFirstPhysicalLaunch=first.ordinal == edge.cycle,
                           serviceDelayTicks=edge.launch_tick - edge.requested_tick, firstObservedTick=observed_tick,
                           serviceToObservedTicks=observed_tick - edge.launch_tick,
                           requestedToObservedTicks=observed_tick - edge.requested_tick)
    return dict(root=root.name, identity=arm.clock["identity"], ventService=edges,
                fullRunClock=arm.clock["cycles"], fullRunDue=arm.clock["due"], pressureWork=arm.work,
                frames={k: arm.clock[k] for k in ("allCompletedFrames", "renderEnqueuedFrames")},
                stopwatchFrequency=arm.clock["clock"]["stopwatchFrequency"], damage=arm.damage.report,
                matchedWindow=dict(
                    launched=cycle_work(within_launch), published=cycle_work(through_sync),
                    seedOnlyTicks=published.count(0), firstTickSample=states[0], lastTickSample=states[-1],
                    publicationAgeTicks=nearest_ranks(s["publishAgeTicks"] for s in states),
                    launchAgeTicks=nearest_ranks(s["launchAgeTicks"] for s in states if s["launchAgeTicks"] is not None),
                    launchGapTicks=nearest_ranks(b.launch_tick - a.launch_tick for a, b in pairwise(within_launch)),
                    syncGapTicks=nearest_ranks(b.sync_tick - a.sync_tick for a, b in pairwise(through_sync)),
                    syncLagTicks=nearest_ranks(c.sync_tick - c.launch_tick for c in through_sync),
                    flowQ={port: flow_summary(arm, port, published) for port in PORTS},
                    regions={region: room_summary(arm, region, published) for region in B_REGIONS},
                    ventAirWhilePublishedOpen=(dict(
                        ticks=len(open_vent_cycles),
                        gaugePa=signed_envelope([arm.states[c]["vent.ventGaugePa"] for c in open_vent_cycles]),
                        maxWindMps=max(arm.states[c]["vent.ventWindMps"] for c in open_vent_cycles))
                        if open_vent_cycles else None),
                ))


def open_interval_report(matched, legacy, bounded):
    if not matched:
        return dict(firstTick=None, lastTick=None, ticks=0, legacy=None, bounded=None)
    report = dict(firstTick=matched[0][0], lastTick=matched[-1][0], ticks=len(matched))
    need(report["lastTick"] - report["firstTick"] + 1 == report["ticks"], "noncontiguous common open interval")
    for arm, column, name in ((legacy, 1, "legacy"), (bounded, 2, "bounded")):
        published = [match[column] for match in matched]
        report[name] = dict(insideBFlowQ=flow_summary(arm, "insideB", published),
                            roomBMinTempC=min(arm.states[c]["region.B.minTempC"] for c in published))
    return report


def inspect_held(root):
    arm = load(root, bounded=True, interval_gate=True)
    ticks = [(tick, bisect_right(arm.ticks, tick)-1) for tick in range(FIRST_TICK, LAST_TICK+1)]
    return dict(schema="ao.b10.elapsed-vent-held.v1", bounded=arm_report(arm, root, ticks, 1),
                intervalGate=arm.clock["intervalGate"], physicalScreen=physical_screen(arm.states))


def inspect_stopped(root):
    arm = load(root, bounded=True)
    need(arm.clock["identity"].get("stoppedService") is True, "explicit StoppedFan service arm")
    ticks = [(tick, bisect_right(arm.ticks, tick)-1) for tick in range(FIRST_TICK, LAST_TICK+1)]
    return dict(schema="ao.b10.elapsed-vent-stopped-service.v1", bounded=arm_report(arm, root, ticks, 1),
                physicalScreen=physical_screen(arm.states))


def compare(legacy_root, bounded_root, *, interval_gate=False):
    legacy = load(legacy_root, bounded=False)
    bounded = load(bounded_root, bounded=True, interval_gate=interval_gate)
    need(all(legacy.clock["identity"][field] == bounded.clock["identity"][field] for field in IDENTITY)
         and legacy.initial == bounded.initial, "unmatched B-v4 build, prepared save, clocks or seed observations")
    need(legacy.damage.initial_buildings == bounded.damage.initial_buildings
         and legacy.damage.initial_roofs == bounded.damage.initial_roofs and legacy.damage.settings == bounded.damage.settings,
         "unmatched initial structure IDs, HP, roofs or damage settings")
    matched = list(matched_ticks(legacy.ticks, bounded.ticks, FIRST_TICK, LAST_TICK))
    phase_groups = {phase: [] for phase in (*PHASES, "differentPublishedVentPhase")}
    command_pairs = Counter()
    published_pairs = Counter()
    both_serviced_open, both_serviced_and_published_open = [], []
    inputs = {c.launch_tick: c for c in bounded.cycles if c.sync_tick <= LAST_TICK}
    aligned = []
    for a in legacy.cycles:
        b = inputs.get(a.launch_tick)
        if (b is not None and a.sync_tick <= LAST_TICK and a.source_ticks == b.source_ticks
                and published_phase(legacy, a.ordinal) == published_phase(bounded, b.ordinal)):
            aligned.append(dict(launchTick=a.launch_tick, sourceTicks=a.source_ticks, representedTicks=a.represented_ticks,
                                legacyCycle=a.ordinal, boundedCycle=b.ordinal, legacySyncTick=a.sync_tick,
                                boundedSyncTick=b.sync_tick, ventPhase=published_phase(legacy, a.ordinal)))
    for match in matched:
        tick, a, b, _, _ = match
        commands = (command_phase(legacy, tick), command_phase(bounded, tick))
        published = (published_phase(legacy, a), published_phase(bounded, b))
        command_pairs[commands] += 1
        published_pairs[published] += 1
        phase_groups[published[0] if published[0] == published[1] else "differentPublishedVentPhase"].append(match)
        if commands == ("open", "open"):
            both_serviced_open.append(match)
            if published == ("open", "open"):
                both_serviced_and_published_open.append(match)

    def phase_counts(pairs):
        return [dict(legacy=a, bounded=b, ticks=count) for (a, b), count in sorted(pairs.items())]

    report = dict(
        schema="ao.b10.elapsed-vent-comparison.v1",
        window=dict(firstTick=FIRST_TICK, lastTick=LAST_TICK, matchedTicks=len(matched)),
        comparisonBasis=("Each game tick uses the newest synchronized snapshot, including the prepared seed before the first sync. "
                         "Command service and published state have separate clocks. Shared launch ticks and durations "
                         "can still have different entering states and earlier source histories."),
        legacy=arm_report(legacy, legacy_root, matched, 1), bounded=arm_report(bounded, bounded_root, matched, 2),
        matchedPublishedStates=dict(
            commandPhasePairs=phase_counts(command_pairs), publishedVentPhasePairs=phase_counts(published_pairs),
            commandPhaseMismatchTicks=sum(n for (a, b), n in command_pairs.items() if a != b),
            publishedVentPhaseMismatchTicks=len(phase_groups["differentPublishedVentPhase"]),
            allTicks=changes(matched, legacy.states, bounded.states, compare_vent=False),
            byPublishedVentPhase={phase: changes(group, legacy.states, bounded.states, compare_vent=phase == "open")
                                  for phase, group in phase_groups.items()},
        ),
        commonOpenIntervals=dict(serviced=open_interval_report(both_serviced_open, legacy, bounded),
                                 published=open_interval_report(phase_groups["open"], legacy, bounded),
                                 servicedAndPublished=open_interval_report(both_serviced_and_published_open, legacy, bounded)),
        sharedLaunchSlots=aligned,
    )
    if interval_gate:
        report["bounded"]["intervalGate"] = bounded.clock["intervalGate"]
        report["bounded"]["physicalScreen"] = physical_screen(bounded.states)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy", type=Path, help="Legacy root, or held bounded root for a single-arm inspection")
    parser.add_argument("bounded", type=Path, nargs="?")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--interval-gate", action="store_true", help="Require held elapsed bounded StoppedFan")
    mode.add_argument("--stopped-service", action="store_true", help="Audit one unheld StoppedFan service arm")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.stopped_service:
        if args.bounded is not None:
            parser.error("--stopped-service requires one root")
        report = inspect_stopped(args.legacy)
    elif args.bounded is not None:
        report = compare(args.legacy, args.bounded, interval_gate=args.interval_gate)
    elif args.interval_gate:
        report = inspect_held(args.legacy)
    else:
        parser.error("a Legacy and bounded root are required for a paired comparison")
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    if args.stopped_service:
        print(report["bounded"]["fullRunClock"]["cycles"], "unheld elapsed StoppedFan cycles",
              report["bounded"]["pressureWork"]["portFlowJoins"], "queued/published port joins")
    elif args.bounded is None:
        print(report["bounded"]["fullRunClock"]["cycles"], "held elapsed cycles",
              report["intervalGate"]["vetoAttempts"], "busy vetoes")
    else:
        print(report["window"]["matchedTicks"], "matched ticks",
              len(report["sharedLaunchSlots"]), "shared launch slots and source intervals")
