"""Check 0.8 twins of SmartBugs-Curated Reentrancy files against docs/week6/twin_rules.md (C1-C3).

For every twin <dir>/<file>.sol, the original is <dataset>/reentrancy/<file>.sol and the labels are the
rows of data/ground_truth.csv with file == reentrancy/<file>.sol.

C1  the twin compiles with solc 0.8.19 (errors fail, warnings are counted)
C2  same number of lines as the original; pragma is exactly 0.8.19; the lines holding
    '<yes> <report>' are identical and at the same line numbers
C3  the labelled (contract, function) exists in the twin's AST and contains every labelled line

Usage:
    python3 scripts/check_twins.py --twins twins/pilot --solc /path/to/solc-v0.8.19 [--solc04 /path/to/solc-v0.4.26] [--out file.csv]

Exit code 1 if any twin fails C1, C2 or C3. --solc04 only reports whether the original compiles with 0.4.
"""
import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRAGMA = re.compile(r"^\s*pragma\s+solidity\s+0\.8\.19\s*;")
REPORT = "<yes> <report>"


def read_lines(path):
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")


def labels(ground_truth, rel):
    with open(ground_truth, newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["file"] == rel]
    units = {}
    for r in rows:
        units.setdefault((r["contract"], r["function"]), []).append(int(r["line"]))
    return units


def compile_ok(solc, path):
    """Return (ok, n_warnings, first_error)."""
    p = subprocess.run([solc, "--bin", str(path)], capture_output=True, text=True)
    err = p.stderr
    n_warn = len(re.findall(r"^Warning", err, flags=re.M))
    first_error = ""
    if p.returncode != 0:
        m = re.search(r"^(\w*Error:.*)$", err, flags=re.M)
        first_error = m.group(1) if m else err.strip().splitlines()[0] if err.strip() else "unknown error"
    return p.returncode == 0, n_warn, first_error


def ast(solc, path):
    p = subprocess.run([solc, "--ast-compact-json", str(path)], capture_output=True, text=True)
    if p.returncode != 0:
        return None
    return json.loads(p.stdout[p.stdout.index("{"):])


def function_spans(tree, source_bytes):
    """{(contract, function_name): [(first_line, last_line), ...]}; fallback/constructor use their kind."""
    def line_of(offset):
        return source_bytes[:offset].count(b"\n") + 1

    spans = {}
    for node in tree.get("nodes", []):
        if node.get("nodeType") != "ContractDefinition":
            continue
        for sub in node.get("nodes", []):
            if sub.get("nodeType") not in ("FunctionDefinition", "ModifierDefinition"):
                continue
            start, length, _ = (int(x) for x in sub["src"].split(":"))
            name = sub.get("name") or sub.get("kind", "")
            spans.setdefault((node["name"], name), []).append((line_of(start), line_of(start + length)))
    return spans


def check(twin, args):
    rel = f"reentrancy/{twin.name}"
    orig = Path(args.dataset) / rel
    row = {"twin": str(twin.relative_to(ROOT) if twin.is_relative_to(ROOT) else twin), "original": rel}
    problems = []

    if not orig.exists():
        row.update(C1="-", C2="-", C3="-", warnings="", problems="original not found")
        return row, False
    units = labels(args.ground_truth, rel)
    if not units:
        problems.append("no Reentrancy label in ground truth")

    ok, n_warn, first_error = compile_ok(args.solc, twin)
    row["C1"] = "pass" if ok else "FAIL"
    row["warnings"] = n_warn
    if not ok:
        problems.append(f"solc: {first_error}")

    t_lines, o_lines = read_lines(twin), read_lines(orig)
    c2 = []
    if len(t_lines) != len(o_lines):
        c2.append(f"{len(t_lines)} lines vs {len(o_lines)} in original")
    if not any(PRAGMA.match(l) for l in t_lines):
        c2.append("pragma is not exactly 0.8.19")
    o_rep = {i: l for i, l in enumerate(o_lines, 1) if REPORT in l}
    t_rep = {i: l for i, l in enumerate(t_lines, 1) if REPORT in l}
    if o_rep != t_rep:
        c2.append("'<yes> <report>' lines moved or changed")
    row["C2"] = "pass" if not c2 else "FAIL"
    problems += c2

    c3 = []
    tree = ast(args.solc, twin) if ok else None
    if tree is None:
        c3.append("no AST")
    else:
        spans = function_spans(tree, twin.read_bytes())
        for (contract, function), lines in units.items():
            ranges = spans.get((contract, function))
            if not ranges:
                c3.append(f"{contract}.{function} not found")
                continue
            for line in lines:
                if not any(a <= line <= b for a, b in ranges):
                    c3.append(f"line {line} outside {contract}.{function} {ranges}")
    row["C3"] = "pass" if not c3 else "FAIL"
    problems += c3

    row["changed_lines"] = sum(1 for a, b in zip(o_lines, t_lines) if a != b)
    if args.solc04:
        ok04, _, err04 = compile_ok(args.solc04, orig)
        row["original_0.4"] = "compiles" if ok04 else f"does not compile ({err04})"
    row["problems"] = "; ".join(problems)
    return row, not (row["C1"] == "FAIL" or c2 or c3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--twins", default="twins/pilot", help="folder with the 0.8 twins")
    ap.add_argument("--solc", default="solc", help="solc 0.8.19 binary")
    ap.add_argument("--solc04", help="optional solc 0.4.x binary, to report whether the original compiles")
    ap.add_argument("--dataset", default=str(ROOT / "data/smartbugs-curated/dataset"))
    ap.add_argument("--ground-truth", default=str(ROOT / "data/ground_truth.csv"))
    ap.add_argument("--out", help="optional CSV report")
    args = ap.parse_args()

    v = subprocess.run([args.solc, "--version"], capture_output=True, text=True).stdout
    if "0.8.19" not in v:
        sys.exit(f"--solc must be solc 0.8.19, got: {v.strip().splitlines()[-1] if v.strip() else 'nothing'}")

    twins = sorted(Path(args.twins).resolve().glob("*.sol"))
    if not twins:
        sys.exit(f"no .sol files in {args.twins}")
    rows, all_ok = [], True
    for t in twins:
        row, ok = check(t, args)
        rows.append(row)
        all_ok &= ok

    cols = ["twin", "C1", "C2", "C3", "warnings", "changed_lines"] + (["original_0.4"] if args.solc04 else []) + ["problems"]
    for r in rows:
        print(" | ".join(str(r.get(c, "")) for c in cols))
    print(f"{sum(1 for r in rows if not r['problems'])}/{len(rows)} twins pass C1-C3")
    if args.out:
        with open(args.out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
