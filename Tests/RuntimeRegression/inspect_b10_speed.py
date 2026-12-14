"""Compare the six B v4 VentCycle speed runs on game time and wall time."""
import argparse
from bisect import bisect_right
from collections import Counter
from itertools import pairwise
import json
import math
from pathlib import Path
from statistics import mean, median

from inspect_b06_vent_candidate import PHYSICAL_LIMITS, PORTS, SAVE
from inspect_b10_cycle_fault import obj, rows
from review_observation_checks import B_REGIONS, TRAJECTORY, need, port_cells, samples, window


CYCLES = 40
OPEN, CLOSE = 11, 31
SPEEDS = ("Normal", "Fast", "Superfast")
SOLVERS = {"Legacy": "Legacy", "Immediate": "RhsOnly"}
VENT_FIELDS = ("ventGaugePa", "ventWindMps")
IDENTITY = ("revision", "gameVersion", "assemblyMvid", "assemblySha256", "baseSaveSha256")


def expect(values, expected, label):
    for key, value in expected.items():
        need(values.get(key) == value, f"{label}.{key}: expected {value!r}, got {values.get(key)!r}")


def distribution(values):
    return {"min": min(values), "median": median(values), "max": max(values)}


def rates(sync_ticks, walls, start_tick):
    tick_gaps = [b - a for a, b in pairwise(sync_ticks)]
    wall_gaps = [b - a for a, b in pairwise(walls)]
    return {
        "wallMs": walls[-1],
        "gameTicks": sync_ticks[-1] - start_tick,
        "observedTps": 1000 * (sync_ticks[-1] - start_tick) / walls[-1],
        "synchronizationHz": 1000 * len(sync_ticks) / walls[-1],
        "firstSyncTickFromMeasurementStart": sync_ticks[0] - start_tick,
        "firstSyncWallMs": walls[0],
        "betweenFirstAndLastSyncTps": 1000 * sum(tick_gaps) / sum(wall_gaps),
        "betweenFirstAndLastSyncHz": 1000 * len(wall_gaps) / sum(wall_gaps),
        "syncGapTicks": distribution(tick_gaps),
        "syncGapTickCounts": dict(sorted(Counter(tick_gaps).items())),
        "syncGapWallMs": distribution(wall_gaps),
    }


def mist_wait(samples):
    # Record 199 predates the timer. Do not interpret absent data as zero wait.
    if not any("mistCalls" in s or "mistWaitMs" in s for s in samples):
        return None
    waits = []
    calls = 0
    previous = 0
    for sample in samples:
        n, ms = sample.get("mistCalls"), sample.get("mistWaitMs")
        wall = sample["wallMs"]
        need(type(n) is int and n >= 0 and type(ms) in (int, float)
             and 0 <= ms <= wall - previous + 1e-6 and (n or ms == 0),
             "invalid mist lock timing")
        if n:
            waits.append(ms)
            calls += n
        previous = wall
    return {"calls": calls, "intervalsWithCalls": len(waits),
            "waitMsPerIntervalWithCalls": distribution(waits) if waits else None,
            "totalMs": sum(waits), "fractionOfWall": sum(waits) / previous}


def mist_report(samples, launch, run, immediate):
    completed = launch.get("completedMist", False)
    need(type(completed) is bool, "launcher.completedMist must be boolean")
    need(not completed or immediate, "completedMist requires the Immediate solver")
    present = ["mistChecks" in sample for sample in samples]
    if not any(present) and not completed:
        return None
    need(all(present), "mixed mistChecks coverage")
    mode = "C1" if completed else "locked"
    previous_sync = run["startTick"]
    last_check = None
    checks = []
    calls = 0
    for sample in samples:
        sample_checks = sample["mistChecks"]
        need(isinstance(sample_checks, list), "mistChecks must be an array")
        n, wait_ms = sample.get("mistCalls"), sample.get("mistWaitMs")
        need(type(n) is int and n >= 0 and type(wait_ms) in (int, float)
             and math.isfinite(wait_ms) and wait_ms >= 0,
             "invalid mist call or wait count")
        need(n == len(sample_checks), "mistCalls does not match mistChecks count")
        need(not completed or wait_ms == 0, "C1 mist lock wait must be zero")
        calls += n
        current_sync = sample["gameTick"]
        for check in sample_checks:
            need(isinstance(check, dict), "mist check must be an object")
            tick, view_tick = check.get("tick"), check.get("viewTick")
            need(type(tick) is int and type(view_tick) is int, "invalid mist check clock")
            need(previous_sync <= tick < current_sync,
                 "mist check must follow collection and precede the next synchronization")
            need(last_check is None or tick > last_check, "non-monotonic mist check tick")
            if completed:
                need(view_tick == previous_sync and tick >= view_tick,
                     "C1 mist view identity or age mismatch")
            else:
                need(view_tick == -1, "locked mist control must have viewTick -1")
            eligible, active, overrides = (check.get(key) for key in
                                           ("eligible", "active", "overrides"))
            need(all(type(value) is int and value >= 0
                     for value in (eligible, active, overrides)), "invalid mist check counts")
            need(active <= eligible and overrides <= eligible,
                 "mist active or overrides exceeds eligible")
            inputs = {key: check.get(key) for key in ("coarseMax", "effectiveMax")}
            need(all(type(value) in (int, float) and math.isfinite(value) and value >= 0
                     for value in inputs.values()), "invalid mist effect inputs")
            checks.append(check)
            last_check = tick
        previous_sync = current_sync
    need(checks or not completed, "completedMist has no C1 checks")
    if not checks:
        return {"mode": mode, "checks": 0, "calls": calls, "ageTicks": None,
                "effectInputs": None, "counts": None}
    age = [check["tick"] - check["viewTick"] for check in checks if completed]
    fields = ("eligible", "active", "overrides", "coarseMax", "effectiveMax")
    return {
        "mode": mode, "checks": len(checks), "calls": calls,
        "ageTicks": distribution(age) if age else None,
        "effectInputs": {key: {"sum": sum(check[key] for check in checks),
                               "max": max(check[key] for check in checks)}
                         for key in fields},
    }


def observations(result, ticks, *, ports=PORTS, region_cells=None, vent_cells=(15, 31), duct_nodes=42,
                 closed_room_cells=None):
    if region_cells is None:
        region_cells = {"ductRoom": 35, "A": 35, "B": 15, "bathroom": 15}
    tables = {name: rows(result / f"{name}.csv")
              for name in ("trajectory", "flows", "vent", "fan", "topology")}
    for name, label, labels, fields in (
        ("trajectory", "region", region_cells, TRAJECTORY),
        ("flows", "port", ports, ("standardVolumeFlow",)),
        ("vent", None, (None,), VENT_FIELDS),
        ("fan", None, (None,), ("sampledSpeed", "spinFraction", "fanHeadPa", "fanWatts")),
        ("topology", None, (None,), ()),
    ):
        need(samples(tables[name], len(ticks) - 1, label, labels, fields) == ticks, f"{name} clocks")
    port_cells(tables["flows"], ports)
    states = [{} for _ in ticks]
    for row in tables["trajectory"]:
        region = row["region"]
        expect(row, {"cells": str(region_cells[region])}, "region")
        states[int(row["cycle"])].update(
            {f"region.{region}.{field}": float(row[field]) for field in TRAJECTORY})
    for row in tables["flows"]:
        states[int(row["cycle"])][f"flow.{row['port']}.standardVolumeFlow"] = float(row["standardVolumeFlow"])
    for row in tables["vent"]:
        cycle = int(row["cycle"])
        opened = OPEN <= cycle < CLOSE
        flag, count = str(int(opened)), str(vent_cells[opened])
        expect(row, {"commandOpen": flag, "actualOpen": flag, "portCells": count,
                     "bathroomCells": count, "aggregateCount": "3" if opened else "2"}, "vent")
        states[cycle].update({f"vent.{field}": float(row[field]) for field in VENT_FIELDS})
    for row in tables["topology"]:
        expect(row, {"doorOpen": "0", "grillePort": "insideA", "grilleOpen": "1",
                     "ductConnected": "1", "ductNodes": str(duct_nodes), "ductComponents": "1",
                     **{f"{port}Component": "0" for port in ports}}, "topology")
        if closed_room_cells is not None:
            expect(row, {"roomSealed": "1", "roomCells": str(closed_room_cells)}, "sealed primary room")
    for row in tables["fan"]:
        need(all(float(row[field]) == 0 for field in
                 ("commandPercent", "sampledSpeed", "spinFraction", "fanHeadPa", "fanWatts")),
             "fan must stay stopped")
    initial = {name: [row for row in table if row["cycle"] == "0"]
               for name, table in tables.items()}
    return states, initial


def physical_screen(states):
    metrics = {
        "maxGaugePa": max(abs(s[f"region.{r}.{field}"]) for s in states for r in B_REGIONS
                          for field in ("minGaugePa", "maxGaugePa")),
        "maxWindMps": max(s[f"region.{r}.maxWindMps"] for s in states for r in B_REGIONS),
        "minTempC": min(s[f"region.{r}.minTempC"] for s in states for r in B_REGIONS),
        "maxTempC": max(s[f"region.{r}.maxTempC"] for s in states for r in B_REGIONS),
        "maxGrilleQ": max(abs(s[f"flow.{p}.standardVolumeFlow"]) for s in states for p in PORTS),
    }
    return {
        "metrics": metrics,
        "limits": PHYSICAL_LIMITS,
        "withinOriginalScreen": all(metrics[k] >= v if k == "minTempC" else metrics[k] <= v
                                    for k, v in PHYSICAL_LIMITS.items()),
    }


def port_floor(samples, states):
    discarded = {}
    for cycle, sample in enumerate(samples, 1):
        mask = sample.get("portFloorMask")
        need(type(mask) is int and 0 <= mask < 128, "missing or invalid seven-window floor mask")
        expect(sample, {"generation": cycle, "components": [0] * 4, "seedPolicy": "WorkingOnly"},
               "floor topology")
        need(1 <= sample["factorBuilds"] <= 7 and 0 <= sample["krylovSteps"] <= 36
             and 0 <= sample["coarseSkips"] <= 3, "floor work")
        for key, limit in (("rawPa", 2000), ("storedPa", 2000), ("rawQ", 40), ("storedQ", 40)):
            need(0 <= sample[key] <= limit, "floor envelope")
        need([p["cell"] for p in sample["ports"]] == list(PORTS.values()), "floor port layout")
        for port, item in zip(PORTS, sample["ports"]):
            need(item["exactQ"] == item["recordedQ"] == states[cycle][f"flow.{port}.standardVolumeFlow"]
                 and abs(item["exactQ"]) <= 4, "floor Record / synchronized flow")
        if mask:
            discarded[cycle] = [i + 1 for i in range(7) if mask & (1 << i)]
    return discarded


def load_arm(root, *, diagnose_mist=False):
    result = root / "result"
    launch, run, trace = (obj(path) for path in
                          (root / "launcher.json", result / "run.json", result / "evidence.json"))
    fixture = obj(result / "fixture.json")
    speed = launch.get("speedProbe")
    need(speed in SPEEDS, f"unknown speedProbe {speed!r}")
    solver = launch.get("solver")
    need(solver in SOLVERS.values(), f"unsupported solver {solver!r}")
    immediate = solver == "RhsOnly"
    expect(launch, {
        "operation": "run", "scenario": "Default", "profile": "Off", "fixture": "B",
        "geometryVersion": 4, "warmup": 0, "measure": CYCLES,
        "roomWidth": 12, "roomHeight": 12, "corridorLength": 9, "corridorWidth": 1,
        "ventSchedule": "0:0,10:1,30:0", "fanSchedule": "0:0", "doorSchedule": "0:0",
        "grillePort": "insideA", "grilleSchedule": "0:1", "ductSchedule": "0:1",
        "matrixTrace": False, "runInBackground": True,
    }, "launcher")
    expect(fixture, {"fixture": "B", "geometryVersion": 4, "roomGaugePa": 200,
                     "lobePressureDifferencePa": 200, "ventOpenSpeedMps": 10}, "fixture")
    failed = diagnose_mist and run.get("status") == "aborted"
    count = run["measurementCompleted"] if failed else CYCLES
    if failed:
        need(immediate and launch.get("completedMist") is True and CLOSE <= count < CYCLES,
             "only a post-reclosure C1 quarantine can supply a diagnostic prefix")
        fault = dict(line.split("=", 1) for line in
                     (result / "b10-ordinary-fault.txt").read_text(encoding="utf-8-sig").splitlines())
        expect(fault, {"schema": "ao.b10.ordinary-fault.v1", "fault": "None", "settled": "True",
                       "saveEntryRejected": "True", "reentryBlocked": "True", "paused": "True",
                       "localTask": "Faulted", "pendingGas": "False", "completedSteps": str(count),
                       "observedSteps": str(count)}, "quarantine")
        need("uncertified stored block energy" in (result / "failure.txt").read_text(encoding="utf-8-sig")
             and (result / f"b10-port-block-rejected-{count+1:04}.csv").is_file(), "missing energy rejection")
    expect(run, {
        "schema": "ao.regression-window.v1", "status": "aborted" if failed else "completed",
        "reason": "ordinary_quarantined" if failed else "target_reached",
        "solver": solver, "profile": "Off", "scenario": "Default", "armTick": 1, "startTick": 6,
        "warmupTarget": 0, "warmupCompleted": 0, "pressureIterations": 24,
        "measurementTarget": CYCLES, "measurementCompleted": count, "jacobiConfigured": False,
        "intervalTicks": 6,
    }, "run")
    identity = {key: launch[key] for key in IDENTITY}
    need(all(identity.values()), "empty build or save identity")
    need(identity["baseSaveSha256"].lower() == SAVE.lower(), "unpinned B v4 prepared save")
    need(run["assemblyMvid"].lower() == identity["assemblyMvid"].lower(), "loaded assembly mismatch")
    expect(trace, {
        "schema": "ao.b10.independent-dispatch.v1" if immediate else "ao.legacy-regression.v1",
        "completedSolves": count, "mapId": run["mapId"], "startGameTick": run["startTick"],
        "exportGameTick": run["endTick"],
    }, "evidence")
    need(not any(result.glob("b10-direct-terminal-*.json")), "unexpected heavy terminal export")
    clocks, walls = [run["armTick"]], []
    need(len(trace["samples"]) == count, "synchronized evidence coverage")
    for cycle, sample in enumerate(trace["samples"], 1):
        expect(sample, {"cycle": cycle, "speed": speed, "sweeps": 7 if immediate else 24}, "sample")
        if immediate:
            expect(sample, {"path": "CoupledRhsSor", "numericalSchedule": "ImmediateGmres"}, "sample")
        else:
            need(sample["path"] == "PackedSor", "unexpected Legacy worker path")
        tick, wall = sample["gameTick"], sample["wallMs"]
        need(type(tick) is int and type(wall) in (int, float) and math.isfinite(wall),
             "invalid synchronization clock")
        need(wall > (walls[-1] if walls else 0), "non-increasing wall clock")
        clocks.append(tick)
        walls.append(wall)
    if failed:
        need(clocks[-1] <= int(fault["launchTick"]) <= run["endTick"], "invalid rejected launch")
    window(clocks, dict(run, endTick=clocks[-1]) if failed else run)
    states, initial = observations(result, clocks)
    ticks = [tick - clocks[0] for tick in clocks]
    arm = {
        "root": str(root),
        "cycles": count,
        "status": "QUARANTINED_PREFIX_ONLY" if failed else "completed",
        "rates": rates(clocks[1:], walls, run["startTick"]),
        "mistLock": mist_wait(trace["samples"]),
        "mist": mist_report(trace["samples"], launch, run, immediate),
        "firstSyncElapsedTick": ticks[1],
        "sealedSnapshots": {
            str(t): {"completed": i, "ageTicks": t - ticks[i], "state": states[i]}
            for t in (60, 90) if t < ticks[OPEN]
            for i in [bisect_right(ticks, t) - 1]
        },
        "firstOpenSyncElapsedTick": ticks[OPEN],
        "firstClosedSyncElapsedTick": ticks[CLOSE],
        "lastSyncElapsedTick": ticks[-1],
        "originalPhysicalScreen": None if failed else physical_screen(states),
    }
    if launch.get("b10PortFloor") is True:
        need(immediate and speed == "Normal" and launch.get("completedMist") is True,
             "unexpected port floor scope")
        arm["portFloorDiscards"] = port_floor(trace["samples"], states)
        if not failed:
            nominal = dict(line.split("=", 1) for line in
                           (result / "b10-ordinary-nominal.txt").read_text(encoding="utf-8-sig").splitlines())
            expect(nominal, {"schema": "ao.b10.ordinary-nominal.v1", "collections": "40",
                             "pendingGas": "False", "localConsumed": "True", "gasConsumed": "True",
                             "failure": "False"}, "floor queue/drain")
    else:
        need(all("portFloorMask" not in sample for sample in trace["samples"]), "unrequested port floor")
    if all("cost" in sample for sample in trace["samples"]):
        costs = [sample["cost"] for sample in trace["samples"]]
        need(all(c["frequency"] > 0 and c["solve"] > 0 for c in costs), "invalid worker timing")
        arm["workerSolveMs"] = distribution([1000 * c["solve"] / c["frequency"] for c in costs])
    key = ("Immediate" if immediate else "Legacy", speed)
    return key, identity, initial, arm, ticks, states


def changes(matched, states_a, states_b, compare_vent=True):
    """Summarize candidate minus baseline on a set of matched integer ticks."""
    if not matched:
        return None
    axes, cycles_a, cycles_b, ages_a, ages_b = zip(*matched)
    fields = {}
    for field in states_a[0]:
        if field.startswith("vent.") and not compare_vent:
            continue
        a = [states_a[cycle][field] for cycle in cycles_a]
        b = [states_b[cycle][field] for cycle in cycles_b]
        delta = [y - x for x, y in zip(a, b)]
        peak = max(range(len(delta)), key=lambda i: abs(delta[i]))
        fields[field] = {
            "meanSignedDelta": mean(delta),
            "meanAbsoluteDelta": mean(map(abs, delta)),
            "maxAbsoluteDelta": abs(delta[peak]),
            "peak": {"tick": axes[peak], "baseline": a[peak], "candidate": b[peak]},
        }
    return {"ticks": len(axes), "firstTick": axes[0], "lastTick": axes[-1],
            "baselineSampleAgeTicks": distribution(ages_a),
            "candidateSampleAgeTicks": distribution(ages_b), "fields": fields}


def matched_ticks(ticks_a, ticks_b, start, end, origin_a=0, origin_b=0):
    for tick in range(start, end + 1):
        a = bisect_right(ticks_a, tick + origin_a) - 1
        b = bisect_right(ticks_b, tick + origin_b) - 1
        yield tick, a, b, tick + origin_a - ticks_a[a], tick + origin_b - ticks_b[b]


def compare(baseline, candidate):
    ticks_a, states_a = baseline
    ticks_b, states_b = candidate
    # Exclude the pre-opening trajectory of either arm from the absolute clock comparison.
    start = max(ticks_a[OPEN], ticks_b[OPEN])
    end = min(ticks_a[-1], ticks_b[-1])
    pre_open_end = min(ticks_a[OPEN], ticks_b[OPEN]) - 1
    pre_open = list(matched_ticks(ticks_a, ticks_b, 0, pre_open_end))
    # The two vent phases can differ at the same elapsed tick because commands
    # are issued according to completed cycle count, not elapsed game ticks.
    phase_samples = {"bothOpen": [], "bothClosedAfterOpen": [], "differentVentPhase": []}
    for match in matched_ticks(ticks_a, ticks_b, start, end):
        _, a, b, _, _ = match
        open_a, open_b = OPEN <= a < CLOSE, OPEN <= b < CLOSE
        if open_a != open_b:
            phase = "differentVentPhase"
        else:
            phase = "bothOpen" if open_a else "bothClosedAfterOpen"
        phase_samples[phase].append(match)
    opening_ticks = min(ticks_a[CLOSE] - ticks_a[OPEN], ticks_b[CLOSE] - ticks_b[OPEN])
    recovery_ticks = min(ticks_a[-1] - ticks_a[CLOSE], ticks_b[-1] - ticks_b[CLOSE])
    opening = list(matched_ticks(ticks_a, ticks_b, 0, opening_ticks - 1, ticks_a[OPEN], ticks_b[OPEN]))
    recovery = list(matched_ticks(ticks_a, ticks_b, 0, recovery_ticks, ticks_a[CLOSE], ticks_b[CLOSE]))
    return {
        "firstOpenSyncTickDelta": ticks_b[OPEN] - ticks_a[OPEN],
        "firstClosedSyncTickDelta": ticks_b[CLOSE] - ticks_a[CLOSE],
        "sameElapsedGameTick": {
            "beforeEitherOpenSync": changes(pre_open, states_a, states_b, compare_vent=False),
            "postOpeningOverlapTicks": max(0, end - start + 1),
            "postOpeningFirstTick": start if start <= end else None,
            "postOpeningLastTick": end if start <= end else None,
            "ventPhaseMismatchTicks": len(phase_samples["differentVentPhase"]),
            **{name: changes(group, states_a, states_b, compare_vent=name == "bothOpen")
               for name, group in phase_samples.items()},
        },
        "eventRelativeGameTick": {
            "sinceFirstOpenSyncWhileBothOpen": changes(opening, states_a, states_b),
            "sinceFirstClosedSync": changes(recovery, states_a, states_b, compare_vent=False),
        },
    }


def inspect(roots, *, diagnose_mist=False, locked_superfast=None):
    evidence = {}
    expected_identity = expected_initial = None
    for root in roots:
        try:
            key, identity, initial, report, ticks, states = load_arm(root, diagnose_mist=diagnose_mist)
            need(key not in evidence, f"duplicate arm {key}")
            if expected_identity is None:
                expected_identity, expected_initial = identity, initial
            need(identity == expected_identity, "unmatched build, game or saved fixture")
            need(initial == expected_initial, "unmatched cycle-zero observations")
            evidence[key] = report, (ticks, states)
        except (ValueError, KeyError, OSError) as exc:
            raise ValueError(f"{root}: {exc}") from exc
    keys = [(solver, speed) for solver in SOLVERS for speed in SPEEDS]
    need(set(keys) == set(evidence), f"missing speed arms: {set(keys) - set(evidence)}")
    need(len({arm["mistLock"] is None for arm, _ in evidence.values()}) == 1,
         "mixed mist timing coverage")
    if diagnose_mist or locked_superfast is not None:
        for solver, speed in keys:
            mist = evidence[solver, speed][0]["mist"]
            need(mist and mist["mode"] == ("C1" if solver == "Immediate" else "locked"),
                 "expected C1 and locked Legacy pairing")
    pairs = [((solver, "Normal"), (solver, speed)) for solver in SOLVERS for speed in SPEEDS[1:]]
    pairs += [(("Legacy", speed), ("Immediate", speed)) for speed in SPEEDS]
    if locked_superfast is not None:
        key, identity, initial, report, ticks, states = load_arm(locked_superfast)
        need(key == ("Immediate", "Superfast") and report["mist"]
             and report["mist"]["mode"] == "locked" and identity == expected_identity
             and initial == expected_initial, "unmatched locked Superfast control")
        locked = ("LockedImmediate", "Superfast")
        keys.append(locked)
        evidence[locked] = report, (ticks, states)
        pairs.append((locked, key))
    comparisons = []
    for baseline, candidate in pairs:
        a, b = evidence[baseline], evidence[candidate]
        rate_a, rate_b = a[0]["rates"], b[0]["rates"]
        comparisons.append({
            "baseline": "/".join(baseline), "candidate": "/".join(candidate),
            "prefixOnly": min(a[0]["cycles"], b[0]["cycles"]) < CYCLES,
            "tpsRatio": rate_b["observedTps"] / rate_a["observedTps"],
            "synchronizationHzRatio": rate_b["synchronizationHz"] / rate_a["synchronizationHz"],
            **compare(a[1], b[1]),
        })
    return {
        "workload": "B v4 ordinary-clock VentCycle, stopped fan, 40 requested cycles per arm",
        "identity": expected_identity,
        "method": [
            "Rates use ticks and synchronized cycles per second of measured wall time. "
            "Whole-window rates start at measurement start. Adjacent-sync rates and gaps omit startup.",
            "A quarantined prefix ends at the last successful sync. Its rates exclude the failed cycle "
            "and do not qualify the full window. Mist age is time since synchronization, not since launch.",
            "Elapsed game ticks are relative to the cycle-zero observation. Every integer tick uses "
            "the latest synchronized observation at or before that tick, through the earlier run end.",
            "Same-clock comparison covers the interval before either first open synchronization "
            "and resumes after both arms have seen an open synchronization. Room pressure, "
            "temperature, wind and signed flow differences are grouped by observed vent phase. "
            "Vent air comparisons require both observed vents to be open.",
            "Event-relative comparisons align the first observed open and first observed reclosed "
            "synchronizations separately. The actual vent command precedes its synchronization.",
            "Differences are candidate minus baseline. Each compared tick has equal weight, so "
            "longer synchronization gaps repeat the previous observation for more ticks. Sample ages "
            "quantify this effect. Closed vent pressure and wind are zero sentinels.",
            "The rates describe these instrumented fixture runs. A single result per arm does not "
            "measure run-to-run variance. The observed trajectories and original physical screen "
            "do not establish conservation or numerical accuracy.",
        ],
        "arms": {"/".join(key): evidence[key][0] for key in keys},
        "comparisons": comparisons,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs=6, type=Path)
    parser.add_argument("--locked-superfast", type=Path, help="Additional same-build Immediate lock control")
    parser.add_argument("--diagnose-mist", action="store_true",
                        help="Include a quarantined C1 prefix for diagnosis only. No physical verdict.")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = inspect(args.roots, diagnose_mist=args.diagnose_mist, locked_superfast=args.locked_superfast)
    except ValueError as exc:
        parser.error(str(exc))
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
