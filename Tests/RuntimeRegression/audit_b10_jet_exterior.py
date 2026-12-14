"""Read one completed C-v1 direct Jet run with the extra outdoor stage witness."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from audit_b04d_reference import reference
from audit_b10_jet_mixing import audit, f32, INSIDE, OUTSIDE
from inspect_b05_candidate import REFERENCE_KEYS, REFERENCE_LIMITS
from inspect_b05_jet import need, verify_rows

STAGES = """input divInput afterTemperature afterMoisture afterOverwrite afterProvisional
afterMovers afterShafts afterJetSetup beforeOddity afterOddity afterThermal afterWallSource
rhs beforeStorage afterLocalAdiabatic afterAdiabaticCorrection afterProjection
afterWallTransport afterJetTransport afterDuctTransport afterForcing""".split()


def history(samples, cycles, ports, flows):
    changes = defaultdict(list)
    temperatures, incoming, excursions = [], [], []
    previous = None
    for i in range(1, 41):
        clock = cycles[i]
        tick = clock["launchTick"]
        need(clock["pendingDuctGasAfterSync"] == "0", "pending gas")
        block = samples[i]
        need([r["stage"] for r in block] == STAGES and
             all(r["launchTick"] == tick and int(r["cell"]) == OUTSIDE for r in block), "outdoor stages")
        t = {r["stage"]: f32(r["tempC"]) for r in block}
        need(all(map(math.isfinite, t.values())) and (previous is None or t["input"] == previous),
             "temperature discontinuity")
        previous = t["afterForcing"]
        need(f32(t["divInput"] + f32(block[0]["aux0"])) == t["afterTemperature"], "applied source")
        for a, b in zip(STAGES, STAGES[1:]):
            changes[b].append(t[b] - t[a])
        for cell in (INSIDE, OUTSIDE):
            r = ports[i, cell]
            flow = flows[i, cell]
            need(r["launchTick"] == tick and float(r["dt"]) == f32(clock["dt"]) and
                 flow["gameTick"] == clock["syncTick"] and
                 float(flow["standardVolumeFlow"]) == float(r["standardFlow"]), "port clock or flow")
        indoor, outdoor = ports[i, INSIDE], ports[i, OUTSIDE]
        source = float(outdoor["sourceTempC"])
        need(source == t["afterJetTransport"] and float(outdoor["portAfterTempC"]) == t["afterDuctTransport"],
             "outdoor readback")
        temperatures.append(source)
        q = float(indoor["standardFlow"])
        if abs(q) > 2.5:
            excursions.append((i, q))
        if q < 0:
            incoming.append(abs(float(indoor["targetTempC"]) - source))
    return dict(stageTotals={k: math.fsum(v) for k, v in changes.items() if any(v)},
                initial=f32(samples[1][0]["tempC"]), final=previous,
                minSource=min(temperatures), minimumCycle=temperatures.index(min(temperatures))+1,
                incoming=len(incoming), maxTargetSourceDifference=max(incoming), aboveDiagnosticQ=excursions)


def inspect(root):
    if not __debug__:
        raise RuntimeError("The historical mixing audit requires Python assertions")
    directory = root / "result"

    def load(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    def read(name):
        with (directory / (name + ".csv")).open(encoding="utf-8-sig") as f:
            yield from csv.DictReader(f)

    launch, run = load(root / "launcher.json"), load(directory / "run.json")
    need(launch["fixture"] == "C" and launch["b10CycleFault"] == "OrdinaryDirectJet" and
         launch["scenario"] == run["scenario"] == "R12Jet" and run["b10DirectAffine"] and
         run["status"] == "completed" and run["measurementCompleted"] == run["measurementTarget"] == 40
         and run["pressureIterations"] == 24 and run["solver"] == "RhsOnly"
         and launch["geometryVersion"] == 1 and launch["assemblyMvid"] == run["assemblyMvid"]
         and launch["ductPressurePa"] == launch["lobePressureDifferencePa"] == 200
         and launch["baseSaveSha256"].upper() == "66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D",
         "direct Jet identity")
    cycles = list(read("b10-jet-stage-cycles"))
    need([int(c["cycle"]) for c in cycles] == list(range(1, 41)), "cycle coverage")
    clocks = {int(c["cycle"]): c for c in cycles}
    ticks = {int(r["cycle"]): int(r["gameTick"]) for r in read("scenario")}
    need(all(int(clocks[i]["syncTick"]) == ticks[i] for i in clocks), "sync ticks")
    controls = list(read("jet-control"))
    pumps = verify_rows(list(read("jet-window")), controls, ticks, load(directory / "fixture.json"))
    for a, b in zip(controls, read("b10-jet-source-law"), strict=True):
        need(all(a[k] == b[k] for k in ("cycle", "index", "inlet", "outlet", "requestedRate", "rate"))
             and a["scaledVolumes"] == b["scaledVolume"] and a["acceptedVolumes"] == b["acceptedVolume"]
             and b["launchTick"] == clocks[int(b["cycle"])]["launchTick"], "grouped pump transfer")
    samples = defaultdict(list)
    for r in read("b10-jet-source-stages"):
        if r["region"] == "exteriorGrille":
            samples[int(r["cycle"])].append(r)
    ports = list(read("b10-jet-duct-temperature"))
    flows = [r for r in read("flows") if int(r["cycle"])]
    need(set(samples) == set(clocks) and len(ports) == len(flows) == 80, "receipt coverage")
    by_port = {(int(r["cycle"]), int(r["cell"])): r for r in ports}
    report = history(samples, clocks, by_port,
                     {(int(r["cycle"]), int(r["z"])*250 + int(r["x"])): r for r in flows})
    report["pumps"] = len(controls)
    report["acceptedVolume"] = pumps["totalAcceptedVolumes"]
    report["references"] = {}
    for i in (1, 20, 40):
        a = load(directory / f"b10-direct-terminal-{i:04d}.json")
        need(a["solve"] == i and a["portCells"] == [INSIDE, OUTSIDE] and a["exactFlow"] == a["recordedFlow"]
             and len(a["nozzlePumps"]) == 36, "terminal identity")
        for cell, flow in zip(a["portCells"], a["recordedFlow"], strict=True):
            need(math.isclose(flow/a["fPerQ"], float(by_port[i, cell]["standardFlow"]),
                              rel_tol=1e-12, abs_tol=1e-12), "terminal to actual transfer")
        v = reference(a, a, 250, 250)
        need(all(v[k] <= lim for k, lim in zip(REFERENCE_KEYS, REFERENCE_LIMITS["R12Jet"]))
             and v["rateError"] <= 2e-5, "Jet reference")
        report["references"][i] = {k: v[k] for k in (*REFERENCE_KEYS, "rateError", "ref_max_q")}
    audit(directory)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(inspect(parser.parse_args().root), indent=2, allow_nan=False))
