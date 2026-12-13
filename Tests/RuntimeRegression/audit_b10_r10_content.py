"""Reconcile the R10 selected room's thermal source and duct field readbacks."""
import argparse
import csv
import hashlib
import io
import json
import math
import struct
import zipfile
from collections import defaultdict
from pathlib import Path


ARCHIVE_SHA = "f54583768949c4858eb4b8bb37db15d8751bc647ca30a95658a7f9722df4a547"
STAGES = ("input", "afterTemperature", "afterMoisture", "afterOverwrite",
          "afterProvisional", "afterOddity", "afterThermal", "afterWallSource",
          "afterProjection", "afterWallTransport", "afterJetTransport", "afterDuctTransport")


def f32(x):
    return struct.unpack("<f", struct.pack("<f", float(x)))[0]


def audit(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError("Expected B10-0042 R10 archive")
    with zipfile.ZipFile(path) as archive:
        def rows(suffix):
            member, = (name for name in archive.namelist() if name.endswith("/result/" + suffix))
            with archive.open(member) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
                yield from csv.DictReader(stream)

        return audit_rows(rows)


def audit_rows(rows):
    stages = defaultdict(dict)
    for r in rows("b10-source-stages.csv"):
        if r["region"] == "ductRoom" and r["stage"] in STAGES:
            stages[int(r["cycle"]), r["stage"]][int(r["cell"])] = r
    use = {int(r["cycle"]): r for r in rows("b07b-use.csv") if r["stage"] == "projection"}
    records = {int(r["cycle"]): r for r in rows("b10-record-flow.csv") if r["cell"] == "2578"}
    accepted = {(int(r["cycle"]), r["port"], r["field"]): r for r in rows("b07b-thermal.csv")}
    queue = {(int(r["cycle"]), r["port"]): r for r in rows("b07b-queue.csv") if r["stage"] == "enqueue"}

    series = defaultdict(list)
    cells = set(stages[1, "input"])
    if len(cells) != 35 or 2578 not in cells or 2585 in cells:
        raise ValueError("R10 sealed room and exterior port membership")
    for cycle in range(1, 41):
        setup = use[cycle]
        rec = records[cycle]
        slot = rec["port"]
        tick = rec["launchTick"]
        q = queue[cycle, slot]
        if (tick != setup["launchTick"] or tick != q["launchTick"]
                or float(rec["recordedFlow"]) / float(rec["fPerQ"]) != float(q["standardFlow"])):
            raise ValueError("Record/queue identity")
        series["duct_standard_volume"].append(float(q["standardFlow"]) * float(q["dt"]))
        stage = {key: stages[cycle, key] for key in STAGES}
        if any(set(table) != cells or any(r["launchTick"] != tick for r in table.values())
               for table in stage.values()):
            raise ValueError("stage membership/clock")
        denom = f32(f32(setup["dt"]) * f32(setup["pressureAcceleration"]))
        changes = defaultdict(list)
        for cell in cells:
            def value(s, k):
                return f32(stage[s][cell][k])

            prev = value("input", "pendingThermal")
            series["thermal_inherited"].append(prev)
            if cycle > 1:
                prior = stages[cycle - 1, "afterDuctTransport"][cell]
                series["between_cycles_gap"].append(prev - f32(prior["pendingThermal"]))
            for before, after in zip(STAGES[-4:-1], STAGES[-3:]):
                delta = value(after, "pendingThermal") - value(before, "pendingThermal")
                series["pending_" + after].append(delta)
            if cycle == 40:
                series["pending_at_end"].append(value("afterDuctTransport", "pendingThermal"))
            for s in STAGES[1:6]:
                cur = value(s, "pendingThermal")
                series["thermal_increment_" + s].append(cur - prev)
                prev = cur
            mask = value("afterOverwrite", "mask")
            for name, before, after in (("external_input", None, "afterOverwrite"),
                                        ("thermal_applied", "afterOddity", "afterThermal"),
                                        ("wall_applied", "afterThermal", "afterWallSource")):
                old = value(before, "divergence") if before else 0.0
                volume = (value(after, "divergence") - old) * mask * denom
                series[name].append(volume)
                if name == "thermal_applied":
                    series["thermal_conversion_gap"].append(volume - prev)
            # Match native float addition before conversion to double in DuctCellAmount.
            amount = 5 * max(1000, f32(f32(setup["ambientPa"]) + value("afterJetTransport", "gaugePa"))) / 101325
            for field, column in (("temperature", "tempC"), ("moisture", "vapor")):
                changes[field].append(amount * (value("afterDuctTransport", column) - value("afterJetTransport", column)))
        for field, deltas in changes.items():
            receipt = accepted[cycle, slot, field]
            if receipt["launchTick"] != tick:
                raise ValueError("thermal receipt clock")
            observed = math.fsum(deltas)
            series[field + "_room_content"].append(observed)
            series[field + "_readback_gap"].append(observed - float(receipt["acceptedContent"]))
            series[field + "_unapplied"].append(float(receipt["proposedContent"]) - float(receipt["acceptedContent"]))
    return {key: {"signed": math.fsum(vals), "absolute": math.fsum(map(abs, vals)),
                  "max_abs": max(map(abs, vals))} for key, vals in series.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(audit(parser.parse_args().archive), indent=2, allow_nan=False))
