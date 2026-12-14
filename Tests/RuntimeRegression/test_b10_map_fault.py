from pathlib import Path
import tempfile
import unittest

from inspect_b10_map_fault import FAULTS, PORTS, verify_fault_rows, verify_ordinary


def receipts(fault):
    nominal = dict(launchTick=6, dt=.2, substeps=1, nodeMassBefore=0, nodeMassAfter=9.5)
    ports = [dict(port=i, id=41 + i, cell=cell, q=q, portAbs=90000 + i, roomAfter=smoke, take=take, give=give,
                  takeCarryAfter=.5 if i == 0 else 0, giveCarryAfter=.75 if i == 1 else 0)
             for i, (cell, q, smoke, take, give) in enumerate(zip(
                 PORTS.values(), (1, -1, .5, -.5), (95, 255, 0, 1), (5, 0, 0, 0), (0, 0, 0, 1), strict=True))]
    queue = fault == "AfterQueue"
    witness = []
    for phase in ("before", "after"):
        for port in ports:
            smoke = 0 if queue else port["roomAfter"]
            witness.append(dict(phase=phase, cycle=1, launchTick=6, port=port["port"], id=port["id"], cell=port["cell"],
                                q=port["q"], portAbs=port["portAbs"], dt=nominal["dt"], substeps=nominal["substeps"],
                                packed=256 | smoke, smoke=smoke, pending=int(queue), priorAmount=int(queue),
                                installed=int(not queue), drained=int(not queue), take=0 if queue else port["take"],
                                give=0 if queue else port["give"], takeCarry=0 if queue else port["takeCarryAfter"],
                                giveCarry=0 if queue else port["giveCarryAfter"], nodeMass=0 if queue else nominal["nodeMassAfter"]))
    return witness, nominal, ports


class MapFaultTests(unittest.TestCase):
    def test_each_fault_preserves_its_transport_boundary(self):
        for fault in FAULTS:
            with self.subTest(fault=fault):
                witness, nominal, ports = receipts(fault)
                retained = verify_fault_rows(witness, nominal, ports, fault)
                self.assertEqual(sum(row["take"] for row in retained), 0 if fault == "AfterQueue" else 5)
                self.assertEqual(sum(row["give"] for row in retained), 0 if fault == "AfterQueue" else 1)

    def test_reentry_rejects_changes_to_other_packed_bytes(self):
        witness, nominal, ports = receipts("AfterDrain")
        witness[4]["packed"] += 256
        with self.assertRaisesRegex(ValueError, "reentry modified"):
            verify_fault_rows(witness, nominal, ports, "AfterDrain")

    def test_equal_snapshots_cannot_hide_wrong_payload_or_transfer(self):
        for fault, change, message in (
            ("AfterQueue", {"pending": 0}, "payload and drain"),
            ("AfterQueue", {"take": 1}, "transfer observations"),
            ("AfterDrain", {"priorAmount": 1}, "payload and drain"),
            ("AfterDrain", {"giveCarry": .25}, "transfer observations"),
            ("AfterDrain", {"q": 0}, "payload and drain"),
            ("AfterDrain", {"packed": 0}, "packed smoke readback"),
        ):
            with self.subTest(fault=fault, change=change):
                witness, nominal, ports = receipts(fault)
                for i in (0, 4):
                    witness[i].update(change)
                with self.assertRaisesRegex(ValueError, message):
                    verify_fault_rows(witness, nominal, ports, fault)

    def test_aborted_window_rejects_any_published_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fields = dict(schema="ao.b10.ordinary-fault.v1", fault="AfterQueue", ordinaryScheduler="True", paced="False",
                          settled="True", paused="True", saveEntryRejected="True", reentryBlocked="True",
                          workerCause="True", completedSteps="0", observedSteps="0", launchTick="6", lastSyncTick="-1",
                          pendingGas="True", localTask="Faulted", patchTask="null", gasTask="RanToCompletion")
            failure = root / "failure.txt"
            failure.write_text("stage=ordinary_collection\nSystem.InvalidOperationException: B10 cycle fault: AfterQueue\n",
                               encoding="utf-8")
            receipt = root / "b10-ordinary-fault.txt"
            run = dict(startTick=6, endTick=43)
            receipt.write_text("\n".join(f"{k}={v}" for k, v in fields.items()), encoding="utf-8")
            self.assertEqual(verify_ordinary(root, run, "AfterQueue"), fields)
            fields.update(completedSteps="1", observedSteps="1", lastSyncTick="43")
            receipt.write_text("\n".join(f"{k}={v}" for k, v in fields.items()), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "completedSteps"):
                verify_ordinary(root, run, "AfterQueue")


if __name__ == "__main__":
    unittest.main()
