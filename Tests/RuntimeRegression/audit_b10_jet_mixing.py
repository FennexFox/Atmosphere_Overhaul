"""Replay selected 0043 Jet duct temperature receipts and a local mixing comparison."""

import argparse
import csv
import hashlib
import io
import math
import struct
import zipfile
from collections import defaultdict
from pathlib import Path


ARCHIVE_SHA256 = "61f505f9abf86c1286f5440217a274e10c8e859780b1940c749a03259c38e01c"
INSIDE = 2578
OUTSIDE = 2585


def f32(value):
    return struct.unpack("<f", struct.pack("<f", float(value)))[0]


def rows(archive, name):
    if isinstance(archive, Path):
        with (archive / f"{name}.csv").open(encoding="utf-8-sig") as member:
            yield from csv.DictReader(member)
        return
    with archive.open(f"native/result/{name}.csv") as member:
        yield from csv.DictReader(io.TextIOWrapper(member, encoding="utf-8-sig"))


def audit(archive):
    ambient = {int(row["cycle"]): f32(row["ambientPa"])
               for row in rows(archive, "thermo") if row["region"] == "ductRoom"}
    room = defaultdict(dict)
    for row in rows(archive, "b10-jet-source-stages"):
        if row["region"] == "ductRoom" and row["stage"] in ("afterJetTransport", "afterDuctTransport"):
            room[int(row["cycle"]), int(row["launchTick"]), row["stage"]][int(row["cell"])] = row

    groups = defaultdict(list)
    signed_by_cycle = defaultdict(list)
    comparisons = []
    for row in rows(archive, "b10-jet-duct-temperature"):
        cycle, tick, cell = (int(row[key]) for key in ("cycle", "launchTick", "cell"))
        q, dt, source, out, mean, target, proposed, accepted, pre, post = (
            float(row[key]) for key in
            ("standardFlow", "dt", "sourceTempC", "outTemperatureContent", "enclosureMeanTempC",
             "targetTempC", "proposedContent", "acceptedContent", "portBeforeTempC", "portAfterTempC")
        )
        v = abs(q) * dt
        assert q != 0 and source == pre
        expected_target = out / v if q < 0 else mean
        expected_proposal = v * (target - (mean if q < 0 else pre))
        assert target == expected_target and proposed == expected_proposal
        groups[cell, "in" if q < 0 else "out"].append((cycle, q * dt, proposed, accepted))
        signed_by_cycle[cycle].append(q * dt)
        if cell != INSIDE:
            assert cell == OUTSIDE
            continue

        before = room[cycle, tick, "afterJetTransport"]
        after = room[cycle, tick, "afterDuctTransport"]
        assert len(before) == 35 and before.keys() == after.keys()
        assert pre == f32(before[cell]["tempC"]) and post == f32(after[cell]["tempC"])
        weights = {i: 5 * max(1000, f32(ambient[cycle] + f32(r["gaugePa"]))) / 101325
                   for i, r in before.items()}
        deltas = {i: f32(after[i]["tempC"]) - f32(r["tempC"]) for i, r in before.items()}
        assert [i for i, delta in deltas.items() if delta != 0] == [cell]
        assert math.fsum(weights[i] * deltas[i] for i in before) == accepted
        total_weight = math.fsum(weights.values())
        rebuilt_mean = math.fsum(weights[i] * f32(r["tempC"]) for i, r in before.items()) / total_weight
        assert abs(rebuilt_mean - mean) < 1e-12
        if q < 0:
            # One-step reference: replace v of the local stored amount with inlet air.
            # It uses the observed initial state and does not predict a new trajectory.
            local_content = v * (target - pre)
            assert 0 < v <= weights[cell]
            comparisons.append({
                "cycle": cycle, "v": v, "a": weights[cell], "W": total_weight,
                "local_before": pre, "target": target, "room_before": mean,
                "local_actual_after": post, "room_actual_after": mean + accepted / total_weight,
                "local_replacement_after": pre + local_content / weights[cell],
                "local_accumulation_after": pre + local_content / (weights[cell] + v),
                "actual_exchange_fraction": (post - pre) / (target - pre),
                "volume_fraction": v / weights[cell], "local_content": local_content,
                "room_based_content": proposed, "accepted_content": accepted,
            })

    for cell in (INSIDE, OUTSIDE):
        assert sorted(row[0] for direction in ("in", "out") for row in groups[cell, direction]) == list(range(1, 41))
    assert all(len(values) == 2 for values in signed_by_cycle.values())
    for (cell, direction), group in sorted(groups.items()):
        signed_volume, proposed_content, accepted_content = (
            math.fsum(values) for values in list(zip(*group))[1:])
        print(f"{cell} {direction}: {len(group)} cycles, signed Q*dt {signed_volume:+.9f}, "
              f"proposed {proposed_content:+.9f}, accepted {accepted_content:+.9f}")
    last = comparisons[-1]
    assert last["cycle"] == 40
    for label, value in last.items():
        print(f"{label} {value:.9f}")
    for label in ("volume_fraction", "actual_exchange_fraction"):
        values = [row[label] for row in comparisons]
        print(f"{label} range {min(values):.9f} to {max(values):.9f}")
    extra = min((row["local_actual_after"] - row["local_replacement_after"], row["cycle"])
                for row in comparisons)
    print(f"largest extra local cooling {extra[0]:.9f} C at cycle {extra[1]}")
    port_imbalance = max(abs(math.fsum(values)) for values in signed_by_cycle.values())
    print(f"max absolute two-port signed Q*dt sum {port_imbalance:.3e}")
    print("All 40 indoor weighted readbacks equal the receipt. Exactly one cell changed in each.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as bundle:
        if hashlib.file_digest(bundle, "sha256").hexdigest() != ARCHIVE_SHA256:
            parser.error("expected the pinned 0043 Jet follow-up archive")
    with zipfile.ZipFile(args.archive) as archive:
        audit(archive)
