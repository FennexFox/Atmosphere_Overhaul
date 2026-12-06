"""Validate exported profile runs and summarize comparable sessions (stdlib only)."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import zipfile

MODES = ("Legacy", "RhsOnly", "CoupledCoarse")
LEGACY_PATHS = {"sor", "packedSor", "adaptiveSor", "jacobi"}
PATHS = {"Legacy": LEGACY_PATHS, "RhsOnly": {"coupledRhsSor", "coupledRhsJacobi"},
         "CoupledCoarse": {"coupledCoarseSor", "coupledCoarseJacobi"}}
IDENTITY = ("revision", "assemblyMvid", "assemblySha256", "baseSaveSha256", "gameVersion")
LAUNCH_MATCH = ("fixture", "geometryVersion", "roomWidth", "roomHeight", "corridorLength",
                "corridorWidth", "ductPressurePa", "lobePressureDifferencePa", "warmup", "measure")
CONTEXT_MATCH = ("mapId", "mapWidth", "mapHeight", "simulationIntervalGameTicks", "timeStep",
                 "pressureIterations", "pressureAccelerationScale", "compressibleSolverSetting",
                 "compressibleAdaptiveSetting", "compressibleMinSweeps", "compressibleMaxSweeps",
                 "compressibleSolveTolerance", "deflationEvery", "chokeEvery")
COVARIATES = ("activeCells", "ductPortCount", "ductNodeCount", "ductConnectedComponents",
              "nozzlePumpCount", "enclosureComponentCount", "airMoverComponentCount",
              "lastSimulationElapsedGameTicks")
TOP_EVENTS = ("localSimulationStep", "solveCompressible")
OUTCOMES = ("skipped", "alreadyConverged", "rejected", "accepted", "error")
TIMING = ("inclusiveMean", "median", "p95", "p99", "maximum")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, label):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0,
            f"invalid nonnegative number: {label}")
    return value


def integer(value, label):
    require(type(value) is int and value >= 0, f"invalid nonnegative integer: {label}")
    return value


def json_bytes(data):
    obj = json.loads(data.decode("utf-8-sig"))
    require(isinstance(obj, dict), "expected JSON object")
    return obj


def read_export(path):
    # Never extract archive contents to the filesystem. Bind all used bytes to the manifest.
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "duplicate ZIP member")
        manifest = json_bytes(z.read("manifest.json"))
        require(manifest["schema"] == "ao.regression-export.v1", "wrong export schema")
        expected = {"manifest.json"}
        ids = set()
        for entry in manifest["runs"]:
            rid = entry["runId"]
            require(isinstance(rid, str) and rid and "/" not in rid and "\\" not in rid
                    and rid not in ids and rid not in (".", ".."), "invalid/duplicate run ID")
            ids.add(rid)
            files = {}
            for item in entry["files"]:
                rel = item["path"]
                require(isinstance(rel, str) and rel and "\\" not in rel
                        and all(p not in ("", ".", "..") for p in rel.split("/")),
                        "invalid evidence path")
                name = rid + "/" + rel
                require(name not in expected, f"duplicate manifest member: {name}")
                expected.add(name)
                data = z.read(name)
                require(len(data) == item["bytes"] and hashlib.sha256(data).hexdigest() == item["sha256"].lower(),
                        f"file size/hash mismatch: {name}")
                files[rel] = data
            yield entry, files
        require(set(names) == expected, "ZIP contains unlisted or missing files")


def summarize_event(event, capacity):
    count = integer(event["invocations"], "invocations")
    t = event["timingMs"]
    a = event["currentThreadAllocatedBytes"]
    total = number(t["inclusiveTotal"], "inclusiveTotal")
    exclusive = number(t["exclusiveTotal"], "exclusiveTotal")
    ai = integer(a["inclusiveTotal"], "thread inclusive bytes")
    ae = integer(a["exclusiveTotal"], "thread exclusive bytes")
    samples = integer(t["percentileSamples"], "percentileSamples")
    require(samples <= min(capacity, count), "percentile sample count exceeds capacity/invocations")
    require(exclusive <= total + 1e-8 and ae <= ai, "exclusive exceeds inclusive")
    if not count:
        require(samples == 0 and total == 0 and exclusive == 0 and ai == 0 and ae == 0,
                "nonzero metrics for zero invocations")
        return None
    require(samples == min(count, capacity), "incomplete percentile samples")
    vals = {k: number(t[k], k) for k in TIMING}
    require(vals["median"] <= vals["p95"] <= vals["p99"] <= vals["maximum"] + 1e-8,
            "inconsistent percentiles")
    require(math.isclose(vals["inclusiveMean"], total / count, rel_tol=1e-7, abs_tol=1e-8),
            "mean does not match total/invocations")
    require(vals["inclusiveMean"] <= vals["maximum"] or
            math.isclose(vals["inclusiveMean"], vals["maximum"], rel_tol=1e-7, abs_tol=1e-8),
            "mean exceeds maximum")
    return dict(invocations=count, **vals, inclusiveTotal=total, exclusiveTotal=exclusive,
                percentileSamples=samples, threadInclusiveBytes=ai, threadExclusiveBytes=ae)


def inspect_profile(entry, files):
    launch = json_bytes(files["launcher.json"])
    run = json_bytes(files["result/run.json"])
    evidence = json_bytes(files["result/evidence.json"])
    fixture = json_bytes(files["result/fixture.json"])
    rid = entry["runId"]
    require(launch["schema"] == "ao.regression-launch.v1" and launch["operation"] == "run",
            "wrong launcher schema or operation")
    require(run["schema"] == "ao.regression-window.v1" and run["status"] == "completed"
            and run["reason"] == "target_reached", "incomplete runtime window")
    require(entry["runtimeStatus"] == run["status"] and entry["reason"] == run["reason"],
            "manifest runtime status mismatch")
    for k in (*IDENTITY, "solver", "scenario", "fixture", "profile"):
        require(entry[k] == launch[k], f"manifest/launcher mismatch: {k}")
    require(entry["dirtyStatus"] == launch["dirtyStatus"], "manifest dirty status mismatch")
    for k in ("solver", "scenario", "profile", "assemblyMvid"):
        require(run[k] == launch[k], f"run/launcher mismatch: {k}")
    mode, scenario, profile = (launch[k] for k in ("solver", "scenario", "profile"))
    require(profile in ("Summary", "Detailed") and mode in MODES and scenario in ("Default", "R09")
            and not (scenario == "R09" and mode == "RhsOnly"), "unsupported performance case")
    require(launch["fixture"] == "C" and launch["geometryVersion"] == 1
            and launch["ductPressurePa"] == launch["lobePressureDifferencePa"] == 200,
            "unexpected fixture or seeds")
    require(fixture["schema"] == "ao.regression-fixture.v1" and fixture["fixture"] == "C"
            and fixture["scenario"] == scenario and fixture.get("geometryVersion", 1) == 1
            and fixture["roomGaugePa"] == fixture["lobePressureDifferencePa"] == 200
            and fixture["ductRoomCells"] == 35
            and fixture["aCells"] == fixture["bCells"] == launch["roomWidth"] * launch["roomHeight"]
            and fixture["corridorCells"] == launch["corridorLength"] * launch["corridorWidth"],
            "fixture geometry/seed mismatch")
    require(launch["matrixTrace"] is False and not launch.get("temporalProbe")
            and not launch.get("jacobiSweeps") and not launch.get("stiffnessDivisor")
            and "result/matrix-trace.json" not in files and "result/simulation-observation.json" not in files,
            "numerical instruments or override present in timing run")
    require(launch["runInBackground"] is True and files["background-confirmed.txt"].decode("utf-8-sig").strip() == "true",
            "background execution not confirmed")
    require(files["fixture-base.txt"].decode("utf-8-sig").strip() ==
            files["fixture-replay-confirmed.txt"].decode("utf-8-sig").strip(),
            "fixture replay not confirmed")
    require(files["fixture-base.txt"].decode("utf-8-sig").strip().split(",")[-1].lower() ==
            launch["baseSaveSha256"].lower(), "fixture sidecar hash mismatch")
    require(files["isolated-ready.txt"].decode("utf-8-sig").strip().lower() ==
            launch["assemblyMvid"].lower(), "isolated assembly mismatch")
    require(evidence["schema"] == "ao.native-profile.v1" and evidence["mode"] == profile,
            "unexpected evidence schema/profile")
    n = launch["measure"]
    require(type(n) is int and n == 400 and launch["warmup"] == 100,
            "baseline requires 100 warmup / 400 measured")
    require(run["warmupTarget"] == run["warmupCompleted"] == 100
            and run["measurementTarget"] == run["measurementCompleted"] ==
            entry["measurementCompleted"] == entry["measurementTarget"] == n,
            "window count mismatch")
    require(run["armTick"] <= run["startTick"] < run["endTick"], "invalid run time bounds")
    ctx, solver, session = (evidence[k] for k in ("context", "solver", "session"))
    require(ctx["mapId"] == run["mapId"] and ctx["capturedAtGameTick"] == run["startTick"]
            and ctx["exportedAtGameTick"] == run["endTick"] and
            ctx["simulationIntervalGameTicks"] == run["intervalTicks"]
            and ctx["pressureIterations"] == run["pressureIterations"], "profile context mismatch")
    require(ctx["compressibleActive"] is True and ctx["temporalPatchesActive"] is False
            and ctx["globalSubcyclingActive"] is False and evidence["residualDiagnostic"]["enabledAtReset"] is False,
            "unsupported timing context")
    require(ctx["pressureIterations"] > 0 and ctx["simulationIntervalGameTicks"] > 0, "invalid context")
    require(solver["compressibleSolveCount"] == n, "incorrect solve count")
    paths = solver["pathCounts"]
    require(set(paths) == set().union(*PATHS.values()), "unknown/missing dispatch counters")
    allowed = LEGACY_PATHS if scenario == "R09" else PATHS[mode]
    require(sum(integer(v, k) for k, v in paths.items()) == n
            and all(not v or k in allowed for k, v in paths.items()), "unexpected dispatch")
    outcomes = solver["coupledCoarseOutcomes"]
    require(set(outcomes) == set(OUTCOMES), "unknown/missing coarse counters")
    invocations = sum(integer(v, k) for k, v in outcomes.items())
    require(outcomes["error"] == 0, "coarse correction error")
    if scenario == "Default" and mode == "CoupledCoarse":
        require(invocations == n * ((run["pressureIterations"] + 7) // 8)
                and outcomes["accepted"] > 0, "unexpected correction count or no accepted correction")
    else:
        require(invocations == 0, "unexpected coarse correction")
    mean_sweeps = number(solver["meanSweeps"], "meanSweeps")
    max_sweeps = integer(solver["maximumSweeps"], "maximumSweeps")
    require(0 < mean_sweeps <= max_sweeps and 0 < solver["lastSweeps"] <= max_sweeps,
            "invalid sweep counts")
    if scenario == "Default" and mode != "Legacy":
        require(mean_sweeps == max_sweeps == solver["lastSweeps"] == run["pressureIterations"],
                "experimental solver sweep budget mismatch")
    capacity = integer(evidence["sampleWindowPerEvent"], "sampleWindowPerEvent")
    require(capacity > 0, "zero sample capacity")
    events = {}
    names = set()
    for event in evidence["events"]:
        name = event["name"]
        require(name not in names, "duplicate profiler event")
        names.add(name)
        result = summarize_event(event, capacity)
        if result is not None:
            events[name] = result
    for name in TOP_EVENTS:
        require(events[name]["invocations"] == n, f"incorrect {name} count")
    elapsed = number(session["elapsedMs"], "elapsedMs")
    require(elapsed > 0, "zero session time")
    process_bytes = integer(session["processWideManagedAllocatedBytes"], "process allocated bytes")
    gc = session["gcCollectionDeltas"]
    require(len(gc) == 3, "invalid GC counters")
    gc = [integer(v, "GC collections") for v in gc]
    metrics = {"sessionMsPerCycle": elapsed / n, "processBytesPerCycle": process_bytes / n,
               "meanSweeps": mean_sweeps, "elapsedGameTicks": run["endTick"] - run["startTick"]}
    for name in TOP_EVENTS:
        event = events[name]
        metrics.update({f"{name}.{key}": event[key] for key in TIMING})
        metrics[f"{name}.threadBytesPerCycle"] = event["threadInclusiveBytes"] / n
        metrics[f"{name}.exclusiveMsPerCycle"] = event["exclusiveTotal"] / n
    # Report other scopes per measured cycle, not as additive portions of a single total.
    scopes = {name: dict(invocations=v["invocations"], inclusiveMsPerCycle=v["inclusiveTotal"]/n,
                         exclusiveMsPerCycle=v["exclusiveTotal"]/n,
                         threadBytesPerCycle=v["threadInclusiveBytes"]/n,
                         percentileSamples=v["percentileSamples"])
              for name, v in events.items()}
    return dict(runId=rid, scenario=scenario, solver=mode, profile=profile,
                identity={k: launch[k] for k in IDENTITY},
                settings={k: launch[k] for k in LAUNCH_MATCH},
                context={k: ctx[k] for k in CONTEXT_MATCH},
                covariates={k: ctx[k] for k in COVARIATES},
                dirtyStatus=launch["dirtyStatus"], metrics=metrics, events=events,
                scopes=scopes, pathCounts=paths, coarseOutcomes=outcomes, gcCollections=gc)


def describe(values):
    return dict(count=len(values), median=statistics.median(values), mean=statistics.mean(values),
                minimum=min(values), maximum=max(values),
                stdev=statistics.stdev(values) if len(values)>1 else None)


def aggregate(rows, *, allow_partial=False):
    require(bool(rows), "no timing runs")
    for r in rows:
        for key in ("identity", "settings", "context"):
            require(r[key] == rows[0][key], f"unmatched {key}; do not pool {r['runId']}")
    ids = [r["runId"] for r in rows]
    require(len(ids) == len(set(ids)), "duplicate run ID across exports")
    groups = defaultdict(list)
    for r in rows:
        groups[r["profile"], r["scenario"], r["solver"]].append(r)
    expected = {(p, s, m): (3 if p == "Summary" else 2)
                for p in ("Summary", "Detailed")
                for s in (("Default", "R09") if p == "Summary" else ("Default",))
                for m in MODES if not (s == "R09" and m == "RhsOnly")}
    require(set(groups) <= set(expected), "unplanned performance group")
    complete = all(len(groups.get(k, [])) == v for k, v in expected.items())
    require(allow_partial or complete, "batch is not the complete 21-run plan; use --allow-partial for an explicitly incomplete report")
    warnings = []
    if not complete:
        warnings.append("INCOMPLETE plan; comparison is provisional. No missing runs are imputed.")
    if any(r["dirtyStatus"] for r in rows):
        warnings.append("Dirty checkout recorded. Inspect tracked diffs; DLL hash/MVID identify the actual build.")
    if any(r["context"]["compressibleAdaptiveSetting"] >= 0.5 for r in rows):
        warnings.append("Adaptive legacy settings: differences may reflect different sweep counts.")
    if any(r["metrics"]["meanSweeps"] != rows[0]["metrics"]["meanSweeps"] for r in rows):
        warnings.append("Actual sweep counts differ across runs; not equal-work timing.")
    for k in COVARIATES:
        if len({r["covariates"][k] for r in rows}) > 1:
            warnings.append(f"Runtime context varies: {k}; review workload/scheduler comparability.")
    result = []
    for key in sorted(groups):
        runs = groups[key]
        metrics = {k: describe([r["metrics"][k] for r in runs]) for k in runs[0]["metrics"]}
        scope_names = sorted(set().union(*(r["scopes"] for r in runs)))
        scopes = {}
        for name in scope_names:
            present = [r["scopes"][name] for r in runs if name in r["scopes"]]
            # Absent events are not imputed; retain coverage.
            scopes[name] = {k: describe([v[k] for v in present]) for k in present[0]}
        paths, outcomes = Counter(), Counter()
        for r in runs:
            paths.update(r["pathCounts"]); outcomes.update(r["coarseOutcomes"])
        result.append(dict(profile=key[0], scenario=key[1], solver=key[2], count=len(runs),
                           expectedCount=expected[key], metrics=metrics, scopes=scopes,
                           pathCounts=dict(paths), coarseOutcomes=dict(outcomes),
                           gcCollections=[describe([r["gcCollections"][i] for r in runs]) for i in range(3)]))
    by_key = {(r["profile"], r["scenario"], r["solver"]): r for r in result}
    for r in result:
        ref = by_key.get((r["profile"], r["scenario"], "Legacy"))
        rhs = by_key.get((r["profile"], r["scenario"], "RhsOnly"))
        r["relativeToLegacy"] = {}
        r["relativeToRhsOnly"] = {}
        for comparator, dest in ((ref, r["relativeToLegacy"]), (rhs, r["relativeToRhsOnly"])):
            if comparator:
                for k in ("localSimulationStep.inclusiveMean", "solveCompressible.inclusiveMean",
                          "processBytesPerCycle"):
                    baseline = comparator["metrics"][k]["median"]
                    dest[k] = r["metrics"][k]["median"]/baseline if baseline > 0 else None
    return dict(schema="ao.performance-report.v1", completePlan=complete,
                warnings=warnings, groups=result, runs=rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path, nargs="+")
    parser.add_argument("--allow-partial", action="store_true", help="explicitly permit incomplete plan")
    parser.add_argument("--output", type=Path, help="write full JSON report (must not exist)")
    a = parser.parse_args(argv)
    try:
        rows = []
        skipped = []
        for path in a.exports:
            for entry, files in read_export(path):
                if entry["profile"] == "Off":
                    skipped.append(entry["runId"])
                    continue
                try:
                    rows.append(inspect_profile(entry, files))
                except (KeyError, ValueError, TypeError, ArithmeticError) as e:
                    raise ValueError(f"{entry['runId']}: {e}") from e
        report = aggregate(rows, allow_partial=a.allow_partial)
        if skipped:
            report["warnings"].append(f"Skipped {len(skipped)} non-timing windows; they are not performance evidence.")
        print("Profile | Scenario | Solver | n | Step mean* ms | Solve mean* ms | Solve P95* ms | Solve ratio vs Legacy | Process B/cycle*")
        for r in report["groups"]:
            m = r["metrics"]
            ratio = r["relativeToLegacy"].get("solveCompressible.inclusiveMean")
            ratio_text = f"{ratio:.4f}" if ratio is not None else "n/a"
            print(f"{r['profile']} | {r['scenario']} | {r['solver']} | {r['count']} | "
                  f"{m['localSimulationStep.inclusiveMean']['median']:.4f} | "
                  f"{m['solveCompressible.inclusiveMean']['median']:.4f} | "
                  f"{m['solveCompressible.p95']['median']:.4f} | "
                  f"{ratio_text} | {m['processBytesPerCycle']['median']:.0f}")
        print("* Median of per-run metrics (not pooled solve samples). Separate profiler modes; no physics PASS.")
        for warning in report["warnings"]:
            print("WARN:", warning)
        if a.output:
            with a.output.open("x", encoding="utf-8") as f:
                json.dump(report, f, indent=2, allow_nan=False)
                f.write("\n")
        return 0
    except (OSError, KeyError, ValueError, TypeError, ArithmeticError, zipfile.BadZipFile) as e:
        print("FAIL:", e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
