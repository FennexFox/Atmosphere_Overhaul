"""Audit B10 recovery receiver amount receipts against accepted input cuts."""

import argparse
import json
from pathlib import Path

from audit_b10_bounded_delivery import read_rows
from inspect_b10_cycle_fault import need, obj
import audit_b10_recovery_service as recovery_service


HEADER = "end,launch,cells,heat,water,oxygen,mist,mix,rates,rateHeat,rateWater,points,expected,received"
INTEGER_FIELDS = "end launch cells heat water oxygen mist mix rates rateHeat rateWater points"
HASH_FIELDS = ("expected", "received")
AMOUNT_COUNTS = ("heat", "water", "oxygen", "mist", "mix")
MAX_MAP_CELLS = 250 * 250
INTERVAL = recovery_service.INTERVAL
TIMING_MARKERS = ("b10MicTimingOnly", "b10MicIntervalGate", "timingOnly")


def validate_rows(receipts, cuts, *, partial=False):
    """Join amount receipts to recovery cuts. Partial mode is diagnostic only."""
    errors = []
    receipt_by_key = {}
    for index, row in enumerate(receipts, 1):
        end, launch = row.get("end"), row.get("launch")
        if type(end) is not int or end <= 0 or end % INTERVAL:
            errors.append(f"amount row {index}: invalid end tick")
            continue
        if type(launch) is not int or launch < end:
            errors.append(f"amount row {index}: invalid launch tick")
            continue
        key = (end, launch)
        if key in receipt_by_key:
            errors.append(f"amount row {index}: duplicate end/launch {key}")
        receipt_by_key[key] = row
        for field in INTEGER_FIELDS.split():
            value = row.get(field)
            if type(value) is not int or value < 0:
                errors.append(f"amount row {index}: invalid {field} range")
        if type(row.get("cells")) is int and not 0 <= row["cells"] <= MAX_MAP_CELLS:
            errors.append(f"amount row {index}: cells outside map range")
        for field in AMOUNT_COUNTS:
            if type(row.get(field)) is int and type(row.get("cells")) is int and row[field] > row["cells"]:
                errors.append(f"amount row {index}: {field} count exceeds cells")
        for field, parent in (("rateHeat", "rates"), ("rateWater", "rates")):
            if type(row.get(field)) is int and type(row.get(parent)) is int and row[field] > row[parent]:
                errors.append(f"amount row {index}: {field} count exceeds {parent}")
        if type(row.get("rates")) is int and row["rates"] > MAX_MAP_CELLS:
            errors.append(f"amount row {index}: rates outside map range")
        if type(row.get("points")) is int and row["points"] > MAX_MAP_CELLS:
            errors.append(f"amount row {index}: points outside map range")
        hashes = [row.get(field) for field in HASH_FIELDS]
        if any(not isinstance(value, str) or len(value) != 16 or
               any(char not in "0123456789abcdefABCDEF" for char in value) for value in hashes):
            errors.append(f"amount row {index}: malformed expected/received hash")
        elif hashes[0].upper() != hashes[1].upper():
            errors.append(f"amount row {index}: expected/received hash mismatch")

    cuts_by_key = {}
    for cut in cuts:
        key = (cut.get("end"), cut.get("launch"))
        if key in cuts_by_key:
            errors.append(f"duplicate recovery end/launch {key}")
        cuts_by_key[key] = cut

    if partial:
        if len(receipts) != len(cuts) or set(receipt_by_key) != set(cuts_by_key):
            errors.append(f"partial coverage: {len(receipts)} amount rows, {len(cuts)} recovery cuts")
        for key, row in receipt_by_key.items():
            cut = cuts_by_key.get(key)
            if cut is not None:
                _compare_cut_counts(row, cut, errors)
        return dict(partial=True, success=False, receiptRows=len(receipts), cutRows=len(cuts),
                    joinedRows=sum(key in cuts_by_key for key in receipt_by_key), errors=errors)

    if len(receipts) != len(cuts):
        errors.append(f"complete row coverage: {len(receipts)} amount rows for {len(cuts)} recovery cuts")
    if set(receipt_by_key) != set(cuts_by_key):
        missing = sorted(set(cuts_by_key) - set(receipt_by_key))
        extra = sorted(set(receipt_by_key) - set(cuts_by_key))
        errors.append(f"exact end/launch join failed: missing={missing[:3]} extra={extra[:3]}")
    if len(receipts) == len(cuts):
        for index, (row, cut) in enumerate(zip(receipts, cuts, strict=True), 1):
            if (row.get("end"), row.get("launch")) != (cut.get("end"), cut.get("launch")):
                errors.append(f"amount row order differs from b10-recovery.csv at row {index}")
    for key, row in receipt_by_key.items():
        cut = cuts_by_key.get(key)
        if cut is not None:
            _compare_cut_counts(row, cut, errors)
    need(not errors, "; ".join(errors))
    return dict(partial=False, success=True, receiptRows=len(receipts), cutRows=len(cuts),
                joinedRows=len(receipts), errors=[])


def _compare_cut_counts(row, cut, errors):
    for field in (*AMOUNT_COUNTS, "rates", "points"):
        if row.get(field) != cut.get(field):
            errors.append(f"end/launch {row.get('end')}/{row.get('launch')}: {field} differs from b10-recovery.csv")
    pulse_cells, rates, amount_cells = cut.get("cells"), cut.get("rates"), row.get("cells")
    if type(pulse_cells) is int and type(rates) is int and type(amount_cells) is int and not (
            pulse_cells <= amount_cells <= pulse_cells + rates):
        errors.append(f"end/launch {row.get('end')}/{row.get('launch')}: cells outside pulse/rate union range")


def _read_amount_rows(path):
    return read_rows(path, HEADER, INTEGER_FIELDS, "expected received")


def _require_untimed(launch, run):
    need(launch.get("profile") == run.get("profile") == "Off" and launch.get("matrixTrace") is False and
         run.get("matrixTrace", False) is False and
         all(not launch.get(key, False) and not run.get(key, False) for key in TIMING_MARKERS),
         "recovery amount receipt must come from an untimed run")


def audit(root):
    """Require the complete recovery-service audit, then join its amount receipts."""
    root = Path(root)
    coverage = recovery_service.audit(root)
    launch = obj(root / "launcher.json")
    run = obj(root / "result" / "run.json")
    _require_untimed(launch, run)
    cuts = read_rows(root / "result" / "b10-recovery.csv", recovery_service.HEADER,
                     recovery_service.INTEGERS)
    amounts = _read_amount_rows(root / "result" / "b10-recovery-amounts.csv")
    joined = validate_rows(amounts, cuts)
    return dict(schema="ao.b10.recovery-amounts.audit.v1", mapOwner=launch["b10MapOwner"],
                serviceCoverage=coverage, amounts=joined,
                meaning="Matching hashes show that the selected receiver words equal their precomputed expected words.")


def diagnose_partial(receipts, cuts):
    """Return useful overlap diagnostics while deliberately never reporting success."""
    return validate_rows(receipts, cuts, partial=True)


def diagnose_root(root):
    """Inspect whichever amount/cut files exist; this path is never an acceptance audit."""
    result = Path(root) / "result"
    errors = []
    amount_path, cut_path = result / "b10-recovery-amounts.csv", result / "b10-recovery.csv"
    if not amount_path.exists():
        errors.append("missing b10-recovery-amounts.csv")
    if not cut_path.exists():
        errors.append("missing b10-recovery.csv")
    amounts = _read_amount_rows(amount_path) if amount_path.exists() else []
    cuts = read_rows(cut_path, recovery_service.HEADER, recovery_service.INTEGERS) if cut_path.exists() else []
    report = diagnose_partial(amounts, cuts)
    report["errors"] = errors + report["errors"]
    report["success"] = False
    report["partial"] = True
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--partial", action="store_true", help="diagnose available rows without acceptance")
    args = parser.parse_args()
    report = diagnose_root(args.root) if args.partial else audit(args.root)
    print(json.dumps(report, indent=2, allow_nan=False))
