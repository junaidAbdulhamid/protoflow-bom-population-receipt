"""Offline reconciliation of synthetic per-board population manifests."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def unique_object(pairs):
    output = {}
    for key, value in pairs:
        require(key not in output, f"duplicate object key: {key!r}")
        output[key] = value
    return output

def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None

def placements(value, label, allow_dnp):
    require(isinstance(value, dict), f"{label} must be an object")
    for ref, sku in value.items():
        require(token(ref), f"{label} has invalid reference")
        require(token(sku) or (allow_dnp and sku is None),
                f"{label} has invalid SKU for {ref}")
    return value

def compare(variant, row):
    require(token(variant), "invalid variant name")
    require(isinstance(row, dict) and set(row) == {"planned", "exported"},
            f"{variant} needs planned and exported objects")
    plan = placements(row["planned"], f"{variant}.planned", True)
    exp = placements(row["exported"], f"{variant}.exported", False)
    require(bool(plan), f"{variant}.planned is empty")
    findings = []
    for ref in sorted(set(plan) | set(exp)):
        if ref not in plan:
            code = "UNKNOWN_REFERENCE"
        elif ref not in exp:
            if plan[ref] is None:
                continue
            code = "MISSING_POPULATION"
        elif plan[ref] is None:
            code = "POPULATED_DNP"
        elif plan[ref] != exp[ref]:
            code = "WRONG_SKU"
        else:
            continue
        findings.append({"reference": ref, "code": code,
                         "planned": plan.get(ref), "exported": exp.get(ref)})
    need = Counter(sku for sku in plan.values() if sku is not None)
    have = Counter(exp.values())
    counts = [{"sku": sku, "planned": need[sku], "exported": have[sku],
               "delta": have[sku] - need[sku]} for sku in sorted(need.keys() | have.keys())]
    return {"variant": variant, "status": "HOLD" if findings else "MATCH",
            "sku_counts_per_board": counts, "findings": findings}

def reconcile(data):
    require(isinstance(data, dict) and set(data) == {"variants"} and
            isinstance(data["variants"], dict) and bool(data["variants"]),
            "expected a nonempty variants object")
    reports = [compare(name, row) for name, row in sorted(data["variants"].items())]
    issue_count = sum(len(r["findings"]) for r in reports)
    return {"status": "HOLD" if issue_count else "MATCH",
            "issue_count": issue_count, "variants": reports}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        report = reconcile(data)
    except (ValueError, OSError, RecursionError) as error:
        print(f"Invalid manifest: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(report["status"] == "HOLD")

if __name__ == "__main__":
    sys.exit(main())
