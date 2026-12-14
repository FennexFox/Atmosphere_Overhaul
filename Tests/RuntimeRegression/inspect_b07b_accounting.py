"""Selected paced R10 source/transport observations; never a conservation gate."""
import base64
import csv
import math
import re
from collections import defaultdict

REGIONS = ("ductRoom", "A", "B", "corridor")
FIELDS = ("temperature", "moisture", "divergence")
SOURCE_STAGES = ("prepared", "afterGround", "afterForcing", "appliedInput")
STATE_STAGES = ("beforeSources", "afterSources", "beforeWall", "afterWall", "beforeDuct", "afterDuct")
USE_STAGES = ("ground", "source", "projection")
QUEUE_STAGES = ("enqueue", "drainBegin", "drained")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        need(reader.fieldnames is not None and len(set(reader.fieldnames)) == len(reader.fieldnames), "missing/duplicate CSV headers " + path.name)
        result = list(reader)
        need(all(None not in r and all(v is not None for v in r.values()) for r in result), "malformed CSV " + path.name)
        return result


def numbers(row, keys):
    result = {k: float(row[k]) for k in keys}
    need(all(math.isfinite(v) for v in result.values()), "nonfinite accounting value")
    return result


def index(data, launches, keys, expected):
    indexed = {}
    for r in data:
        c = int(r["cycle"])
        need(1 <= c <= len(launches) and int(r["launchTick"]) == launches[c-1], "accounting clock")
        key = (c, *(r[k] for k in keys))
        need(key not in indexed, "duplicate accounting record")
        indexed[key] = r
    need(set(indexed) == {(c, *suffix) for c in range(1, len(launches)+1) for suffix in expected}, "accounting coverage")
    return indexed


def validate(tables, clock, *, ordinary_elapsed=None):
    launches = clock["launchTicks"]
    elapsed = [6]*len(launches) if ordinary_elapsed is None else ordinary_elapsed
    need(len(elapsed)==len(launches) and all(type(n) is int and n>0 for n in elapsed), "accounting elapsed scope")
    counts = {r: int(v["cells"]) for r, v in clock["initialState"]["trajectory.csv"].items()}
    need(set(counts) == set(REGIONS), "region identity")
    sources = index(tables["sources"], launches, ("stage", "field"), [(s, f) for s in SOURCE_STAGES for f in FIELDS])
    for r in sources.values():
        need(int(r["cells"]) == 62500 and re.fullmatch(r"[0-9a-f]{64}", r["sha256"]), "source shape/digest")
        numbers(r, ("total", *REGIONS))
    state = index(tables["state"], launches, ("stage", "region"), [(s, r) for s in STATE_STAGES for r in REGIONS])
    for r in state.values():
        need(int(r["cells"]) == counts[r["region"]], "state region size")
        numbers(r, ("gaugePaSum", "tempCSum", "moistureSum"))
    use = index(tables["use"], launches, ("stage",), [(s,) for s in USE_STAGES])
    for r in use.values():
        v = numbers(r, ("dt", "ambientPa", "ambientTempC", "ambientHumidity", "ambientWindX", "ambientWindZ", "pressureAcceleration", "sunPower"))
        need(int(r["elapsedTicks"]) == elapsed[int(r["cycle"])-1] and abs(v["dt"]-.2) < 1e-7 and v["ambientPa"] > 0, "settings at use")
        need(all(int(r[k]) >= 0 for k in ("beamCount", "shaftCount", "airMoverCount")), "command count")
    queue = index(tables["queue"], launches, ("stage", "port"), [(s, str(g)) for s in QUEUE_STAGES for g in range(2)])
    qkeys = ("dt", "substeps", "standardFlow", "portAbsPa", "nodeAmountSum")
    for c in range(1, len(launches)+1):
        for g in ("0", "1"):
            q = numbers(queue[c, "enqueue", g], qkeys)
            need(q["dt"] > 0 and q["substeps"] > 0 and q["substeps"].is_integer() and q["portAbsPa"] >= 1000 and q["nodeAmountSum"] > 0, "queue values")
            need(math.isclose(q["dt"], float(use[c, "projection"]["dt"]), rel_tol=1e-7, abs_tol=0.), "queue/projection dt mismatch")
            need(all(numbers(queue[c, s, g], qkeys) == q for s in QUEUE_STAGES[1:]), "queue receipt mismatch")
    thermal = index(tables["thermal"], launches, ("port", "field"), [(str(g), f) for g in range(2) for f in FIELDS[:2]])
    for (c, g, f), r in thermal.items():
        v = numbers(r, ("sourceValue", "outContent", "proposedContent", "acceptedContent"))
        need(r["eligible"] in ("0", "1"), "thermal eligibility")
        if r["eligible"] == "0":
            need(v["proposedContent"] == v["acceptedContent"] == 0, "skipped thermal spread")
        if float(queue[c, "enqueue", g]["standardFlow"]) == 0:
            need(r["eligible"] == "0", "zero-flow thermal spread")
    expected_visits = {}
    for c in range(1, len(launches)+1):
        need(all(int(queue[c, "enqueue", g]["speciesCount"]) == -1 for g in ("0", "1")), "enqueue species count")
        counts_at_drain = {int(queue[c, s, g]["speciesCount"]) for s in QUEUE_STAGES[1:] for g in ("0", "1")}
        need(len(counts_at_drain) == 1 and min(counts_at_drain) >= 0, "drain species count")
        expected_visits[c] = counts_at_drain.pop()
    visits = defaultdict(set)
    write_keys = set()
    writes = defaultdict(lambda: {"take": 0.0, "give": 0.0, "writeCount": 0, "requestedTake": 0.0, "requestedGive": 0.0})
    for r in tables["gas"]:
        c = int(r["cycle"])
        need(1 <= c <= len(launches) and int(r["launchTick"]) == launches[c-1], "gas clock")
        species = base64.b64decode(r["species64"], validate=True).decode("utf-8")
        need(bool(species), "gas species")
        stage = r["stage"]
        v = numbers(r, ("requested", "before", "after"))
        need(all(x >= 0 for x in v.values()), "gas density/request")
        if stage == "visit":
            need(species not in visits[c] and r["port"] == r["cell"] == "-1" and all(x == 0 for x in v.values()), "gas visit")
            visits[c].add(species)
        else:
            need(stage in ("take", "give") and species in visits[c] and r["port"] in ("0", "1") and 0 <= int(r["cell"]) < 62500 and v["requested"] > 0, "gas write identity")
            if stage == "take":
                need(float(queue[c, "enqueue", r["port"]]["standardFlow"]) > 0, "gas take without intake")
            key = (c, species, stage, r["port"])
            need(key not in write_keys, "duplicate gas write")
            write_keys.add(key)
            delta = v["before"] - v["after"] if stage == "take" else v["after"] - v["before"]
            # Signed actual readback difference; do not impose a new physics gate.
            item = writes[species]
            item[stage] += delta
            item["requested" + stage.title()] += v["requested"]
            item["writeCount"] += 1
    # Visits may legitimately be empty if no gas definitions exist. Do not infer conservation.
    visited = sorted(set().union(*visits.values())) if visits else []
    need(all(visits[c] == set(visited) and len(visits[c]) == expected_visits[c] for c in range(1, len(launches)+1)), "gas visit coverage")
    for s in visited:
        writes[s]
    return {"disposition": "SELECTED_ACCOUNTING_COLLECTED_PHYSICAL_HOLD", "cycles": len(launches),
            "sourceRows": len(sources), "stateRows": len(state), "useRows": len(use), "queueRows": len(queue),
            "thermalRows": len(thermal), "gasSpecies": visited, "gasWrites": dict(writes),
            "sourceDigests": {f"{c}/{stage}/{field}": r["sha256"] for (c, stage, field), r in sources.items()},
            "useHistory": [use[k] for k in sorted(use)],
            "wallStateChanges": [{"cycle": c, "region": r, **{k: float(state[c, "afterWall", r][k])-float(state[c, "beforeWall", r][k]) for k in ("gaugePaSum", "tempCSum", "moistureSum")}} for c in range(1, len(launches)+1) for r in REGIONS],
            "thermalContent": [{"cycle": c, "port": g, "field": f, **numbers(r, ("proposedContent", "acceptedContent"))} for (c, g, f), r in thermal.items()],
            "fullExogenousHistoryMatched": False, "acceptedTransportLedgerComplete": False,
            "limitations": ["source digests describe call inputs, not accepted energy or mass", "wall changes are field sums, not accepted wall flux", "thermal content is AO amount-weighted native field change, not joules or kg", "gas readback covers individual grid writes, not full species/node/carry conservation", "same-tick visibility remains uncontrolled"]}


def inspect(root, clock):
    return validate({k: rows(root / "result" / ("b07b-" + k + ".csv")) for k in ("sources", "state", "use", "queue", "thermal", "gas")}, clock)


def compare(arms):
    need(len(arms) == 3, "three arms required")
    ref = arms[0]
    matches = []
    for i, a in enumerate(arms):
        breakdown = {}
        for stage in SOURCE_STAGES:
            breakdown[stage] = {}
            for field in FIELDS:
                keys = [k for k in ref["sourceDigests"] if k.endswith("/"+stage+"/"+field)]
                breakdown[stage][field] = {"matching": sum(ref["sourceDigests"][k] == a["sourceDigests"].get(k) for k in keys), "total": len(keys)}
        matches.append({"arm": i, "matching": sum(d == a["sourceDigests"].get(k) for k, d in ref["sourceDigests"].items()), "total": len(ref["sourceDigests"]), "byStageField": breakdown})
    return {"disposition": "SELECTED_ACCOUNTING_COMPARISON_PHYSICAL_HOLD", "sameSourceDigestCounts": matches,
            "observedUseHistoryMatch": all(a["useHistory"] == ref["useHistory"] for a in arms[1:]),
            "fullExogenousHistoryMatched": False, "acceptedTransportLedgerComplete": False}
