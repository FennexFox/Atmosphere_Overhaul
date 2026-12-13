"""Reconstruct the one-cycle high-seed exterior temperature proposal gap from B10-0055."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import struct


SOURCE_REL = Path("1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs")
SOURCE_SHA256 = "8F70145569F1A3AA9FFB1231A3744F619C83BD816EEB14E2193692058103CD4A"
PSTD = 101325.0
CELL_VOLUME = 5.0


def need(condition, message):
    if not condition:
        raise ValueError(message)


def f32(value):
    return struct.unpack("<f", struct.pack("<f", float(value)))[0]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def one(rows, message):
    need(len(rows) == 1, message)
    return rows[0]


def audit(root, source_path):
    root = root.resolve()
    result = root / "result"
    launch = json.loads((root / "launcher.json").read_text(encoding="utf-8-sig"))
    run = json.loads((result / "run.json").read_text(encoding="utf-8-sig"))
    need(launch["revision"] == "491a0f4e465170cb898029b1ed45e2639573515a", "pinned B10 source revision")
    need(launch["ductPressurePa"] == 4000 and launch["baseSaveSha256"].lower() ==
         "66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d", "high-seed fixture")
    need(launch["assemblyMvid"].lower() == run["assemblyMvid"].lower() ==
         "224b8907-7fb4-4a25-ab0f-6d59ef0ae2f3", "loaded build identity")

    source_bytes = source_path.read_bytes().replace(b"\r\n", b"\n")
    need(hashlib.sha256(source_bytes).hexdigest().upper() == SOURCE_SHA256, "source does not match B10-0055 revision")
    source = source_bytes.decode("utf-8")
    for fragment in (
        "private const int DuctSpreadCells = 48;",
        "if (tail >= DuctSpreadCells) continue;",
        "if (Math.Abs(remaining) <= 1e-12 || encl <= 0) return;",
        "double room = a * (target - x);",
        "if (audit) accepted += DuctCellAmount(i) * (DuctField(k, i) - before);",
    ):
        need(fragment in source, "expected DuctSpread implementation fragment missing")

    thermal = read_csv(result / "b07b-thermal.csv")
    exterior = [r for r in thermal if r["port"] == "1" and r["field"] == "temperature"]
    need(len(exterior) == 40 and [int(r["cycle"]) for r in exterior] == list(range(1, 41)),
         "exterior temperature cycle coverage")
    gaps = [float(r["proposedContent"]) - float(r["acceptedContent"]) for r in exterior]
    absolute_gap = math.fsum(abs(x) for x in gaps)
    rest_abs = math.fsum(abs(x) for x in gaps[1:])
    first = exterior[0]

    queue = one([r for r in read_csv(result / "b07b-queue.csv")
                 if r["cycle"] == "1" and r["port"] == "1" and r["stage"] == "enqueue"], "cycle-1 exterior enqueue")
    cycle = one([r for r in read_csv(result / "b10-accounting-cycles.csv") if r["cycle"] == "1"], "cycle-1 clock/settings")
    direct = json.loads((result / "b10-direct-terminal-0001.json").read_text(encoding="utf-8-sig"))
    cell = 2585
    need(direct["portCells"] == [2578, 2585] and direct["paPerUnit"] > 0, "direct receipt cell mapping")
    need(first["launchTick"] == cycle["launchTick"] == queue["launchTick"]
         and first["eligible"] == "1" and direct["solve"] == 1, "cycle-1 identity")
    dt = float(queue["dt"])
    need(dt == f32(cycle["dt"]) and direct["recordedFlow"][1] / direct["fPerQ"] == float(queue["standardFlow"]),
         "Record to queue clock and flow")
    volume = abs(float(queue["standardFlow"])) * dt
    target = float(first["outContent"]) / volume
    source_temp = float(first["sourceValue"])
    proposed = float(first["proposedContent"])
    accepted = float(first["acceptedContent"])
    reconstructed_proposal = volume * (target - source_temp)
    need(float(queue["standardFlow"]) < 0, "exterior is an inward-flow port on cycle 1")
    need(math.isclose(proposed, reconstructed_proposal, rel_tol=1e-13, abs_tol=1e-13),
         "cycle-1 proposal formula")

    gauge = direct["pressure"][cell] * direct["paPerUnit"]
    thermo = one([r for r in read_csv(result / "thermo.csv")
                  if r["cycle"] == "1" and r["region"] == "ductRoom"], "cycle-1 thermodynamic conditions")
    absolute = f32(f32(thermo["ambientPa"]) + f32(gauge))
    need(absolute == float(queue["portAbsPa"]) and thermo["gameTick"] == cycle["syncTick"],
         "stored port pressure and sync clock")
    amount = CELL_VOLUME * max(1000.0, absolute) / PSTD
    # The represented write is float32; infer its applied temperature change from accepted scalar content.
    applied_temp = source_temp + accepted / amount
    rounded_target = f32(target)
    one_cell_content = amount * (rounded_target - source_temp)

    need(math.isclose(accepted, one_cell_content, rel_tol=0, abs_tol=1e-13),
         "accepted content does not match the exterior port cell's stored float32 write")
    need(math.isclose(source_temp + accepted / amount, rounded_target, rel_tol=0, abs_tol=1e-13),
         "accepted write does not land at the float32 target")
    need(math.isclose(gaps[0], proposed - accepted, rel_tol=0, abs_tol=1e-14), "cycle-1 gap arithmetic")

    return {
        "cycles": len(exterior),
        "cycle1": {
            "flowQ": float(queue["standardFlow"]), "dt": dt, "requestedVolume": volume,
            "sourceTempC": source_temp, "outTargetTempC": target, "storedTargetTempC": rounded_target,
            "proposedContent": proposed, "acceptedContent": accepted,
            "unappliedContent": gaps[0], "portGaugePa": gauge, "portCellAmount": amount,
            "acceptedImpliedCellTempC": applied_temp,
            "oneCellFloat32Content": one_cell_content,
        },
        "exteriorTemperatureGap": {
            "signedSum": math.fsum(gaps), "absoluteSum": absolute_gap,
            "cycle1Absolute": abs(gaps[0]), "cycles2to40Absolute": rest_abs,
            "cycle1Share": abs(gaps[0]) / absolute_gap,
            "maxAbsoluteOtherCycle": max(abs(x) for x in gaps[1:]),
        },
        "source": {"path": str(SOURCE_REL).replace("\\", "/"),
                   "normalizedSha256": SOURCE_SHA256, "spreadCellLimit": 48,
                   "nonEnclosureResidualFallback": False},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="the stored 4000 Pa B10-0055 isolated run root")
    parser.add_argument("--source", type=Path, default=SOURCE_REL, help="matching checked-out source file")
    args = parser.parse_args()
    print(json.dumps(audit(args.root, args.source), indent=2, sort_keys=True, allow_nan=False))
