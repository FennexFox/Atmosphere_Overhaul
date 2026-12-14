"""Join ordinary B v4 admission, synchronization and sealed-state clocks offline."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median

from inspect_b10_speed import load_arm, need


def launch_intervals(rows, sync, failed):
    # Quarantine adds one authenticated launch without a successful publication.
    need(len(rows) == 2 * (len(sync) + int(failed)), "admission coverage")
    starts = []
    for i in range(0, len(rows), 2):
        tick = rows[i][0]
        for j, stage in enumerate(("registry", "graph")):
            need(rows[i+j] == [tick, stage, "AffineCandidate", "FanCandidate"], "admission pair")
        starts.append(int(tick))
    need(starts[0] == 6, "first nominal interval")
    for i, end in enumerate(sync):
        need(starts[i] <= end and (i+1 == len(starts) or end <= starts[i+1]), "launch/sync order")
    starts = starts[:len(sync)]
    return [starts[0], *(b - a for a, b in zip(starts, starts[1:]))]


def audit(root):
    key, identity, _, arm, elapsed, states = load_arm(root, diagnose_mist=True)
    need(key[0] == "Immediate", "requires Immediate admission receipts")
    with (root / "result/b10-production-topology.csv").open(encoding="utf-8-sig") as f:
        # The fixture arm tick is 1. The loader verified the receipt clocks.
        gaps = launch_intervals(list(csv.reader(f)), [t + 1 for t in elapsed[1:]],
                                arm["status"] != "completed")
    first = []
    for i in (1, 2, 3):
        first.append(dict(cycle=i, launchTick=sum(gaps[:i]), syncTick=elapsed[i]+1,
                          elapsedForSources=gaps[i-1], meanPa=states[i]["region.ductRoom.meanGaugePa"],
                          minC=states[i]["region.ductRoom.minTempC"]))
    return dict(root=root.name, identity=identity, speed=key[1], status=arm["status"],
                nominalTicks=6*len(gaps), sourceTicks=sum(gaps), medianLaunchGap=median(gaps[1:]),
                firstSealedCycles=first)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps([audit(root) for root in args.roots], indent=2, allow_nan=False))
