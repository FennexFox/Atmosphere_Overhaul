"""Compare terminal port pressures with the ordinary save's Int16 pressure field."""

import argparse
import json
import math
from pathlib import Path
from uuid import UUID

from audit_b10_history import decode_history, history_sidecar, map_component
from audit_b10_resume import exact_fields
from audit_b10_resume_smoke import grid_data
from inspect_affine_epoch import f32
from inspect_b04_candidate import packed_flow
from inspect_b10_cycle_fault import need, obj
from inspect_b10_independent_fixture import save_digest


FIELD = "engineCompressiblePressure"
LOW, HIGH = -303975.0, 303975.0
SPAN = HIGH - LOW
PORTS = {
    "BIndependent": (150, (2323, 2341, 4829, 7323)),
    "B": (40, (2346, 2355, 4846, 7346)),
}
ROLES = ("inside", "outside", "insideA", "insideB")


def encode_pressure(pressure):
    # AtmosphereScribeUtility.EncodeInt16 truncates the normalized float.
    normalized = f32(f32(pressure - LOW) * f32(1.0 / SPAN))
    normalized = min(1.0, max(0.0, normalized))
    return int(f32(normalized * 65535.0)) - 32768


def decode_pressure(code):
    # Round at the same operations as the C# binary32 decoder.
    return f32(f32(f32((code + 32768) / 65535.0) * SPAN) + LOW)


def inspect(root):
    launch, run = obj(root / "launcher.json"), obj(root / "result/run.json")
    fixture = launch.get("fixture")
    need(fixture in PORTS, "supported checkpoint fixture")
    ordinal, ports = PORTS[fixture]
    run_type = "b10Coast" if fixture == "BIndependent" else "b10Delivery"
    marker = True if fixture == "BIndependent" else "R07Bridge"
    need(all(row.get("b10Save") == "Capture" and row.get(run_type) == marker for row in (launch, run))
         and launch.get("operation") == "run" and launch.get("measure") == ordinal
         and run.get("b10Schedule") == "BoundedInterior" and run.get("status") == "completed"
         and run.get("reason") == "target_reached" and run.get("measurementCompleted") == ordinal,
         "settled checkpoint producer identity")

    save = root / "Saves/ao-b10-checkpoint.rws"
    receipt = exact_fields((root / "b10-checkpoint.txt").read_text(encoding="utf-8-sig"),
                           {"tick", "mapId", "mvid", "packed", "payload", "sha256"}, "checkpoint receipt")
    need(receipt["sha256"] == save_digest(save)
         and UUID(receipt["mvid"]).int != 0
         and UUID(receipt["mvid"]) == UUID(launch["assemblyMvid"]) == UUID(run["assemblyMvid"]),
         "checkpoint SHA and producer assembly")
    _, history_text = history_sidecar(root)
    history = decode_history(history_text)
    xml, game_map, component = map_component(save, history_text)
    need(receipt["tick"] == str(history.tick) == str(run["endTick"]) == xml.findtext("./game/tickManager/ticksGame")
         and receipt["mapId"] == str(history.map_id) == str(run["mapId"]) == game_map.findtext("uniqueID") == "0"
         and (history.width, history.height) == (250, 250)
         and game_map.findtext("mapInfo/size").replace(" ", "") == "(250,1,250)"
         and tuple(g[1] for g in history.grilles) == ports,
         "checkpoint map, clock, dimensions and original port order")

    direct = obj(root / "result" / f"b10-direct-terminal-{ordinal:04d}.json")
    size = history.width * history.height
    need(direct.get("schema") == "ao.b10.direct-terminal.v1" and direct.get("solve") == ordinal
         and direct.get("generation") == ordinal and direct.get("width") == history.width
         and direct.get("height") == history.height and tuple(direct.get("portCells", ())) == ports
         and direct.get("paPerUnit") == 12 and len(direct["pressure"]) == len(direct["mask"]) == size,
         "terminal pressure export identity and dimensions")
    need(len(component.findall(FIELD)) + len(component.findall(FIELD + "Deflate")) == 1,
         "exactly one ordinary stored pressure field")
    codes = grid_data(component, FIELD, "<h", size)
    port_rows = []
    for role, cell in zip(ROLES, ports, strict=True):
        solver_units = direct["pressure"][cell]
        need(math.isfinite(solver_units) and direct["mask"][cell] > 0, f"finite open terminal cell {cell}")
        terminal_pa = f32(f32(solver_units) * direct["paPerUnit"])
        code = codes[cell]
        need(code == encode_pressure(terminal_pa), f"ordinary save pressure code differs at port {cell}")
        decoded_pa = decode_pressure(code)
        port_rows.append(dict(port=role, cell=cell, terminalGaugePa=terminal_pa, savedInt16=code,
                              decodedGaugePa=decoded_pa, quantizationDeltaPa=decoded_pa-terminal_pa))

    terminal = [row["terminalGaugePa"] for row in port_rows]
    decoded = [row["decodedGaugePa"] for row in port_rows]
    # Frozen terminal sensitivity only. Never substitute this for the next solve.
    def flow(values):
        return [v / direct["fPerQ"] for v in packed_flow({**direct, "recordedPressure": values})]

    original = flow([direct["pressure"][cell] for cell in ports])
    quantized = flow([f32(value / direct["paPerUnit"]) for value in decoded])
    need(len(direct["recordedFlow"]) == len(ports) and
         all(math.isclose(v / direct["fPerQ"], q, abs_tol=1e-12, rel_tol=1e-12)
             for v, q in zip(direct["recordedFlow"], original)), "terminal Record differs from packed response")
    for row, before, after in zip(port_rows, original, quantized, strict=True):
        row.update(terminalQ=before, frozenDecodedQ=after)
    return dict(schema="ao.b10.saved-pressure.v1", fixture=fixture, cycle=ordinal, tick=history.tick,
                checkpointSha256=receipt["sha256"], nominalBinWidthPa=SPAN/65535,
                terminalPortSpreadPa=max(terminal)-min(terminal), decodedPortSpreadPa=max(decoded)-min(decoded),
                scope="Four original cells in the producer terminal export and serialized stored pressure field",
                ports=port_rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.capture), indent=2, allow_nan=False))
