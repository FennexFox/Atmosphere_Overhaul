"""Reconstruct the pre-drain smoke bytes for the B10-0135 resumed R07 arm.

The model assumes two ordinary AO blind-smoke batches with stationary cached
velocity, four open cardinal neighbors throughout the plume, no vacuum, and no
intervening gas writes. Inputs are the saved smoke and roof grids and the
paused release readback. The archive has no per-batch velocity or execution
receipts, so matching bytes cannot establish the precise dispatch order or
account for the observed change uniquely.
"""

import argparse
import base64
import json
import math
from pathlib import Path
import struct
import zlib

from audit_b10_bounded_delivery import RELEASE, read_rows
from audit_b10_history import history_sidecar, map_component
from audit_b10_resume import audit as audit_resume
from inspect_b10_cycle_fault import need


INTERVAL = 6
BATCHES = 2
BYTE_MASK = 255
UINT_MASK = 0xffffffff


def single(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


def grid_data(parent, label, fmt, size):
    raw = parent.findtext(label)
    compressed = parent.findtext(label + "Deflate")
    need((raw is None) != (compressed is None), f"one saved {label} grid")
    text = raw if raw is not None else compressed
    data = base64.b64decode("".join(text.split()), validate=True)
    if compressed is not None:
        data = zlib.decompress(data, -zlib.MAX_WBITS)
    need(len(data) == struct.calcsize(fmt) * size, f"saved {label} grid size")
    return [value for (value,) in struct.iter_unpack(fmt, data)]


def cardinal(cell, width):
    return cell - 1, cell + 1, cell - width, cell + width


def round_bridge(value, cell, serial):
    # RoundBridgeDensity in AtmosphereGasManager.cs uses a batch-serial hash.
    salt = serial * 2246822519 & UINT_MASK
    hashed = (cell * 2654435761 & UINT_MASK) ^ salt
    hashed = ((hashed ^ (hashed >> 15)) * 2246822519) & UINT_MASK
    hashed = ((hashed ^ (hashed >> 13)) * 3266489917) & UINT_MASK
    hashed ^= hashed >> 16
    whole = math.floor(value)
    return whole + ((hashed & 0xffffff) / (1 << 24) < value - whole)


def smoke_batch(smoke, roofs, width, serial):
    # AO_BlindSmoke uses one diffusion iteration, capped to 0.24 by DiffuseGas.
    # With zero velocity the advection pass preserves the input field.
    work = set(smoke)
    work.update(neighbor for cell in smoke for neighbor in cardinal(cell, width))
    diffusion = single(0.24)
    diffused = {}
    for cell in work:
        before = smoke.get(cell, 0)
        average = sum(smoke.get(neighbor, 0) for neighbor in cardinal(cell, width)) / 4
        diffused[cell] = single(before + single((average - before) * diffusion))

    # The symmetric open-cell stencil should leave the pre-dissipation mass cap idle.
    need(abs(math.fsum(diffused.values()) - sum(smoke.values())) <= 0.001,
         "open-cell diffusion mass check")
    extinction = single(single(0.01) * BYTE_MASK)
    result = {}
    for cell, value in diffused.items():
        # AO_BlindSmoke has additive 0.02-per-tick loss, halved under a roof.
        roof_factor = 0.5 if roofs[cell] else 1
        loss = single(single(single(0.02) * roof_factor) * INTERVAL)
        value = single(value - loss)
        if value >= extinction:
            rounded = round_bridge(min(value, BYTE_MASK), cell, serial)
            if rounded:
                result[cell] = rounded
    return result


def audit(capture, restore):
    resume = audit_resume(capture, restore)
    _, history_text = history_sidecar(restore)
    _, saved_map, _ = map_component(restore / "Saves/ao-regression-base.rws", history_text)
    width, _, height = map(int, saved_map.findtext("mapInfo/size").strip("()").split(","))
    gas = grid_data(saved_map.find("gasGrid"), "gasDensity", "<I", width * height)
    roof = grid_data(saved_map.find("roofGrid"), "roofs", "<H", width * height)
    need(all(value <= BYTE_MASK for value in gas), "only blind smoke in the saved packed grid")
    payment, = read_rows(restore / "result/b10-delivery-release.csv", RELEASE,
                         "cell before repeated", "species")
    need(gas[payment["cell"]] == payment["before"] and payment["repeated"] <= BYTE_MASK,
         "paused release agrees with the saved smoke")
    gas[payment["cell"]] = payment["repeated"]
    smoke = {cell: value for cell, value in enumerate(gas) if value}
    ports = {row["cell"]: row["smokeByteBefore"] for row in resume["ports"]}
    need(set(smoke) <= ports.keys(), "smoke starts in the R07 port cells")
    need(all(BATCHES < cell % width < width - 1 - BATCHES and
             BATCHES < cell // width < height - 1 - BATCHES for cell in smoke),
         "plume stays away from the map edge")

    initial = smoke.copy()
    predicted_batches = []
    for serial in range(1, BATCHES + 1):
        smoke = smoke_batch(smoke, roof, width, serial)
        predicted_batches.append(smoke)

    rows = [dict(cell=cell, roofed=bool(roof[cell]), afterPausedPayment=initial.get(cell, 0),
                 predictedAfterEachBatch=[batch.get(cell, 0) for batch in predicted_batches],
                 predictedBeforeDrain=smoke.get(cell, 0), observedBeforeDrain=observed)
            for cell, observed in ports.items()]
    return dict(schema="ao.b10.resume-smoke-audit.v1", saveSha256=resume["history"]["saveSha256"],
                checkpointTick=resume["resume"]["tick"], launchTick=resume["resume"]["launch"],
                syncTick=resume["resume"]["sync"], modeledBatches=BATCHES, batchInterval=INTERVAL,
                ports=rows, allMatch=all(row["predictedBeforeDrain"] == row["observedBeforeDrain"] for row in rows),
                scope="Conditional reconstruction. The archive does not record AO batch times, velocities, or writes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("restore", type=Path)
    args = parser.parse_args()
    report = audit(args.capture, args.restore)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["allMatch"] else 1)
