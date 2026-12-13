"""Compare detached pressure solves on the twelve archived B06-0010 starts."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import numpy as np
from scipy.sparse.linalg import spsolve

from audit_b10_general_convergence import assemble, file_sha
from audit_b10_nominal_regional import DLL
from inspect_b04_candidate import packed_flow, vector
from inspect_b06_vent_candidate import (
    B, BATH, PORTS, PROJECTED_LIMIT, REFERENCE_LIMITS, SAVE, SELECTED, VENT,
    check, close, finite, need, opened, read,
)

RUNS = {
    "OpenAggregate": "20261209_112431_300_3608d8c1da8946f6b25776f9b9bedada",
    "CycleAggregate": "20261209_112534_560_d3ec7e14d9b94ab6bb75561aa465698f",
}
MVID = "442012ce-1594-41da-aa40-c9eabe054225"
ASSEMBLY_SHA = "d4967738172920eca5ac199fde6097f5ce9bf9768aff8a7f172226083b7c9cd9"
WORKING_Q = 40
RECORD_Q = 4
PRESSURE_PA = 2000
IMMEDIATE_WORK = dict(sweeps=7, factorBuilds=1, krylovSteps=36, fullProducts=50,
                      gridSolves=43, projectionProducts=86)
PORT_LABELS = {cell: label for label, cell in PORTS.items()}


def load_controls(parent):
    archives, starts = {}, []
    for arm, run_id in RUNS.items():
        root = parent / run_id
        launch = read(root / "launcher.json")
        need((launch["assemblyMvid"].lower(), launch["assemblySha256"].lower(),
              launch["baseSaveSha256"].lower()) == (MVID, ASSEMBLY_SHA, SAVE),
             f"{arm}: control build or fixture identity")
        archived = check(root, arm)
        need(archived["allScreensPass"] and archived["recordedAndQueued"] == 40 and
             [row["solve"] for row in archived["references"]] == list(SELECTED),
             f"{arm}: archived control coverage or screen")
        archives[arm] = archived
        for sample in archived["references"]:
            solve = sample["solve"]
            raw = (root / "result" / f"b06-vent-record-{solve:04d}.json").read_bytes()
            row = json.loads(raw)
            need(row["finalEpoch"] == 1 and all(before == after == 1 for _, before, after in row["updates"]),
                 f"{arm}/{solve}: changing represented operator")
            need(packed_flow(row) == row["recordedFlow"], f"{arm}/{solve}: packed port order")
            starts.append((row, hashlib.sha256(raw).hexdigest(), sample))
    return archives, starts


def request(row, mode):
    data = {k: row[k] for k in (
        "arm", "solve", "airStamp", "width", "height", "mask", "x", "z", "alpha", "beta", "pn", "rhs",
        "omega", "paPerUnit", "fPerQ", "pressureLimitPa", "components", "recordedFlow", "coarseGroups",
        "groups", "atmosphericGroups", "enclosure", "frames", "updates", "initialResidual", "finalResidual",
        "order", "starts", "counts", "offsets", "packedY", "open", "portGroup",
    )}
    response = np.zeros((len(row["portCells"]),) * 2)
    for start, count, offset in zip(row["starts"], row["counts"], row["offsets"], strict=True):
        group = row["order"][start:start + count]
        response[np.ix_(group, group)] = np.asarray(row["packedY"][offset:offset + count**2]).reshape(count, count)
    data.update(ventB06=mode, start=row["pn"], terminal=row["pressure"], ports=row["portCells"],
                offset=row["f0"], response=response.tolist(), flowLimitQ=WORKING_Q, recordLimitQ=RECORD_Q)
    return data


def run_managed(dll, row, mode):
    with TemporaryDirectory() as directory:
        source, target = Path(directory) / "input.json", Path(directory) / "output.json"
        source.write_text(json.dumps(request(row, mode), allow_nan=False), encoding="utf-8")
        proc = subprocess.run(["dotnet", str(dll), "--grid-replay", str(source), str(target)],
                              capture_output=True, text=True)
        need(proc.returncode == 0, f"{row['arm']}/{row['solve']} {mode}: {proc.stderr.strip() or proc.stdout.strip()}")
        return read(target)


def check_control(row, control):
    label = f"{row['arm']}/{row['solve']} control"
    need(vector(control.get("pressure"), row["width"] * row["height"]) and
         np.array_equal(np.asarray(control["pressure"], np.float32), np.asarray(row["pressure"], np.float32)),
         f"{label}: stored pressure mismatch")
    need(control.get("flow") == row["recordedFlow"], f"{label}: stored affine flow mismatch")
    need(control.get("updates") == row["updates"], f"{label}: update cadence or epoch mismatch")
    for key in ("initialResidual", "finalResidual"):
        other = control.get(key)
        need(vector(other, 3) and other[0] == row[key][0] and
             all(close(a, b) for a, b in zip(other[1:], row[key][1:], strict=True)),
             f"{label}: {key} mismatch")
    frames = control.get("frames")
    need(isinstance(frames, list) and len(frames) == 24, f"{label}: frame coverage")
    for found, expected in zip(frames, row["frames"], strict=True):
        need(found.keys() == expected.keys(), f"{label}: frame {expected['sweep']} guard fields")
        for key, value in expected.items():
            actual = found[key]
            if key in ("sweep", "epoch", "jointRows", "jointGroups") or type(value) is bool:
                same = type(actual) is type(value) and actual == value
            elif finite(value):
                same = close(actual, value)
            else:
                same = actual == value
            need(same, f"{label}: frame {expected['sweep']} {key} differs ({actual!r}, archived {value!r})")


def check_candidate_frames(row, name, answer):
    frames, work = answer["frames"], answer["work"]
    need(frames and [f["sweep"] for f in frames] == list(range(1, work["sweeps"] + 1)), f"{name}: sweep receipts")
    need(all(f["epoch"] == 1 and type(f["coarse"]) is bool and
             finite(f["maxPa"]) and 0 <= f["maxPa"] <= PRESSURE_PA and
             finite(f["maxQ"]) and 0 <= f["maxQ"] <= WORKING_Q for f in frames), f"{name}: stored envelope")
    coarse = [f for f in frames if f["coarse"]]
    if name == "immediate":
        need(all(work.get(k) == v for k, v in IMMEDIATE_WORK.items()) and
             [f["sweep"] for f in coarse] == [2, 4, 7], "Immediate: work or coarse cadence")
        for frame in frames:
            need(type(frame["residualGuard"]) is bool, "Immediate: guard mode")
            for stage in (("block", "coarse") if frame["coarse"] else ("block",)):
                if stage == "coarse" and "coarseSkippedEnergyUpper" in frame:
                    need(frame["residualGuard"] is False and finite(frame["coarseSkippedEnergyUpper"]) and
                         frame["coarseSkippedEnergyUpper"] > 0 and frame["coarseUnchanged"] is True,
                         "Immediate: discarded energy guard")
                elif frame["residualGuard"]:
                    check_residual(frame, stage)
                else:
                    upper = frame[stage + "EnergyUpper"]
                    need(finite(upper) and upper <= 0, "Immediate: up-gradient stored update")
    else:
        need([f["sweep"] for f in coarse] == [8, 16, 24] and
             work == dict(sweeps=24, aggregatePasses=72, enclosureSolves=3),
             f"{row['arm']}/{row['solve']} repair: packed sweep or coarse cadence")
        for frame in coarse:
            check_residual(frame, "aggregate")
            check_residual(frame, "coarse")
            if not row["frames"][frame["sweep"] - 1]["residualGuard"]:
                upper = frame["aggregateEnergyUpper"]
                need(finite(upper) and upper <= 0, "repair: stored aggregate energy")
                if "coarseSkippedEnergyUpper" in frame:
                    upper = frame["coarseSkippedEnergyUpper"]
                    need(finite(upper) and upper > 0 and frame["coarseUnchanged"] is True,
                         "repair: discarded enclosure store")
                else:
                    upper = frame["coarseEnergyUpper"]
                    need(finite(upper) and upper <= 0, "repair: stored enclosure energy")


def check_residual(frame, stage):
    after, limit = (frame[stage + suffix] for suffix in ("ResidualAfter", "ResidualLimit"))
    need(finite(after) and finite(limit) and 0 <= after <= limit, f"{stage}: stored residual guard")


def rms(values):
    return float(np.sqrt(np.mean(values**2)))


def peak(values, cells):
    i = int(np.argmax(np.abs(values)))
    return dict(cell=int(cells[i]), signedPa=float(values[i]), maxAbsPa=float(abs(values[i])))


def regions(row, cells):
    port_groups = dict(zip(row["portCells"], row["portGroup"], strict=True))
    groups = row["groups"]
    result = {
        "ductRoom": groups[port_groups[PORTS["inside"]]]["cells"],
        "A": groups[port_groups[PORTS["insideA"]]]["cells"],
        "B": sorted(B),
        "bathroom": sorted(BATH),
        "independentEnclosure": next(g["cells"] for g in row["atmosphericGroups"] if len(g["cells"]) == 163),
    }
    if opened(row["arm"], row["solve"]):
        result["vent"] = [VENT]
    result["remainingActiveCells"] = np.setdiff1d(cells, np.concatenate(list(result.values())))
    return {k: np.asarray(v, dtype=int) for k, v in result.items()}


def compare_terminals(row, archived, answers):
    cells, lookup, grid, op, rhs, ports, response, offset = assemble(row)
    diag = grid.diagonal()
    direct = spsolve(op, rhs)
    pa, f_per_q = row["paPerUnit"], row["fPerQ"]
    direct_residual = float(np.max(abs((rhs - op @ direct) / diag)) * pa)
    need(np.isfinite(direct).all() and finite(direct_residual) and direct_residual < 1e-8,
         "independent direct reference residual")
    project = [[lookup[group] for group in groups] for groups in (
        [g["cells"] for g in row["groups"]], row["coarseGroups"],
    )]
    by_region = regions(row, cells)
    need(all(np.all(group >= 0) for groups in project for group in groups) and
         all(len(group) and np.all(lookup[group] >= 0) for group in by_region.values()), "region or projection on fixed row")
    flow_ref_q = (offset + response @ direct[ports]) / f_per_q
    seed = np.asarray(row["pn"], np.float32)
    seed_q = np.asarray(packed_flow(dict(row, recordedPressure=[float(seed[c]) for c in row["portCells"]]))) / f_per_q
    seed_pa = float(np.max(abs(seed.astype(float))) * pa)
    need(seed_pa <= PRESSURE_PA and np.max(abs(seed_q)) <= WORKING_Q, "raw seed envelope")
    result = {}
    for name, answer in answers.items():
        if answer.get("rejection") is not None:
            need(name != "control" and isinstance(answer["rejection"], str) and answer["rejection"],
                 f"{name}: malformed rejection")
            result[name] = dict(passScreens=False, rejection=answer["rejection"])
            continue
        if name != "control":
            check_candidate_frames(row, name, answer)
        need(vector(answer.get("pressure"), len(lookup)) and vector(answer.get("flow"), len(ports)),
             f"{name}: terminal coverage")
        pressure = np.asarray(answer["pressure"], np.float32).astype(float)
        need(np.isfinite(pressure).all() and not np.any(pressure[lookup < 0]), f"{name}: fixed pressure or nonfinite store")
        stored_ports = pressure[row["portCells"]].tolist()
        need(all(close(a, b) for a, b in zip(packed_flow(dict(row, recordedPressure=stored_ports)),
                                                  answer["flow"], strict=True)), f"{name}: affine flow at stored pressure")
        flow_q = np.asarray(answer["flow"]) / f_per_q
        res = rhs - op @ pressure[cells]
        res[ports] += offset + response @ pressure[cells[ports]] - np.asarray(answer["flow"])
        delta, normalized = (pressure[cells] - direct) * pa, (res / diag) * pa
        metrics = dict(control_error_rms_pa=rms(delta), control_error_max_pa=float(max(abs(delta))),
                       control_res_rms_pa=rms(normalized), control_res_max_pa=float(max(abs(normalized))),
                       control_flow_error_q=float(max(abs(flow_q - flow_ref_q))))
        original, refined = ([float(res[group].sum()) for group in groups] for groups in project)
        if name == "control":
            need(all(close(metrics[k], archived["reference"][k]) for k in metrics) and
                 all(close(x, y) for x, y in zip(original, archived["projected"], strict=True)) and
                 all(close(x, y) for x, y in zip(refined, archived["aggregateProjected"], strict=True)),
                 "archived control reference or projected metrics mismatch")
        flow = {PORT_LABELS[cell]: dict(actualQ=float(flow_q[i]), directQ=float(flow_ref_q[i]),
                                        signedErrorQ=float(flow_q[i] - flow_ref_q[i]))
                for i, cell in enumerate(row["portCells"])}
        terminal_pa, terminal_q = float(max(abs(pressure)) * pa), float(max(abs(flow_q)))
        frames = answer["frames"]
        need(finite(answer["elapsedMs"]) and answer["elapsedMs"] > 0 and
             type(answer["allocatedBytes"]) is int and answer["allocatedBytes"] >= 0, f"{name}: cost receipt")
        direct_ok = all(0 <= metrics[k] <= limit for k, limit in REFERENCE_LIMITS.items())
        projected_ok = all(abs(v) <= PROJECTED_LIMIT for v in original + refined)
        terminal_ok = terminal_pa <= PRESSURE_PA and terminal_q <= RECORD_Q
        result[name] = dict(reference=metrics, passReference=direct_ok, passProjected=projected_ok,
                            passTerminal=terminal_ok, passScreens=direct_ok and projected_ok and terminal_ok,
                            projected=original, refinedProjected=refined, flowByPort=flow,
                            pressureError=peak(delta, cells), normalizedResidual=peak(normalized, cells),
                            regions={key: dict(cells=len(group), pressureError=peak(delta[lookup[group]], group),
                                               pressureErrorRmsPa=rms(delta[lookup[group]]),
                                               normalizedResidual=peak(normalized[lookup[group]], group),
                                               signedResidual=float(res[lookup[group]].sum()))
                                     for key, group in by_region.items()},
                            terminalMaxPa=terminal_pa, terminalMaxQ=terminal_q,
                            workingMaxPa=max(seed_pa, max(f["maxPa"] for f in frames)),
                            workingMaxQ=max(float(max(abs(seed_q))), max(f["maxQ"] for f in frames)),
                            workingFramesOver500Pa=[f["sweep"] for f in frames if f["maxPa"] > 500],
                            coarseEnergySkips=[f["sweep"] for f in frames if "coarseSkippedEnergyUpper" in f],
                            guards=frames,
                            elapsedMs=answer["elapsedMs"], allocatedBytes=answer["allocatedBytes"],
                            work=answer.get("work", dict(sweeps=24, coarseCorrections=3)))
    return dict(referenceResidualMaxPa=direct_residual, seedMaxPa=seed_pa, seedMaxQ=float(max(abs(seed_q))),
                **result)


def summary(rows, name):
    solved = [r[name] for r in rows if "rejection" not in r[name]]
    result = dict(passed=sum(r["passScreens"] for r in solved), solved=len(solved), total=len(rows))
    if solved:
        times = [r["elapsedMs"] for r in solved]
        # B10-0066 measured 3.37 ms median worker time outside its prepared Immediate solve.
        # This historical addend gives a scale estimate. It cannot bound preparation or collection here.
        result.update(worstReference={k: max(r["reference"][k] for r in solved) for k in REFERENCE_LIMITS},
                      worstOriginalProjected=max(abs(v) for r in solved for v in r["projected"]),
                      worstRefinedProjected=max(abs(v) for r in solved for v in r["refinedProjected"]),
                      maxWorkingPa=max(r["workingMaxPa"] for r in solved), maxWorkingQ=max(r["workingMaxQ"] for r in solved),
                      maxTerminalPa=max(r["terminalMaxPa"] for r in solved), maxTerminalQ=max(r["terminalMaxQ"] for r in solved),
                      detachedMedianMs=median(times), detachedWorstMs=max(times),
                      historicalWorkerEstimateMedianMs=median(times) + 3.37,
                      historicalWorkerEstimateWorstMs=max(times) + 3.37,
                      allocatedMedianBytes=median(r["allocatedBytes"] for r in solved),
                      allocatedMaxBytes=max(r["allocatedBytes"] for r in solved))
    return result


def audit(parent, dll, control_only=False):
    archive, starts = load_controls(parent)
    need(len(starts) == len(RUNS) * len(SELECTED), "incomplete B06 preflight")
    managed_sha = file_sha(dll)
    # Finish the entire control preflight before asking the runner for either comparison arm.
    controls = []
    for row, digest, old in starts:
        control = run_managed(dll, row, "control")["control"]
        check_control(row, control)
        metrics = compare_terminals(row, old, {"control": control})
        need(metrics["control"]["passScreens"], f"{row['arm']}/{row['solve']}: control numerical screen")
        controls.append(dict(arm=row["arm"], solve=row["solve"], recordSha256=digest, **metrics))
    rows = controls
    if not control_only:
        rows = []
        for row, digest, old in starts:
            answers = run_managed(dll, row, "compare")
            check_control(row, answers["control"])
            metrics = compare_terminals(row, old, {key: answers[key] for key in ("control", "immediate", "repair")})
            need(metrics["control"]["passScreens"], f"{row['arm']}/{row['solve']}: measured control screen")
            rows.append(dict(arm=row["arm"], solve=row["solve"], recordSha256=digest, **metrics))
    need(file_sha(dll) == managed_sha, "managed assembly changed during the comparison")
    arms = ("control",) if control_only else ("control", "immediate", "repair")
    return dict(controlEvidence=dict(runs=RUNS, assemblyMvid=MVID, assemblySha256=ASSEMBLY_SHA, saveSha256=SAVE,
                                     history=archive, reproducedStarts=len(controls)),
                managedAssemblySha256=managed_sha, detachedOnly=True, launches=0, samples=rows,
                summary={name: summary(rows, name) for name in arms},
                provisionalNormalWindowMs=100, historicalOutsidePreparedWorkerMs=3.37)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path, help="directory containing the two pinned run directories")
    parser.add_argument("--dll", type=Path, default=DLL, help="built B10NoCoarseSchedule test assembly")
    parser.add_argument("--control-only", action="store_true", help="stop after reproducing the archived controls")
    args = parser.parse_args()
    print(json.dumps(audit(args.parent, args.dll, args.control_only), indent=2, allow_nan=False))
