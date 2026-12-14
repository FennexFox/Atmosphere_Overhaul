"""Controls for the single ordinary-cycle resume auditor."""
import math
import unittest

from audit_b10_resume import PORT_CELLS, verify_command, verify_launch, verify_ledger, verify_ports, verify_receipt


MVID = "5d875895-3083-469e-b1a0-8eb235cdf4a5"
HISTORY = dict(tick=377, mapId=0, fanId=42662, fanSpin=0.9816843622029628, grilleIds=[42658, 42659, 42660, 42661],
               tracerTakeRequests=(0.6002278343351621, 0.955555037741032, 0., 0.013595203458175179))


def receipt(speed=1):
    dt = 0.20000000298023224
    spin = HISTORY["fanSpin"]
    return dict(schema="ao.b10.resume.v1", tick=377, launch=378, sync=380, steps=1, represented=6, sweeps=24,
                mapOwner="OpenFan", observer=0, pending=0, speed=speed, spinBefore=spin,
                spinAfter=spin + (speed - spin) * (1 - math.exp(-dt / 2)), dt=dt)


def key_values(fields):
    return "\n".join(f"{k}={v}" for k, v in fields.items()) + "\n"


def port_data():
    carries = (0.6411791674624598, 6.504956843118154, 0.2729475650242856, 0.5809164243951833)
    terminal, ports = [], []
    for i, (ident, cell, take, give) in enumerate(
        zip(HISTORY["grilleIds"], PORT_CELLS, HISTORY["tracerTakeRequests"], carries, strict=True)
    ):
        identity = dict(port=i, id=ident, cell=cell)
        terminal.append(dict(**identity, takeCarryAfter=take, giveCarryAfter=give))
        ports.append(dict(**identity, before=0x12345680, after=0x12345681, takeBefore=take,
                          giveBefore=give - (5 if i == 1 else 0), takeAfter=1. if i == 1 else 0.,
                          giveAfter=0. if i == 2 else give, q=0.25 if i == 1 else -0.01))
    return ports, terminal, dict(cell=PORT_CELLS[1], debt=carries[1], paid=5, remaining=carries[1] - 5)


def ledger_line(ports, other=False):
    records = {(p["cell"], "AO_BlindSmoke"): p["giveAfter"] for p in ports if p["giveAfter"] > 0}
    if other:
        records[(PORT_CELLS[2], "AO_RotStink")] = 0.1
    return "|".join([f"1:0:250:250:{len(records)}",
                     *(f"{cell}:{species}:{amount}" for (cell, species), amount in sorted(records.items()))]) + "\n"


class ResumeTests(unittest.TestCase):
    def test_explicit_resume_and_same_loaded_binary(self):
        capture, restore = dict(assemblyMvid=MVID), dict(assemblyMvid=MVID, b10Resume=1)
        verify_launch(capture, restore, MVID, MVID)
        for value in (True, "1", 1., 0, None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "numeric b10Resume"):
                verify_launch(capture, {**restore, "b10Resume": value}, MVID, MVID)
        with self.assertRaisesRegex(ValueError, "loaded assembly identity"):
            verify_launch(capture, restore, MVID, "00000000-0000-0000-0000-000000000000")

    def test_one_ordinary_step_and_spin_for_both_commands(self):
        for speed in (0, 1):
            resume = verify_receipt(key_values(receipt(speed)), HISTORY)
            self.assertEqual((resume["launch"], resume["sync"], resume["speed"]), (378, 380, speed))
        raw = receipt()
        for key, value, error in (("launch", 384, "ordinary interval"), ("sync", 378, "synchronization"),
                                  ("sync", 498, "synchronization"), ("steps", 2, "ordinary resumed cycle"),
                                  ("sweeps", 7, "ordinary resumed cycle"), ("represented", 12, "ordinary resumed cycle"),
                                  ("pending", 1, "ordinary resumed cycle"), ("observer", 1, "ordinary resumed cycle"),
                                  ("mapOwner", "Legacy", "ordinary resumed cycle"), ("tick", 378, "ordinary resumed cycle"),
                                  ("spinBefore", 0, "restored spin"), ("dt", .4, "restored spin"),
                                  ("spinAfter", 0.99, "one-step fan spin"), ("spinAfter", float("nan"), "restored spin")):
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, error):
                verify_receipt(key_values({**raw, key: value}), HISTORY)
        text = key_values(raw)
        for invalid in (text + "extra=0\n", text.replace("observer=0", "pending=0"), text.replace("sweeps=24", "sweeps")):
            with self.assertRaisesRegex(ValueError, "row shape|unique fields"):
                verify_receipt(invalid, HISTORY)

    def test_target_and_power_match_the_same_launch_and_fan(self):
        command = dict(launch=378, fanId=HISTORY["fanId"], powerOn=True, switchOn=True, target=1)
        resume = verify_receipt(key_values(receipt()), HISTORY)
        self.assertEqual(verify_command(key_values(command), resume, HISTORY)["target"], 1)
        for key, value, error in (("powerOn", False, "command, power"), ("switchOn", False, "command, power"),
                                  ("target", 0, "command, power"), ("launch", 384, "launch tick"),
                                  ("fanId", 0, "fan identity")):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, error):
                verify_command(key_values({**command, key: value}), resume, HISTORY)
        stopped = verify_receipt(key_values(receipt(0)), HISTORY)
        self.assertEqual(verify_command(key_values({**command, "powerOn": False, "target": 0}), stopped, HISTORY)
                         ["target"], 0)

    def test_packed_readbacks_and_paid_carry_join(self):
        ports, terminal, paid = port_data()
        result = verify_ports(ports[::-1], terminal, paid, HISTORY)
        self.assertEqual((result[1]["smokeByteBefore"], result[1]["smokeByteAfter"]), (128, 129))
        self.assertEqual(result[1]["giveBefore"], paid["remaining"])
        for key, value, error in (("id", 1, "grille IDs"), ("cell", 1, "grille IDs"),
                                  ("takeBefore", .25, "before-drain carry"), ("giveBefore", paid["debt"], "before-drain carry"),
                                  ("takeAfter", 1.01, "carry bounds"), ("giveAfter", -1, "carry bounds"),
                                  ("before", -1, "packed readback"), ("after", 0x100000000, "packed readback"),
                                  ("after", 0x12345781, "sibling bytes"), ("q", -4.1, "flow bound")):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, error):
                verify_ports([ports[0], {**ports[1], key: value}, *ports[2:]], terminal, paid, HISTORY)
        with self.assertRaisesRegex(ValueError, "no nonzero"):
            verify_ports([{**p, "q": 0.} for p in ports], terminal, paid, HISTORY)
        with self.assertRaisesRegex(ValueError, "payment adjustment"):
            verify_ports(ports, terminal, {**paid, "remaining": paid["debt"]}, HISTORY)

    def test_recollected_ledger_preserves_smoke_debts_and_owner(self):
        ports, _, _ = port_data()
        text = ledger_line(ports, other=True)
        self.assertEqual(len(verify_ledger(text, ports, HISTORY)), 4)
        header, *rows = text.strip().split("|")
        for payload, error in (
            (text + text, "single line"),
            (text.replace("1:0:250:", "1:1:250:"), "owner and count"),
            ("|".join([header, *reversed(rows)]), "order"),
            ("|".join([header, rows[0], rows[0], *rows[2:]]), "duplicate"),
            (text.replace("2346:", "2347:"), "original cell"),
            (text.replace("AO_BlindSmoke", "AO_Other"), "smoke obligations"),
            (text.replace("0.6411791674624598", "0.641"), "smoke obligations"),
            (text.replace("0.6411791674624598", "1e999"), "finite positive"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                verify_ledger(payload, ports, HISTORY)


if __name__ == "__main__":
    unittest.main()
