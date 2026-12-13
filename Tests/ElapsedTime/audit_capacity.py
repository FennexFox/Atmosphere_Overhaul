"""Audit the isolated B v4 full-map cost probes. No game or scheduler changes."""
import csv
import json
import math
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "RuntimeRegression"))
from inspect_b10_immediate_powered import RAMP_SELECTED, SAVE, inspect, need, obj, rows

COLD = "20261213_192124_497_1c2266793dc84aafbe538a92b663c959"
LEGACY = "20261213_192555_185_2024a165db7544d894b48eeb8d8fec19"
IMMEDIATE = "20261213_192445_366_0d461e25cb5b4249aaf5bef57fe9f292"
WARM_DLL = "F57B64B537E813C9A0A5BEFDD9F1D6F9D825E4AE1366A8EEDC387057F0D99AE7"


def identity(root, legacy=False):
    launch = obj(root / "launcher.json")
    run = obj(root / "result/run.json")
    need(launch["gameVersion"] == "1.7.5028 rev893" and launch["fixture"] == "B"
         and launch["fanSchedule"] == "0:0,8:10,16:50,24:100,32:0"
         and launch["baseSaveSha256"].upper() == SAVE and launch["assemblyMvid"] == run["assemblyMvid"]
         and run["solver"] == ("Legacy" if legacy else "RhsOnly") and run["pressureIterations"] == 24,
         "probe identity")
    if root.name == COLD:
        need(launch["assemblySha256"].upper() == "25D9EFA00ED0E3E1F5E283A0A5F1BA01964EC20D98813A369CFA877E4864443D"
             and run["intervalTicks"] == 12 and run["measurementCompleted"] == 0
             and run["reason"] == "ordinary_quarantined", "cold rejection")
        result = root / "result"
        fault = dict(line.split("=", 1) for line in (result/"b10-ordinary-fault.txt").read_text(encoding="utf-8-sig").splitlines())
        need(all(fault[k] == "True" for k in ("settled", "paused", "saveEntryRejected", "reentryBlocked"))
             and fault["pendingGas"] == "False" and fault["completedSteps"] == "0"
             and "initial working flow envelope port=0 actual=41.61269526708936 limit=40"
             in (result/"failure.txt").read_text(encoding="utf-8-sig"), "cold containment")
    else:
        need(launch["assemblySha256"].upper() == WARM_DLL and run["intervalTicks"] == 6
             and run["measurementCompleted"] == 40 and run["status"] == "completed", "warm completion")


def capacity(ms, tps):
    # Single serial worker with periodic arrivals. This is a workload replay,
    # not measured game TPS or a policy for queueing actual mutable steps.
    budget = 12000 / tps
    lag = peak = 0
    for duration in ms:
        lag = max(0, lag + duration - budget)
        peak = max(peak, lag)
    return dict(budgetMs=budget, meanSpareMs=budget-statistics.mean(ms),
                within=sum(v <= budget for v in ms), finalLagMs=lag, peakLagMs=peak)


def arm(root, legacy):
    identity(root, legacy)
    p = root/"result"
    samples = obj(p/"evidence.json")["samples"]
    with (p/"elapsed-probe.csv").open(encoding="utf-8-sig") as f:
        timing = list(csv.reader(f))
    need(len(samples) == len(timing) == 40, "timing coverage")
    stats = []
    prev = last = nominal = 0
    for i, (row, sample) in enumerate(zip(timing, samples), 1):
        cycle, start, worker, published, end, freq = map(int, row[:6])
        interval, tick, synced, elapsed = map(int, row[7:])
        cost = sample["cost"]
        need(cycle == sample["cycle"] == i and sample["gameTick"] == synced
             and sample["path"] == ("PackedSor" if legacy else "CoupledRhsSor")
             and sample["sweeps"] == (24 if legacy else 7)
             and interval == (6 if i == 1 else 12) and float(row[6]) == interval/30
             and elapsed == tick-prev and synced >= tick and last < start <= worker < published <= end
             and freq == cost["frequency"] > 0 and 0 < cost["solve"] <= published-worker, "cycle join")
        nominal += interval
        prev, last = tick, end
        stats.append(dict(cycle=i, solve=1000*cost["solve"]/freq, worker=1000*(published-worker)/freq,
                          throughSync=1000*(end-start)/freq))
    result = dict(sourceTicks=prev, nominalTicks=nominal, syncTick=synced)
    for name, selected in [("all12", stats[1:]), ("ordinary12", [r for r in stats if r["cycle"] not in RAMP_SELECTED])]:
        data = dict(n=len(selected))
        for metric in ("solve", "worker", "throughSync"):
            values = [r[metric] for r in selected]
            data[metric] = dict(median=statistics.median(values), mean=statistics.mean(values),
                                p95=sorted(values)[math.ceil(.95*len(values))-1])
        data["capacity"] = {speed: capacity([r["throughSync"] for r in selected], speed) for speed in (60, 180, 360)}
        if not legacy:
            data["outsideInnerMedianMs"] = statistics.median(
                r["solve"]-samples[r["cycle"]-1]["solveMs"] for r in selected)
        result[name] = data
    if not legacy:
        result["referenceOutsideInnerMedianMs"] = statistics.median(
            r["solve"]-samples[r["cycle"]-1]["solveMs"] for r in stats[1:] if r["cycle"] in RAMP_SELECTED)
    return result


def audit(base):
    identity(base/COLD)
    for file in ("trajectory.csv", "fan.csv", "flows.csv", "topology.csv", "vent.csv"):
        def initial(name):
            return [r for r in rows(base/name/"result"/file) if int(r["cycle"]) == 0]
        need(initial(LEGACY) and initial(LEGACY) == initial(IMMEDIATE), "initial " + file)
    numerical = inspect(base/IMMEDIATE, "FanRamp", powered_floor=True, warm_interval=True)
    return dict(legacy=arm(base/LEGACY, True), immediate=arm(base/IMMEDIATE, False),
                numerical=numerical["numericalDisposition"], physical=numerical["physicalScreen"])


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, allow_nan=False))
