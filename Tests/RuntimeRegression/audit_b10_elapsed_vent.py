"""Compare published VentCycle observations on the same game ticks."""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise
import json
from pathlib import Path

from audit_b10_frame_clock import audit as audit_clock
from audit_b10_frame_clock import csv_rows, nearest_ranks, parse_cycles, unsigned_fields
from inspect_b10_cycle_fault import obj, read, rows
from inspect_b10_interior_vent import (
    BOUNDED_TOTALS, WORK, cost_evidence, key_values, mic_timing_evidence, registration_evidence, sample_work,
    worker_stages,
)
from inspect_b10_speed import VENT_FIELDS, changes, expect, matched_ticks
from review_observation_checks import B_REGIONS, TRAJECTORY, need, port_cells, samples, window


FIRST_TICK, LAST_TICK = 6, 240
DEADLINES = (66, 186)
SERVICE_HEADER = ("requestedTick", "launchTick", "cycle", "open")
PORTS = {"inside": 2346, "outside": 2355, "insideA": 4846, "insideB": 7346}
CELLS = dict(ductRoom=35, A=35, B=15, bathroom=15)
IDENTITY = ("revision", "gameVersion", "assemblyMvid", "assemblySha256", "baseSaveSha256", "mapId", "timeSpeed")
PHASES = ("closedBeforeOpen", "open", "closedAfterOpen")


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


def parse_service(stream, cycles):
    service = [VentService(*unsigned_fields(row, len(SERVICE_HEADER), "vent service"))
               for row in csv_rows(stream, SERVICE_HEADER)]
    need(len(service) == len(DEADLINES), "both elapsed vent command receipts")
    for edge, deadline, opened in zip(service, DEADLINES, (1, 0), strict=True):
        first_safe = next((cycle for cycle in cycles if cycle.launch_tick >= deadline), None)
        need(first_safe is not None and edge.requested_tick == deadline and edge.opened == opened
             and edge.cycle == first_safe.ordinal and edge.launch_tick == first_safe.launch_tick,
             f"elapsed vent service at first safe launch for tick {deadline}")
    need(service[0].cycle < service[1].cycle, "elapsed vent must apply both edges on distinct solves")
    return tuple(service)


def observations(result, ticks, services):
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
        expect(row, {"commandOpen": flag, "actualOpen": flag, "portCells": count, "bathroomCells": count,
                     "aggregateCount": "3" if opened else "2"}, f"observed vent cycle {cycle}")
        need(float(row["speedLimitMps"]) == (10 if opened else 0)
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


def bounded_work(result, run, cycles, ticks, states, frequency):
    drain = key_values(result / "b10-ordinary-nominal.txt")
    need(drain == dict(schema="ao.b10.ordinary-nominal.v1", collections="40", pendingGas="False",
                       localConsumed="True", gasConsumed="True", failure="False")
         and not (result / "failure.txt").exists() and not (result.parent / "bootstrap-error.txt").exists()
         and not any(result.glob("b10-direct-terminal-*.json"))
         and not any(result.glob("b10-port-block-rejected-*.csv")), "bounded timing-only completion receipt")
    trace = obj(result / "evidence.json")
    expect(trace, {"schema": "ao.b10.independent-dispatch.v1", "completedSolves": 40, "mapId": run["mapId"],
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
    timing = mic_timing_evidence(measured, registration, run, required=True, terminal_cycles=())
    need(timing["stopwatchFrequency"] == costs["stopwatchFrequency"] == frequency, "shared frame and worker clock")
    for c, sample in zip(cycles, measured, strict=True):
        raw = sample["micTiming"]
        need(raw["sourceElapsedTicks"] == c.source_ticks and c.launch <= raw["launch"] <= raw["sync"] <= c.sync,
             "worker clock inside its measured launch and synchronization")
    return dict(totals={key: sum(sample[key] for sample in measured) for key in (*WORK, *BOUNDED_TOTALS)},
                costs=costs, timing=timing, workerStages=worker_stages(measured),
                queueDrain=drain, referenceAgreement="NOT_RUN_TIMING_ONLY")


def load(root, *, bounded):
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    need(launch.get("b10ElapsedVent") is True and run.get("b10ElapsedVent") is True,
         "explicit elapsed vent launcher and run markers")
    clock = audit_clock(root, elapsed=True)
    expected_solver = "BoundedInterior" if bounded else "Legacy"
    expect(clock["identity"], {"numericalSchedule": expected_solver, "clockMode": "ordinary"}, "elapsed arm")
    need(not clock["cycles"]["pendingCycles"], "elapsed comparison requires no pending duct gas at synchronization")
    fixture = obj(result / "fixture.json")
    expect(fixture, {"fixture": "B", "geometryVersion": 4, "roomGaugePa": 200, "lobePressureDifferencePa": 200,
                     "originX": 89, "originZ": 4, "ventX": 95, "ventZ": 29, "ventOpenSpeedMps": 10}, "fixture")
    with (result / "b10-clock-cycles.csv").open(encoding="utf-8-sig", newline="") as stream:
        cycles = parse_cycles(stream, end_tick=run["endTick"], bounded=bounded)
    with (result / "b10-vent-service.csv").open(encoding="utf-8-sig", newline="") as stream:
        services = parse_service(stream, cycles)
    ticks = [run["armTick"], *(cycle.sync_tick for cycle in cycles)]
    window(ticks, run)
    need(ticks[0] <= FIRST_TICK and ticks[-1] >= LAST_TICK, "full matched elapsed tick coverage")
    states, initial = observations(result, ticks, services)
    work = bounded_work(result, run, cycles, ticks, states, clock["clock"]["stopwatchFrequency"]) if bounded else None
    return Arm(clock, cycles, ticks, states, services, initial, work)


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
        edges[name] = dict(requestedTick=edge.requested_tick, launchTick=edge.launch_tick, cycle=edge.cycle,
                           serviceDelayTicks=edge.launch_tick - edge.requested_tick, firstObservedTick=observed_tick,
                           serviceToObservedTicks=observed_tick - edge.launch_tick,
                           requestedToObservedTicks=observed_tick - edge.requested_tick)
    return dict(root=root.name, identity=arm.clock["identity"], ventService=edges,
                fullRunClock=arm.clock["cycles"], fullRunDue=arm.clock["due"], pressureWork=arm.work,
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


def compare(legacy_root, bounded_root):
    legacy, bounded = load(legacy_root, bounded=False), load(bounded_root, bounded=True)
    need(all(legacy.clock["identity"][field] == bounded.clock["identity"][field] for field in IDENTITY)
         and legacy.initial == bounded.initial, "unmatched B-v4 build, prepared save, clocks or seed observations")
    matched = list(matched_ticks(legacy.ticks, bounded.ticks, FIRST_TICK, LAST_TICK))
    phase_groups = {phase: [] for phase in (*PHASES, "differentPublishedVentPhase")}
    command_pairs = Counter()
    published_pairs = Counter()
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

    def phase_counts(pairs):
        return [dict(legacy=a, bounded=b, ticks=count) for (a, b), count in sorted(pairs.items())]

    return dict(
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
        sharedLaunchSlots=aligned,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy", type=Path)
    parser.add_argument("bounded", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = compare(args.legacy, args.bounded)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["window"]["matchedTicks"], "matched ticks",
          len(report["sharedLaunchSlots"]), "shared launch slots and source intervals")
