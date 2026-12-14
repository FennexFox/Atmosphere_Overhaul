#!/usr/bin/env python3
"""Offline audit of the six historical passive B2/B v1 R02 receipts.

Example (PowerShell):
  python Tests/RuntimeRegression/audit_passive_r02_batch.py `
    "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression/20261206_113*"

This binds each result to its launcher and prepared-save receipt, runs the
single-run inspector, checks the complete B2/B x solver matrix, and prints
SHA-256 fingerprints plus observed pressure/flow summaries. It does not launch
RimWorld and does not declare a physical acceptance gate.
"""

from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path


SOLVERS = ("CoupledCoarse", "RhsOnly", "Legacy")
EXPECTED_RESULT_FILES = {
    "evidence.json",
    "fixture.json",
    "flows.csv",
    "mods.txt",
    "progress.tsv",
    "run.json",
    "trajectory.csv",
}
INSPECTOR = Path(__file__).with_name("inspect_run.py")


class AuditError(Exception):
    pass


def need(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def read_json(path: Path) -> dict:
    with path.open(encoding="utf-8-sig") as stream:
        value = json.load(stream)
    need(isinstance(value, dict), f"{path.name} must contain a JSON object")
    return value


def finite(value: str, label: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as ex:
        raise AuditError(f"invalid numeric {label}: {value!r}") from ex
    need(math.isfinite(number), f"nonfinite {label}")
    return number


def discover(specifications: list[str]) -> list[Path]:
    runs: list[Path] = []
    for specification in specifications:
        matches = [Path(x) for x in glob.glob(specification)] or [Path(specification)]
        for match in matches:
            if (match / "launcher.json").is_file():
                runs.append(match)
            elif match.is_dir():
                runs.extend(sorted(p for p in match.iterdir() if p.is_dir() and (p / "launcher.json").is_file()))
            else:
                raise AuditError(f"no run directory or matching path: {match}")
    unique = {p.resolve() for p in runs}
    return sorted(unique, key=lambda p: p.name)


def result_fingerprint(result_dir: Path) -> tuple[str, list[tuple[str, str]]]:
    members = sorted((p for p in result_dir.iterdir() if p.is_file()), key=lambda p: p.name)
    names = {p.name for p in members}
    need(names == EXPECTED_RESULT_FILES, f"unexpected result members: {sorted(names ^ EXPECTED_RESULT_FILES)}")
    hashes = [(p.name, sha256(p)) for p in members]
    canonical = "".join(f"{name}\t{digest}\n" for name, digest in hashes).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest().upper(), hashes


def inspect_single(run_root: Path, launch: dict) -> str:
    result = run_root / "result"
    command = [
        sys.executable,
        str(INSPECTOR),
        str(result),
        "--expect-fixture",
        launch["fixture"],
        "--expect-duct-pressure-pa",
        "200",
        "--expect-lobe-pressure-difference-pa",
        "200",
        "--expect-launcher",
        str(run_root / "launcher.json"),
        "--expect-mvid",
        launch["assemblyMvid"],
    ]
    completed = subprocess.run(command, text=True, capture_output=True, check=False)
    output = completed.stdout.strip()
    if completed.stderr.strip():
        output += ("\n" if output else "") + completed.stderr.strip()
    need(completed.returncode == 0, f"inspect_run.py failed for {run_root.name}:\n{output}")
    return output


def inspect_run_root(run_root: Path) -> dict:
    launch_path = run_root / "launcher.json"
    fixture_base_path = run_root / "fixture-base.txt"
    diff_path = run_root / "tracked-diff.txt"
    save_path = run_root / "Saves" / "ao-regression-base.rws"
    result_dir = run_root / "result"
    launch = read_json(launch_path)
    window = read_json(result_dir / "run.json")
    fixture = read_json(result_dir / "fixture.json")
    evidence = read_json(result_dir / "evidence.json")

    need(launch.get("schema") == "ao.regression-launch.v1" and launch.get("operation") == "run",
         "invalid launcher identity")
    need(launch.get("fixture") in ("B2", "B") and launch.get("solver") in SOLVERS,
         "not a passive B2/B solver run")
    need(launch.get("scenario", "Default") == "Default" and launch.get("geometryVersion", 1) == 1,
         "not the historical passive v1 geometry")
    need(launch.get("profile") == "Off" and launch.get("warmup") == 0 and launch.get("measure") == 100,
         "unexpected profile or run length")
    need(launch.get("ductPressurePa") == 200 and launch.get("lobePressureDifferencePa") == 200,
         "unexpected initial pressure seeds")
    need(window.get("schema") == "ao.regression-window.v1" and window.get("status") == "completed"
         and window.get("reason") == "target_reached" and window.get("measurementCompleted") == 100
         and window.get("measurementTarget") == 100 and window.get("warmupCompleted") == 0
         and window.get("intervalTicks") == 6 and window.get("pressureIterations") == 24,
         "run receipt is incomplete or uses different settings")

    need(fixture.get("schema") == "ao.regression-fixture.v1" and fixture.get("fixture") == launch["fixture"],
         "fixture receipt differs from launcher")
    need((fixture.get("originX"), fixture.get("originZ")) == (89, 4), "unexpected fixture origin")
    need((fixture.get("ductRoomCells"), fixture.get("aCells"), fixture.get("bCells"), fixture.get("corridorCells"))
         == ((35, 35, 0, 0) if launch["fixture"] == "B2" else (35, 35, 35, 0)),
         "fixture room membership/counts differ from passive v1")
    need((fixture.get("roomGaugePa"), fixture.get("lobePressureDifferencePa"), fixture.get("aGaugePa"),
          fixture.get("bGaugePa"), fixture.get("outsideGaugePa"), fixture.get("seedTempC"))
         == (200, 200, 100, -100, 0, 21), "fixture initial state differs from passive v1")

    need(fixture_base_path.is_file() and save_path.is_file() and diff_path.is_file(),
         "missing launcher-adjacent provenance receipt")
    base_fields = next(csv.reader([fixture_base_path.read_text(encoding="utf-8-sig").strip()]))
    need(len(base_fields) == 13 and base_fields[0] == "ao.fixture-base.v1"
         and base_fields[1] == launch["fixture"] and base_fields[2:8] == ["12", "12", "9", "1", "89", "4"]
         and base_fields[8:12] == ["1", "0", "250", "250"], "prepared-save manifest is not v1 or differs")
    save_hash = sha256(save_path)
    need(save_hash == launch.get("baseSaveSha256") == base_fields[12], "prepared-save hash mismatch")

    trajectory_path = result_dir / "trajectory.csv"
    flow_path = result_dir / "flows.csv"
    with trajectory_path.open(encoding="utf-8-sig", newline="") as stream:
        trajectory = list(csv.DictReader(stream))
    regions = ["ductRoom", "A"] + (["B"] if launch["fixture"] == "B" else [])
    region_counts = Counter(row["region"] for row in trajectory)
    need(set(region_counts) == set(regions) and all(region_counts[name] == 101 for name in regions),
         "trajectory does not contain every room for cycles 0..100")
    by_region: dict[str, list[dict]] = defaultdict(list)
    per_cycle: dict[int, dict[str, float]] = defaultdict(dict)
    peak_abs_gauge = 0.0
    for row in trajectory:
        cycle = int(row["cycle"])
        need(0 <= cycle <= 100 and int(row["cells"]) == 35, "trajectory room/cycle membership mismatch")
        mean = finite(row["meanGaugePa"], "meanGaugePa")
        minimum = finite(row["minGaugePa"], "minGaugePa")
        maximum = finite(row["maxGaugePa"], "maxGaugePa")
        finite(row["minTempC"], "minTempC")
        finite(row["maxTempC"], "maxTempC")
        finite(row["maxWindMps"], "maxWindMps")
        need(minimum <= mean <= maximum, "trajectory pressure extrema do not contain mean")
        peak_abs_gauge = max(peak_abs_gauge, abs(minimum), abs(maximum))
        per_cycle[cycle][row["region"]] = mean
        by_region[row["region"]].append(row)
    need(set(per_cycle) == set(range(101)) and all(set(v) == set(regions) for v in per_cycle.values()),
         "trajectory cycle coverage mismatch")
    max_room_mean_spread = max(max(values.values()) - min(values.values()) for values in per_cycle.values())
    final_means = {name: finite(next(r["meanGaugePa"] for r in by_region[name] if int(r["cycle"]) == 100), "final room mean")
                   for name in regions}

    origin_x, origin_z = fixture["originX"], fixture["originZ"]
    expected_ports = {
        "inside": (origin_x + 7, origin_z + 5),
        "outside": (origin_x + 14, origin_z + 5),
        "insideA": (origin_x + 7, origin_z + 15),
    }
    if launch["fixture"] == "B":
        expected_ports["insideB"] = (origin_x + 7, origin_z + 25)
    with flow_path.open(encoding="utf-8-sig", newline="") as stream:
        flows = list(csv.DictReader(stream))
    flow_counts = Counter((int(row["cycle"]), row["port"]) for row in flows)
    need(set((cycle, port) for cycle, port in flow_counts) ==
         {(cycle, port) for cycle in range(101) for port in expected_ports}
         and all(count == 1 for count in flow_counts.values()), "flow port/cycle membership mismatch")
    final_flows: dict[str, float] = {}
    for row in flows:
        port = row["port"]
        need(port in expected_ports and (int(row["x"]), int(row["z"])) == expected_ports[port],
             f"port-to-coordinate mismatch for {port}")
        value = finite(row["standardVolumeFlow"], "standardVolumeFlow")
        if int(row["cycle"]) == 100:
            final_flows[port] = value

    if evidence.get("schema") == "ao.coupled-diagnostics.v1":
        summary = evidence.get("summary", {})
        samples = evidence.get("samples", [])
        need(summary.get("completedCoupledSolves") == 100 and summary.get("failedCoupledSolves") == 0
             and summary.get("invalidSamples") == 0
             and summary.get("sampledSolves") == len(samples) and len(samples) == 11,
             "coupled diagnostic sample/window mismatch")
        need(summary.get("maxSampledRecordedFlowGapSolverUnits") == 0
             and summary.get("maxSampledRecordedPortPressureGapPa") == 0,
             "sampled recorded flow/pressure gap is nonzero")
        for sample in samples:
            need(sample.get("ductComponents") == 1 and
                 sample.get("ductNodes") == (24 if launch["fixture"] == "B2" else 40),
                 "unexpected passive duct connectivity")
            need(sample.get("validFinalSample") is True and sample.get("nozzlePumps") == 0 and sample.get("fanCount") == 0
                 and sample.get("fanSpeeds") == [] and sample.get("portCount") == len(expected_ports)
                 and sample.get("recorded") is True, "sample is not a passive open-port record")
            ports = sample.get("ports", [])
            need(len(ports) == len(expected_ports), "sample omits a port")
            for port, coordinate in zip(ports, expected_ports.values()):
                need((port.get("x"), port.get("z")) == coordinate and port.get("open") is True,
                     "sample port coordinate/open-state mismatch")
            need(sample["mode"] == launch["solver"] and all(p["ductComponent"] == 0 for p in ports),
                 "sample solver or common duct mismatch")
            if sample["mode"] == "CoupledCoarse":
                rooms = set()
                for name, port in zip(expected_ports, ports):
                    exterior = name == "outside"
                    need(port["basisStatus"] == ("open_component" if exterior else "selected"),
                         f"{name} has the wrong enclosure status")
                    if not exterior:
                        rooms.add(port["airMoverComponent"])
                components = {port["airMoverComponent"] for port in ports}
                need(None not in components and len(components) == len(ports), "shared or missing enclosure")
                need(len(sample["corrections"]) == 3, "incomplete correction history")
                for correction in sample["corrections"]:
                    groups = correction["groupDetails"]
                    need(len(groups) == len(rooms) and {g["component"] for g in groups} == rooms
                         and all(g["cells"] == 35 for g in groups), "port-to-room correction mismatch")
        last_sample = max(samples, key=lambda sample: sample["solve"])
        for port, coordinate in zip(last_sample["ports"], expected_ports):
            need(abs(port["recordedFlowM3PerSec"] - final_flows[coordinate]) <= 1e-12,
                 f"cycle 100 {coordinate} flow differs from final diagnostic receipt")
    else:
        need(evidence.get("schema") == "ao.legacy-regression.v1" and evidence.get("completedSolves") == 100
             and len(evidence.get("samples", [])) == 100,
             "legacy evidence does not cover all 100 solves")

    output = inspect_single(run_root, launch)
    result_hash, member_hashes = result_fingerprint(result_dir)
    diff_hash = sha256(diff_path)
    return {
        "root": run_root,
        "launch": launch,
        "fixture": fixture,
        "window": window,
        "save_sha256": save_hash,
        "launcher_sha256": sha256(launch_path),
        "fixture_base_sha256": sha256(fixture_base_path),
        "tracked_diff_sha256": diff_hash,
        "result_manifest_sha256": result_hash,
        "result_member_hashes": member_hashes,
        "peak_abs_gauge": peak_abs_gauge,
        "max_room_mean_spread": max_room_mean_spread,
        "final_means": final_means,
        "final_flows": final_flows,
        "flow_gap": evidence.get("summary", {}).get("maxSampledRecordedFlowGapSolverUnits"),
        "inspector_output": output,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="run directories, a parent directory, or quoted glob patterns")
    parser.add_argument("--member-hashes", action="store_true", help="print SHA-256 for every raw result member")
    args = parser.parse_args()
    try:
        roots = discover(args.paths)
        need(len(roots) == 6, f"expected six completed runs; found {len(roots)}")
        reports = [inspect_run_root(root) for root in roots]
        expected = {(fixture, solver) for fixture in ("B2", "B") for solver in SOLVERS}
        observed = [(r["launch"]["fixture"], r["launch"]["solver"]) for r in reports]
        need(set(observed) == expected and len(set(observed)) == 6, "incomplete or duplicate B2/B solver matrix")
        identities = {(r["launch"]["revision"], r["launch"]["gameVersion"], r["launch"]["assemblyMvid"],
                       r["launch"]["assemblySha256"]) for r in reports}
        need(len(identities) == 1, "runs do not share one source/build identity")
        diffs = {r["tracked_diff_sha256"] for r in reports}
        need(len(diffs) == 1, "captured tracked diffs differ across runs")
        for fixture in ("B2", "B"):
            members = [r for r in reports if r["launch"]["fixture"] == fixture]
            need(len({r["save_sha256"] for r in members}) == 1
                 and len({r["fixture_base_sha256"] for r in members}) == 1,
                 f"{fixture} solver arms do not share one prepared base")
        print("PASS: six passive v1 B2/B raw receipts; inspect_run.py reports evidence consistency only.")
        print("layout solver             cycles ticks      peak|gauge| max-room-mean-spread final-room-means (Pa) final-flows (m3/s)")
        for r in reports:
            launch = r["launch"]
            means = ",".join(f"{k}={v:.4f}" for k, v in r["final_means"].items())
            flows = ",".join(f"{k}={v:.6f}" for k, v in r["final_flows"].items())
            window = r["window"]
            print(f"{launch['fixture']:<6} {launch['solver']:<20} {window['measurementCompleted']:>3} "
                  f"{window['startTick']}..{window['endTick']:<7} {r['peak_abs_gauge']:>10.4f} Pa "
                  f"{r['max_room_mean_spread']:>10.4f} Pa {means} ; {flows}")
            print(f"  baseSave={r['save_sha256']} launcher={r['launcher_sha256']} "
                  f"fixtureBase={r['fixture_base_sha256']} resultManifest={r['result_manifest_sha256']}")
            if args.member_hashes:
                for name, digest in r["result_member_hashes"]:
                    print(f"  result/{name} {digest}")
            print("  " + r["inspector_output"].replace("\n", "\n  "))
        launch = reports[0]["launch"]
        print(f"Shared build: game={launch['gameVersion']} revision={launch['revision']} "
              f"MVID={launch['assemblyMvid']} DLL-SHA256={launch['assemblySha256']}")
        print(f"Shared tracked-diff SHA-256: {reports[0]['tracked_diff_sha256']}")
        print("Limit: these historical receipts do not execute the later B10 passive candidate or prove physical acceptance.")
        return 0
    except (AuditError, OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as ex:
        print(f"FAIL: {ex}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
