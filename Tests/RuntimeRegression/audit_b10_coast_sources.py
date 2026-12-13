"""Account for a sealed room's recorded sources in a 150-cycle BIndependent run."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from audit_b10_frame_clock import parse_cycles, parse_frames
from audit_b10_jet_mixing import f32
from inspect_b10_coast import (BATTERY_SELECTED, BOUNDED_SCHEDULE, CYCLES, SELECTED, check_owner, coast_clocks, grille_open,
                               powered_clocks, terminal, validate_request, validate_sample)
from inspect_b10_cycle_fault import obj, rows
from inspect_b10_immediate_r08 import sealed_balance
from review_observation_checks import TRAJECTORY, need, port_cells, samples


STAGES = ("afterOddity", "afterThermal", "afterWallSource", "rhs", "afterProjection")
FIELDS = ("mask", "divergence", "pendingThermal", "thermalStep", "tempC", "vapor", "gaugePa", "aux0", "aux1", "aux2")
SOURCE_FILES = {"bathroom": "b10-source-stages.csv", "disjoint": "b10-disjoint-stages.csv"}
SOURCE_HEADER = ("cycle", "launchTick", "stage", "region", "cell", *FIELDS)


def region_stages(result, clocks, cells, *, region):
    captured = defaultdict(dict)
    path = result / SOURCE_FILES[region]
    need(path.is_file(), f"missing {region} source stages")
    for row in rows(path):
        if region == "disjoint":
            need(tuple(row) == SOURCE_HEADER and all(value is not None for value in row.values()),
                 "disjoint source stages header or row width")
        cycle, cell, stage = int(row["cycle"]), int(row["cell"]), row["stage"]
        need(row["region"] == region and 1 <= cycle <= CYCLES and cell in cells
             and int(row["launchTick"]) == clocks[cycle-1].launch_tick, f"{region} source row identity")
        record = captured[cycle, cell]
        need(len(record) < len(STAGES) and stage == STAGES[len(record)], f"{region} stage order")
        record[stage] = {key: f32(row[key]) for key in FIELDS}
        need(all(map(math.isfinite, record[stage].values())) and record[stage]["mask"] == 1, f"{region} stage values")
    need(len(captured) == CYCLES * len(cells) and all(len(record) == len(STAGES) for record in captured.values()),
         f"{region} source stage coverage")
    return captured


def sampled_terminals(result, fixture, work, by_flow, cells, captures, *, battery=False, region="bathroom"):
    selected = BATTERY_SELECTED if battery else SELECTED
    expected = {f"b10-direct-terminal-{cycle:04d}.json" for cycle in selected}
    need({path.name for path in result.glob("b10-direct-terminal-*.json")} == expected, f"{region} terminal coverage")
    stencil = None
    proof = {}
    for i in selected:
        direct = obj(result / f"b10-direct-terminal-{i:04d}.json")
        need(direct["numericalSchedule"] == BOUNDED_SCHEDULE, f"{region} terminal schedule")
        checked = terminal(direct, work[i-1], fixture, grille_open(i, battery=battery), by_flow)
        reference = checked["independentReference"]["regions"].get(region)
        need(reference is not None, f"missing {region} independent reference")
        if region == "disjoint":
            balance = checked["groups"]["disjointBalance"]
            need(reference.get("cells") == len(cells), "missing disjoint reference cells")
        else:
            index = [set(group) for group in direct["coarseGroups"]].index(set(cells))
            balance = sealed_balance(direct, checked["projectedCoarseGroups"][index], set(cells), index)
        pa, w = direct["paPerUnit"], direct["width"]
        current = {c: (direct["alpha"][c], direct["x"][c-1], direct["x"][c], direct["z"][c-w], direct["z"][c])
                   for c in cells}
        need(abs(pa * .2 - 2.4) < 1e-5 and all(abs(row[0] - .0003) < 1e-9 for row in current.values())
             and (stencil is None or stencil == (pa, current)), "unchanged sampled sealed stencil")
        stencil = pa, current
        conversion = []
        for c in cells:
            stages = captures[i, c]
            pressure = direct["pressure"][c] * pa
            after = stages["afterProjection"]["gaugePa"]
            need(stages["rhs"]["aux0"] == direct["rhs"][c] and f32(pressure) == after,
                 f"{region} terminal RHS and stored pressure")
            conversion.append((direct["pn"][c] * pa - stages["rhs"]["gaugePa"]) + (after - pressure))
        proof[i] = dict(balance, gaugeConversionPa=math.fsum(conversion) / len(cells), reference=reference)
    return stencil, proof


def inspect(root, *, map_owner=False, interval_gate=False, battery=False, disjoint=False,
            delivery=False, delivery_checkpoint=False):
    need(not disjoint or (map_owner and interval_gate and not battery),
         "disjoint source audit requires --map-owner and --interval-gate without --battery")
    need(not battery or (map_owner and interval_gate), "battery source audit requires --map-owner and --interval-gate")
    region = "disjoint" if disjoint else "bathroom"
    seed_pressure = 0. if disjoint else -100.
    result = root / "result"
    launch, run, trace = obj(root / "launcher.json"), obj(result / "run.json"), obj(result / "evidence.json")
    fixture = validate_request(root, launch, run, trace, map_owner=map_owner, interval_gate=interval_gate,
                               battery=battery, delivery=delivery, delivery_checkpoint=delivery_checkpoint)
    cells = sorted(fixture.regions[region])
    work = trace["samples"]
    owner = check_owner(launch, run, work, map_owner, delivery_checkpoint=delivery_checkpoint)
    if interval_gate:
        clocks, _, _, gate_report = coast_clocks(result, run, work, interval_gate=True, owner=owner)
    else:
        with (result / "b10-clock-cycles.csv").open(encoding="utf-8-sig", newline="") as stream:
            clocks = parse_cycles(stream, end_tick=run["endTick"], bounded=True, expected_count=CYCLES)
        with (result / "b10-frames.csv").open(encoding="utf-8-sig", newline="") as stream:
            frames = parse_frames(stream)
        powered_clocks(clocks, rows(result / "b10-powered-cycles.csv"), work, frames[0].frequency)
    ticks = [run["armTick"], *(clock.sync_tick for clock in clocks)]
    trajectory = [row for row in rows(result / "trajectory.csv") if row["region"] == region]
    need(samples(trajectory, CYCLES, "region", (region,), TRAJECTORY) == ticks
         and [int(row["cycle"]) for row in trajectory] == list(range(CYCLES + 1))
         and all(int(row["cells"]) == len(cells) for row in trajectory), f"{region} synchronized trajectory")
    need(all(float(trajectory[0][key]) == seed_pressure for key in TRAJECTORY[:3])
         and all(float(trajectory[0][key]) == 21 for key in TRAJECTORY[3:5]), f"{region} seed pressure and temperature")
    flows = rows(result / "flows.csv")
    ports = fixture.ports
    need(samples(flows, CYCLES, "port", ports, ("standardVolumeFlow",)) == ticks, "coast flow clock")
    port_cells(flows, ports)
    by_flow = {(int(row["cycle"]), ports[row["port"]]): (int(row["gameTick"]), float(row["standardVolumeFlow"]))
               for row in flows}
    for i, sample in enumerate(work, 1):
        validate_sample(sample, i, ticks[i], grille_open(i, battery=battery), ports, by_flow)

    captures = region_stages(result, clocks, set(cells), region=region)
    (pa, stencil), selected = sampled_terminals(result, fixture, work, by_flow, cells, captures,
                                               battery=battery, region=region)
    count = len(cells)
    balances = []
    previous_gauge = dict.fromkeys(cells, seed_pressure)
    previous_temp = dict.fromkeys(cells, 21.)
    for i in range(1, CYCLES + 1):
        terms = defaultdict(float)
        for cell in cells:
            oddity, thermal, wall, rhs, after = captures[i, cell].values()
            d, e, w = (stage["divergence"] for stage in (oddity, thermal, wall))
            pending, velocity, forcing = oddity["pendingThermal"], rhs["aux1"], rhs["aux0"]
            need(f32(d + f32(pending / f32(2 * work[i-1]["queueDt"]))) == e
                 and oddity["thermalStep"] == after["thermalStep"] == 0
                 and all(stage["pendingThermal"] == 0 for stage in (thermal, wall, rhs, after))
                 and all(stage["thermalStep"] == pending for stage in (thermal, wall, rhs)), "thermal source write and consume")
            need(rhs["divergence"] == w and rhs["aux2"] == 1 and f32(w - velocity) == forcing,
                 f"represented {region} RHS")
            need(rhs["gaugePa"] == previous_gauge[cell]
                 and all(stage[key] == oddity[key] for stage in (thermal, wall, rhs)
                         for key in ("gaugePa", "tempC", "vapor")), f"{region} pre-projection state continuity")
            alpha, left, right, lower, upper = stencil[cell]
            scale = pa / (count * alpha)
            for key, value in (("preThermal", d), ("thermal", e - d), ("wallAir", w - e),
                               ("velocity", -velocity), ("rhs", forcing)):
                terms[key] += scale * value
            diagonal = f32(f32(f32(f32(left + right) + lower) + upper) + alpha)
            terms["estimatedDiagonal"] += ((math.fsum(stencil[cell]) - diagonal) / (count * alpha)) * after["gaugePa"]
            terms["stored"] += (after["gaugePa"] - rhs["gaugePa"]) / count
            terms["betweenStageWindowsC"] += (oddity["tempC"] - previous_temp[cell]) / count
            terms["rhsThroughProjectionC"] += (after["tempC"] - rhs["tempC"]) / count
            previous_gauge[cell], previous_temp[cell] = after["gaugePa"], after["tempC"]

        row = trajectory[i]
        need(math.isclose(math.fsum(previous_gauge.values()) / count, float(row["meanGaugePa"]), rel_tol=0, abs_tol=1e-9)
             and min(previous_gauge.values()) == float(row["minGaugePa"])
             and max(previous_gauge.values()) == float(row["maxGaugePa"]), f"{region} synchronized pressure extrema")
        terms["rhsRounding"] = terms["rhs"] - math.fsum(terms[key] for key in ("preThermal", "thermal", "wallAir", "velocity"))
        terms["unassigned"] = terms["stored"] - terms["rhs"] - terms["estimatedDiagonal"]
        if i in selected:
            witness = selected[i]
            need(math.isclose(terms["unassigned"], witness["gaugeConversionPa"] - witness["residualPa"],
                              rel_tol=0, abs_tol=1e-8),
                 "sampled balance accounts for gauge conversion and projected residual")
        balances.append(dict(terms))

    def total(start, stop):
        return {key: math.fsum(row[key] for row in balances[start-1:stop]) for key in balances[0]}

    warning = [i for i, row in enumerate(trajectory)
               if max(abs(float(row[key])) for key in ("minGaugePa", "maxGaugePa")) > 500]
    periods = (dict(powerPolicy="battery_supply", requestedFanPercent=100) if battery else
               dict(initialStopped=total(1, 8), commandedFull=total(9, 40), coast=total(41, CYCLES)))
    report = dict(schema=f"ao.b10.coast-{region}-sources.v1", cycles=CYCLES, cells=count,
                assemblyMvid=run["assemblyMvid"], assemblySha256=launch["assemblySha256"],
                sourceTicks=sum(clock.source_ticks for clock in clocks), solverDt=.2, totals=total(1, CYCLES), **periods,
                seed=trajectory[0], final=trajectory[-1], finalMeanAfterProjectionC=math.fsum(previous_temp.values()) / count,
                maxFramePressurePa=max(sample["frameMaxPa"] for sample in work),
                diagnosticOver500Pa=warning, firstOver500Pa=balances[warning[0]-1] if warning else None,
                selected=selected, unsampledUnassignedPa=math.fsum(row["unassigned"] for i, row in enumerate(balances, 1)
                                                                  if i not in selected),
                limitations=["The sampled stencil estimates diagonal rounding between terminal exports.",
                             "Unsampled remainder can include gauge conversion, diagonal estimation and actual residual.",
                             "Temperature windows do not identify individual producers or accepted heat or mass.",
                             "The 500 Pa screen is diagnostic on this geometry."])
    if disjoint:
        report.update(region=region, sourceFile=SOURCE_FILES[region], sourceStageRows=len(captures) * len(STAGES))
    if interval_gate:
        report["intervalGateDueJoin"] = gate_report
    if delivery or delivery_checkpoint:
        report["delivery"] = launch["b10Delivery"]
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--map-owner", action="store_true")
    parser.add_argument("--interval-gate", action="store_true")
    parser.add_argument("--battery", action="store_true", help="Audit the constant-request battery arm")
    parser.add_argument("--disjoint", action="store_true", help="Audit the unrelated room in the held ideal-power arm")
    delivery_group = parser.add_mutually_exclusive_group()
    delivery_group.add_argument("--delivery", action="store_true", help="Audit the held CoastBridge experiment")
    delivery_group.add_argument("--delivery-checkpoint", action="store_true", help="Audit the held CoastCheckpoint capture")
    args = parser.parse_args()
    print(json.dumps(inspect(args.root, map_owner=args.map_owner, interval_gate=args.interval_gate,
                             battery=args.battery, disjoint=args.disjoint, delivery=args.delivery,
                             delivery_checkpoint=args.delivery_checkpoint),
                     indent=2, allow_nan=False))
