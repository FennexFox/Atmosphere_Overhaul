import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import audit_b10_coast_sources as audit


class CoastSourceTests(unittest.TestCase):
    def test_delivery_modes_join_source_audit_validation_with_optional_disjoint(self):
        root = Path("unused")
        for checkpoint in (False, True):
            held = {"b10Delivery": "CoastCheckpoint" if checkpoint else "CoastBridge",
                    "b10MapOwner": "EndpointFan", "b10MicIntervalGate": True}
            if checkpoint:
                held["b10Save"] = "Capture"
            run = dict(held, micFrameTicks=[1000])
            mode = dict(delivery=not checkpoint, delivery_checkpoint=checkpoint)
            for disjoint in (False, True):
                with self.subTest(disjoint=disjoint, checkpoint=checkpoint):
                    with patch.object(audit, "obj", side_effect=(held, run, {})):
                        with self.assertRaisesRegex(ValueError, "require explicit --delivery"):
                            audit.inspect(root, map_owner=True, interval_gate=True, disjoint=disjoint)
                    with (patch.object(audit, "obj", side_effect=(held, run, {})),
                          patch.object(audit, "validate_request", side_effect=ValueError("validated request")) as validate):
                        with self.assertRaisesRegex(ValueError, "validated request"):
                            audit.inspect(root, map_owner=True, interval_gate=True, disjoint=disjoint, **mode)
                        validate.assert_called_once_with(root, held, run, {}, map_owner=True, interval_gate=True,
                                                         battery=False, **mode)

    def test_disjoint_requires_nonbattery_map_owner(self):
        for map_owner, interval_gate, battery in ((False, False, False), (True, False, True),
                                                 (False, True, False), (True, True, True)):
            with self.subTest(map_owner=map_owner, interval_gate=interval_gate, battery=battery):
                with self.assertRaisesRegex(ValueError, "disjoint source audit requires"):
                    audit.inspect(Path("unused"), map_owner=map_owner, interval_gate=interval_gate,
                                  battery=battery, disjoint=True)

    def test_ordinary_disjoint_preserves_request_and_clock_identity(self):
        root = Path("unused")
        launch, run, trace = {"b10MapOwner": "EndpointFan"}, {}, {"samples": []}
        fixture = SimpleNamespace(regions={"disjoint": range(24)})
        with (patch.object(audit, "obj", side_effect=(launch, run, trace)),
              patch.object(audit, "validate_request", return_value=fixture) as request,
              patch.object(audit, "check_owner", return_value="EndpointFan"),
              patch.object(audit, "coast_clocks", side_effect=ValueError("ordinary clock")) as clocks):
            with self.assertRaisesRegex(ValueError, "ordinary clock"):
                audit.inspect(root, map_owner=True, disjoint=True)
            request.assert_called_once_with(root, launch, run, trace, map_owner=True, interval_gate=False,
                                            battery=False, delivery=False, delivery_checkpoint=False)
            clocks.assert_called_once_with(root / "result", run, [], interval_gate=False, owner="EndpointFan")

    def test_disjoint_stages_require_distinct_file_and_exact_scope(self):
        cells = set(range(4, 28))
        clocks = [SimpleNamespace(launch_tick=6)]
        good = [[1, 6, stage, "disjoint", cell, 1, *([0] * (len(audit.FIELDS) - 1))]
                for cell in sorted(cells) for stage in audit.STAGES]
        variants = [
            (("wrong", *audit.SOURCE_HEADER[1:]), good, "header"),
            (audit.SOURCE_HEADER, [good[0] + [0], *good[1:]], "row width"),
            (audit.SOURCE_HEADER, [[1, 6, audit.STAGES[0], "bathroom", *good[0][4:]], *good[1:]], "row identity"),
            (audit.SOURCE_HEADER, [[1, 7, *good[0][2:]], *good[1:]], "row identity"),
            (audit.SOURCE_HEADER, [[*good[0][:4], 28, *good[0][5:]], *good[1:]], "row identity"),
            (audit.SOURCE_HEADER, [good[1], good[0], *good[2:]], "stage order"),
            (audit.SOURCE_HEADER, good[:-1], "stage coverage"),
        ]
        with TemporaryDirectory() as tmp, patch.object(audit, "CYCLES", 1):
            result = Path(tmp)
            (result / "b10-source-stages.csv").touch()
            with self.assertRaisesRegex(ValueError, "missing disjoint source stages"):
                audit.region_stages(result, clocks, cells, region="disjoint")
            path = result / "b10-disjoint-stages.csv"
            for header, records, reason in [*variants, (audit.SOURCE_HEADER, good, None)]:
                with self.subTest(reason=reason):
                    with path.open("w", encoding="utf-8", newline="") as stream:
                        writer = csv.writer(stream)
                        writer.writerow(header)
                        writer.writerows(records)
                    if reason:
                        with self.assertRaisesRegex(ValueError, reason):
                            audit.region_stages(result, clocks, cells, region="disjoint")
                    else:
                        actual = audit.region_stages(result, clocks, cells, region="disjoint")
                        self.assertEqual(set(actual), {(1, cell) for cell in cells})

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

    def test_disjoint_terminal_joins_regional_reference_balance_and_source_rows(self):
        zero = [0.] * 9
        direct = dict(numericalSchedule="BoundedInterior", paPerUnit=12, width=3,
                      alpha=[.0003] * 9, x=zero, z=zero, pressure=zero, rhs=zero, pn=zero)
        captures = {(1, 4): {"afterProjection": {"gaugePa": 0}, "rhs": {"gaugePa": 0, "aux0": 0}}}
        terminal_receipt = dict(groups={"disjointBalance": {"residualPa": 0}},
                                independentReference={"regions": {"disjoint": {"cells": 1}}})
        with TemporaryDirectory() as tmp, patch.object(audit, "SELECTED", (1,)):
            result = Path(tmp)
            (result / "b10-direct-terminal-0001.json").touch()
            with (patch.object(audit, "obj", return_value=direct),
                  patch.object(audit, "terminal", return_value=terminal_receipt)):
                def sample():
                    return audit.sampled_terminals(result, None, [{"cycle": 1}], None, [4], captures,
                                                   region="disjoint")
                _, proof = sample()
                self.assertEqual(proof[1], {"reference": {"cells": 1}, "residualPa": 0, "gaugeConversionPa": 0})
                terminal_receipt["independentReference"]["regions"]["disjoint"] = {"cells": 2}
                with self.assertRaisesRegex(ValueError, "missing disjoint reference cells"):
                    sample()
                terminal_receipt["independentReference"]["regions"]["disjoint"] = {"cells": 1}
                captures[1, 4]["rhs"]["aux0"] = .1
                with self.assertRaisesRegex(ValueError, "disjoint terminal RHS and stored pressure"):
                    sample()
