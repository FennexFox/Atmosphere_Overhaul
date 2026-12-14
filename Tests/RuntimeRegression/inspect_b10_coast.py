"""Inspect the isolated BIndependent bounded fan coast and grille replay."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
from uuid import UUID
from xml.etree import ElementTree as ET

import audit_b10_frame_clock as frame_clock
from audit_b04d_reference import LIMITS as REFERENCE_LIMITS, reference
from audit_b10_bounded_delivery import read_rows
from audit_b10_frame_clock import parse_cycles, parse_due, parse_frames
from audit_b10_frame_clock import summarize_cycles, summarize_due, summarize_frames
from audit_b10_history import saved_cell
from audit_b10_jet_mixing import f32
from inspect_b04_candidate import LIMITS as PHYSICAL_LIMITS, packed_flow
from inspect_b06_vent_candidate import PROJECTED_LIMIT, projected
from inspect_b10_cycle_fault import obj, read, rows
from inspect_b10_immediate_powered import screen_flags, validate_groups
from inspect_b10_immediate_powered import validate_independent_vent_rows, validate_transitions
from inspect_b10_immediate_vent import finite
from inspect_b10_independent_fixture import NAME, disjoint_balance, validate_independent_fixture
from inspect_b10_interior_vent import BOUNDED_SCHEDULE, BOUNDED_TOTALS, WORK
from inspect_b10_interior_vent import cost_evidence, key_values, mic_timing_evidence
from inspect_b10_interior_vent import registration_evidence, sample_work, worker_stages
from review_observation_checks import TRAJECTORY, need, port_cells, samples


BASE_SAVE = "40DD11459A9A81966D7E90536EFF1A004F70EA6559FC825F82BF5FEBF92A8FA9"
CYCLES = 150
SELECTED = (1, 8, 9, 16, 17, 32, 33, 40, 41, 80, 130, 140, 150)
FAN_SCHEDULE = "0:0,8:100,40:0"
GRILLE_SCHEDULE = "0:1,16:0,32:1"
BATTERY_SELECTED = (1, 35, 49, 50, 51, 55, 60, 61, 70, 96, 100, 140, 150)
BATTERY_FAN_SCHEDULE = "0:100"
BATTERY_GRILLE_SCHEDULE = "0:1"
BATTERY_CUT, BATTERY_RESTORE = 51, 61
BATTERY_LOSS_TICKS, BATTERY_RESTART_TICKS = 20 + 6, 200 + 6
BATTERY_ORIGIN = (95, 14)
BATTERY_ENERGY = 200
BATTERY_COLUMNS = ("cycle,gameTick,fanId,batteryId,batteryX,batteryZ,powerNet,linkIntact,storedEnergyBefore,"
                   "storedEnergyAfter,powerOn,switchOn,requestedSpeed,effectiveSpeed,drawWatts,intervention")
FAN_FIELDS = ("sampledSpeed", "spinFraction", "fanHeadPa", "fanFlowM3s", "chainStandardFlow", "fanWatts")
REFERENCE_FIELDS = ("control_error_rms_pa", "control_error_max_pa", "control_res_rms_pa",
                    "control_res_max_pa", "control_flow_error_q")


def expect(receipt, expected, label):
    for name, value in expected.items():
        need(receipt.get(name) == value, f"{label}.{name}")


def fan_command(cycle):
    return 100 if 9 <= cycle <= 40 else 0


def grille_open(cycle, *, battery=False):
    return battery or not 17 <= cycle <= 32


def spin_step(previous, applied_speed, dt):
    spin = previous + (applied_speed - previous) * (1 - math.exp(-dt / 2))
    return 0.0 if applied_speed == 0 and spin < 1e-4 else spin


def fan_observations(fans, queue_dts, clocks, *, command_at=fan_command):
    need(len(fans) == len(clocks) == len(queue_dts) + 1, "fan observation coverage")
    spin = 0.0
    history = []
    for cycle, (row, tick) in enumerate(zip(fans, clocks, strict=True)):
        requested = command_at(cycle)
        speed, actual, head, flow, chain, watts = (finite(row[key], key) for key in FAN_FIELDS)
        need(int(row["cycle"]) == cycle and int(row["gameTick"]) == tick
             and int(row["commandPercent"]) == requested, f"fan request and clock at solve {cycle}")
        need(speed == f32(requested / 100), f"fan applied command at solve {cycle}")
        if cycle:
            dt = queue_dts[cycle-1]
            need(dt == f32(.2), f"fan solver dt at solve {cycle}")
            spin = spin_step(spin, speed, dt)
        need(0 <= actual <= 1 and math.isclose(actual, spin, rel_tol=1e-12)
             and (actual == 0) == (spin == 0), f"fan spin recurrence and snap at solve {cycle}")
        if not spin:
            need(head == flow == watts == 0 and (cycle > 0 or chain == 0),
                 f"resting fan model readout at solve {cycle}")
        else:
            expected_head = max(0.0, 300 * spin * (spin - flow / 1.5))
            expected_watts = 10 + max(0.0, expected_head * flow) / .4
            need((flow == chain == 0 or flow * chain > 0)
                 and head >= 0 and math.isclose(head, expected_head, rel_tol=3e-7, abs_tol=1e-6)
                 and math.isclose(watts, expected_watts, rel_tol=3e-7),
                 f"signed fan flow, head and model watts at solve {cycle}")
        history.append(dict(cycle=cycle, gameTick=tick, requestedPercent=requested, appliedSpeed=speed,
                            spin=actual, headPa=head, flowM3s=flow, chainStandardFlow=chain, modelWatts=watts))
    return history


def prepared_fan_id(root, fixture):
    document = ET.parse(root / "Saves/ao-regression-base.rws")
    maps = document.findall("./game/maps/li")
    need(len(maps) == 1 and maps[0].findtext("uniqueID") == "0", "battery prepared map owner")
    fans = [thing for thing in maps[0].findall("things/thing") if thing.findtext("def") == "AO_DuctFan"]
    need(len(fans) == 1, "one battery trial fan in the prepared save")
    fan = fans[0]
    thing_id = fan.findtext("id", "")
    need(re.fullmatch(r"AO_DuctFan[1-9][0-9]*", thing_id) and fan.findtext("map") == "0"
         and saved_cell(fan.findtext("pos"), 250, 250) == fixture.cell(24, 5) and fan.findtext("rot") == "1",
         "battery prepared fan identity and placement")
    return int(thing_id.removeprefix("AO_DuctFan"))


def battery_timeline(observations, cycles, *, fan_id):
    need(len(observations) == len(cycles) == CYCLES, "one battery observation per actual launch")
    first = observations[0]
    identity = tuple(first[key] for key in ("batteryId", "batteryX", "batteryZ", "powerNet"))
    battery_id, battery_x, battery_z, net_id = identity
    need(battery_id > 0 and battery_id != fan_id and net_id == 1 and (battery_x, battery_z) == BATTERY_ORIGIN,
         "attached physical battery identity")
    states = []
    previous_energy = first["storedEnergyBefore"]
    for cycle, row in zip(cycles, observations, strict=True):
        ordinal = cycle.ordinal
        intervention = "Cut" if ordinal == BATTERY_CUT else "Restore" if ordinal == BATTERY_RESTORE else "None"
        expect(row, dict(cycle=ordinal, gameTick=cycle.launch_tick, fanId=fan_id, linkIntact="True", switchOn="True",
                         requestedSpeed=1, intervention=intervention), f"battery at launch {ordinal}")
        need(tuple(row[key] for key in ("batteryId", "batteryX", "batteryZ", "powerNet")) == identity,
             f"same battery and live power net at launch {ordinal}")
        before, after = row["storedEnergyBefore"], row["storedEnergyAfter"]
        need(0 <= before <= previous_energy and after >= 0, f"battery energy between interventions at launch {ordinal}")
        need(before > 5 if ordinal <= BATTERY_CUT or ordinal > BATTERY_RESTORE else before == 0,
             f"stored energy agrees with the intervention phase at launch {ordinal}")
        if intervention == "Cut":
            need(before > 0 and after == 0, "battery cut removes stored energy")
        elif intervention == "Restore":
            need(before == 0 and after == BATTERY_ENERGY, "battery restore refills the empty battery to 200 Wd")
        else:
            need(before == after, f"no battery energy write at launch {ordinal}")
        power, speed, draw = row["powerOn"], row["effectiveSpeed"], row["drawWatts"]
        need(power in ("True", "False") and speed == int(power == "True")
             and draw >= 0 and (power == "True" or draw == 0), f"real electrical state and fan draw at launch {ordinal}")
        states.append(int(speed))
        previous_energy = after

    cut, restore = BATTERY_CUT-1, BATTERY_RESTORE-1
    first_engagement = next((i for i in range(cut) if states[i]), None)
    need(BATTERY_ENERGY >= first["storedEnergyBefore"] > observations[cut]["storedEnergyBefore"] > 0
         and first_engagement is not None and all(states[first_engagement:cut+1]),
         "charged battery supplies the initial full command")
    first_loss = next((i for i in range(cut+1, restore) if not states[i]), None)
    first_restart = next((i for i in range(restore+1, CYCLES) if states[i]), None)
    need(first_loss is not None and first_restart is not None, "observed electrical loss and restart")
    need(not any(states[first_loss:first_restart]) and all(states[first_restart:])
         and observations[-1]["storedEnergyAfter"] < observations[restore]["storedEnergyAfter"],
         "electrical loss persists to recovery and the restored battery supplies the restart")
    loss_delay = cycles[first_loss].launch_tick - cycles[cut].launch_tick
    restart_delay = cycles[first_restart].launch_tick - cycles[restore].launch_tick
    need(0 <= loss_delay <= BATTERY_LOSS_TICKS and 0 <= restart_delay <= BATTERY_RESTART_TICKS,
         "observed loss and restart within the launch-tick response bounds")
    return dict(fanId=fan_id, batteryId=battery_id, batteryCell=[battery_x, battery_z], powerNet=net_id,
                cutCycle=BATTERY_CUT, restoreCycle=BATTERY_RESTORE,
                firstPoweredCycle=cycles[first_engagement].ordinal,
                firstLostCycle=cycles[first_loss].ordinal, firstRestoredCycle=cycles[first_restart].ordinal,
                cutLaunchTick=cycles[cut].launch_tick, restoreLaunchTick=cycles[restore].launch_tick,
                lossLaunchTick=cycles[first_loss].launch_tick, restartLaunchTick=cycles[first_restart].launch_tick,
                observedLossDelayTicks=loss_delay, observedRestartDelayTicks=restart_delay,
                lossLimitTicks=BATTERY_LOSS_TICKS, restartLimitTicks=BATTERY_RESTART_TICKS,
                energyUnit="Wd", history=observations)


def battery_observations(result, cycles, *, fixture):
    observations = read_rows(result / "trial-battery.csv", BATTERY_COLUMNS,
                            "cycle gameTick fanId batteryId batteryX batteryZ powerNet",
                            "linkIntact powerOn switchOn intervention")
    return battery_timeline(observations, cycles, fan_id=prepared_fan_id(result.parent, fixture))


def battery_fan_observations(fans, queue_dts, clocks, battery):
    effective = [0, *(int(row["effectiveSpeed"] * 100) for row in battery["history"])]
    history = fan_observations(fans, queue_dts, clocks, command_at=effective.__getitem__)
    for row in battery["history"][1:]:
        cycle = row["cycle"]
        previous_watts = history[cycle-1]["modelWatts"]
        need(f32(row["drawWatts"]) == (max(10, f32(previous_watts)) if row["powerOn"] == "True" else 0),
             f"real electrical draw follows the previously published fan load at launch {cycle}")
    engagement, loss, restart = (battery[key] for key in ("firstPoweredCycle", "firstLostCycle", "firstRestoredCycle"))
    need(history[engagement]["spin"] > 0 and any(row["headPa"] > 0 for row in history[engagement:loss])
         and history[loss]["spin"] < history[loss-1]["spin"]
         and history[restart]["spin"] > history[restart-1]["spin"], "initial fan motion, coast-down and powered restart")
    for cycle, row in enumerate(history):
        row["effectiveCommandPercent"] = row["requestedPercent"]
        row["requestedPercent"] = 100 if cycle else 0
    return history


def validate_interval_request(launch, run, *, map_owner, interval_gate, delivery_checkpoint=False,
                              partial_delivery=False):
    need(not interval_gate or map_owner, "held coast requires explicit EndpointFan map ownership")
    problem = ("held CoastCheckpoint requires EndpointFan capture without resume or partial delivery"
               if delivery_checkpoint else "held coast requires EndpointFan and excludes checkpoint requests")
    for receipt in (launch, run):
        need(receipt.get("b10MicIntervalGate", False) is interval_gate, "coast interval gate launcher/run markers")
        if interval_gate:
            need(receipt.get("b10MapOwner") == "EndpointFan"
                 and (receipt.get("b10Save") == "Capture" if delivery_checkpoint else "b10Save" not in receipt)
                 and "b10Resume" not in receipt
                 and (receipt.get("b10PartialDelivery") is True if partial_delivery and receipt is launch
                      else "b10PartialDelivery" not in receipt),
                 problem)
    if interval_gate:
        frame_clock.validate_speed_request(launch, run, "Normal")
        spans = run.get("micFrameTicks")
        need(isinstance(spans, list) and 0 < len(spans) <= 65536
             and all(type(tick) is int and tick > 0 for tick in spans), "held coast map frame interval receipt")


def validate_battery_request(launch, run, *, map_owner, interval_gate, battery):
    need(not battery or (map_owner and interval_gate), "battery trial requires EndpointFan and the interval gate")
    need(all(item.get("b10Battery", False) is battery for item in (launch, run)), "explicit battery launcher/run markers")


def validate_delivery_request(root, launch, run, *, map_owner, interval_gate, battery, delivery,
                              delivery_checkpoint=False, partial_delivery=False):
    need(not (delivery and delivery_checkpoint), "--delivery and --delivery-checkpoint are mutually exclusive")
    need(not delivery or (map_owner and interval_gate and not battery),
         "CoastBridge requires --map-owner and --interval-gate without --battery")
    if delivery_checkpoint:
        need(map_owner and interval_gate and not battery,
             "CoastCheckpoint requires --map-owner and --interval-gate without --battery")
        need(all(receipt.get("b10Delivery") == "CoastCheckpoint" and receipt.get("b10Save") == "Capture"
                 and (receipt.get("b10PartialDelivery") is True if partial_delivery and receipt is launch
                      else "b10PartialDelivery" not in receipt)
                 for receipt in (launch, run)), "CoastCheckpoint requires exact launcher/run Capture and delivery markers")
        need(not (root / "b10-reloaded.txt").exists(), "CoastCheckpoint excludes restore artifacts")
    elif delivery:
        need(all(receipt.get("b10Delivery") == "CoastBridge" for receipt in (launch, run)),
             "CoastBridge requires exact launcher/run delivery markers")
        need(not any((root / path).exists() for path in (
            "b10-checkpoint.txt", "b10-reloaded.txt", "Saves/ao-b10-checkpoint.rws",
        )), "CoastBridge excludes checkpoint artifacts")
    else:
        need(all("b10Delivery" not in receipt for receipt in (launch, run))
             and not any((root / "result").glob("b10-delivery-*.csv")),
             "coast delivery markers or receipts require explicit --delivery or --delivery-checkpoint")


def validate_request(root, launch, run, trace, *, map_owner=False, interval_gate=False, battery=False,
                     delivery=False, delivery_checkpoint=False, partial_delivery=False):
    validate_delivery_request(root, launch, run, map_owner=map_owner, interval_gate=interval_gate,
                              battery=battery, delivery=delivery, delivery_checkpoint=delivery_checkpoint,
                              partial_delivery=partial_delivery)
    validate_interval_request(launch, run, map_owner=map_owner, interval_gate=interval_gate,
                              delivery_checkpoint=delivery_checkpoint, partial_delivery=partial_delivery)
    validate_battery_request(launch, run, map_owner=map_owner, interval_gate=interval_gate, battery=battery)
    expect(launch, dict(schema="ao.regression-launch.v1", operation="run", fixture=NAME, scenario="Default",
                        solver="RhsOnly", profile="Off", gameVersion="1.7.5028 rev893", geometryVersion=5,
                        warmup=0, measure=CYCLES, roomWidth=12, roomHeight=12, corridorLength=9,
                        corridorWidth=1, matrixTrace=False, repeatIndex=1, runInBackground=True,
                        b10CycleFault="OrdinaryDirectFan", b10Schedule=BOUNDED_SCHEDULE,
                        fanSchedule=BATTERY_FAN_SCHEDULE if battery else FAN_SCHEDULE, grillePort="insideA",
                        grilleSchedule=BATTERY_GRILLE_SCHEDULE if battery else GRILLE_SCHEDULE,
                        doorSchedule="0:0", ventSchedule="0:0", ductSchedule="0:1",
                        ductPressurePa=200, lobePressureDifferencePa=200), "launcher")
    expect(run, dict(schema="ao.regression-window.v1", status="completed", reason="target_reached",
                     scenario="Default", solver="RhsOnly", profile="Off", measurementTarget=CYCLES,
                     measurementCompleted=CYCLES, warmupTarget=0, warmupCompleted=0, pressureIterations=24,
                     jacobiConfigured=False, b10DirectAffine=True, b10Schedule=BOUNDED_SCHEDULE,
                     mapId=0, armTick=1, startTick=6, intervalTicks=6), "run")
    for receipt in (launch, run):
        need(receipt.get("b10FrameClock") is True and receipt.get("b10Coast") is True
             and not any(receipt.get(key) for key in (
                 "b10ElapsedVent", "b10MicTimingOnly",
                 "b10MatchedR10", "b10ImmediateFault", "b10StagedNoCoarse", "speedProbe", "completedMist",
                 "b10PortFloor", "b05Affine", "b06VentAffine", "b06Projection", "b06R10ControlRows",
                 "b07bPacing", "b07bAccounting", "temporalProbe",
             )) and "portFloorMask" not in receipt, "ordinary bounded coast options")
    identity = UUID(launch["assemblyMvid"])
    need(identity.int != 0 and identity == UUID(run["assemblyMvid"]) == UUID(read(root / "isolated-ready.txt").strip())
         and re.fullmatch(r"[0-9a-fA-F]{64}", launch["assemblySha256"])
         and re.fullmatch(r"[0-9a-f]{40}", launch["revision"]), "coast assembly identity")
    need(type(run.get("endTick")) is int and run["endTick"] > 6, "coast end tick")
    expect(trace, dict(schema="ao.b10.independent-dispatch.v1", completedSolves=CYCLES, mapId=run["mapId"],
                       startGameTick=run["startTick"], exportGameTick=run["endTick"]), "dispatch")
    fixture = validate_independent_fixture(root, launch, run, BASE_SAVE)
    policy = "battery_supply" if battery else "ideal_at_launch"
    need(obj(root / "result" / "fixture.json").get("powerPolicy") == policy, f"coast {policy} power policy")
    return fixture


def validate_sample(sample, cycle, tick, opened, ports, by_flow):
    need(type(sample.get("cycle")) is int and type(sample.get("generation")) is int,
         f"bounded cycle and generation at solve {cycle}")
    sample_work(sample, cycle, bounded=True, port_rows=3 + int(opened))
    need(sample["gameTick"] == tick and sample["poweredMaxPa"] == sample["frameMaxPa"]
         and sample["poweredMaxQ"] == sample["frameMaxQ"], f"powered working receipt at solve {cycle}")
    items, queued = sample["ports"], sample["queuedQ"]
    need([item.get("cell") for item in items] == list(ports.values()) and len(queued) == len(ports)
         and type(sample.get("queueSubsteps")) is int and sample["queueSubsteps"] > 0,
         f"bounded queue layout and substeps at solve {cycle}")
    for (name, cell), item, queued_q in zip(ports.items(), items, queued, strict=True):
        q = finite(queued_q, "queuedQ")
        need(all(abs(finite(item[key], key)) <= 2000 for key in ("initialPa", "terminalPa"))
             and item["exactQ"] == item["recordedQ"] == q == by_flow[cycle, cell][1] and abs(q) <= 4
             and (name != "insideA" or opened or q == 0), f"Record/queue/sync join at solve {cycle}: {name}")


def terminal(direct, sample, fixture, opened, by_flow):
    cycle = sample["cycle"]
    ports = list(fixture.ports.values())
    openings = [1, 1, int(opened), 1]
    expect(direct, dict(schema="ao.b10.direct-terminal.v1", solve=cycle, generation=cycle, width=250, height=250,
                        portCells=ports, open=openings, components=[0]*4, order=list(range(4)),
                        counts=[4], starts=[0], offsets=[0]), f"terminal {cycle}")
    p, q = direct["pressure"], direct["exactFlow"]
    pa, fq = (finite(direct[key], key) for key in ("paPerUnit", "fPerQ"))
    need(pa > 0 and fq > 0 and len(q) == 4 and q == direct["recordedFlow"]
         and not any(key in direct for key in ("portFloorMask", "nozzlePumps", "baseRhs"))
         and len(direct["packedY"]) == 16 and len(direct["f0"]) == 4
         and len(p) == len(direct["omega"]) == 250**2
         and all(abs(finite(value, "pressure")) * pa <= 2000 for value in p)
         and all(finite(value, "omega") > 0 for value in direct["omega"]), f"terminal operands at solve {cycle}")
    groups = validate_groups(direct, "R06", cycle, fixture)
    support = {cell for cell, active in zip(ports, openings, strict=True) if active}.union(*direct["coarseGroups"])
    need(len(support) <= sample["boundedRows"], f"terminal bounded support at solve {cycle}")
    computed = packed_flow({**direct, "recordedPressure": [p[cell] for cell in ports]})
    for index, (cell, item) in enumerate(zip(ports, sample["ports"], strict=True)):
        if not openings[index]:
            y = direct["packedY"]
            need(direct["f0"][index] == 0 and not any(y[index*4:index*4+4]) and not any(y[index::4]),
                 f"terminal closed grille affine terms at solve {cycle}")
        need(math.isclose(computed[index], q[index], rel_tol=1e-12, abs_tol=1e-12)
             and item["initialPa"] == direct["pn"][cell] * pa and item["terminalPa"] == p[cell] * pa
             and item["exactQ"] == q[index] / fq == by_flow[cycle, cell][1],
             f"terminal affine/pressure/flow join at solve {cycle}")
    transitions = validate_transitions(direct, sample["epoch"], bounded=True)
    ref = reference(direct, direct, 250, 250, regions=fixture.regions)
    limits = dict(zip(REFERENCE_FIELDS, REFERENCE_LIMITS["R06"], strict=True))
    need(all(0 <= ref[field] <= limit for field, limit in limits.items()),
         f"existing R06 independent-reference limits at solve {cycle}")
    duct_projected = projected(direct, direct["ductGroups"])
    coarse_projected = projected(direct, direct["coarseGroups"])
    need(len(duct_projected) == len(direct["ductGroups"])
         and len(coarse_projected) == len(direct["coarseGroups"])
         and all(abs(value) <= PROJECTED_LIMIT for value in duct_projected + coarse_projected),
         f"existing projected residual limits at solve {cycle}")
    groups["disjointBalance"] = disjoint_balance(direct, fixture, coarse_projected)
    return dict(cycle=cycle, gameTick=sample["gameTick"], grilleOpen=opened, transitions=transitions, groups=groups,
                independentReference=ref, referenceLimits=limits, projectedDuctGroups=duct_projected,
                projectedCoarseGroups=coarse_projected)


def powered_clocks(cycles, prepared, work, timing):
    need(len(prepared) == len(cycles) == len(work), "powered cycle record coverage")
    for cycle, row, sample in zip(cycles, prepared, work, strict=True):
        raw = sample["micTiming"]
        expect(row, dict(cycle=str(cycle.ordinal), launchTick=str(cycle.launch_tick), syncTick=str(cycle.sync_tick),
                         elapsedTicks=str(cycle.source_ticks), pendingDuctGasAfterSync="0"), "powered cycle")
        dt = f32(finite(row["dt"], "dt"))
        need(dt == f32(.2) == sample["queueDt"] == f32(raw["solverDt"])
             and raw["launchTick"] == cycle.launch_tick and raw["syncTick"] == cycle.sync_tick
             and raw["sourceElapsedTicks"] == cycle.source_ticks
             and cycle.launch <= raw["launch"] <= raw["sync"] <= cycle.sync
             and raw["frequency"] == timing, f"coherent powered/worker/frame clock at solve {cycle.ordinal}")
        for field in ("ambientTempC", "ambientHumidity", "ambientWindX", "ambientWindZ"):
            finite(row[field], field)


def check_owner(launch, run, work, map_owner, *, delivery_checkpoint=False):
    owner = "EndpointFan" if map_owner else None
    need(all(item.get("b10MapOwner") == owner
             and (map_owner and item.get("b10Save") == "Capture" if delivery_checkpoint
                  else not map_owner or "b10Save" not in item)
             for item in (launch, run)) and len(work) == CYCLES
         and all(row.get("mapOwner") == owner for row in work), "coast map owner or checkpoint mismatch")
    return owner


def timed_terminal_exports(run, selected):
    # A deferred worker only copies fields. Keep its full cost in every timing aggregate.
    if "b10DeferredTerminalCount" not in run:
        return selected
    count = run["b10DeferredTerminalCount"]
    need(type(count) is int and count == len(selected), "deferred terminal coverage")
    return ()


def coast_clocks(result, run, work, *, interval_gate, owner):
    with (result / "b10-clock-cycles.csv").open(encoding="utf-8-sig", newline="") as stream:
        cycles = parse_cycles(stream, end_tick=run["endTick"], bounded=True, expected_count=CYCLES)
    with (result / "b10-due.csv").open(encoding="utf-8-sig", newline="") as stream:
        due = parse_due(stream, cycles, held=interval_gate, allow_rechecks=interval_gate)
    with (result / "b10-frames.csv").open(encoding="utf-8-sig", newline="") as stream:
        frames = parse_frames(stream)
    need(cycles[0].launch <= frames[0].start and frames[-1].end <= cycles[-1].sync
         and cycles[0].launch_tick <= frames[0].tick_start and frames[-1].tick_end <= cycles[-1].sync_tick,
         "completed frames inside the coast window")
    powered_clocks(cycles, rows(result / "b10-powered-cycles.csv"), work, frames[0].frequency)
    if interval_gate:
        gate_report = frame_clock.verify_interval_receipts(cycles, due, work, frames[0].frequency, map_owner=owner)
    else:
        need(all("intervalGate" not in sample["micTiming"] for sample in work),
             "full ordinary observations without interval holds")
        gate_report = None
    return cycles, due, frames, gate_report


def inspect(root, *, map_owner=False, interval_gate=False, battery=False, delivery=False, delivery_checkpoint=False,
            partial_delivery=False):
    result = root / "result"
    launch, run, trace = obj(root / "launcher.json"), obj(result / "run.json"), obj(result / "evidence.json")
    request_options = dict(map_owner=map_owner, interval_gate=interval_gate, battery=battery, delivery=delivery,
                           delivery_checkpoint=delivery_checkpoint)
    if partial_delivery:
        request_options["partial_delivery"] = True
    fixture = validate_request(root, launch, run, trace, **request_options)
    drain = key_values(result / "b10-ordinary-nominal.txt")
    need(drain == dict(schema="ao.b10.ordinary-nominal.v1", collections=str(CYCLES), pendingGas="False",
                       localConsumed="True", gasConsumed="True", failure="False")
         and not list(result.glob("b10-port-block-rejected-*.csv"))
         and not (root / "bootstrap-error.txt").exists() and not (result / "failure.txt").exists(),
         "bounded coast ordinary collection without containment")
    selected = BATTERY_SELECTED if battery else SELECTED
    file_names = {f"b10-direct-terminal-{cycle:04d}.json" for cycle in selected}
    need({path.name for path in result.glob("b10-direct-terminal-*.json")} == file_names, "coast reference coverage")
    work = trace["samples"]
    owner = check_owner(launch, run, work, map_owner, delivery_checkpoint=delivery_checkpoint)
    cycles, due, frames, gate_report = coast_clocks(result, run, work, interval_gate=interval_gate, owner=owner)
    frequency = frames[0].frequency
    clocks = [run["armTick"], *(c.sync_tick for c in cycles)]
    admission = read(result / "b10-production-topology.csv").splitlines()
    need(admission == [f"{c.launch_tick},{stage},AffineCandidate,FanCandidate"
                       for c in cycles for stage in ("registry", "graph")], "bounded coast launch admissions")
    ports = fixture.ports
    flows, trajectory, topology = (rows(result / file) for file in ("flows.csv", "trajectory.csv", "topology.csv"))
    region_sizes = {name: len(cells) for name, cells in fixture.regions.items()}
    need(samples(flows, CYCLES, "port", ports, ("standardVolumeFlow",)) == clocks
         and samples(trajectory, CYCLES, "region", region_sizes, TRAJECTORY) == clocks
         and samples(topology, CYCLES, None, (None,), ()) == clocks, "coast synchronized fixture coverage")
    port_cells(flows, ports)
    by_flow = {(int(row["cycle"]), ports[row["port"]]): (int(row["gameTick"]), float(row["standardVolumeFlow"]))
               for row in flows}
    need(all(by_flow[0, cell][1] == 0 for cell in ports.values()), "coast seed grille flows")
    validate_independent_vent_rows(rows(result / "vent.csv"), dict(enumerate(clocks)), region_sizes)
    for row in trajectory:
        need(int(row["cells"]) == region_sizes[row["region"]]
             and float(row["minGaugePa"]) <= float(row["meanGaugePa"]) <= float(row["maxGaugePa"])
             and float(row["minTempC"]) <= float(row["maxTempC"]) and float(row["maxWindMps"]) >= 0,
             "coast trajectory region and extrema")
    for row in topology:
        ordinal = int(row["cycle"])
        expect(row, dict(doorOpen="0", roomSealed="1", roomCells=str(region_sizes["ductRoom"]), grillePort="insideA",
                         grilleOpen=str(int(grille_open(ordinal, battery=battery))), ductConnected="1", ductNodes="65", ductComponents="1",
                         **{f"{port}Component": "0" for port in ports}), f"topology at solve {ordinal}")
    for c, sample in zip(cycles, work, strict=True):
        validate_sample(sample, c.ordinal, c.sync_tick, grille_open(c.ordinal, battery=battery), ports, by_flow)
    fan_rows, queue_dts = rows(result / "fan.csv"), [s["queueDt"] for s in work]
    if battery:
        electrical = battery_observations(result, cycles, fixture=fixture)
        fans = battery_fan_observations(fan_rows, queue_dts, clocks, electrical)
        loss, restart = electrical["firstLostCycle"], electrical["firstRestoredCycle"]
        first_snap = next((row["cycle"] for row in fans[loss:restart] if row["spin"] == 0), None)
        transitions = sorted({electrical["firstPoweredCycle"], BATTERY_CUT, loss, BATTERY_RESTORE, restart})
        fan = dict(requestSchedule=BATTERY_FAN_SCHEDULE, grilleSchedule=BATTERY_GRILLE_SCHEDULE,
                   firstSnappedCycle=first_snap, history=fans, power="BATTERY_SUPPLY", gridPower="OBSERVED_FAN_DRAW_WATTS",
                   battery=electrical)
    else:
        need(not (result / "trial-battery.csv").exists(), "unexpected coast battery receipt")
        fans = fan_observations(fan_rows, queue_dts, clocks)
        first_snap = next((row["cycle"] for row in fans[41:] if row["spin"] == 0), None)
        need(first_snap is not None and any(row["headPa"] > 0 for row in fans[9:41]), "powered and settled coast evidence")
        fan = dict(requestSchedule=FAN_SCHEDULE, grilleSchedule=GRILLE_SCHEDULE, firstSnappedCycle=first_snap,
                   history=fans, power="IDEAL_AT_LAUNCH_MODEL_WATTS", gridPower="NOT_MEASURED")
        transitions = (9, 17, 33, 41)
    references = [terminal(obj(result / f"b10-direct-terminal-{c:04d}.json"), work[c-1], fixture,
                           grille_open(c, battery=battery), by_flow) for c in selected]
    metrics = dict(
        maxGaugePa=max(abs(float(row[key])) for row in trajectory for key in ("minGaugePa", "maxGaugePa")),
        maxWindMps=max(float(row["maxWindMps"]) for row in trajectory),
        minTempC=min(float(row["minTempC"]) for row in trajectory),
        maxTempC=max(float(row["maxTempC"]) for row in trajectory),
        maxGrilleQ=max(abs(q) for _, q in by_flow.values()))
    limits = dict(zip(metrics, PHYSICAL_LIMITS["R06"], strict=True))
    within_screen = all(metrics[key] >= value if key == "minTempC" else metrics[key] <= value
                        for key, value in limits.items())
    exports = timed_terminal_exports(run, selected)
    costs = cost_evidence(work, True, terminal_cycles=exports)
    costs["excludedTerminalExports"] = list(exports)
    costs["deferredCaptures"] = [] if exports else list(selected)
    registration = registration_evidence([c.source_ticks for c in cycles], clocks, run, True, terminal_cycles=exports)
    timing = mic_timing_evidence(work, registration, run, required=True, terminal_cycles=exports,
                                 interval_gate=interval_gate)
    # This helper also reports a historical 40-cycle comparison subset.
    timing.pop("matchedComparisonCycles", None)
    stages = worker_stages(work, expected_count=CYCLES)
    cycle_report = summarize_cycles(cycles, frequency)
    clock_report = dict(cycles=cycle_report, due=summarize_due(due, cycles, frequency, cycle_report["missedLaunchSlots"]),
                        registration=registration, timing=timing, costs=costs, workerStages=stages,
                        frames=summarize_frames(frames, frequency),
                        renderEnqueuedFrames=summarize_frames([frame for frame in frames if frame.render_enqueued], frequency))
    if map_owner and not interval_gate:
        clock_report["afterStartup"] = frame_clock.after_startup(cycles, frames, due, frequency)
    if interval_gate:
        clock_report["intervalGateDueJoin"] = gate_report
        clock_report["mapFrameIntervalsMs"] = frame_clock.nearest_ranks(
            1000 * duration / frequency for duration in run["micFrameTicks"])
    report = dict(
        schema="ao.b10.coast-inspection.v1", cycles=CYCLES, numericalSchedule=BOUNDED_SCHEDULE,
        assemblyMvid=run["assemblyMvid"], assemblySha256=launch["assemblySha256"], revision=launch["revision"],
        fixtureOrigin=fixture.origin, baseSaveSha256=BASE_SAVE, queueDrain=drain, mapOwner=owner,
        numericalDisposition="PASS_BOUNDED_SELECTED_REFERENCE_AND_PROJECTED_GROUPS",
        physicalDisposition="DIAGNOSTIC_B04_SCREEN_DIFFERENT_LAYOUT_AND_COMMANDS",
        physicalScreen=dict(metrics=metrics, limits=limits, withinOriginalScreen=within_screen,
                            diagnosticOnly=True), pressureScreens=screen_flags(work, trajectory),
        selectedReferences=references,
        disjointTrajectory=[r for r in trajectory if r["region"] == "disjoint"],
        fan=fan,
        transitions=[dict(cycle=c, launchTick=cycles[c-1].launch_tick, syncTick=clocks[c],
                          requestedPercent=fans[c]["requestedPercent"], appliedSpeed=fans[c]["appliedSpeed"],
                          grilleOpen=grille_open(c, battery=battery)) for c in transitions],
        queuedVolume=dict(
            signedByCell={cell: math.fsum(by_flow[c.ordinal, cell][1] * work[c.ordinal-1]["queueDt"] for c in cycles)
                          for cell in ports.values()},
            maxAbsNetPerCycle=max(abs(math.fsum(q * s["queueDt"] for q in s["queuedQ"])) for s in work)),
        work={key: sum(s[key] for s in work) for key in (*WORK, *BOUNDED_TOTALS)},
        clock=clock_report)
    if delivery or delivery_checkpoint:
        report["delivery"] = launch["b10Delivery"]
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--map-owner", action="store_true")
    parser.add_argument("--interval-gate", action="store_true")
    parser.add_argument("--battery", action="store_true")
    delivery_group = parser.add_mutually_exclusive_group()
    delivery_group.add_argument("--delivery", action="store_true", help="Inspect the held CoastBridge experiment")
    delivery_group.add_argument("--delivery-checkpoint", action="store_true", help="Inspect the held CoastCheckpoint capture")
    args = parser.parse_args()
    report = inspect(args.root, map_owner=args.map_owner, interval_gate=args.interval_gate,
                     battery=args.battery, delivery=args.delivery, delivery_checkpoint=args.delivery_checkpoint)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["numericalDisposition"], report["physicalDisposition"], report["cycles"])
