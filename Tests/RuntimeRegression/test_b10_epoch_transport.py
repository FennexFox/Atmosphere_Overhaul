import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

from inspect_b10_epoch_transport import PROJECTION_PREFIX, PROJECTION_SHA, REGIONS
from inspect_b10_epoch_transport import canonical_projection, verify_authorization, verify_record, verify_trajectory


MID = "f715d9a5-3949-4a48-b3d1-a625505c6790"


def prefix_text(value):
    encoded = value.encode("utf-8")
    return bytes([len(encoded)]) + encoded


class EpochTransportTests(unittest.TestCase):
    def test_projection_digest_keeps_both_magic_values_and_version(self):
        prefix = struct.pack("<III", *PROJECTION_PREFIX)
        suffix = b"record data"
        expected = hashlib.sha256(prefix + suffix).hexdigest()
        one = prefix + prefix_text(MID) + prefix_text("one") + suffix
        two = prefix + prefix_text(MID.upper()) + prefix_text("second-run") + suffix
        self.assertEqual(canonical_projection(one, "one", MID), expected)
        self.assertEqual(canonical_projection(two, "second-run", MID), expected)
        with self.assertRaisesRegex(ValueError, "projection identity"):
            canonical_projection(two, "one", MID)
        with self.assertRaisesRegex(ValueError, "projection wire"):
            canonical_projection(one[:4] + b"ZZZZ" + one[8:], "one", MID)

    def test_new_request_rejects_old_authorization_or_digest(self):
        auth = dict(schema="ao.b10-epoch-transport-authorized.v1", runId="one", assemblyMvid=MID,
                    solver="RhsOnly", projectionSha256=PROJECTION_SHA, sweeps=24, transportAuthorized=True)
        verify_authorization(auth, "one", MID)
        with self.assertRaisesRegex(ValueError, "schema"):
            verify_authorization({**auth, "schema": "ao.b03b-transport-authorized.v1"}, "one", MID)
        with self.assertRaisesRegex(ValueError, "projectionSha256"):
            verify_authorization({**auth, "projectionSha256": "0" * 64}, "one", MID)
        with self.assertRaisesRegex(ValueError, "authorization identity"):
            verify_authorization({**auth, "transportAuthorized": 1}, "one", MID)

    def test_terminal_record_pressure_and_signed_exact_values(self):
        pressure = [0.0] * 2586
        pressure[2578], pressure[2585] = .125, -.125
        record = dict(portCells=[2578, 2585], portIds=[100, 101], open=[1, 1], components=[0, 0], order=[0, 1],
                      counts=[2], starts=[0], offsets=[0], pressure=pressure, recordedPressure=[.125, -.125],
                      fPerQ=.101325, recordedFlow=[.001, -.001], exactFlow=[.001, -.001])
        verify_record(record)
        with self.assertRaisesRegex(ValueError, "records both ordered"):
            verify_record({**record, "recordedPressure": [-.125, .125]})
        with self.assertRaisesRegex(ValueError, "signed Record"):
            verify_record({**record, "recordedFlow": [-.001, .001], "exactFlow": [-.001, .001]})

    def test_region_above_50_is_diagnostic_and_sorted_q_cannot_hide_a_swap(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = Path(tmp)
            trajectory = ["cycle,gameTick,region,cells,meanGaugePa,minGaugePa,maxGaugePa,minTempC,maxTempC,maxWindMps"]
            for cycle, tick in ((0, 1), (1, 10)):
                for region, cells in REGIONS.items():
                    wind = 80 if cycle and region == "corridor" else 0
                    trajectory.append(f"{cycle},{tick},{region},{cells},0,-1,1,20,21,{wind}")
            (result / "trajectory.csv").write_text("\n".join(trajectory), encoding="utf-8")
            flows = ("cycle,gameTick,port,x,z,standardVolumeFlow\n"
                     "0,1,inside,78,10,0\n0,1,outside,85,10,0\n"
                     "1,10,inside,78,10,{inside}\n1,10,outside,85,10,{outside}\n")
            path = result / "flows.csv"
            path.write_text(flows.format(inside=.007, outside=-.007), encoding="utf-8")
            run = dict(armTick=1, endTick=10)
            final = dict(maxWindMps=82, windCapMps=120)
            observed = verify_trajectory(result, run, [.007, -.007], final)
            self.assertTrue(observed["corridor"]["legacyWindGuardExceeded"])
            self.assertFalse(observed["ductRoom"]["legacyWindGuardExceeded"])
            path.write_text(flows.format(inside=-.007, outside=.007), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exact signed synchronized flow"):
                verify_trajectory(result, run, [.007, -.007], final)


if __name__ == "__main__":
    unittest.main()
