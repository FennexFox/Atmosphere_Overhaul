import unittest
from copy import deepcopy

from audit_b10_bounded_delivery import (
    CAP, HOLD, PORT_CELLS, SPECIES, accepted_delivery, audit_drain, check_continuity, check_seed, join_cycle,
    by_cycle, ordered, check_release,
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


class BoundedDeliveryAudit(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
