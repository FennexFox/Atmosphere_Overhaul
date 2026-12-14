"""Additional joins after the paired AOS5 checkpoint and first-drain audit."""

import argparse
import json
import math
from pathlib import Path
import statistics
from types import SimpleNamespace

from audit_b10_bounded_delivery import read_rows
from audit_b10_coast_checkpoint import DELIVERY_MODE, PORTS, verify_smoke_ledger
from audit_b10_resume import PORT_SCHEMA, verify_receipt
from inspect_b10_cycle_fault import need, obj, read

HEADER = ("step,launch,sync,elapsed,represented,pending,frequency,start,workerStart,workerEnd,finish,bytes,"
          "sweeps,dt,sourceLast,sourceTicks,q0,q1,q2,q3,g0,g1,g2,g3")
INTEGERS = ("step launch sync elapsed represented pending frequency start workerStart workerEnd finish bytes "
            "sweeps sourceLast sourceTicks")
CELLS = tuple(PORTS.values())


def verify_clocks(rows):
    need(len(rows) == 40, "exactly 40 rows")
    launch, sync, finish = 900, 901, 0
    for i, row in enumerate(rows, 1):
        need(row["step"] == i, "step order")
        need(row["represented"] == 6 and row["sweeps"] == 24 and
             math.isclose(row["dt"], .2, abs_tol=1e-8), "nominal work")
        need(row["launch"] >= sync and row["launch"] < row["sync"] <= 901 + 960, "serial dispatch ticks")
        need(row["elapsed"] == row["launch"] - launch > 0, "elapsed since prior launch")
        need(row["sourceLast"] == row["launch"] and row["sourceTicks"] == row["launch"] -
             (901 if i == 1 else launch), "trial source tick accounting")
        need(row["pending"] in (0, 1) and (row["launch"] % 6 == 0 or row["pending"]), "dispatch slot")
        need(row["frequency"] == rows[0]["frequency"] > 0 and row["bytes"] >= 0, "worker counters")
        need(row["start"] > 0 and finish <= row["start"] <= row["workerStart"] <
             row["workerEnd"] <= row["finish"], "serial wall clocks")
        need(all(row[f"g{j}"] >= 0 for j in range(4)), "negative credit")
        launch, sync, finish = row["launch"], row["sync"], row["finish"]


def verify_carries(root, rows):
    ports = read_rows(root / "result/b10-resumed-ports.csv", PORT_SCHEMA, "port id cell before after")
    need(len(ports) == 4 and all((p["port"], p["cell"], p["q"], p["giveAfter"]) ==
         (i, CELLS[i], rows[0][f"q{i}"], rows[0][f"g{i}"]) for i, p in enumerate(ports)), "first port join")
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


def audit(root):
    launch = obj(root / "launcher.json")
    need(launch.get("fixture") == "BIndependent" and launch.get("b10Save") == "Restore" and
         launch.get("b10Coast") is True and launch.get("b10Delivery") == DELIVERY_MODE and
         launch.get("b10PartialDelivery") is True and type(launch.get("b10Resume")) is int and
         launch["b10Resume"] == 1 and type(launch.get("b10ResumeSeries")) is int and
         launch["b10ResumeSeries"] == 40 and not any(launch.get(k) for k in
         ("matrixTrace", "b10PauseCollector", "b10MicTimingOnly", "b10MicIntervalGate", "b07bPacing")),
         "ordinary partial delivery Restore")
    first = verify_receipt(read(root / "b10-resumed.txt"), dict(tick=901, fanSpin=0))
    rows = read_rows(root / "result/b10-resume-series.csv", HEADER, INTEGERS)
    verify_clocks(rows)
    need(first["speed"] == first["spinAfter"] == 0 and
         all(rows[0][k] == first[k] for k in ("launch", "sync", "dt")), "first resumed command or clock")
    verify_carries(root, rows)
    return dict(schema="ao.b10.resume-series.audit.v1", firstLaunch=first["launch"], firstSync=first["sync"],
                all=window(rows, 901), sevenOnward=window(rows[6:], rows[5]["sync"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(audit(parser.parse_args().root), indent=2, allow_nan=False))
