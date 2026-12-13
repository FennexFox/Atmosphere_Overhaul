"""Audit one R08 execution without resolving prior failures."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from inspect_b04_candidate import LIMITS
from inspect_b10_immediate_vent import (BATH, SAVE, PORTS, REGIONS, finite, inspect_terminal,
                                        need, obj, read, rows, PROJECTED_LIMIT, REFERENCE_LIMITS)


def bathroom_balance(a, projected, *, group_index=4):
    return sealed_balance(a, projected, BATH, group_index)


def sealed_balance(a, projected, support, group_index):
    """Sum the sealed rows in Pa, preserving the production float32 diagonal."""
    cells = sorted(support)
    w = a["width"]
    need(set(a["coarseGroups"][group_index]) == support and not support.intersection(a["portCells"]),
         "unported sealed group")
    alpha = a["alpha"][cells[0]]
    need(alpha > 0 and all(a["mask"][c] and a["alpha"][c] == alpha and a["beta"][c] == 0
                           for c in cells), "uniform sealed storage")
    rounding = []
    for c in cells:
        faces = (a["x"][c-1], a["x"][c], a["z"][c-w], a["z"][c])
        need(all(f == 0 or c+j in support for j, f in zip((-1, 1, -w, w), faces)),
             "sealed boundary flux")
        diagonal = sum(map(np.float32, (*faces, alpha)), np.float32(0))
        rounding.append((math.fsum((*faces, alpha)) - float(diagonal)) * a["pressure"][c])
    scale = a["paPerUnit"] / (len(cells) * alpha)
    delta = scale * alpha * math.fsum(a["pressure"][c] - a["pn"][c] for c in cells)
    forcing = scale * math.fsum(a["rhs"][c] for c in cells)
    correction = scale * math.fsum(rounding)
    residual = scale * projected
    need(math.isclose(delta, forcing + correction - residual, abs_tol=1e-8),
         "sealed aggregate identity")
    return dict(deltaPa=delta, rhsPa=forcing, diagonalPa=correction, residualPa=residual)


def inspect(root):
    r = root / "result"
    launch, run = obj(root / "launcher.json"), obj(r / "run.json")
    need(launch["baseSaveSha256"].upper() == SAVE and launch["fixture"] == "B"
         and launch["geometryVersion"] == 4 and launch["b10CycleFault"] == "OrdinaryDirectFan"
         and launch["b10Schedule"] == run["b10Schedule"] == "ImmediateGmres"
         and launch["fanSchedule"] == launch["ventSchedule"] == launch["doorSchedule"] == "0:0"
         and launch["ductSchedule"] == "0:1,10:0,30:1" and launch["grilleSchedule"] == "0:1"
         and launch["assemblyMvid"] == run["assemblyMvid"], "R08 identity")
    n = run["measurementCompleted"]
    complete = run["status"] == "completed"
    if complete:
        need(run["reason"] == "target_reached" and n == run["measurementTarget"] == 40
             and run["warmupTarget"] == run["warmupCompleted"] == 0
             and run["pressureIterations"] == 24 and run["b10DirectAffine"] is True
             and run["jacobiConfigured"] is False, "completed R08 method")
        nominal = dict(line.split("=", 1) for line in read(r / "b10-ordinary-nominal.txt").splitlines())
        need(nominal == dict(schema="ao.b10.ordinary-nominal.v1", collections="40",
                             pendingGas="False", localConsumed="True", gasConsumed="True", failure="False")
             and not any(r.glob("b10-port-block-rejected-*.csv")), "nominal collection")
    else:
        fault = dict(line.split("=", 1) for line in read(r / "b10-ordinary-fault.txt").splitlines())
        need(run["status"] == "aborted" and run["reason"] == "ordinary_quarantined"
             and 0 < n < run["measurementTarget"] == 40 and fault["fault"] == "None"
             and fault["completedSteps"] == fault["observedSteps"] == str(n)
             and fault["pendingGas"] == "False" and fault["localTask"] == "Faulted"
             and all(fault[k] == "True" for k in ("settled", "paused", "reentryBlocked", "saveEntryRejected"))
             and "GuardedPortBlock: uncertified stored block energy" in read(r / "failure.txt"),
             "expected contained energy rejection")
    trace = obj(r / "evidence.json")
    samples = trace["samples"]
    need(len(samples) == trace["completedSolves"] == n, "completed prefix")
    clocks = [run["armTick"]] + [s["gameTick"] for s in samples]
    flows, tr = rows(r / "flows.csv"), rows(r / "trajectory.csv")
    by_flow = {(int(x["cycle"]), int(x["z"])*250+int(x["x"])):
               (int(x["gameTick"]), finite(x["standardVolumeFlow"], "flow")) for x in flows}
    need(len(by_flow) == len(flows) == len(tr) == 4*(n+1) and
         {(int(x["cycle"]), x["region"]) for x in tr} ==
         {(i, name) for i in range(n+1) for name in REGIONS}, "flow and room coverage")
    for x in tr + flows:
        need(int(x["gameTick"]) == clocks[int(x["cycle"])], "synchronized clock")
    top, fans, vents = (rows(r / name) for name in ("topology.csv", "fan.csv", "vent.csv"))
    need(len(top) == len(fans) == len(vents) == n+1, "state coverage")
    refs = []
    for i, s in enumerate(samples, 1):
        split = 11 <= i <= 30
        components = [0, 0, 1, 1] if split else [0]*4
        t = top[i]
        need(all(int(x["cycle"]) == i and int(x["gameTick"]) == clocks[i] for x in (t, fans[i], vents[i]))
             and all(finite(fans[i][k], k) == 0 for k in
                     ("commandPercent", "sampledSpeed", "spinFraction", "fanHeadPa", "fanWatts"))
             and vents[i]["commandOpen"] == "0" and float(vents[i]["ventWindMps"]) == 0
             and vents[i]["portCells"] == vents[i]["bathroomCells"] == "15"
             and vents[i]["actualOpen"] == t["doorOpen"] == "0" and t["grilleOpen"] == "1"
             and int(t["ductConnected"]) == int(not split) and int(t["ductNodes"]) == 42-split
             and int(t["ductComponents"]) == 1+split
             and [int(t[p+"Component"]) for p in PORTS] == s["components"] == components, "network ownership")
        need(s["cycle"] == s["generation"] == i and s["seedPolicy"] == "WorkingOnly"
             and s["numericalSchedule"] == "ImmediateGmres" and s["sweeps"] == 7
             and max(s["rawQ"], s["storedQ"]) <= 40 and max(s["rawPa"], s["storedPa"]) <= 2000
             and [p["cell"] for p in s["ports"]] == list(PORTS.values()), "working state")
        for p in s["ports"]:
            need(p["exactQ"] == p["recordedQ"] == by_flow[i, p["cell"]][1]
                 and abs(p["recordedQ"]) <= 4, "Record and synchronization")
        if i in (1, 10, 11, 30, 31, 40):
            a = obj(r / f"b10-direct-terminal-{i:04d}.json")
            need(a["components"] == components and a["counts"] == ([2, 2] if split else [4])
                 and a["order"] == [0, 1, 2, 3], "packed response")
            ref = inspect_terminal(r, s, by_flow, closed=True)
            ref["bathroom"] = bathroom_balance(a, ref["projectedCoarseGroups"][4])
            refs.append(ref)
    for ref in refs:
        need(len(ref["projectedDuctGroups"]) == 3
             and len(ref["projectedCoarseGroups"]) == len(ref["groups"]["coarseGroupCells"])
             and all(abs(v) <= PROJECTED_LIMIT for v in
                     ref["projectedDuctGroups"] + ref["projectedCoarseGroups"]), "projected residual")
    metrics = [max(abs(finite(x[k], k)) for x in tr for k in ("minGaugePa", "maxGaugePa")),
               max(finite(x["maxWindMps"], "wind") for x in tr),
               min(finite(x["minTempC"], "temperature") for x in tr),
               max(finite(x["maxTempC"], "temperature") for x in tr),
               max(abs(v) for _, v in by_flow.values())]
    if complete:
        need(clocks[-1] == run["endTick"] and all(a < b for a, b in zip(clocks, clocks[1:])),
             "full measurement window")
    cap, wind, low, high, flow = LIMITS["R08"]
    physical = (metrics[0] <= cap and metrics[1] <= wind and metrics[2] >= low
                and metrics[3] <= high and metrics[4] <= flow)
    return dict(disposition="COMPLETED_REPLAY" if complete else "HOLD_ENERGY_REJECTION",
                physicalScreenPass=complete and physical, completed=n, assembly=run["assemblyMvid"],
                prefixMetrics=metrics, prefixLimits=LIMITS["R08"], references=refs,
                prefixReferencePass=bool(refs) and all(0 <= x["independentReference"][k] <= limit
                    for x in refs for k, limit in REFERENCE_LIMITS.items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = inspect(args.root)
    args.output.write_text(json.dumps(report, allow_nan=False, indent=2), encoding="utf8")
    print(report["disposition"], report["completed"], report["prefixMetrics"], report["prefixReferencePass"], report["physicalScreenPass"])
