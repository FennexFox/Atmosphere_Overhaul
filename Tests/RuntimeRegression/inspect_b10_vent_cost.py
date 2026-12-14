"""Matched ordinary B v4 cost diagnostic. No timing pass threshold."""
import argparse
import json
import statistics
from pathlib import Path

from inspect_b10_immediate_vent import SAVE, SELECTED, need, obj, rows, vent_is_open


def arm(root, immediate):
    result = root / "result"
    launch, run = obj(root / "launcher.json"), obj(result / "run.json")
    trace = obj(result / "evidence.json")
    solver = "RhsOnly" if immediate else "Legacy"
    need(launch["fixture"] == "B" and launch["geometryVersion"] == 4
         and launch["baseSaveSha256"].upper() == SAVE and not launch["matrixTrace"]
         and launch["fanSchedule"] == launch["doorSchedule"] == "0:0"
         and launch["ventSchedule"] == "0:0,10:1,30:0"
         and launch["ductSchedule"] == launch["grilleSchedule"] == "0:1"
         and launch["solver"] == run["solver"] == solver and run["profile"] == "Off"
         and run["assemblyMvid"] == launch["assemblyMvid"]
         and run["status"] == "completed" and run["reason"] == "target_reached"
         and run["scenario"] == "Default" and run["intervalTicks"] == 6
         and run["pressureIterations"] == 24 and run["jacobiConfigured"] is False
         and run["warmupTarget"] == run["warmupCompleted"] == 0
         and run["measurementCompleted"] == run["measurementTarget"] == 40, "cost arm identity")
    fixture = obj(result / "fixture.json")
    need(fixture["roomGaugePa"] == fixture["lobePressureDifferencePa"] == 200
         and run["startTick"] == 6 and run["armTick"] == 1, "matched initial pressure and clock")
    samples = trace["samples"]
    need(trace["schema"] == ("ao.b10.independent-dispatch.v1" if immediate else "ao.legacy-regression.v1")
         and len(samples) == trace["completedSolves"] == 40, "trace coverage")
    vent, fan = rows(result/"vent.csv"), rows(result/"fan.csv")
    need(len(vent) == len(fan) == 41, "fixture coverage")
    timings, warm, gaps = [], [], []
    prev = run["armTick"]
    for i, s in enumerate(samples, 1):
        tick, t = s["gameTick"], s["cost"]
        need(s["cycle"] == i and tick > prev and int(vent[i]["actualOpen"]) == int(vent_is_open(i))
             and all(int(r["cycle"]) == i and int(r["gameTick"]) == tick for r in (vent[i], fan[i]))
             and float(fan[i]["sampledSpeed"]) == float(fan[i]["spinFraction"]) == 0, "matched schedule")
        need((s["path"] == "CoupledRhsSor" and s["numericalSchedule"] == "ImmediateGmres"
              and s["sweeps"] == 7) if immediate else
             (s["path"] in ("Sor", "PackedSor") and s["sweeps"] == 24), "worker path")
        need(t["frequency"] > 0 and t["solve"] > 0 and t["collectCalls"] > 0 and t["gen0"] >= 0
             and t["collectTotal"] >= t["collectPeak"] >= 0, "cost values")
        ms = 1000/t["frequency"]
        if i not in SELECTED:
            timings.append((ms*t["solve"], t["gen0"], ms*t["collectPeak"], ms*t["collectTotal"], t["collectCalls"]))
            if i > 10 and not t["gen0"]:
                warm.append(ms*t["solve"])
            if i-1 not in SELECTED:
                gaps.append(tick-prev)
        prev = tick
    need(prev == run["endTick"], "cost clock")
    solve, gc, peak, total, calls = zip(*timings)
    metrics = dict(root=root.name, cycles=len(solve), solveMedianMs=statistics.median(solve),
                   solveMaxMs=max(solve), gen0=sum(gc), solveMinMs=min(solve),
                   warmWithoutGC=len(warm), warmMedianMs=statistics.median(warm) if warm else None,
                   medianSpacingTicks=statistics.median(gaps), solvesOver100ms=sum(v > 100 for v in solve), peakCollectionMs=max(peak),
                   meanCollectionMs=sum(total)/sum(calls), collectionCalls=sum(calls),
                   fullWindowTicks=prev-run["armTick"])
    if immediate:
        core = [s["solveMs"] for s in samples if s["cycle"] not in SELECTED]
        need(all(0 < v <= elapsed for v, elapsed in zip(core, solve)), "nested solve timing")
        metrics["preparedMedianMs"] = statistics.median(core)
        metrics["outsidePreparedMedianMs"] = statistics.median(a-b for a, b in zip(solve, core))
    return launch, metrics


def compare(legacy, immediate):
    a, baseline = arm(legacy, False)
    b, candidate = arm(immediate, True)
    for key in ("assemblyMvid", "assemblySha256", "revision", "gameVersion", "baseSaveSha256",
                "roomWidth", "roomHeight", "corridorLength", "corridorWidth", "runInBackground"):
        need(a[key] == b[key], "unmatched " + key)
    for name in ("trajectory.csv", "flows.csv", "topology.csv"):
        def initial(root):
            return [r for r in rows(root/"result"/name) if int(r["cycle"]) == 0]
        need(initial(legacy) and initial(legacy) == initial(immediate), "initial " + name)
    return dict(legacy=baseline, immediate=candidate,
                solveMedianRatio=candidate["solveMedianMs"]/baseline["solveMedianMs"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy", type=Path)
    parser.add_argument("immediate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.legacy, args.immediate), allow_nan=False, indent=2))
