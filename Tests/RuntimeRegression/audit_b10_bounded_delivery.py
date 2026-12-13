"""Audit accepted AO_BlindSmoke writes within each isolated R07Bridge drain."""

import argparse
import csv
import json
import hashlib
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from inspect_b09_tracer_control import SPECIES, close
from inspect_b10_accounting import need
from inspect_b10_cycle_fault import obj
from inspect_b10_immediate_powered import PORTS, expected_open, validate_request
from inspect_b10_immediate_r08 import SPLIT_X, SPLIT_Z, inspect as inspect_r08


MODE = "R07Bridge"
SPLIT_MODE = "R08Bridge"
ROUNDS = range(1, 41)
CAP = 255
HOLD = 1e-6
PORT_CELLS = tuple(PORTS.values())
SPLIT_NODE = (SPLIT_Z * 250 + SPLIT_X, 0)
FAN_NODE = (2354, 2)
CYCLES = ("cycle,launchTick,syncTick,mapId,species,dt,substeps,advected,hadAmountRef,"
          "seedInside,seedOutside,mapBeforeSeed,mapBefore,mapAfter,bathroomBefore,bathroomAfter,"
          "nodeMassBefore,nodeMassAfter")
PORT_ROWS = ("cycle,port,id,cell,key,component,open,q,portAbs,roomBefore,roomAfter,takeBefore,"
             "takeRequested,take,takeAfter,takeCarryBefore,takeCarryAfter,source,giveBefore,offered,"
             "give,giveAfter,giveCarryBefore,giveCarryAfter")
NODES = ("cycle,node,cell,layer,key,keyOwner,chain,amountBefore,concentrationBefore,amountAfter,"
         "concentrationAfter")
CHAINS = "cycle,chain,startKey,endKey,q"
POWERED = ("cycle,launchTick,syncTick,elapsedTicks,dt,ambientTempC,ambientHumidity,ambientWindX,"
           "ambientWindZ,pendingDuctGasAfterSync")
FLOWS = "cycle,gameTick,port,x,z,standardVolumeFlow"
INFLIGHT_GRILLE = "cycle,launchTick,grilleId,port,sampledOpen,liveOpen,incomplete"


def read_rows(path, columns, integers="", strings=""):
    ints, words = set(integers.split()), set(strings.split())
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        need(reader.fieldnames == columns.split(","), f"{path.name} schema")
        rows = []
        for row in reader:
            need(None not in row and all(value is not None for value in row.values()), f"{path.name} row shape")
            parsed = {key: value if key in words else int(value) if key in ints else float(value)
                      for key, value in row.items()}
            need(all(key in words or math.isfinite(value) for key, value in parsed.items()),
                 f"{path.name} finite values")
            rows.append(parsed)
        return rows


def by_cycle(rows):
    result = defaultdict(list)
    for row in rows:
        result[row["cycle"]].append(row)
    need(set(result) == set(ROUNDS), "40-cycle delivery coverage")
    return result


def ordered(rows, index, expected_count=None):
    rows = sorted(rows, key=lambda row: row[index])
    count = len(rows) if expected_count is None else expected_count
    need(len(rows) == count and [row[index] for row in rows] == list(range(count)),
         f"missing or duplicate {index} receipts")
    return rows


def check_amounts(rows, keys):
    need(all(type(row[k]) is int and row[k] >= 0 for row in rows for k in keys.split()),
         "nonnegative integer bridge readback")


def check_mix(ports, nodes, chains, dt, advected, takes, had_amount_ref):
    """Rebuild the algebraic key hold. Amount-weighted node samples are diagnostics."""
    key_nodes = {row["key"]: row for row in nodes if row["keyOwner"]}
    keys = set(key_nodes)
    need(keys and keys == set(range(len(keys))) and sum(row["keyOwner"] for row in nodes) == len(keys)
         and all(row["keyOwner"] in (0, 1) for row in nodes), "unique key-node ownership")
    need(all(row["startKey"] in keys and row["endKey"] in keys for row in chains)
         and all(row["key"] in keys for row in ports), "chain and grille key mapping")
    need(all((row["key"] in keys or row["key"] == -1)
             and -1 <= row["chain"] < len(chains)
             and row["amountBefore"] > 0 and row["amountAfter"] > 0
             and row["concentrationBefore"] >= 0 and row["concentrationAfter"] >= 0
             for row in nodes), "node inputs and source flow mapping")
    remapped = {
        row["node"]: row["concentrationBefore"] * (
            row["amountBefore"]/row["amountAfter"] if had_amount_ref else 1.)
        for row in nodes
    }
    weighted_before = math.fsum(row["amountBefore"]*row["concentrationBefore"] for row in nodes)
    weighted_remapped = math.fsum(row["amountAfter"]*remapped[row["node"]] for row in nodes)
    need(close(weighted_before, weighted_remapped), "amount-reference remap balance")
    hold_remap = HOLD*math.fsum(remapped[row["node"]]-row["concentrationBefore"]
                                for row in key_nodes.values())
    need(advected in (0, 1)
         and bool(advected) == (any(takes) or any(value > 0 for value in remapped.values())),
         "active/idle mixer identity")
    if not advected:
        need(all(row["concentrationAfter"] == remapped[row["node"]] for row in nodes)
             and all(row["offered"] == 0 for row in ports), "idle mixer mutation")
        return 0., 0., hold_remap

    count = len(keys)
    before = [remapped[key_nodes[k]["node"]] for k in range(count)]
    after = [key_nodes[k]["concentrationAfter"] for k in range(count)]
    incoming = [[] for _ in keys]
    outgoing = [[] for _ in keys]
    matrix = np.eye(count)*HOLD
    rhs = np.array(before)*HOLD
    for port, taken in zip(ports, takes, strict=True):
        key, volume = port["key"], port["q"]*dt
        if volume > 0:
            incoming[key].append(volume)
            rhs[key] += taken
        elif volume < 0:
            outgoing[key].append(-volume)
    for chain in chains:
        source, target = chain["startKey"], chain["endKey"]
        volume = chain["q"]*dt
        if volume < 0:
            source, target = target, source
        if volume and source != target:
            volume = abs(volume)
            incoming[target].append(volume)
            outgoing[source].append(volume)
            matrix[target, source] -= volume
    in_volume = list(map(math.fsum, incoming))
    for key in range(count):
        matrix[key, key] += in_volume[key]
    expected = np.linalg.solve(matrix, rhs)
    need(np.isfinite(expected).all(), "finite mixer reference")
    for row in nodes:
        key = row["key"]
        if key < 0 and row["chain"] >= 0:
            chain = chains[row["chain"]]
            key = chain["startKey"] if chain["q"] >= 0 else chain["endKey"]
        concentration = remapped[row["node"]] if key < 0 else max(0., expected[key])
        need(close(row["concentrationAfter"], concentration), "node mixer concentration")
    for row in ports:
        offered = max(0., -row["q"]*dt)*after[row["key"]]
        need(close(row["offered"], offered), "new mixer outlet offer")
    hold_delta = HOLD*math.fsum(b-a for a, b in zip(before, after, strict=True))
    imbalance = math.fsum(math.fsum((*incoming[k], *(-v for v in outgoing[k])))*after[k]
                          for k in range(count))
    need(close(sum(takes), math.fsum(row["offered"] for row in ports) + hold_delta + imbalance),
         "mixer outlet/hold/signed-volume balance")
    return hold_delta, imbalance, hold_remap


def take_readback(row, dt):
    density, carry = row["takeBefore"], row["takeCarryBefore"]
    need(0 <= carry <= 1 and 0 <= row["takeCarryAfter"] <= 1, "take carry bounds")
    demand = 0.
    taken = 0
    volume = row["q"]*dt
    if volume > 0 and density > 0:
        demand = density*volume/5*101325/max(1000., row["portAbs"])
        need(close(row["takeRequested"], demand), "bridge take demand")
        # Apply floor to the actual round-trip demand used for the write.
        total = row["takeRequested"] + carry
        taken = min(math.floor(total), density)
        carry = min(1., total - taken)
    need(close(row["takeRequested"], demand) and row["take"] == taken
         and row["takeAfter"] == density - taken
         and close(row["takeCarryAfter"], carry)
         and close(row["source"], taken/volume if taken else 0.), "actual bridge take/readback/carry")
    return density - row["takeAfter"]


def give_readback(row, advected):
    density, carry = row["giveBefore"], row["giveCarryBefore"]
    total = math.fsum((row["offered"], carry))
    room = CAP - density
    given = 0
    new_carry = carry
    if advected and total > 0:
        given = min(math.floor(total), room)
        new_carry = total - given
    need(row["give"] == given and row["giveAfter"] == density + given
         and close(row["giveCarryAfter"], new_carry), "actual bridge give/readback/carry")
    return row["giveAfter"] - density, advected and math.floor(total) > room


def audit_drain(cycle, ports, nodes, chains):
    dt, active = cycle["dt"], cycle["advected"]
    need(dt > 0 and cycle["substeps"] > 0 and cycle["hadAmountRef"] in (0, 1), "drain settings")
    check_amounts([cycle], "seedInside seedOutside mapBeforeSeed mapBefore mapAfter bathroomBefore bathroomAfter")
    check_amounts(ports, "roomBefore roomAfter takeBefore take takeAfter giveBefore give giveAfter")
    need(all(row["portAbs"] >= 1000 and row["giveCarryBefore"] >= 0 and row["giveCarryAfter"] >= 0
             and row["offered"] >= 0 and row["source"] >= 0
             and all(row[k] <= CAP for k in ("takeBefore", "takeAfter", "giveBefore", "giveAfter"))
             and row["giveBefore"] == row["takeAfter"] for row in ports), "port readback inputs")
    takes = [take_readback(row, dt) for row in ports]
    hold_delta, imbalance, hold_remap = check_mix(ports, nodes, chains, dt, active, takes,
                                                  cycle["hadAmountRef"])
    gives, saturated = zip(*(give_readback(row, active) for row in ports), strict=True)
    for row, taken, given in zip(ports, takes, gives, strict=True):
        need(row["roomBefore"] >= row["takeBefore"] and row["roomAfter"] >= row["giveAfter"]
             and row["roomAfter"] - row["roomBefore"] == given - taken, "actual room readback delta")
        if not row["open"]:
            need(row["q"] == row["offered"] == taken == 0, "closed port produced new transfer")
    for postfix in ("Before", "After"):
        need(cycle["map" + postfix] >= cycle["bathroom" + postfix] + sum(row["room" + postfix] for row in ports),
             "room/bathroom exceed map readback")
    grid_delta = cycle["mapAfter"] - cycle["mapBefore"]
    need(grid_delta == sum(gives) - sum(takes) and cycle["bathroomAfter"] == cycle["bathroomBefore"],
         "whole-map tracer readback delta")
    carry_delta = math.fsum(row["giveCarryAfter"] - row["giveCarryBefore"] for row in ports)
    need(close(-grid_delta, carry_delta + hold_delta + imbalance), "grid/carry/key hold balance")
    for end in ("Before", "After"):
        mass = math.fsum(row["amount" + end]*row["concentration" + end] for row in nodes)
        need(close(cycle["nodeMass" + end], mass), "amount-weighted node diagnostic readback")
    return dict(cycle=cycle["cycle"], actualTake=list(takes), actualGive=list(gives),
                takeRequested=[row["takeRequested"] for row in ports],
                newOffer=[row["offered"] for row in ports], receiverSaturated=list(saturated),
                mapBefore=cycle["mapBefore"], mapAfter=cycle["mapAfter"],
                mapDelta=grid_delta, giveCarryDelta=carry_delta, keyHoldDelta=hold_delta,
                keyHoldRemapDelta=hold_remap,
                modeledSignedVolumeCorrection=imbalance,
                nodeAmountWeightedDiagnosticDelta=cycle["nodeMassAfter"] - cycle["nodeMassBefore"])


def join_cycle(run, cycle, ports, sample, clock, flows, *, split=False):
    ordinal = cycle["cycle"]
    need(cycle["species"] == SPECIES and cycle["mapId"] == run["mapId"]
         and cycle["cycle"] == sample["cycle"] == sample["generation"] == clock["cycle"]
         and sample["gameTick"] == cycle["syncTick"] == clock["syncTick"]
         and cycle["launchTick"] == clock["launchTick"] == sample["micTiming"]["launchTick"]
         and sample["micTiming"]["syncTick"] == cycle["syncTick"]
         and clock["pendingDuctGasAfterSync"] == 0
         and clock["elapsedTicks"] == sample["micTiming"]["sourceElapsedTicks"]
         and cycle["dt"] == sample["queueDt"] and close(cycle["dt"], clock["dt"])
         and cycle["substeps"] == sample["queueSubsteps"], "delivery generation/queue/sync join")
    need(len(sample["ports"]) == len(sample["queuedQ"]) == len(ports) == len(PORTS)
         and len(flows) == len(PORTS), "four-port queue and synchronization rows")
    by_port = {row["port"]: row for row in flows}
    need(set(by_port) == set(PORTS) and len({row["id"] for row in ports}) == len(PORTS),
         "unique port entity and synchronized receipts")
    opened = [1]*4 if split else expected_open("R07", ordinal)
    components = [0, 0, 1, 1] if split and 11 <= ordinal <= 30 else [0]*4
    need(not split or sample.get("components") == components, "split sample component ownership")
    for index, (label, port) in enumerate(zip(PORTS, ports, strict=True)):
        observed = sample["ports"][index]
        flow = by_port[label]
        need(port["cell"] == PORTS[label] == observed["cell"] == flow["z"]*250 + flow["x"]
             and port["open"] == opened[index] and port["component"] == components[index] and port["id"] > 0
             and flow["gameTick"] == cycle["syncTick"]
             and port["q"] == observed["exactQ"] == observed["recordedQ"]
             == sample["queuedQ"][index] == flow["standardVolumeFlow"],
             "exact/Record/Finish/queued/synchronized flow or port identity")


def check_seed(cycle, ports, nodes):
    actual = cycle["seedInside"], cycle["seedOutside"]
    if cycle["cycle"] == 1:
        need(actual == (100, CAP) and cycle["mapBeforeSeed"] == 0 and cycle["mapBefore"] == sum(actual)
             and cycle["bathroomBefore"] == 0 and ports[0]["q"] > 0 > ports[1]["q"]
             and [row["takeBefore"] for row in ports] == [*actual, 0, 0]
             and [row["roomBefore"] for row in ports] == [*actual, 0, 0]
             and all(row["concentrationBefore"] == 0 for row in nodes)
             and all(row["takeCarryBefore"] == row["giveCarryBefore"] == 0 for row in ports),
             "single empty-map and empty-duct seed")
    else:
        need(actual == (0, 0) and cycle["mapBeforeSeed"] == cycle["mapBefore"], "unexpected reseed")


def check_continuity(cycle, ports, nodes, chains, previous_ports, previous_nodes, previous_chains):
    need(cycle["hadAmountRef"] == 1
         and [row["startKey"] for row in chains] == [row["startKey"] for row in previous_chains]
         and [row["endKey"] for row in chains] == [row["endKey"] for row in previous_chains],
         "stable chain graph and previous amount reference")
    for row, previous in zip(ports, previous_ports, strict=True):
        need(all(row[key] == previous[key] for key in ("id", "cell", "key", "component"))
             and row["takeCarryBefore"] == previous["takeCarryAfter"]
             and row["giveCarryBefore"] == previous["giveCarryAfter"],
             "stable port identity and carry continuity")
    for row, previous in zip(nodes, previous_nodes, strict=True):
        need(all(row[key] == previous[key] for key in ("cell", "layer", "key", "keyOwner", "chain"))
             and row["concentrationBefore"] == previous["concentrationAfter"]
             and row["amountBefore"] == previous["amountAfter"],
             "stable node identity and concentration/amount continuity")


def split_node_layout(nodes):
    layout = {(row["cell"], row["layer"]): row for row in nodes}
    need(len(layout) == len(nodes) and all(0 <= cell < 250**2 and layer in (0, 2) for cell, layer in layout),
         "split layered node identities")
    return layout


def check_split_graph(ordinal, ports, nodes, chains):
    separated = 11 <= ordinal <= 30
    layout = split_node_layout(nodes)
    keys = [p["key"] for p in ports]
    need(len(nodes) == 42 - separated and (SPLIT_NODE in layout) != separated
         and len(chains) == 1 and chains[0]["chain"] == 0
         and keys[0] != keys[1] and keys[2] == keys[3]
         and ((keys[2] not in keys[:2]) if separated else keys[2] == keys[0])
         and {n["key"] for n in nodes if n["key"] >= 0} == set(keys), "split component and chain graph")
    for row in (*ports, {"cell": FAN_NODE[0], "key": -1}):
        node = layout.get((row["cell"], 2))
        need(node is not None and node["key"] == row["key"], "split device node attachment")
    # The east-facing fan chain survives the edit with the same end cells.
    left = layout.get((FAN_NODE[0] - 1, 0))
    need(left is not None and left["key"] == keys[0] == chains[0]["startKey"]
         and chains[0]["endKey"] == keys[1] and layout[FAN_NODE]["chain"] == 0,
         "split directed fan chain attachment")


def check_split_transition(cycle, ports, nodes, previous_cycle, previous_ports, previous_nodes, migration):
    ordinal = cycle["cycle"]
    removing = ordinal == 11
    need(ordinal in (11, 31) and previous_cycle["cycle"] == migration["completed"] == ordinal - 1
         and migration["action"] == ("removed" if removing else "added")
         and (migration["cell"], migration["layer"]) == SPLIT_NODE
         and cycle["hadAmountRef"] == 1, "split transition clock and amount reference")
    previous, current = split_node_layout(previous_nodes), split_node_layout(nodes)
    removed, inserted = previous.keys() - current.keys(), current.keys() - previous.keys()
    need((removed, inserted) == ({SPLIT_NODE}, set()) if removing else
         (removed, inserted) == (set(), {SPLIT_NODE}), "exact split/rejoin graph edit")
    survivors = previous.keys() & current.keys()
    need(len(survivors) == migration["survivingNodes"] == 41 and migration["survivingChains"] == 1
         and all(current[key]["amountBefore"] == previous[key]["amountAfter"]
                 and current[key]["concentrationBefore"] == previous[key]["concentrationAfter"] for key in survivors),
         "split survivor amount references and tracer concentrations")
    carry = {}
    for row, prior in zip(ports, previous_ports, strict=True):
        need(row["port"] == prior["port"] and row["id"] == prior["id"] and row["cell"] == prior["cell"]
             and row["takeCarryBefore"] == prior["takeCarryAfter"]
             and row["giveCarryBefore"] == prior["giveCarryAfter"], "split original-cell take/give carry continuity")
        carry[row["cell"]] = dict(id=row["id"], take=row["takeCarryBefore"], give=row["giveCarryBefore"])
    need(any(row["give"] > 0 for row in carry.values()), "split needs nonzero original-cell give carry at each edit")
    staged = migration["state"]
    species_mass = migration["speciesMass"].get(SPECIES, 0.)
    if removing:
        item = previous[SPLIT_NODE]
        amount, concentration = item["amountAfter"], item["concentrationAfter"]
        need(staged["amount"] == staged["amountReference"] == amount and species_mass == amount*concentration,
             "split removed inventory matches previous synchronized drain")
        reset = -species_mass
    else:
        item = current[SPLIT_NODE]
        amount, concentration = item["amountBefore"], item["concentrationBefore"]
        need(staged["amount"] == staged["amountReference"] == amount == .5 and concentration == species_mass == 0,
             "split inserted node fresh amount reference and no tracer")
        reset = 0.
    need(close(cycle["nodeMassBefore"], previous_cycle["nodeMassAfter"] + reset), "split weighted node inventory reset")
    return dict(cycle=ordinal, priorSyncTick=previous_cycle["syncTick"], launchTick=cycle["launchTick"],
                firstSyncTick=cycle["syncTick"], action=migration["action"], cell=SPLIT_NODE[0], layer=SPLIT_NODE[1],
                survivingNodes=len(survivors), survivingChains=migration["survivingChains"], originalCellCarries=carry,
                changedNode=dict(amountReference=amount, concentration=concentration,
                                 amountWeightedDiagnosticDelta=reset))


def accepted_delivery(records, *, split=False):
    taken = sum(sum(row["actualTake"]) for row in records)
    given = sum(sum(row["actualGive"]) for row in records)
    disposition = (("PASS_SELECTED_R08_BRIDGE_DELIVERY" if split else "PASS_SELECTED_R07_BRIDGE_DELIVERY")
                   if taken > 0 and given > 0
                   else "HOLD_NO_ACTUAL_TAKE_OR_GIVE")
    return dict(disposition=disposition, acceptedTake=taken, acceptedGive=given)


RELEASE = ("cycle,syncTick,mapId,cell,species,before,freed,after,repeated,debt,paid,remaining,"
           "second,graphGives,pending")
RETIRED_GRILLE = ("cycle,syncTick,mapId,grilleId,cell,registeredBefore,registeredAfter,spawnedAfter,retired,"
                  "graphAttached,oldGives,oldTake,paid,remaining,repeat")


def check_release(row, cycle, port):
    need(row["cycle"] == cycle["cycle"] == 40 and row["syncTick"] == cycle["syncTick"]
         and row["mapId"] == cycle["mapId"] and row["species"] == cycle["species"] == SPECIES
         and row["cell"] == port["cell"] == PORT_CELLS[1] and port["port"] == 1, "release owner")
    before = row["before"]
    need(0 <= before <= 0xffffffff and before & 255 == port["giveAfter"] == CAP
         and row["freed"] == before - 5, "independent withdrawal and sibling bytes")
    debt = port["giveCarryAfter"]
    paid = min(5, math.floor(debt))
    need(paid > 0 and row["debt"] == debt and row["paid"] == paid and row["second"] == 0
         and row["remaining"] == debt - paid and row["after"] == row["repeated"] == row["freed"] + paid
         and row["pending"] == row["graphGives"] == 0, "actual readback, debt and unique payment")
    return dict(cell=row["cell"], independentWithdrawal=5, paid=paid, remaining=debt-paid,
                mapAfter=cycle["mapAfter"]-5+paid, repeatedPayment=0)


def check_inflight_grille(witness, cycles, ports):
    need([row["cycle"] for row in witness] == [10, 30], "one in-flight grille edit on each sampled cycle 10 and 30")
    outside = tuple(PORTS).index("outside")
    grille_id = None
    checked = []
    for edit, (ordinal, sampled_open, live_open) in zip(witness, ((10, 1, 0), (30, 0, 1)), strict=True):
        cycle, following = cycles[ordinal-1:ordinal+1]
        sampled, next_port = (ordered(ports[i], "port", len(PORTS))[outside] for i in (ordinal, ordinal+1))
        if grille_id is None:
            grille_id = sampled["id"]
        need(edit["grilleId"] == sampled["id"] == next_port["id"] == grille_id > 0
             and edit["port"] == sampled["cell"] == next_port["cell"] == PORTS["outside"],
             "same outside grille ID and linear cell through in-flight edits")
        need(edit["launchTick"] == cycle["launchTick"] < cycle["syncTick"] <= following["launchTick"]
             and edit["incomplete"] == 1, "in-flight edit must occur on the actual launch tick with a live worker")
        need(edit["sampledOpen"] == sampled["open"] == sampled_open
             and edit["liveOpen"] == next_port["open"] == live_open,
             "in-flight edit preserves the sampled opening and changes the next launch")
        closed = sampled if not sampled_open else next_port
        need(closed["q"] == 0, "closed outside grille has exact zero flow")
        checked.append(dict(edit, sampledQ=sampled["q"], followingCycle=following["cycle"], followingQ=next_port["q"]))
    return checked


def check_full_fan_owner(launch, run, samples, *, scope):
    need(launch.get("b10MapOwner") == run.get("b10MapOwner") == "FullFan" and len(samples) == len(ROUNDS)
         and all(sample.get("mapOwner") == "FullFan" for sample in samples), f"{scope} requires FullFan on every cycle")


def check_retired_grille_scope(path, mode, launch, run, samples):
    owned_release = mode == "R07Release" and (
        launch.get("b10MapOwner") is not None or run.get("b10MapOwner") is not None
        or any(sample.get("mapOwner") is not None for sample in samples))
    if owned_release:
        check_full_fan_owner(launch, run, samples, scope="retired grille")
    need(path.is_file() == owned_release, "retired grille receipt is required only for a FullFan R07Release")
    return owned_release


def check_retired_grille(path, release, cycle, port):
    rows = read_rows(path, RETIRED_GRILLE,
                     "cycle syncTick mapId grilleId cell registeredBefore registeredAfter spawnedAfter retired graphAttached")
    need(len(rows) == 1, "one retired outside grille receipt")
    row = rows[0]
    need(row["cycle"] == cycle["cycle"] == 40 and row["syncTick"] == cycle["syncTick"]
         and row["mapId"] == cycle["mapId"] and row["grilleId"] == port["id"] > 0
         and row["cell"] == port["cell"] == PORTS["outside"], "retirement identity of the final outside grille")
    need(row["registeredBefore"] == 4 and row["registeredAfter"] == 3 and row["spawnedAfter"] == 0
         and row["retired"] == 1 and row["graphAttached"] == 0, "outside grille retired from the map and graph")
    need(row["oldGives"] == 0 and row["oldTake"] == port["takeCarryAfter"],
         "retired graph owns no gives and retains the last unfulfilled take request")
    need(row["paid"] == release["paid"] and row["remaining"] == release["remaining"] and row["repeat"] == release["second"],
         "retirement agrees with independently verified original-cell payment")
    return row


def audit(root, *, split=False, inflight_grille=False):
    result = root/"result"
    need(not (split and inflight_grille), "in-flight grille requires the non-split R07Bridge arm")
    inflight_path = result/"b10-inflight-grille.csv"
    need(inflight_path.is_file() == inflight_grille, "in-flight grille receipt and explicit --inflight-grille must agree")
    launch, run, trace = (obj(path) for path in
                          (root/"launcher.json", result/"run.json", result/"evidence.json"))
    mode = launch.get("b10Delivery")
    need(mode == run.get("b10Delivery") and mode in ((SPLIT_MODE,) if split else (MODE, "R07Release")),
         "explicit R08Bridge split request" if split else "explicit R07Bridge request")
    if inflight_grille:
        need(mode == MODE, "in-flight grille requires R07Bridge delivery")
        check_full_fan_owner(launch, run, trace["samples"], scope="in-flight grille")
    retired_path = result/"b10-retired-grille.csv"
    retired_release = check_retired_grille_scope(retired_path, mode, launch, run, trace["samples"])
    if split:
        need(not any(row.get("b10Save") or row.get("b10Resume") for row in (launch, run)),
             "R08Bridge excludes checkpoint and resume")
        topology = inspect_r08(root, bounded=True)
        need(topology["completed"] == 40 and topology["prefixReferencePass"], "R08Bridge selected R08 reference gate")
        migrations = {row["completed"]+1: row for row in topology["migrationStages"]}
        need(set(migrations) == {11, 31}, "R08Bridge both migration receipts")
    else:
        validate_request(root, launch, run, trace, "R07", bounded=True)

    cycles = read_rows(result/"b10-delivery-cycles.csv", CYCLES,
        "cycle launchTick syncTick mapId substeps advected hadAmountRef seedInside seedOutside "
        "mapBeforeSeed mapBefore mapAfter bathroomBefore bathroomAfter", "species")
    need([row["cycle"] for row in cycles] == list(ROUNDS), "40 unique ordered synchronized drains")
    ports = by_cycle(read_rows(result/"b10-delivery-ports.csv", PORT_ROWS,
        "cycle port id cell key component open roomBefore roomAfter takeBefore take takeAfter giveBefore give giveAfter"))
    nodes = by_cycle(read_rows(result/"b10-delivery-nodes.csv", NODES, "cycle node cell layer key keyOwner chain"))
    chains = by_cycle(read_rows(result/"b10-delivery-chains.csv", CHAINS, "cycle chain startKey endKey"))
    clocks = read_rows(result/"b10-powered-cycles.csv", POWERED,
                       "cycle launchTick syncTick elapsedTicks pendingDuctGasAfterSync")
    need([row["cycle"] for row in clocks] == list(ROUNDS), "40 powered queue/drain clocks")
    flow_rows = read_rows(result/"flows.csv", FLOWS, "cycle gameTick x z", "port")
    initial_flows = [row for row in flow_rows if row["cycle"] == 0]
    need(len(initial_flows) == len(PORTS) and {row["port"] for row in initial_flows} == set(PORTS),
         "initial synchronized port rows")
    flows = by_cycle([row for row in flow_rows if row["cycle"] != 0])

    records, split_events = [], []
    for cycle, sample, clock in zip(cycles, trace["samples"], clocks, strict=True):
        ordinal = cycle["cycle"]
        p = ordered(ports[ordinal], "port", len(PORTS))
        n = ordered(nodes[ordinal], "node", 41 if split and 11 <= ordinal <= 30 else 42)
        c = ordered(chains[ordinal], "chain", 1 if split else len(chains[1]))
        need(len({(row["cell"], row["layer"]) for row in n}) == len(n), "unique layered duct nodes")
        join_cycle(run, cycle, p, sample, clock, flows[ordinal], split=split)
        if split:
            check_split_graph(ordinal, p, n, c)
        check_seed(cycle, p, n)
        if not cycle["hadAmountRef"]:
            need(all(row["amountBefore"] == row["amountAfter"] for row in n),
                 "initial step amount used for empty node reference")
        if records:
            previous = cycles[ordinal-2]
            need(previous["syncTick"] <= cycle["launchTick"]
                 and cycle["launchTick"] > previous["launchTick"], "drains overlap or launch replayed")
            if split and ordinal in migrations:
                split_events.append(check_split_transition(cycle, p, n, previous, prior_ports, prior_nodes,
                                                           migrations[ordinal]))
            else:
                check_continuity(cycle, p, n, c, prior_ports, prior_nodes, prior_chains)
        records.append(audit_drain(cycle, p, n, c))
        prior_ports, prior_nodes, prior_chains = p, n, c

    release_path = result/"b10-delivery-release.csv"
    release = None
    if mode == "R07Release":
        release_rows = read_rows(release_path, RELEASE,
                                 "cycle syncTick mapId cell before freed after repeated graphGives pending", "species")
        need(len(release_rows) == 1, "one final receiver release")
        release_row, = release_rows
        release = check_release(release_row, cycles[-1], prior_ports[1])
    else:
        need(not release_path.exists(), "unexpected final receiver release")
    report = dict(**accepted_delivery(records, split=split),
                runId=root.name, assemblyMvid=launch["assemblyMvid"], assemblySha256=launch["assemblySha256"],
                baseSaveSha256=launch["baseSaveSha256"], species=SPECIES, cycles=len(records),
                portReceipts=len(records)*len(PORTS),
                saturatedReceiverOpportunityCount=sum(sum(r["receiverSaturated"]) for r in records),
                finalGiveCarry=[row["giveCarryAfter"] for row in prior_ports],
                finalTakeCarry=[row["takeCarryAfter"] for row in prior_ports],
                modeledSignedVolumeCorrection=math.fsum(r["modeledSignedVolumeCorrection"] for r in records),
                keyHoldRemapDelta=math.fsum(r["keyHoldRemapDelta"] for r in records),
                observedGridChangeBetweenDrains=sum(b["mapBefore"]-a["mapAfter"]
                    for a, b in zip(records, records[1:])),
                saturationRecovery="PASS_ORIGINAL_CELL" if release else "UNVERIFIED",
                postDrainRelease=release, finalDeliveryDebtDischarge="UNVERIFIED",
                betweenDrainSourceAccounting="UNVERIFIED", physicalApproval=False,
                perCycle=records)
    if split:
        report.update(splitContinuityDisposition="PASS_SELECTED_R08_SPLIT_REJOIN_CONTINUITY", splitTransitions=split_events,
                      splitEvidenceScope="AO_BlindSmoke drain concentrations, amount references, original-cell carries and resets",
                      r08PhysicalScreenPass=topology["physicalScreenPass"],
                      r08OriginalPressureScreen=topology["originalPressureScreen"])
    if inflight_grille:
        report.update(mapOwner="FullFan", inflightGrille=check_inflight_grille(
            read_rows(inflight_path, INFLIGHT_GRILLE, INFLIGHT_GRILLE.replace(",", " ")), cycles, ports))
    if retired_release:
        report.update(mapOwner="FullFan", retiredGrille=check_retired_grille(retired_path, release_row, cycles[-1], prior_ports[1]))
    return report


def checkpoint(root, report, restore):
    result = root/"result"
    data = (root/"b10-checkpoint.txt").read_bytes()
    lines = data.decode("utf-8-sig").splitlines()
    receipt = dict(line.split("=", 1) for line in lines)
    need(len(lines) == 6 and set(receipt) == {"tick", "mapId", "mvid", "packed", "payload", "sha256"},
         "unique delivery receipt fields")
    digest = hashlib.sha256((root/"Saves/ao-b10-checkpoint.rws").read_bytes()).hexdigest().upper()
    run = obj(result/"run.json")
    need(run["b10Save"] == "Capture" and receipt["tick"] == str(run["endTick"])
         and receipt["sha256"] == digest and receipt["mapId"] == "0"
         and receipt["mvid"].lower() == report["assemblyMvid"].lower(), "saved producer identity")
    header, *entries = receipt["payload"].split("|")
    rows = [item.split(":") for item in entries]
    debts = {(int(cell), species): float(amount) for cell, species, amount in rows}
    need(header == f"1:0:250:250:{len(rows)}" and len(debts) == len(rows)
         and all(math.isfinite(amount) and amount > 0 for amount in debts.values()), "saved owner and debts")
    expected = {(cell, SPECIES): amount for cell, amount in zip(PORT_CELLS, report["finalGiveCarry"]) if amount}
    need({key: value for key, value in debts.items() if key[1] == SPECIES} == expected,
         "all original smoke debts match the final producer")
    if restore is None:
        return
    launch = obj(restore/"launcher.json")
    need(launch["operation"] == "reload" and launch["measure"] == 0 and launch["b10Save"] == "Restore"
         and launch["assemblySha256"] == report["assemblySha256"] and launch["baseSaveSha256"] == digest
         and not (restore/"result/run.json").exists()
         and (restore/"b10-reloaded.txt").read_bytes() == (restore/"b10-checkpoint.txt").read_bytes() == data
         and hashlib.sha256((restore/"Saves/ao-regression-base.rws").read_bytes()).hexdigest().upper() == digest,
         "paused reload provenance and pre-payment snapshot")
    releases = read_rows(restore/"result/b10-delivery-release.csv", RELEASE,
                         "cycle syncTick mapId cell before freed after repeated graphGives pending", "species")
    need(len(releases) == 1 and releases[0]["before"] == int(receipt["packed"])
         and releases[0]["debt"] == debts[PORT_CELLS[1], SPECIES], "one restored receiver and debt")
    cycle = read_rows(result/"b10-delivery-cycles.csv", CYCLES, "cycle syncTick mapId", "species")[-1]
    port = next(row for row in read_rows(result/"b10-delivery-ports.csv", PORT_ROWS, "cycle port cell")
                if row["cycle"] == 40 and row["port"] == 1)
    report["pausedReloadPayment"] = check_release(releases[0], cycle, port)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--restore", type=Path)
    parser.add_argument("--split", action="store_true", help="Require the R08Bridge split/rejoin transport arm")
    parser.add_argument("--inflight-grille", action="store_true", help="Require both FullFan in-flight outside grille edits")
    args = parser.parse_args()
    need(not (args.split and args.restore), "R08Bridge excludes restore")
    report = audit(args.root, split=args.split, inflight_grille=args.inflight_grille)
    if args.restore or obj(args.root/"launcher.json").get("b10Save") == "Capture":
        checkpoint(args.root, report, args.restore)
    rendered = json.dumps(report, indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(report["disposition"])
    else:
        print(rendered)


if __name__ == "__main__":
    main()
