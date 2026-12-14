import unittest
from copy import deepcopy
import json
import math
from pathlib import Path
import tempfile
from unittest.mock import patch

from audit_b10_bounded_delivery import (
    CAP, COAST_FAN_NODE, COAST_PORT_IDS, COAST_PORTS, COAST_ROUNDS, FAN_NODE, HOLD, INFLIGHT_GRILLE, PORT_CELLS,
    REPLACED_GRILLE, RETIRED_GRILLE, SPECIES, SPLIT_NODE, accepted_delivery, audit, audit_drain,
    check_coast_graph, check_continuity, check_full_fan_owner, check_inflight_grille, check_replaced_grille, check_retired_grille,
    check_retired_grille_scope, check_seed, check_split_graph, coast_port_readbacks, coast_saturation_payments,
    check_split_transition, join_cycle, by_cycle, main, ordered, check_release, read_rows,
)


def example(receiver=0, receiver_port=1, old_outside_carry=0):
    concentration = 20/(1 + HOLD)
    outlet = concentration/(1 + HOLD)
    ports = []
    for index, cell in enumerate(PORT_CELLS):
        density = 100 if index == 0 else receiver if index == receiver_port else 0
        key = 0 if index == 0 else 1
        taken = 20 if index == 0 else 0
        source = taken
        offered = outlet if index == receiver_port else 0
        carry = old_outside_carry if index == 1 else 0
        room = CAP - density
        given = min(int(offered + carry), room)
        after_take = density - taken
        after_give = after_take + given
        ports.append(dict(cycle=1, port=index, id=index+10, cell=cell, key=key, component=0,
            open=int(receiver_port == 1 or index != 1), q=1 if index == 0 else -1 if index == receiver_port else 0,
            portAbs=101325, roomBefore=density, roomAfter=after_give, takeBefore=density,
            takeRequested=taken, take=taken, takeAfter=after_take, takeCarryBefore=0, takeCarryAfter=0,
            source=source, giveBefore=after_take, offered=offered, give=given, giveAfter=after_give,
            giveCarryBefore=carry, giveCarryAfter=offered + carry - given))
    nodes = [dict(cycle=1, node=i, cell=500+i, layer=0, key=i, keyOwner=1, chain=-1,
                  amountBefore=6, amountAfter=6, concentrationBefore=0, concentrationAfter=value)
             for i, value in enumerate((concentration, outlet))]
    chains = [dict(cycle=1, chain=0, startKey=0, endKey=1, q=1)]
    cycle = dict(cycle=1, launchTick=6, syncTick=12, mapId=2, species=SPECIES, dt=1.,
                 substeps=1, advected=1, hadAmountRef=0, seedInside=100, seedOutside=receiver,
                 mapBeforeSeed=0, mapBefore=100+receiver, mapAfter=sum(p["roomAfter"] for p in ports),
                 bathroomBefore=0, bathroomAfter=0, nodeMassBefore=0,
                 nodeMassAfter=6*(concentration + outlet))
    return cycle, ports, nodes, chains


def split_fixture(ordinal):
    def graph(separated, before):
        left, right = (1, 0) if separated else (0, 1)
        lower = 2 if separated else left
        keys = (left, right, lower, lower)
        cells = {(p, 2): k for p, k in zip(PORT_CELLS, keys, strict=True)}
        cells.update({(2353, 0): left, FAN_NODE: -1})
        cells.update({(c, 0): lower if c < 4005 else left for c in range(4000, 4035)})
        if not separated:
            cells[SPLIT_NODE] = left
        nodes = []
        for (cell, layer), key in (reversed(list(cells.items())) if before else cells.items()):
            concentration = 0. if before and (cell, layer) == SPLIT_NODE else ((cell % 7) + 1) / 4
            nodes.append(dict(cell=cell, layer=layer, key=key, chain=0 if (cell, layer) == FAN_NODE else -1,
                              amountAfter=.5, amountBefore=.5, concentrationBefore=concentration,
                              concentrationAfter=concentration))
        ports = [dict(port=g, id=20+g, cell=c, component=int(separated and g >= 2), key=k, open=1,
                      takeCarryBefore=.1*g, takeCarryAfter=.1*g,
                      giveCarryBefore=1.5 if g == 1 else .1*g, giveCarryAfter=1.5 if g == 1 else .1*g)
                 for g, (c, k) in enumerate(zip(PORT_CELLS, keys, strict=True))]
        chain = [dict(chain=0, startKey=left, endKey=right, q=.01 if before else -.05)]
        return ports, nodes, chain

    removing = ordinal == 11
    old_ports, old_nodes, old_chain = graph(not removing, False)
    ports, nodes, chain = graph(removing, True)
    previous = dict(cycle=ordinal-1, syncTick=ordinal*6-1,
                    nodeMassAfter=math.fsum(n["amountAfter"]*n["concentrationAfter"] for n in old_nodes))
    cycle = dict(cycle=ordinal, hadAmountRef=1, launchTick=ordinal*6, syncTick=ordinal*6+1,
                 nodeMassBefore=math.fsum(n["amountBefore"]*n["concentrationBefore"] for n in nodes))
    removed = next((n for n in old_nodes if (n["cell"], n["layer"]) == SPLIT_NODE), None)
    mass = removed["amountAfter"]*removed["concentrationAfter"] if removed else 0
    migration = dict(completed=ordinal-1, action="removed" if removing else "added",
                     cell=SPLIT_NODE[0], layer=SPLIT_NODE[1], survivingNodes=41, survivingChains=1,
                     state=dict(amount=.5, amountReference=.5), speciesMass={SPECIES: mass})
    return (cycle, ports, nodes, previous, old_ports, old_nodes, migration), (chain, old_chain)


class BoundedDeliveryAudit(unittest.TestCase):
    def test_r08_split_and_rejoin_compare_cells_through_reindex_and_reset(self):
        for ordinal in (11, 31):
            with self.subTest(cycle=ordinal):
                data, (chain, old_chain) = split_fixture(ordinal)
                cycle, ports, nodes, previous, old_ports, old_nodes, migration = data
                check_split_graph(ordinal - 1, old_ports, old_nodes, old_chain)
                check_split_graph(ordinal, ports, nodes, chain)
                report = check_split_transition(*data)
                self.assertEqual(report["originalCellCarries"][2355]["give"], 1.5)
                self.assertEqual(report["survivingNodes"], 41)
                self.assertEqual(report["changedNode"]["amountWeightedDiagnosticDelta"],
                                 -migration["speciesMass"][SPECIES] if ordinal == 11 else 0)

    def test_r08_split_rejects_carry_loss_and_survivor_or_graph_mutation(self):
        data, (chain, _) = split_fixture(11)
        for part, index, field, value, error in (
            (1, 1, "giveCarryBefore", 0, "original-cell take/give carry"),
            (1, 1, "takeCarryBefore", .05, "original-cell take/give carry"),
            (1, 1, "id", 999, "original-cell take/give carry"),
            (2, 0, "amountBefore", .51, "survivor amount references"),
            (2, 0, "concentrationBefore", 2., "tracer concentrations"),
            (2, 0, "cell", 5000, "exact split/rejoin graph edit"),
            (0, None, "nodeMassBefore", 999, "weighted node inventory reset"),
            (0, None, "hadAmountRef", 0, "amount reference"),
        ):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, error):
                edited = deepcopy(data)
                target = edited[part] if index is None else edited[part][index]
                target[field] = value
                check_split_transition(*edited)
        with self.assertRaisesRegex(ValueError, "fan chain attachment"):
            check_split_graph(11, data[1], data[2], [dict(chain[0], endKey=2)])
        edit = deepcopy(data)
        for row in edit[1]:
            row["giveCarryBefore"] = 0
        for row in edit[4]:
            row["giveCarryAfter"] = 0
        with self.assertRaisesRegex(ValueError, "nonzero original-cell give carry"):
            check_split_transition(*edit)

    def test_r08_reset_receipt_must_match_removed_mass_and_fresh_insert(self):
        removal, _ = split_fixture(11)
        removal[-1]["speciesMass"][SPECIES] *= 2
        with self.assertRaisesRegex(ValueError, "removed inventory"):
            check_split_transition(*removal)
        rejoin, _ = split_fixture(31)
        node = next(n for n in rejoin[2] if (n["cell"], n["layer"]) == SPLIT_NODE)
        node["concentrationBefore"] = .5
        with self.assertRaisesRegex(ValueError, "no tracer"):
            check_split_transition(*rejoin)

    def test_release_at_original_cell(self):
        cycle = dict(cycle=40, syncTick=430, mapId=2, species=SPECIES, mapAfter=350)
        debt = 4.504956842734019
        port = dict(cell=2355, port=1, giveAfter=255, giveCarryAfter=debt)
        base = 0xa0b0c000
        row = dict(cycle, cell=2355, before=base+255, freed=base+250, after=base+254, repeated=base+254,
                   debt=debt, paid=4, remaining=debt-4, second=0, graphGives=0, pending=0)
        self.assertEqual(check_release(row, cycle, port)["remaining"], debt-4)
        for field in row:
            if field == "mapAfter":
                continue
            invalid = dict(row)
            invalid[field] = "wrong" if field == "species" else row[field] + 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_release(invalid, cycle, port)
        with self.assertRaises(ValueError):
            check_release(dict(row, freed=250), cycle, port)

    def test_retired_grille_joins_hardware_and_original_cell_payment(self):
        cycle = dict(cycle=40, syncTick=430, mapId=0)
        port = dict(cell=2355, id=100, takeCarryAfter=.125)
        release = dict(paid=5, remaining=.75, second=0)
        fields = [40, 430, 0, 100, 2355, 4, 3, 0, 1, 0, 0, .125, 5, .75, 0]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "b10-retired-grille.csv"

            def write(values):
                path.write_text(RETIRED_GRILLE + "\n" + ",".join(map(str, values)) + "\n", encoding="utf-8-sig")

            write(fields)
            seen = check_retired_grille(path, release, cycle, port)
            self.assertEqual((seen["paid"], seen["oldTake"]), (5, .125))
            for index, wrong, problem in ((1, 429, "retirement identity"), (3, 101, "retirement identity"),
                                          (6, 4, "retired from"), (7, 1, "retired from"), (9, 1, "retired from"),
                                          (10, .05, "owns no gives"), (11, 0, "take request"),
                                          (12, 4, "original-cell payment"), (13, 0, "original-cell payment"),
                                          (14, 1, "original-cell payment")):
                bad = fields.copy()
                bad[index] = wrong
                write(bad)
                with self.subTest(index=index), self.assertRaisesRegex(ValueError, problem):
                    check_retired_grille(path, release, cycle, port)

    def test_retired_grille_receipt_scope_preserves_historical_release(self):
        owner = {"b10MapOwner": "FullFan"}
        samples = [{"mapOwner": "FullFan"} for _ in range(40)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "b10-retired-grille.csv"
            self.assertFalse(check_retired_grille_scope(path, "R07Release", {}, {}, [{}] * 40))
            self.assertFalse(check_retired_grille_scope(path, "R07Bridge", owner, owner, samples))
            with self.assertRaisesRegex(ValueError, "receipt is required"):
                check_retired_grille_scope(path, "R07Release", owner, owner, samples)
            path.touch()
            self.assertTrue(check_retired_grille_scope(path, "R07Release", owner, owner, samples))
            with self.assertRaisesRegex(ValueError, "receipt is required"):
                check_retired_grille_scope(path, "R07Release", {}, {}, [{}] * 40)
            with self.assertRaisesRegex(ValueError, "FullFan on every cycle"):
                check_retired_grille_scope(path, "R07Release", owner, {}, samples)
            samples[-1] = {"mapOwner": "OpenFan"}
            with self.assertRaisesRegex(ValueError, "FullFan on every cycle"):
                check_retired_grille_scope(path, "R07Release", owner, owner, samples)

    def test_replacement_receipt_joins_original_debt_and_fresh_graph(self):
        cycle = dict(cycle=40, syncTick=430, mapId=0)
        ports = [dict(cell=cell, id=42658+i, takeCarryAfter=.125) for i, cell in enumerate(PORT_CELLS)]
        release = dict(paid=5, remaining=.75, second=0)
        fields = [40, 430, 0, 42659, 2355, 4, 4, 0, 1, 1, 0, .125, 5, .75, 0, 43000, 1, 0, 0, 42, 1]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "b10-replaced-grille.csv"

            def write(values):
                path.write_text(REPLACED_GRILLE + "\n" + ",".join(map(str, values)) + "\n", encoding="utf-8-sig")

            write(fields)
            seen = check_replaced_grille(path, release, cycle, ports)
            self.assertEqual((seen["grilleId"], seen["newId"], seen["paid"]), (42659, 43000, 5))
            for name, wrong, problem in (("syncTick", 429, "retirement identity"), ("registeredAfter", 3, "successor graph"),
                                         ("spawnedAfter", 1, "successor graph"), ("graphAttached", 0, "successor graph"),
                                         ("oldGives", .01, "owns no gives"), ("oldTake", 0, "take request"),
                                         ("paid", 4, "original-cell payment"), ("repeat", 1, "original-cell payment"),
                                         ("newId", 42659, "fresh grille"), ("newId", 42658, "fresh grille"),
                                         ("newSpawned", 0, "fresh grille"), ("newQ", .01, "old flow"),
                                         ("newTake", .125, "take request"), ("survivingNodes", 41, "42 node"),
                                         ("survivingChains", 2, "one chain")):
                bad = fields.copy()
                bad[REPLACED_GRILLE.split(",").index(name)] = wrong
                write(bad)
                with self.subTest(name=name, wrong=wrong), self.assertRaisesRegex(ValueError, problem):
                    check_replaced_grille(path, release, cycle, ports)
            ports[1]["id"] = fields[3] = 43001
            write(fields)
            with self.assertRaisesRegex(ValueError, "pinned outside grille"):
                check_replaced_grille(path, release, cycle, ports)

    def test_replacement_receipt_and_active_owner_are_required_only_for_explicit_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = root / "result"
            result.mkdir()
            launch, run = root / "launcher.json", result / "run.json"
            replaced, retired = result / "b10-replaced-grille.csv", result / "b10-retired-grille.csv"
            (result / "evidence.json").write_text('{"samples": []}', encoding="utf-8")

            for before, after, has_replaced, has_retired, problem in (
                ("R07Release", "R07Release", True, False, "only for R07Replace"),
                ("R07Replace", "R07Release", True, False, "explicit R07Bridge"),
                ("R07Replace", "R07Replace", False, True, "only for a FullFan R07Release"),
                ("R07Replace", "R07Replace", True, True, "only for a FullFan R07Release"),
                ("R07Replace", "R07Replace", False, False, "only for R07Replace"),
                ("R07Replace", "R07Replace", True, False, "FullFan on every launch"),
            ):
                launch.write_text(json.dumps(dict(b10Delivery=before)), encoding="utf-8")
                run.write_text(json.dumps(dict(b10Delivery=after)), encoding="utf-8")
                for path, present in ((replaced, has_replaced), (retired, has_retired)):
                    if present:
                        path.touch()
                    else:
                        path.unlink(missing_ok=True)
                with self.subTest(before=before, after=after, replaced=has_replaced, retired=has_retired), \
                        self.assertRaisesRegex(ValueError, problem):
                    audit(root)

    def test_rejects_missing_drain_or_duplicate_port(self):
        rows = [dict(cycle=cycle, port=port) for cycle in range(1, 41) for port in range(4)]
        samples = by_cycle(rows)
        self.assertEqual(len(ordered(samples[40], "port", 4)), 4)
        with self.assertRaisesRegex(ValueError, "40-cycle delivery coverage"):
            by_cycle(rows[:-4])
        with self.assertRaisesRegex(ValueError, "missing or duplicate port"):
            ordered(samples[40][:3] + [samples[40][0]], "port", 4)

    def test_actual_readbacks_reconcile_with_hold_and_carry(self):
        audit = audit_drain(*example())
        self.assertEqual(audit["actualTake"], [20, 0, 0, 0])
        self.assertEqual(audit["actualGive"], [0, 19, 0, 0])
        self.assertEqual(audit["mapDelta"], -1)
        self.assertAlmostEqual(audit["giveCarryDelta"] + audit["keyHoldDelta"], 1)
        self.assertGreater(audit["nodeAmountWeightedDiagnosticDelta"], 200)

    def test_saturation_keeps_offer_in_give_carry(self):
        cycle, ports, nodes, chains = example(CAP)
        check_seed(cycle, ports, nodes)
        audit = audit_drain(cycle, ports, nodes, chains)
        self.assertEqual(audit["actualGive"], [0, 0, 0, 0])
        self.assertTrue(audit["receiverSaturated"][1])
        self.assertAlmostEqual(audit["giveCarryDelta"] + audit["keyHoldDelta"], 20)
        self.assertEqual(accepted_delivery([audit])["disposition"], "HOLD_NO_ACTUAL_TAKE_OR_GIVE")
        self.assertEqual(accepted_delivery([audit, audit_drain(*example())])["disposition"],
                         "PASS_SELECTED_R07_BRIDGE_DELIVERY")

    def test_closed_port_can_pay_only_existing_give_carry(self):
        args = example(receiver_port=2, old_outside_carry=1.25)
        audit = audit_drain(*args)
        self.assertEqual(audit["newOffer"][1], 0)
        self.assertEqual(audit["actualGive"][1], 1)
        args[1][2]["open"] = 0
        with self.assertRaisesRegex(ValueError, "closed port produced"):
            audit_drain(*args)

    def test_requested_transfer_cannot_substitute_for_actual_readback(self):
        for row, field, value, expected in (
            (0, "takeAfter", 81, "bridge take/readback"),
            (1, "giveAfter", 18, "bridge give/readback"),
            (0, "takeCarryAfter", .5, "bridge take/readback"),
            (1, "giveCarryAfter", 0, "bridge give/readback"),
            (1, "offered", 19., "mixer outlet offer"),
            (0, "roomAfter", 81, "room readback delta"),
        ):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, expected):
                cycle, ports, nodes, chains = example()
                ports[row][field] = value
                if field == "takeAfter":
                    ports[row]["giveBefore"] = value
                audit_drain(cycle, ports, nodes, chains)

    def test_map_or_node_content_cannot_be_fabricated(self):
        cycle, ports, nodes, chains = example()
        cycle["mapAfter"] += 1
        with self.assertRaisesRegex(ValueError, "whole-map tracer"):
            audit_drain(cycle, ports, nodes, chains)
        cycle["mapAfter"] -= 1
        cycle["nodeMassAfter"] += 1
        with self.assertRaisesRegex(ValueError, "node diagnostic"):
            audit_drain(cycle, ports, nodes, chains)

    def test_carry_and_amount_reference_must_join_across_drains(self):
        cycle, ports, nodes, chains = example()
        prior_ports, prior_nodes = deepcopy(ports), deepcopy(nodes)
        cycle["hadAmountRef"] = 1
        for port in ports:
            port["takeCarryBefore"] = port["takeCarryAfter"]
            port["giveCarryBefore"] = port["giveCarryAfter"]
        for node in nodes:
            node["concentrationBefore"] = node["concentrationAfter"]
            node["amountBefore"] = node["amountAfter"]
        check_continuity(cycle, ports, nodes, chains, prior_ports, prior_nodes, chains)
        ports[1]["giveCarryBefore"] = 0
        with self.assertRaisesRegex(ValueError, "carry continuity"):
            check_continuity(cycle, ports, nodes, chains, prior_ports, prior_nodes, chains)

    def test_key_hold_consumes_rescaled_input(self):
        cycle, ports, nodes, chains = example()
        cycle.update(hadAmountRef=1, nodeMassBefore=360, mapAfter=100)
        first = 20.
        second = (first + HOLD*40)/(1 + HOLD)
        for row, old, current in zip(nodes, (40, 80), (first, second), strict=True):
            row.update(amountBefore=3, concentrationBefore=old, concentrationAfter=current)
        cycle["nodeMassAfter"] = 6*(first + second)
        ports[1].update(offered=second, give=20, giveAfter=20, roomAfter=20,
                        giveCarryAfter=second - 20)
        audited = audit_drain(cycle, ports, nodes, chains)
        self.assertEqual(audited["actualGive"][1], 20)
        self.assertAlmostEqual(audited["keyHoldRemapDelta"], -60e-6)
        cycle["hadAmountRef"] = 0
        with self.assertRaisesRegex(ValueError, "amount-reference remap"):
            audit_drain(cycle, ports, nodes, chains)

    def test_queue_and_synchronization_join_require_exact_port_flow(self):
        cycle, ports, _, _ = example()
        flows = [dict(port=name, z=cell//250, x=cell%250, gameTick=12, standardVolumeFlow=port["q"])
                 for name, cell, port in zip(("inside", "outside", "insideA", "insideB"), PORT_CELLS, ports, strict=True)]
        sample = dict(cycle=1, generation=1, gameTick=12, micTiming=dict(launchTick=6, syncTick=12, sourceElapsedTicks=6),
                      queueDt=1., queueSubsteps=1, queuedQ=[row["q"] for row in ports],
                      ports=[dict(cell=row["cell"], exactQ=row["q"], recordedQ=row["q"]) for row in ports])
        clock = dict(cycle=1, launchTick=6, syncTick=12, elapsedTicks=6, dt=1., pendingDuctGasAfterSync=0)
        join_cycle({"mapId": 2}, cycle, ports, sample, clock, flows)
        sample["queuedQ"][1] = 0
        with self.assertRaisesRegex(ValueError, "exact/Record/Finish"):
            join_cycle({"mapId": 2}, cycle, ports, sample, clock, flows)

    def test_coast_joins_held_four_ports_and_inside_a_closure(self):
        for ordinal in (16, 17, 32, 33, 150):
            launch = ordinal*6
            closed = ordinal in (17, 32)
            ports = [dict(id=ident, cell=cell, open=int(name != "insideA" or not closed), component=0, q=0)
                     for (name, cell), ident in zip(COAST_PORTS.items(), COAST_PORT_IDS, strict=True)]
            cycle = dict(cycle=ordinal, launchTick=launch, syncTick=launch+5, mapId=0, species=SPECIES, dt=.2, substeps=1)
            clock = dict(cycle=ordinal, launchTick=launch, syncTick=launch+5, elapsedTicks=6, dt=.2, pendingDuctGasAfterSync=0)
            sample = dict(cycle=ordinal, generation=ordinal, gameTick=launch+5,
                          micTiming=dict(launchTick=launch, syncTick=launch+5, sourceElapsedTicks=6),
                          queueDt=.2, queueSubsteps=1, queuedQ=[0]*4,
                          ports=[dict(cell=cell, exactQ=0, recordedQ=0) for cell in COAST_PORTS.values()])
            flows = [dict(port=name, z=cell//250, x=cell%250, gameTick=launch+5, standardVolumeFlow=0)
                     for name, cell in COAST_PORTS.items()]
            with self.subTest(ordinal=ordinal):
                join_cycle({"mapId": 0}, cycle, ports, sample, clock, flows, coast=True)
                ports[2]["open"] = int(closed)
                with self.assertRaisesRegex(ValueError, "port identity"):
                    join_cycle({"mapId": 0}, cycle, ports, sample, clock, flows, coast=True)

    def test_coast_graph_retains_exact_device_keys_and_synchronized_signed_chain(self):
        ports = [dict(id=ident, cell=cell, key=1 if name == "outside" else 0)
                 for (name, cell), ident in zip(COAST_PORTS.items(), COAST_PORT_IDS, strict=True)]
        nodes = [dict(cell=port["cell"], layer=2, key=port["key"], chain=-1) for port in ports]
        nodes += [dict(cell=COAST_FAN_NODE[0], layer=2, key=-1, chain=0),
                  dict(cell=COAST_FAN_NODE[0]-1, layer=0, key=0, chain=-1)]
        nodes += [dict(cell=cell, layer=0, key=0, chain=-1) for cell in range(59)]
        chain = dict(chain=0, startKey=0, endKey=1, q=-.03)
        fan = dict(chainStandardFlow=-.03)
        check_coast_graph(ports, nodes, [chain], fan)
        with self.assertRaisesRegex(ValueError, "directed synchronized chain"):
            check_coast_graph(ports, nodes, [{**chain, "q": .03}], fan)
        nodes[4]["cell"] += 2
        with self.assertRaisesRegex(ValueError, "original fan node"):
            check_coast_graph(ports, nodes, [chain], fan)

    def test_coast_reports_closed_carry_payment_without_new_flow(self):
        cycle, ports, nodes, chains = example(receiver_port=2, old_outside_carry=2.25)
        ports[1], ports[2] = ports[2], ports[1]
        for index, (row, cell) in enumerate(zip(ports, COAST_PORTS.values(), strict=True)):
            row.update(port=index, cell=cell)
        record = audit_drain(cycle, ports, nodes, chains)
        closed = coast_port_readbacks(ports, record)[2]
        self.assertEqual((closed["port"], closed["open"], closed["q"], closed["newOffer"], closed["acceptedGive"]),
                         ("insideA", False, 0, 0, 2))
        self.assertEqual(accepted_delivery([record], coast=True)["disposition"], "PASS_SELECTED_COAST_BRIDGE_DELIVERY")
        with self.assertRaisesRegex(ValueError, "actual accepted take and give"):
            accepted_delivery([{**record, "actualGive": [0]*4}], coast=True)

    def test_coast_reports_old_saturation_debt_paid_when_take_frees_space(self):
        saturated = dict(port="outside", cell=2341, open=True, q=-0.13, newOffer=.25, acceptedTake=0,
                         acceptedGive=0, takeBefore=255, giveBefore=255, giveAfter=255,
                         giveCarryBefore=7.5, giveCarryAfter=7.75, receiverSaturated=True)
        partial = dict(saturated, q=.33, newOffer=0, acceptedTake=3, acceptedGive=3, giveBefore=252,
                       giveCarryBefore=7.75, giveCarryAfter=4.75)
        paid = dict(partial, q=.37, acceptedTake=4, acceptedGive=4, giveBefore=251,
                    giveCarryBefore=4.75, giveCarryAfter=.75, receiverSaturated=False)
        records = [dict(cycle=i, ports=[row]) for i, row in enumerate((saturated, partial, paid), start=3)]
        observed = coast_saturation_payments(records)
        self.assertEqual([(p["saturationCycle"], p["paymentCycle"], p["acceptedGive"], p["giveCarryAfter"])
                          for p in observed], [(3, 4, 3, 4.75), (4, 5, 4, .75)])

    def test_coast_does_not_attribute_unsaturated_or_mixed_or_independently_freed_debt(self):
        sat = dict(port="outside", cell=2341, open=True, q=-.13, newOffer=.25, acceptedTake=0, acceptedGive=0,
                   takeBefore=255, giveBefore=255, giveAfter=255, giveCarryBefore=7.5, giveCarryAfter=7.75,
                   receiverSaturated=True)
        payment = dict(sat, q=.33, newOffer=0, acceptedTake=3, acceptedGive=3, giveBefore=252,
                       giveCarryBefore=7.75, giveCarryAfter=4.75)
        mixed = dict(sat, giveCarryBefore=7.75, giveCarryAfter=.75, acceptedGive=8, takeBefore=247,
                     giveBefore=247, receiverSaturated=False)
        for receipts in ((payment,), (sat, dict(payment, newOffer=.25, q=-.1, acceptedTake=0, takeBefore=252)),
                         (sat, dict(payment, acceptedTake=0, takeBefore=252)), (sat, dict(payment, acceptedGive=0)),
                         (sat, dict(payment, cell=4829)), (sat, mixed, dict(payment, giveCarryBefore=.75))):
            with self.subTest(receipts=receipts):
                self.assertEqual(coast_saturation_payments([dict(cycle=i, ports=[p])
                                                            for i, p in enumerate(receipts, 1)]), [])

    def test_coast_requires_dedicated_scope_and_all_150_drains(self):
        rows = [dict(cycle=cycle) for cycle in COAST_ROUNDS]
        self.assertEqual(len(by_cycle(rows, COAST_ROUNDS)), 150)
        with self.assertRaisesRegex(ValueError, "150-cycle delivery coverage"):
            by_cycle(rows[:-1], COAST_ROUNDS)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, "dedicated --coast"):
                audit(root, coast=True, split=True)

    def test_coast_checkpoint_requires_both_capture_markers_and_explicit_scope(self):
        marker = dict(b10Delivery="CoastCheckpoint", b10Save="Capture")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = root / "result"
            result.mkdir()
            (result / "evidence.json").write_text('{"samples": []}', encoding="utf-8")
            (root / "launcher.json").write_text(json.dumps(marker), encoding="utf-8")
            for run in (dict(marker, b10Save="Restore"), dict(marker, b10Delivery="CoastBridge"), marker):
                (result / "run.json").write_text(json.dumps(run), encoding="utf-8")
                with self.subTest(run=run):
                    with self.assertRaisesRegex(ValueError, "requires --coast"):
                        audit(root, delivery_checkpoint=True)
                    with self.assertRaisesRegex(ValueError, "exact launcher/run Capture markers"):
                        audit(root, coast=True)
                    if run != marker:
                        with self.assertRaisesRegex(ValueError, "exact launcher/run Capture markers"):
                            audit(root, coast=True, delivery_checkpoint=True)
            with patch("inspect_b10_coast.inspect", side_effect=ValueError("coast validator called")) as inspect_coast:
                with self.assertRaisesRegex(ValueError, "coast validator called"):
                    audit(root, coast=True, delivery_checkpoint=True)
                inspect_coast.assert_called_once_with(root, map_owner=True, interval_gate=True, delivery_checkpoint=True)

    def test_coast_checkpoint_cli_skips_r07_checkpoint_verification(self):
        argv = ["audit_b10_bounded_delivery.py", "capture", "--coast", "--delivery-checkpoint"]
        with (patch("sys.argv", argv), patch("builtins.print"),
              patch("audit_b10_bounded_delivery.audit", return_value={}) as audit_call,
              patch("audit_b10_bounded_delivery.checkpoint") as older_checkpoint):
            main()
        audit_call.assert_called_once_with(Path("capture"), split=False, inflight_grille=False, coast=True,
                                           delivery_checkpoint=True)
        older_checkpoint.assert_not_called()

    def test_inflight_edit_joins_old_sample_and_next_launch(self):
        cycles = [dict(cycle=i, launchTick=i*12, syncTick=i*12+9) for i in range(1, 41)]
        ports = {i: [dict(port=index, id=index+10, cell=cell, open=1, q=.2)
                     for index, cell in enumerate(PORT_CELLS)] for i in range(1, 41)}
        for i in range(11, 31):
            ports[i][1].update(open=0, q=0)
        csv = INFLIGHT_GRILLE + "\n10,120,11,2355,1,0,1\n30,360,11,2355,0,1,1\n"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "b10-inflight-grille.csv"
            path.write_text(csv, encoding="utf-8-sig")
            witness = read_rows(path, INFLIGHT_GRILLE, INFLIGHT_GRILLE.replace(",", " "))
        edits = check_inflight_grille(witness, cycles, ports)
        self.assertEqual([(row["sampledQ"], row["followingCycle"], row["followingQ"]) for row in edits],
                         [(.2, 11, 0), (0, 31, .2)])
        for change, message in ((dict(launchTick=129), "actual launch tick"), (dict(incomplete=0), "live worker"),
                                (dict(grilleId=12), "grille ID"), (dict(port=1), "linear cell"),
                                (dict(liveOpen=1), "next launch")):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                check_inflight_grille([{**witness[0], **change}, witness[1]], cycles, ports)
        with self.assertRaisesRegex(ValueError, "each sampled cycle"):
            check_inflight_grille(witness[::-1], cycles, ports)
        ports[30][1]["q"] = .00001
        with self.assertRaisesRegex(ValueError, "exact zero flow"):
            check_inflight_grille(witness, cycles, ports)
        ports[30][1]["q"] = 0
        ports[31][1]["open"] = 0
        with self.assertRaisesRegex(ValueError, "next launch"):
            check_inflight_grille(witness, cycles, ports)

    def test_inflight_receipt_and_fullfan_scope_are_explicit(self):
        owner = {"b10MapOwner": "FullFan"}
        samples = [{"mapOwner": "FullFan"} for _ in range(40)]
        check_full_fan_owner(owner, owner, samples, scope="in-flight grille")
        for launch, run, work in (({}, owner, samples), (owner, {}, samples), (owner, owner, samples[:-1])):
            with self.assertRaisesRegex(ValueError, "FullFan on every cycle"):
                check_full_fan_owner(launch, run, work, scope="in-flight grille")
        samples[9] = {"mapOwner": "OpenFan"}
        with self.assertRaisesRegex(ValueError, "FullFan on every cycle"):
            check_full_fan_owner(owner, owner, samples, scope="in-flight grille")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, "non-split R07Bridge"):
                audit(root, split=True, inflight_grille=True)
            with self.assertRaisesRegex(ValueError, "explicit --inflight-grille"):
                audit(root, inflight_grille=True)
            (root / "result").mkdir()
            (root / "result/b10-inflight-grille.csv").touch()
            with self.assertRaisesRegex(ValueError, "explicit --inflight-grille"):
                audit(root)


if __name__ == "__main__":
    unittest.main()
