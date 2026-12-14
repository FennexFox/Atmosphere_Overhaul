"""Audit one ordinary resumed cycle after a verified paused R07 checkpoint."""
import argparse
import json
import math
from pathlib import Path
import re
from uuid import UUID

import audit_b10_history
from audit_b10_bounded_delivery import PORT_CELLS, PORT_ROWS, RELEASE, SPECIES, ordered, read_rows
from inspect_b10_cycle_fault import need, obj, read


RECEIPT_FIELDS = {
    "schema", "tick", "launch", "sync", "steps", "represented", "sweeps", "mapOwner", "observer",
    "pending", "speed", "spinBefore", "spinAfter", "dt",
}
PORT_SCHEMA = "port,id,cell,before,after,takeBefore,giveBefore,takeAfter,giveAfter,q"
COMMAND_FIELDS = {"launch", "fanId", "powerOn", "switchOn", "target"}
SMOKE_BYTE = 0xff
SIBLING_BYTES = 0xffffff00


def verify_launch(capture_launch, restore_launch, capture_ready, restore_ready):
    need(type(restore_launch.get("b10Resume")) is int and restore_launch["b10Resume"] == 1,
         "explicit numeric b10Resume=1 in restore launcher")
    need("b10Resume" not in capture_launch, "resume marker belongs to the restore arm")
    loaded = UUID(restore_ready.strip())
    need(loaded.int != 0 and loaded == UUID(restore_launch["assemblyMvid"])
         == UUID(capture_ready.strip()) == UUID(capture_launch["assemblyMvid"]),
         "resume loaded assembly identity")


def exact_fields(text, fields, label):
    lines = [line.split("=", 1) for line in text.splitlines()]
    need(all(len(line) == 2 for line in lines) and len(lines) == len(fields), f"{label} row shape and count")
    receipt = dict(lines)
    need(set(receipt) == fields, f"{label} exact unique fields")
    return receipt


def verify_receipt(text, history):
    receipt = exact_fields(text, RECEIPT_FIELDS, "resume receipt")
    expected = dict(schema="ao.b10.resume.v1", steps="1", represented="6", sweeps="24",
                    mapOwner="OpenFan", observer="0", pending="0", tick=str(history["tick"]))
    need(all(receipt[k] == value for k, value in expected.items()), "one ordinary resumed cycle receipt")
    for field in ("launch", "sync"):
        need(receipt[field].isascii() and receipt[field].isdecimal(), f"resume {field} tick")
    launch, sync = int(receipt["launch"]), int(receipt["sync"])
    tick = history["tick"]
    need(launch == (tick // 6 + 1) * 6 and launch < sync <= tick + 120,
         "resume first ordinary interval and bounded synchronization")
    speed, before, after, dt = (float(receipt[k]) for k in ("speed", "spinBefore", "spinAfter", "dt"))
    need(all(map(math.isfinite, (speed, before, after, dt))) and speed in (0, 1)
         and before == history["fanSpin"] and 0 <= before <= 1 and 0 <= after <= 1
         and math.isclose(dt, 0.2, rel_tol=0, abs_tol=1e-8), "resume fan target, restored spin or dt")
    expected_spin = before + (speed - before) * (1 - math.exp(-dt / 2))
    need(math.isclose(after, expected_spin, rel_tol=0, abs_tol=1e-15), "resume one-step fan spin")
    return dict(tick=tick, launch=launch, sync=sync, steps=1, represented=6, sweeps=24,
                mapOwner=receipt["mapOwner"], observer=0, pending=0, speed=int(speed),
                spinBefore=before, spinAfter=after, dt=dt)


def verify_command(text, resumed, history):
    command = exact_fields(text, COMMAND_FIELDS, "resume launch command")
    need(command["launch"] == str(resumed["launch"]) and command["fanId"] == str(history["fanId"]),
         "resume command launch tick or saved fan identity")
    power, switch = command["powerOn"], command["switchOn"]
    target = float(command["target"])
    need(power in ("True", "False") and switch in ("True", "False")
         and target in (0, 1) and target == resumed["speed"]
         and (target == 0 or power == switch == "True"), "resume fan command, power and switch")
    return dict(launch=resumed["launch"], fanId=history["fanId"], powerOn=power == "True",
                switchOn=switch == "True", target=int(target))


def verify_ports(ports, terminal, payment, history):
    ports, terminal = ordered(ports, "port", 4), ordered(terminal, "port", 4)
    expected_layout = list(zip(history["grilleIds"], PORT_CELLS, strict=True))
    need([(p["id"], p["cell"]) for p in ports] == [(p["id"], p["cell"]) for p in terminal] == expected_layout,
         "resume terminal grille IDs, cells and order")
    need(payment["cell"] == PORT_CELLS[1], "resume restored payment cell")
    result = []
    for row, saved, take in zip(ports, terminal, history["tracerTakeRequests"], strict=True):
        give = saved["giveCarryAfter"]
        if row["cell"] == payment["cell"]:
            need(give == payment["debt"] and payment["remaining"] == give - payment["paid"],
                 "resume payment adjustment to the original receiver")
            give = payment["remaining"]
        need(row["takeBefore"] == saved["takeCarryAfter"] == take and row["giveBefore"] == give,
             "resume before-drain carry from saved history and paused payment")
        need(0 <= row["takeAfter"] <= 1 and math.isfinite(row["giveAfter"]) and row["giveAfter"] >= 0,
             "resume next-cycle carry bounds")
        before, after = row["before"], row["after"]
        need(all(type(value) is int and 0 <= value <= 0xffffffff for value in (before, after))
             and (before & SIBLING_BYTES) == (after & SIBLING_BYTES), "resume packed readback sibling bytes")
        need(math.isfinite(row["q"]) and abs(row["q"]) <= 4, "resume standard flow bound")
        result.append(dict(**row, smokeByteBefore=before & SMOKE_BYTE, smokeByteAfter=after & SMOKE_BYTE))
    need(any(row["q"] != 0 for row in ports), "resume has no nonzero standard flow")
    return result


def verify_ledger(text, ports, history):
    lines = text.splitlines()
    need(len(lines) == 1, "resume recollected ledger single line")
    header, *records = lines[0].split("|")
    need(header == f"1:{history['mapId']}:250:250:{len(records)}", "resume recollected ledger owner and count")
    keys = []
    ledger = []
    for record in records:
        fields = record.split(":")
        need(len(fields) == 3, "resume recollected ledger row shape")
        cell, species, raw = fields
        need(cell in tuple(map(str, PORT_CELLS)) and bool(species.strip())
             and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", raw),
             "resume recollected ledger row each original cell and positive amount")
        cell, amount = int(cell), float(raw)
        need(math.isfinite(amount) and amount > 0, "resume recollected ledger finite positive amount")
        keys.append((cell, species.encode("utf-16-be")))
        ledger.append(dict(cell=cell, species=species, amount=amount))
    need(keys == sorted(set(keys)), "resume recollected ledger order or duplicate obligation")
    smoke = {row["cell"]: row["amount"] for row in ledger if row["species"] == SPECIES}
    need(smoke == {row["cell"]: row["giveAfter"] for row in ports if row["giveAfter"] > 0},
         "resume all recollected smoke obligations match current give carry")
    return ledger


def audit(capture, restore):
    launch, reload_launch = obj(capture / "launcher.json"), obj(restore / "launcher.json")
    verify_launch(launch, reload_launch, read(capture / "isolated-ready.txt"), read(restore / "isolated-ready.txt"))
    history = audit_b10_history.inspect(capture, restore)
    resumed = verify_receipt(read(restore / "b10-resumed.txt"), history)
    command = verify_command(read(restore / "b10-resumed-command.txt"), resumed, history)
    result = restore / "result"
    need(not (result / "evidence.json").exists(), "ordinary resume created observer evidence")
    terminal = [row for row in read_rows(capture / "result" / "b10-delivery-ports.csv", PORT_ROWS, "cycle port id cell")
                if row["cycle"] == 40]
    payment, = read_rows(result / "b10-delivery-release.csv", RELEASE, "cell paid", "species")
    ports = read_rows(result / "b10-resumed-ports.csv", PORT_SCHEMA, "port id cell before after")
    ports = verify_ports(ports, terminal, payment, history)
    return dict(schema="ao.b10.resume.audit.v1", assemblyMvid=reload_launch["assemblyMvid"],
                assemblySha256=reload_launch["assemblySha256"], history=history, resume=resumed, command=command,
                pausedPayment={key: payment[key] for key in ("cell", "paid", "remaining")},
                ports=ports, recollectedLedger=verify_ledger(read(restore / "b10-resumed-ledger.txt"), ports, history),
                ledgerScope="Smoke obligations are checked against give carry. Other species are ledger observations.",
                readbackScope="The packed bytes bracket the resumed drain. Their net change is an observed grid change.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("restore", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.capture, args.restore), indent=2, allow_nan=False))
