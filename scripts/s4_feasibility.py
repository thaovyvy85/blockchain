"""S4 feasibility (Week 6, RQ-B / X4): can each tool analyse the 0.8 twins? Two layers per task.

Input:  results/raw/s4-pilot/<tool-id>/1/<sol04|sol08>/reentrancy/<file>/  (from scripts/s4_run.sh),
        with the analysed sources copied to results/raw/s4-pilot/<sol04|sol08>/reentrancy/<file>.
Layer 1 (ran?):      status from pipeline/parse_results.classify (success / compile_fail / other_error / ...);
                     SmartCheck tasks whose log has ANTLR syntax errors become parse_error (SmartCheck
                     exits normally and reports findings from a partial parse tree).
Layer 2 (detected?): only for successful tasks; the labelled unit (file, contract, function) of
                     data/ground_truth.csv is reported by a Reentrancy detector of that tool version
                     (same detector sets as scripts/rq2_analysis.py). Tools without a Reentrancy detector
                     (SmartCheck) get "n/a". The twin keeps the original's ground truth (twin_rules R2).

Output: results/tables/Tab_S4_feasibility.csv   one row per tool version x side (sol04, sol08)
        results/processed/S4_tasks.csv           one row per task, with fails and Reentrancy findings

    python3 scripts/s4_feasibility.py [--raw results/raw/s4-pilot]
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "scripts"))
import parse_results as P  # noqa: E402
import metrics as M  # noqa: E402
from rq2_analysis import reent_sets, slug  # noqa: E402

SIDES = ("sol04", "sol08")
ANTLR_ERROR = re.compile(r"^line \d+:\d+ (?:no viable alternative|missing|mismatched input|extraneous input|"
                         r"token recognition error)", re.MULTILINE)


def split_side(file):
    """'sol08/reentrancy/x.sol' -> ('sol08', 'reentrancy/x.sol')."""
    side, _, rel = file.partition("/")
    return side, rel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "results" / "raw" / "s4-pilot"))
    ap.add_argument("--table", default=str(ROOT / "results" / "tables" / "Tab_S4_feasibility.csv"))
    ap.add_argument("--tasks", default=str(ROOT / "results" / "processed" / "S4_tasks.csv"))
    a = ap.parse_args()
    raw = Path(a.raw)

    gt = defaultdict(set)
    for r in M.read_csv(ROOT / "data" / "ground_truth.csv"):
        gt[M.norm_file(r["file"])].add(M.norm_unit(r["file"], r["contract"], r["function"]))
    dets, _ = reent_sets()
    names = P.load_tool_names()
    locator = P.FunctionLocator(functions_csv=raw / "no-functions.csv", dataset=raw)

    tasks = []
    for log in sorted(raw.rglob("smartbugs.json")):
        s, findings = P.parse_task(log.parent, names, locator)
        if not s:
            continue
        side, rel = split_side(s["file"])
        # SmartCheck exits normally even when its ANTLR grammar cannot parse the file (e.g. 0.8 `call{value: v}`):
        # the findings then come from a partial parse tree, so the task did not really analyse the file.
        parse_errors = 0
        if s["tool"].lower() == "smartcheck" and (log.parent / "result.log").exists():
            text = (log.parent / "result.log").read_text(encoding="utf-8", errors="replace")
            parse_errors = len(ANTLR_ERROR.findall(text))
            if parse_errors and s["status"] == "success":
                s["status"] = "parse_error"
                findings = []
        key = (s["tool"].lower(), s["version"])
        tool_dets = dets.get(key, set())
        reent = [f for f in findings if slug(f["detector"]) in tool_dets]
        units = {M.norm_unit(rel, f["contract"], f["function"]) for f in reent}
        labelled = gt.get(rel, set())
        if s["status"] != "success":
            detected = ""
        elif not tool_dets:
            detected = "n/a"
        else:
            detected = "yes" if labelled and labelled <= units else ("partial" if labelled & units else "no")
        tasks.append({
            "tool": s["tool"], "version": s["version"], "side": side, "file": rel,
            "status": s["status"], "time_s": s["time_s"], "exit_code": s["exit_code"],
            "detected": detected, "n_findings": len(findings), "n_reentrancy": len(reent),
            "reentrancy_findings": "; ".join(sorted({f"{f['contract']}.{f['function']}:{f['line']}:{f['detector']}"
                                                     for f in reent})),
            "fails": s["fails"], "crash": s["crash"], "parse_errors": parse_errors,
        })
    if not tasks:
        sys.exit(f"no smartbugs.json under {raw}: run scripts/s4_run.sh first")

    Path(a.tasks).parent.mkdir(parents=True, exist_ok=True)
    with open(a.tasks, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tasks[0]))
        w.writeheader()
        w.writerows(sorted(tasks, key=lambda t: (t["tool"], t["version"], t["side"], t["file"])))

    groups = defaultdict(list)
    for t in tasks:
        groups[(t["tool"], t["version"], t["side"])].append(t)
    rows = []
    for (tool, ver, side), ts in sorted(groups.items()):
        ok = [t for t in ts if t["status"] == "success"]
        det = [t for t in ok if t["detected"] == "yes"]
        na = not dets.get((tool.lower(), ver))   # tool has no Reentrancy detector
        by_status = defaultdict(int)
        for t in ts:
            by_status[t["status"]] += 1
        rows.append({
            "tool": tool, "version": ver, "side": side, "tasks": len(ts),
            "ran_ok": len(ok), "ran_ok_pct": f"{100 * len(ok) / len(ts):.0f}",
            "status_counts": "; ".join(f"{k}={v}" for k, v in sorted(by_status.items())),
            "detected": "n/a" if na else len(det),
            "detected_of_ok": "n/a" if na else f"{len(det)}/{len(ok)}",
        })
    Path(a.table).parent.mkdir(parents=True, exist_ok=True)
    with open(a.table, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print(f"{'tool':<10} {'version':<9} {'side':<6} ran_ok   detected/ok  statuses")
    for r in rows:
        print(f"{r['tool']:<10} {r['version']:<9} {r['side']:<6} {r['ran_ok']}/{r['tasks']:<6} "
              f"{r['detected_of_ok']:<12} {r['status_counts']}")
    print("-> results/tables/Tab_S4_feasibility.csv, results/processed/S4_tasks.csv")


if __name__ == "__main__":
    main()
