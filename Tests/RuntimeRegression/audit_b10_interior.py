"""Check source-linked frozen interior solves against the archived B reference limits."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from scipy.sparse.linalg import spsolve

from audit_b04d_reference import LIMITS as POWERED_LIMITS, reference as powered_reference
from audit_b10_general_convergence import ARCHIVES, assemble, file_sha, receipts
from audit_b10_nominal_regional import DLL
from audit_b10_powered import MVID as POWERED_MVID, RUNS as POWERED_RUNS, SELECTED as POWERED_SOLVES
from audit_b10_r01_entry import PINS as R01_PINS
from audit_b10_vent import load_controls, peak, regions, rms
from inspect_b04_candidate import check as check_powered, vector
from inspect_b05_candidate import REFERENCE_KEYS, REFERENCE_LIMITS
from inspect_b06_r10_candidate import REGIONS, REGIONAL_LIMITS, regional_math
from inspect_b06_r10_candidate import REFERENCE_LIMITS as R10_LIMITS
from inspect_b06_vent_candidate import FIXED_OMEGA, PROJECTED_LIMIT, SAVE, close, finite, need, read
from inspect_b06_vent_candidate import REFERENCE_LIMITS as VENT_LIMITS
from inspect_b10_window_witness import verify

LATE = "0037/R10OpenPassive/20/40"
R10 = "0025/R10/200/1/setup-frozen"
B10_INPUTS = (LATE, R10, *(f"0044/R10OpenPassive/{pa}/{solve}" for pa in (20, 200) for solve in (1, 20, 40)))
VENT = "B06-0010/"
POWERED = "B04-0015/"
POWERED_SHA = "045996032daf5f235dd7af1d8186cf13d24bc741a7ffc287272464040733c27c"
SWEEPS = 24
PRESSURE_LIMIT = 2000


def load_inputs(runs, downloads):
    inputs = {}
    for label, row in receipts(downloads):
        if label not in B10_INPUTS:
            continue
        archive, _, pressure, solve, *_ = label.split("/")
        solve = int(solve)
        need(label not in inputs and row["solve"] == solve and row["open"] == [1, 1] and
             row["portCells"] == [2578, 2585], f"{label}: input identity")
        if archive == "0044":
            witness = verify(row, solve)
            need(len(set(witness["epochs"])) == 1, f"{label}: changed represented operator")
            if pressure == "20":
                need(np.array_equal(np.asarray(row["pn"], np.float32),
                                    np.asarray(row["windowWitness"][0]["pressureIn"], np.float32)),
                     f"{label}: archived start differs from pn")
        elif label == LATE:
            need(not row["coarseGroups"] and not row["ductGroups"], "0037: no-coarse failure witness")
        elif label == R10:
            need(len(row["coarseGroups"]) == 13, "0025: archived aggregate count")
        inputs[label] = (row, dict(archiveSha256=ARCHIVES[archive]))
    need(set(inputs) == set(B10_INPUTS), f"missing B10 inputs {set(B10_INPUTS) - set(inputs)}")
    _, vent = load_controls(runs)
    seeds = []
    for seed, (key, digest) in R01_PINS.items():
        archive, = (p for p in downloads.glob(f"AO-phase35-b09-{key}-*.zip") if file_sha(p) == digest)
        with ZipFile(archive) as z:
            name, = (n for n in z.namelist() if n.endswith("/b06-r10-record-0001.json"))
            row = json.loads(z.read(name))
        need(row["initialCoarseApplied"] and row["epochChangeMask"] == [0]*6 and row["finalEpoch"] == 1
             and row["open"] == [1,1] and row["exactFlow"] == row["recordedFlow"], "R01 control")
        seeds.append((f"R01/{seed}/1", row, dict(archiveSha256=digest, r01SeedPa=seed)))
    return [(label, *inputs[label]) for label in B10_INPUTS] + [
        (f"{VENT}{row['arm']}/200/{row['solve']}", row, dict(recordSha256=digest)) for row, digest, _ in vent
    ] + seeds


def load_powered_inputs(runs):
    inputs = []
    for arm, run_id in POWERED_RUNS.items():
        root = runs / run_id
        launch = read(root / "launcher.json")
        expected = dict(assemblyMvid=POWERED_MVID, fixture="B", scenario="Default", geometryVersion=4,
                        ductPressurePa=200, lobePressureDifferencePa=200, ventSchedule="0:0",
                        fanSchedule="0:0" if arm == "R08" else "0:100",
                        doorSchedule="0:0,10:1,30:0" if arm == "R05" else "0:0",
                        grilleSchedule="0:1,10:0,30:1" if arm in ("R06", "R07") else "0:1",
                        grillePort="outside" if arm == "R07" else "insideA",
                        ductSchedule="0:1,10:0,30:1" if arm == "R08" else "0:1")
        need(all(launch.get(k) == v for k, v in expected.items()) and launch["baseSaveSha256"].lower() == SAVE and
             launch["assemblySha256"].lower() == POWERED_SHA, f"{arm}: powered control request or build")
        control = check_powered(root, arm, joint=True, source_envelope=True, fixed_omega=True)
        need(control["recordedAndQueued"] == 40, f"{arm}: incomplete powered control history")
        for solve in POWERED_SOLVES:
            label = f"{POWERED}{arm}/{solve}"
            raw = (root / "result" / f"b04-record-{solve:04d}.json").read_bytes()
            row = json.loads(raw)
            need(row["finalEpoch"] == 1 and all(before == after == 1 for _, before, after in row["updates"]),
                 f"{label}: changed represented operator")
            middle = 10 < solve <= 30
            split = arm == "R08" and middle
            open_ports = [1, 1, 1, 1]
            if arm in ("R06", "R07") and middle:
                open_ports[2 if arm == "R06" else 1] = 0
            need(row["portCells"] == [2346, 2355, 4846, 7346] and row["order"] == [0, 1, 2, 3] and
                 row["open"] == open_ports and row["counts"] == ([2, 2] if split else [4]) and
                 row["components"] == ([0, 0, 1, 1] if split else [0, 0, 0, 0]), f"{label}: powered topology")
            # The archived checker authenticates the full response, including closed rows and columns.
            need(all(v == 0 for k in ("f0", "recordedFlow") for live, v in zip(row["open"], row[k], strict=True) if not live),
                 f"{label}: nonzero closed affine source or flow")
            archived = powered_reference(row, row, row["width"], row["height"])
            need(archived["control_max_q"] <= 4 and all(0 <= archived[k] <= limit for k, limit in
                 zip(REFERENCE_KEYS, POWERED_LIMITS[arm], strict=True)), f"{label}: archived reference screen")
            row["coarseGroups"] = [g["cells"] for g in row["groups"] + row["atmosphericGroups"]]
            inputs.append((label, row, dict(recordSha256=hashlib.sha256(raw).hexdigest(),
                                            controlAssemblySha256=POWERED_SHA, controlRunId=run_id)))
    return inputs


def request(label, row, cells, ports, response, offset):
    data = {key: row[key] for key in ("width", "height", "mask", "x", "z", "alpha", "beta", "pn", "rhs",
                                     "paPerUnit", "fPerQ", "coarseGroups")}
    components = np.full(len(row["open"]), -1)
    for index, (count, start) in enumerate(zip(row["counts"], row["starts"], strict=True)):
        components[row["order"][start:start + count]] = index
    active = np.flatnonzero(row["open"])
    need(np.all(components[active] >= 0) and np.array_equal(cells[ports], np.asarray(row["portCells"])[active]),
         f"{label}: packed port membership")
    b04_limits = label.startswith((VENT, POWERED))
    omega = row.get("omega")
    need(omega is not None or label in (LATE, R10), f"{label}: missing archived relaxation array")
    if omega is None:
        omega = [FIXED_OMEGA] * (row["width"] * row["height"])
    need(vector(omega, row["width"] * row["height"]) and all(0 < v < 2 for v in omega), f"{label}: relaxation array")
    data.update(interior=True, start=row["pressure" if label == LATE else "pn"], omega=omega,
                ports=cells[ports].tolist(), components=components[active].tolist(), response=response.tolist(),
                offset=offset.tolist(), flowLimitQ=40 if b04_limits else 20, recordLimitQ=4 if b04_limits else 6,
                pressureLimitPa=PRESSURE_LIMIT)
    return data


def run_managed(dll, label, data):
    with TemporaryDirectory() as tmp:
        source, output = Path(tmp) / "input.json", Path(tmp) / "output.json"
        source.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        run = subprocess.run(["dotnet", str(dll), "--grid-replay", str(source), str(output)],
                             capture_output=True, text=True)
        need(run.returncode == 0, f"{label}: {run.stderr.strip() or run.stdout.strip()}")
        return read(output)


def max_abs(values):
    return float(np.max(np.abs(values), initial=0))


def check_frames(label, result, flow_limit, raw_skew, detached=False):
    frames = result["frames"]
    need([f["sweep"] for f in frames] == list(range(0 if detached else 1, SWEEPS + 1)), f"{label}: sweep receipts")
    for frame in frames:
        need(finite(frame["maxPa"]) and 0 <= frame["maxPa"] <= PRESSURE_LIMIT and
             finite(frame["maxQ"]) and 0 <= frame["maxQ"] <= flow_limit, f"{label}: working guard")
        need(type(frame["coordinate"]) is bool and
             (not frame["coordinate"] or (not raw_skew and frame["sweep"] > 0)), f"{label}: update stencil")
        need(frame["residualGuard"] is raw_skew, f"{label}: guard mode disagrees with raw response")
        if frame["residualGuard"]:
            after, bound = frame["residualAfter"], frame["residualLimit"]
            need(finite(after) and finite(bound) and 0 <= after <= bound, f"{label}: stored residual guard")
        else:
            energy = frame["energyUpper"]
            need(finite(energy) and energy <= 0, f"{label}: stored energy guard")
    return frames


def compare(dll, label, row, evidence):
    cells, lookup, grid, op, rhs, ports, response, offset = assemble(row)
    data = request(label, row, cells, ports, response, offset)
    diag = grid.diagonal()
    pa, fq = row["paPerUnit"], row["fPerQ"]
    need(np.all(diag > 0) and np.all(np.asarray(op.sum(axis=1)) > 0), f"{label}: represented row margin")
    direct = spsolve(op, rhs)
    ref_res = max_abs((rhs - op @ direct) * pa / diag)
    need(np.isfinite(direct).all() and ref_res < 1e-8, f"{label}: direct reference residual")

    def affine(pressure):
        return offset + response @ pressure[ports]

    def stored(values):
        need(vector(values, len(lookup)), f"{label}: pressure coverage")
        field = np.asarray(values, np.float32).astype(float)
        need(np.isfinite(field).all() and not np.any(field[lookup < 0]), f"{label}: unsupported fixed or nonfinite pressure")
        return field

    start = stored(data["start"])
    archive = stored(row["pressure"])
    active = np.flatnonzero(row["open"])
    need(np.allclose(affine(archive[cells]), np.asarray(row["recordedFlow"])[active], atol=1e-12, rtol=1e-12),
         f"{label}: archived flow law")
    seed_pa, seed_q = max_abs(start) * pa, max_abs(affine(start[cells])) / fq
    seed = evidence.get("r01SeedPa")
    if seed:
        need(close(seed_pa, row["seedMaxPa"]) and close(seed_q, row["seedMaxQ"]), "R01 seed identity")
        data.update(flowLimitQ=row["flowLimitQ"], recordLimitQ=row["recordLimitQ"])
        rejected = run_managed(dll, label, data)
        need("Affine initial" in rejected.get("rejection", ""), "R01 WorkingOnly negative")
        data["r01SeedPa"] = seed
    else:
        need(seed_pa <= PRESSURE_LIMIT and seed_q <= data["flowLimitQ"], f"{label}: raw seed envelope")
    local = np.asarray(row["beta"], np.float32)[cells] == 0
    local[ports] = False
    count = int(np.count_nonzero(local))
    vent = label.startswith(VENT)
    powered = label.startswith(POWERED)
    if vent:
        threshold = VENT_LIMITS
    elif powered:
        threshold = dict(zip(REFERENCE_KEYS, POWERED_LIMITS[row["arm"]], strict=True))
    elif label == R10 or seed:
        threshold = R10_LIMITS
    else:
        threshold = dict(zip(REFERENCE_KEYS, REFERENCE_LIMITS["R11Open"], strict=True))
    result = dict(label=label, **evidence, start="archived-terminal" if label == LATE else "pn",
                  archivedOmega="omega" in row, omegaRange=[min(data["omega"]), max(data["omega"])],
                  seedMaxPa=seed_pa, seedMaxQ=seed_q, activeRows=len(cells), interiorRows=count,
                  responseSkew=max_abs(response - response.T), referenceResidualPa=ref_res, referenceLimits=threshold,
                  workingFlowLimitQ=data["flowLimitQ"], terminalFlowLimitQ=data["recordLimitQ"])
    if powered:
        result.update(activePortCells=data["ports"], activePortComponents=data["components"],
                      closedPortCells=[c for c, live in zip(row["portCells"], row["open"], strict=True) if not live])
    report = run_managed(dll, label, data)
    if "rejection" in report:
        need(isinstance(report["rejection"], str) and report["rejection"], f"{label}: malformed rejection")
        return dict(result, passScreens=False, rejection=report["rejection"])
    work = report["work"]
    need((work["sweeps"], work["interiorRows"], work["ports"]) == (SWEEPS, count, len(set(ports))) and
         all(type(work[k]) is int and work[k] > 0 for k in ("factorWork", "factorNonzeros")), f"{label}: work receipt")
    frames = check_frames(label, report, data["flowLimitQ"], result["responseSkew"] != 0, bool(seed))
    field = stored(report["pressure"])
    p = field[cells]
    need(vector(report["flow"], len(ports)) and np.allclose(affine(p), report["flow"], atol=1e-12, rtol=1e-12),
         f"{label}: affine flow at stored pressure")
    flow = np.asarray(report["flow"])
    terminal_q = max_abs(flow) / fq
    terminal_pa = max_abs(field) * pa
    need(all(actual <= final or close(actual, final) for actual, final in (
        (terminal_pa, frames[-1]["maxPa"]), (terminal_q, frames[-1]["maxQ"]),
    )), f"{label}: terminal state exceeds observed envelope")
    direct_flow = affine(direct)

    def scores(p, observed_flow):
        residual = rhs - op @ p
        delta, scaled = (p - direct) * pa, residual * pa / diag
        values = (rms(delta), max_abs(delta), rms(scaled), max_abs(scaled), max_abs(observed_flow - direct_flow) / fq)
        values = dict(zip(REFERENCE_KEYS, values, strict=True))
        return values, delta, scaled, residual

    metrics, delta, scaled, residual = scores(p, flow)
    original = [float(residual[lookup[g["cells"]]].sum()) for g in row["groups"]] if vent or powered else []
    coarse = [float(residual[lookup[group]].sum()) for group in row["coarseGroups"]]
    regional = {}
    regional_pass = True
    if label == R10 or seed:
        regional = regional_math(dict(row, pressure=field, recordedFlow=flow))
        regional_pass = all(regional[k]["rms"] <= limit for k, limit in REGIONAL_LIMITS.items())
    region_cells = regions(row, cells) if vent else REGIONS if label == R10 or seed else {}
    need(all(np.all(lookup[g] >= 0) for g in row["coarseGroups"]) and
         all(np.all(lookup[g] >= 0) for g in region_cells.values()), f"{label}: projection or region on fixed row")
    for name, group in region_cells.items():
        regional.setdefault(name, {}).update(pressureError=peak(delta[lookup[group]], group),
                                            pressureErrorRmsPa=rms(delta[lookup[group]]),
                                            normalizedResidual=peak(scaled[lookup[group]], group))
    direct_pass = all(0 <= metrics[k] <= limit for k, limit in threshold.items())
    projected_pass = max_abs(original + coarse) <= PROJECTED_LIMIT
    terminal_pass = terminal_q <= data["recordLimitQ"] and terminal_pa <= PRESSURE_LIMIT
    need(finite(report["elapsedMs"]) and report["elapsedMs"] > 0 and type(report["allocatedBytes"]) is int and
         report["allocatedBytes"] >= 0, f"{label}: cost receipt")
    return dict(result, reference=metrics, archivedTerminalReference=scores(archive[cells], affine(archive[cells]))[0],
                startReference=scores(start[cells], affine(start[cells]))[0],
                pressureError=peak(delta, cells), normalizedResidual=peak(scaled, cells),
                regions=regional, coarseProjected=coarse, originalProjected=original,
                flowByPort=[dict(cell=int(c), actualQ=float(f / fq), directQ=float(ref / fq))
                            for c, f, ref in zip(cells[ports], flow, direct_flow, strict=True)],
                terminalMaxPa=terminal_pa, terminalMaxQ=terminal_q, work=work, guards=frames,
                workingMaxPa=max(0 if seed else seed_pa, max(f["maxPa"] for f in frames)),
                workingMaxQ=max(0 if seed else seed_q, max(f["maxQ"] for f in frames)),
                passReference=direct_pass, passProjected=projected_pass, passRegional=regional_pass,
                passTerminal=terminal_pass, passScreens=direct_pass and projected_pass and regional_pass and terminal_pass,
                elapsedMs=report["elapsedMs"], allocatedBytes=report["allocatedBytes"])


def audit(runs, downloads, dll, powered=False):
    inputs = load_powered_inputs(runs) if powered else load_inputs(runs, downloads)
    digest = file_sha(dll)
    reports = [compare(dll, *case) for case in inputs]
    need(len(reports) == (24 if powered else 23) and file_sha(dll) == digest,
         "incomplete cohort or managed assembly changed")
    solved = [r for r in reports if "rejection" not in r]
    summary = dict(attempted=len(reports), solved=len(solved), passed=sum(r["passScreens"] for r in reports))
    if solved:
        summary.update(medianMs=median(r["elapsedMs"] for r in solved), maxMs=max(r["elapsedMs"] for r in solved),
                       medianAllocatedBytes=median(r["allocatedBytes"] for r in solved),
                       maxAllocatedBytes=max(r["allocatedBytes"] for r in solved),
                       worstReference={k: max(r["reference"][k] for r in solved) for k in REFERENCE_KEYS},
                       maxFactorNonzeros=max(r["work"]["factorNonzeros"] for r in solved),
                       maxFactorWork=max(r["work"]["factorWork"] for r in solved))
    return dict(managedAssemblySha256=digest, detachedOnly=True, launches=0, summary=summary, samples=reports)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path, help="directory containing the pinned vent or powered runs")
    parser.add_argument("--downloads", type=Path, default=Path.home() / "Downloads", help="directory of pinned B10 ZIPs")
    parser.add_argument("--dll", type=Path, default=DLL, help="built B10NoCoarseSchedule test assembly")
    parser.add_argument("--powered", action="store_true", help="check the 24 archived R05-R08 starts")
    args = parser.parse_args()
    print(json.dumps(audit(args.parent, args.downloads, args.dll, args.powered), indent=2, allow_nan=False))
