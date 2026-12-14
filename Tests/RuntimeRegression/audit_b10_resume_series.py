"""Audit ordinary post-checkpoint service after the coast or powered R07 drain."""

import argparse
import json
import math
from pathlib import Path
import statistics
from types import SimpleNamespace

from audit_b10_bounded_delivery import PORT_CELLS as R07_CELLS, check_full_fan_owner, read_rows
from audit_b10_coast_checkpoint import DELIVERY_MODE, PORTS, verify_smoke_ledger
from audit_b10_partial import audit as audit_partial
from audit_b10_resume import PORT_SCHEMA, verify_ledger, verify_receipt
from inspect_b10_cycle_fault import need, obj, read

HEADER = ("step,launch,sync,elapsed,represented,pending,frequency,start,workerStart,workerEnd,finish,bytes,"
          "sweeps,dt,sourceLast,sourceTicks,q0,q1,q2,q3,g0,g1,g2,g3")
INTEGERS = ("step launch sync elapsed represented pending frequency start workerStart workerEnd finish bytes "
            "sweeps sourceLast sourceTicks")
CELLS = tuple(PORTS.values())


def verify_clocks(rows, *, anchor=900, tick=901):
    need(len(rows) == 40, "exactly 40 rows")
    launch, sync, finish = anchor, tick, 0
    for i, row in enumerate(rows, 1):
        need(row["step"] == i, "step order")
        need(row["represented"] == 6 and row["sweeps"] == 24 and
             math.isclose(row["dt"], .2, abs_tol=1e-8), "nominal work")
        need(row["launch"] >= sync and row["launch"] < row["sync"] <= tick + 960, "serial dispatch ticks")
        need(row["elapsed"] == row["launch"] - launch > 0, "elapsed since prior launch")
        need(row["sourceLast"] == row["launch"] and row["sourceTicks"] == row["launch"] -
             (tick if i == 1 else launch), "trial source tick accounting")
        need(row["pending"] in (0, 1) and (row["launch"] % 6 == 0 or row["pending"]), "dispatch slot")
        need(row["frequency"] == rows[0]["frequency"] > 0 and row["bytes"] >= 0, "worker counters")
        need(row["start"] > 0 and finish <= row["start"] <= row["workerStart"] <
             row["workerEnd"] <= row["finish"], "serial wall clocks")
        need(all(row[f"g{j}"] >= 0 for j in range(4)), "negative credit")
        launch, sync, finish = row["launch"], row["sync"], row["finish"]


def verify_first_ports(ports, row, cells):
    need(len(ports) == 4 and all((p["port"], p["cell"], p["q"], p["giveAfter"]) ==
         (i, cells[i], row[f"q{i}"], row[f"g{i}"]) for i, p in enumerate(ports)), "first port join")


def verify_carries(root, rows):
    ports = read_rows(root / "result/b10-resumed-ports.csv", PORT_SCHEMA, "port id cell before after")
    verify_first_ports(ports, rows[0], CELLS)
    owner = SimpleNamespace(map_id=0, width=250, height=250, grilles=list(enumerate(CELLS)))
    for label, row in (("resumed", rows[0]), ("series", rows[-1])):
        expected = {cell: row[f"g{i}"] for i, cell in enumerate(CELLS) if row[f"g{i}"] > 0}
        verify_smoke_ledger(read(root / f"b10-{label}-ledger.txt").rstrip("\r\n"), owner, expected, label)


def summary(values):
    return dict(median=statistics.median(values), p95=sorted(values)[math.ceil(.95 * len(values))-1], max=max(values))


def window(rows, prior_sync):
    scale = 1000 / rows[0]["frequency"]
    span = (rows[-1]["finish"] - rows[0]["start"]) * scale / 1000
    syncs = [prior_sync] + [r["sync"] for r in rows]
    return dict(steps=len(rows), elapsedTicks=sum(r["elapsed"] for r in rows),
                sourceTicks=sum(r["sourceTicks"] for r in rows),
                representedTicks=sum(r["represented"] for r in rows),
                launchGapTicks=summary([r["elapsed"] for r in rows]),
                syncSpacingTicks=summary([b-a for a, b in zip(syncs, syncs[1:])]),
                syncAgeTicks=summary([r["sync"]-r["launch"] for r in rows]),
                workerMs=summary([(r["workerEnd"]-r["workerStart"])*scale for r in rows]),
                serviceMs=summary([(r["finish"]-r["start"])*scale for r in rows]),
                workerBytes=summary([r["bytes"] for r in rows]), wallSeconds=span,
                gameTicksPerSecond=(rows[-1]["sync"]-rows[0]["launch"])/span,
                qRanges=[[min(r[q] for r in rows), max(r[q] for r in rows)] for q in ("q0","q1","q2","q3")])


def resume_marker(launch):
    return (type(launch.get("b10Resume")) is int and launch["b10Resume"] == 1 and
            type(launch.get("b10ResumeSeries")) is int and launch["b10ResumeSeries"] == 40 and
            not any(launch.get(k) for k in ("matrixTrace", "b10PauseCollector", "b10MicTimingOnly",
                                            "b10MicIntervalGate", "b07bPacing")))


def audit(root):
    launch = obj(root / "launcher.json")
    need(launch.get("fixture") == "BIndependent" and launch.get("b10Save") == "Restore" and
         launch.get("b10Coast") is True and launch.get("b10Delivery") == DELIVERY_MODE and
         launch.get("b10PartialDelivery") is True and resume_marker(launch),
         "ordinary partial delivery Restore")
    first = verify_receipt(read(root / "b10-resumed.txt"), dict(tick=901, fanSpin=0))
    rows = read_rows(root / "result/b10-resume-series.csv", HEADER, INTEGERS)
    verify_clocks(rows)
    need(first["speed"] == first["spinAfter"] == 0 and
         all(rows[0][k] == first[k] for k in ("launch", "sync", "dt")), "first resumed command or clock")
    verify_carries(root, rows)
    return dict(schema="ao.b10.resume-series.audit.v1", firstLaunch=first["launch"], firstSync=first["sync"],
                all=window(rows, 901), sevenOnward=window(rows[6:], rows[5]["sync"]))


def audit_r07(capture, restore):
    maker, launch = obj(capture / "launcher.json"), obj(restore / "launcher.json")
    run = obj(capture / "result/run.json")
    need(maker.get("fixture") == launch.get("fixture") == "B" and maker.get("geometryVersion") == 4 and
         maker.get("operation") == "run" and maker.get("b10Save") == run.get("b10Save") == "Capture" and
         maker.get("b10Delivery") == run.get("b10Delivery") == "R07Bridge" and maker.get("b10PartialDelivery") is True and
         not any(receipt.get(k) for receipt in (maker, run) for k in
                 ("b10MicIntervalGate", "b07bPacing", "b10Resume", "b10ResumeSeries", "speedProbe")),
         "unheld B-v4 R07Bridge partial capture")
    need(launch.get("operation") == "reload" and launch.get("b10Save") == "Restore" and
         launch.get("b10PartialDelivery") is True and resume_marker(launch) and
         not any(launch.get(k) for k in ("b10Coast", "speedProbe")), "ordinary B-v4 R07 partial resume series")
    need(all(maker.get(k) and maker[k] == launch.get(k) for k in ("revision", "gameVersion", "assemblySha256")),
         "R07 resume series common build")
    check_full_fan_owner(maker, run, obj(capture / "result/evidence.json")["samples"], scope="R07 partial capture")
    need(not (restore / "bootstrap-error.txt").exists() and not (restore / "result/failure.txt").exists() and
         not any((restore / "result").glob("b10-direct-terminal-*.json")), "R07 resume has failure or solver evidence")

    partial = audit_partial(capture, restore, idle_payment=True)
    saved, report = partial["capture"], partial["resume"]
    first, command, history = report["resume"], report["command"], report["history"]
    rows = read_rows(restore / "result/b10-resume-series.csv", HEADER, INTEGERS)
    verify_clocks(rows, anchor=saved["anchor"], tick=saved["tick"])
    need(first["mapOwner"] == "OpenFan" and first["speed"] == command["target"] == 1 and
         command["powerOn"] and command["switchOn"] and 0 < first["spinBefore"] <= first["spinAfter"] <= 1,
         "R07 resumed fan must retain full power and saved spin")
    need(all(rows[0][key] == first[key] for key in ("launch", "sync", "dt")), "first resumed command or clock")
    verify_first_ports(report["ports"], rows[0], R07_CELLS)
    terminal = verify_ledger(read(restore / "b10-series-ledger.txt"),
                             [dict(cell=cell, giveAfter=rows[-1][f"g{i}"]) for i, cell in enumerate(R07_CELLS)], history)
    return dict(schema="ao.b10.resume-series.r07.audit.v1", anchor=saved["anchor"], checkpointTick=saved["tick"],
                firstLaunch=first["launch"], firstSync=first["sync"], first=first, firstCommand=command,
                idlePayment=report["idlePayment"], firstLedger=report["recollectedLedger"], terminalLedger=terminal,
                all=window(rows, saved["tick"]), sevenOnward=window(rows[6:], rows[5]["sync"]),
                ledgerScope="First and terminal smoke carry join the original port ledger. Other species are observations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("restore", type=Path, nargs="?")
    parser.add_argument("--r07", action="store_true", help="Audit paired R07Bridge capture and ordinary restore")
    args = parser.parse_args()
    if args.r07 != (args.restore is not None):
        parser.error("--r07 requires CAPTURE and RESTORE. The coast audit takes one RESTORE root.")
    report = audit_r07(args.root, args.restore) if args.r07 else audit(args.root)
    print(json.dumps(report, indent=2, allow_nan=False))
