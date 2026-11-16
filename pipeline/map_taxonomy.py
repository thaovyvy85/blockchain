"""Step 5 - Taxonomy mapping (RQ1).

Input : tools/detector_map.csv
        columns: tool,version,detector,type_id,type_name,category
        one row per (detector -> taxonomy type); a detector mapped to several
        types has several rows; a detector mapped to none has type_id empty.
Output: results/final/coverage.csv  (tool,version,supported,coverage,types)
        results/final/coverage_delta.csv (tool,v_old,v_new,delta,gained,lost)

Coverage(t, v) = |S(t, v)| / 45,  S(t, v) = union of mu(d) over detectors d.
Correctness check: 2024 versions must give exactly the numbers of Li et al. [1].
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

N_TYPES = 45
EXPECTED_2024 = {  # Li et al., FSE 2024, RQ1
    ("slither", "0.9.3"): 43,
    ("mythril", "0.23.15"): 17,
    ("smartcheck", "2.0"): 14,
}
# Slither 0.9.3 is reported to miss these two types in [1]
SLITHER_2024_MISSING = {"integer overflow/underflow", "transaction order dependence"}

ROOT = Path(__file__).resolve().parent.parent
MAP_CSV = ROOT / "tools" / "detector_map.csv"
OUT_DIR = ROOT / "results" / "final"


def load_map(path=MAP_CSV):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def supported_types(rows):
    """-> {(tool, version): set(type_id)}"""
    s = defaultdict(set)
    for r in rows:
        key = (r["tool"].strip().lower(), r["version"].strip())
        s[key]  # register tool-version even if it maps to nothing
        if r.get("type_id", "").strip():
            s[key].add(r["type_id"].strip())
    return dict(s)


def coverage(types):
    return len(types) / N_TYPES


def type_names(rows):
    return {r["type_id"].strip(): r["type_name"].strip() for r in rows if r.get("type_id", "").strip()}


def reentrancy_detectors(rows):
    """-> {(tool, version): set(detector)} for detectors mapped to the Reentrancy category."""
    out = defaultdict(set)
    for r in rows:
        if r.get("category", "").strip().lower() == "reentrancy":
            out[(r["tool"].strip().lower(), r["version"].strip())].add(r["detector"].strip())
    return dict(out)


def check_baseline(sup, names):
    """Return a list of error strings; empty list = matches [1]."""
    errors = []
    for key, expected in EXPECTED_2024.items():
        if key not in sup:
            errors.append(f"{key}: missing from detector_map.csv")
            continue
        got = len(sup[key])
        if got != expected:
            errors.append(f"{key}: coverage {got}/45, expected {expected}/45 (Li et al. 2024)")
    key = ("slither", "0.9.3")
    if key in sup:
        present = {names.get(t, "").lower() for t in sup[key]}
        wrongly = present & SLITHER_2024_MISSING
        if wrongly:
            errors.append(f"slither 0.9.3 should NOT support: {sorted(wrongly)}")
    return errors


def main():
    rows = load_map()
    sup = supported_types(rows)
    names = type_names(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(OUT_DIR / "coverage.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "supported", "coverage", "types"])
        for (tool, ver), types in sorted(sup.items()):
            w.writerow([tool, ver, len(types), f"{coverage(types):.4f}", ";".join(sorted(types))])

    by_tool = defaultdict(list)
    for tool, ver in sup:
        by_tool[tool].append(ver)
    with open(OUT_DIR / "coverage_delta.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "v_old", "v_new", "delta", "gained", "lost"])
        for tool, vers in sorted(by_tool.items()):
            old = [v for v in vers if (tool, v) in EXPECTED_2024]
            new = [v for v in vers if (tool, v) not in EXPECTED_2024]
            for vo in old:
                for vn in new:
                    a, b = sup[(tool, vo)], sup[(tool, vn)]
                    w.writerow([tool, vo, vn, len(b) - len(a),
                                ";".join(sorted(b - a)), ";".join(sorted(a - b))])

    errors = check_baseline(sup, names)
    if errors:
        print("BASELINE CHECK FAILED:\n  " + "\n  ".join(errors), file=sys.stderr)
        sys.exit(1)
    print("Baseline check OK: 43 / 17 / 14 reproduced.")


if __name__ == "__main__":
    main()
