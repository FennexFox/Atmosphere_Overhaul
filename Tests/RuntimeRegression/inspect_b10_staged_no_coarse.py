"""Explicit staged no-coarse Native qualification. Historical witnesses stay unchanged."""
import argparse
import json
from pathlib import Path
from inspect_b07b_accounting import need
from inspect_b10_no_coarse import inspect, SELECTED

SCHEDULE = "DetachedNoCoarse192Then100"


def verify_schedule(launch, run, samples):
    need(launch.get("b10Schedule") == run.get("b10Schedule") == SCHEDULE
         and launch.get("ductPressurePa") == launch.get("lobePressureDifferencePa") == 20,
         "staged launch/run identity")
    need(len(samples) == 40 and all(s.get("cycle") == i and s.get("numericalSchedule") == SCHEDULE
                                   for i, s in enumerate(samples, 1)), "staged synchronized receipts")


def verify_transitions(record):
    need(record.get("numericalSchedule") == SCHEDULE, "staged Record identity")
    ts = record.get("scheduleTransitions", [])
    need([t["sweep"] for t in ts] == [4, 8, 12, 16, 20, 23], "staged transition coverage")
    version = 1
    for i, t in enumerate(ts):
        change = t["change"]
        allowed = 3 | (32 if i == 5 else 0)
        need(isinstance(change, int) and change >= 0 and not (change & ~allowed)
             and bool(change & 32) == (i == 5), "staged transition domain")
        need(t["before"] == version and t["after"] == version + bool(change), "staged epoch identity")
        version = t["after"]
    return version


def qualify(root):
    def load(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))
    result = root / "result"
    verify_schedule(load(root / "launcher.json"), load(result / "run.json"),
                    load(result / "evidence.json")["samples"])
    report = inspect(root)
    need(report["noJointCoarseCycles"] == 40 and report["noDuctCoarseCycles"] == 40,
         "staged actual no-coarse support")
    report["numericalSchedule"] = SCHEDULE
    report["finalEpochs"] = {str(c): verify_transitions(load(result / f"b10-direct-terminal-{c:04d}.json"))
                             for c in SELECTED}
    report["stagedQualification"] = ("PASS_BOUNDED_STAGED_NO_COARSE" if report["qualification"] == "PASS_BOUNDED_NO_COARSE"
                                      else "HOLD_STAGED_REFERENCE")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    report = qualify(args.root)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["stagedQualification"])
