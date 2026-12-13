from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import audit_b10_coast_sources as audit


class CoastSourceTests(unittest.TestCase):
    def test_battery_requires_both_explicit_flags(self):
        for map_owner, interval_gate in ((False, False), (True, False), (False, True)):
            with self.subTest(map_owner=map_owner, interval_gate=interval_gate):
                with self.assertRaisesRegex(ValueError, "requires --map-owner and --interval-gate"):
                    audit.inspect(Path("unused"), map_owner=map_owner, interval_gate=interval_gate, battery=True)

    def test_source_audit_rejects_wrong_battery_identity(self):
        held = {"b10MapOwner": "EndpointFan", "b10MicIntervalGate": True}
        for marker in (False, 1, None):
            with self.subTest(marker=marker):
                launch = dict(held, b10Battery=True)
                run = dict(held, micFrameTicks=[1], b10Battery=marker)
                with patch.object(audit, "obj", side_effect=(launch, run, {})):
                    with self.assertRaisesRegex(ValueError, "explicit battery launcher/run markers"):
                        audit.inspect(Path("unused"), map_owner=True, interval_gate=True, battery=True)
        with patch.object(audit, "obj", side_effect=({"b10Battery": True}, {}, {})):
            with self.assertRaisesRegex(ValueError, "explicit battery launcher/run markers"):
                audit.inspect(Path("unused"))

    def test_each_mode_requires_its_own_terminal_set_and_grille_commands(self):
        expected_battery = (1, 35, 49, 50, 51, 55, 60, 61, 70, 96, 100, 140, 150)
        expected_coast = (1, 8, 9, 16, 17, 32, 33, 40, 41, 80, 130, 140, 150)
        zero = [0.] * 9
        direct = dict(numericalSchedule="BoundedInterior", coarseGroups=[[4]], paPerUnit=12, width=3,
                      alpha=[.0003] * 9, x=zero, z=zero, pressure=zero, rhs=zero, pn=zero)
        work = [{"cycle": i} for i in range(1, 151)]
        for battery, selected, foreign_cycle in ((True, expected_battery, 17), (False, expected_coast, 35)):
            with self.subTest(battery=battery), TemporaryDirectory() as tmp:
                result = Path(tmp)
                for cycle in selected:
                    (result / f"b10-direct-terminal-{cycle:04d}.json").touch()
                captures = {(cycle, 4): {"afterProjection": {"gaugePa": 0}, "rhs": {"gaugePa": 0, "aux0": 0}}
                            for cycle in selected}
                terminal_receipt = dict(projectedCoarseGroups=[{}], independentReference={"regions": {"bathroom": {}}})
                with (patch.object(audit, "obj", return_value=direct),
                      patch.object(audit, "terminal", return_value=terminal_receipt) as terminal,
                      patch.object(audit, "sealed_balance", return_value={"residualPa": 0})):
                    _, proof = audit.sampled_terminals(result, None, work, None, [4], captures, battery=battery)
                    self.assertEqual(tuple(proof), selected)
                    self.assertEqual([(call.args[1]["cycle"], call.args[3]) for call in terminal.call_args_list],
                                     [(cycle, battery or not 17 <= cycle <= 32) for cycle in selected])
                (result / f"b10-direct-terminal-{foreign_cycle:04d}.json").touch()
                with self.assertRaisesRegex(ValueError, "bathroom terminal coverage"):
                    audit.sampled_terminals(result, None, work, None, [4], captures, battery=battery)
