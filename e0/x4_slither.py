"""X4 (RQ-B), Slither part: is Slither's lower recall due to dropped support for old syntax, or to detection?

Input   results/raw/x4/<tool-id>/1/<sol04|sol08>/reentrancy/<file>/   (scripts/x4_run.sh, ONE run)
        results/raw/x4/<sol04|sol08>/reentrancy/<file>                  analysed sources (line lookup)
        twins/units.csv                                                 31 labelled units and their twins
Layer 1 (ran?)       task status from pipeline/parse_results.classify (success / compile_fail / other_error / ...)
Layer 2 (detected?)  only for successful tasks: the labelled unit (file, contract, function) is reported by a
                     Reentrancy detector of that Slither version (detector sets of scripts/rq2_analysis.py,
                     i.e. tools/detector_map.csv); the twin keeps the original's names and lines (twin_rules R2).

Per unit and version the pair (0.4, 0.8) gets one pattern:
  detected_both        ran and detected on both sides
  syntax_only          0.4 did not run, 0.8 ran and detected     -> the miss on 0.4 is a syntax-support miss
  not_detected_0.4     both ran; detected on 0.8 only            -> a detection difference
  not_detected_0.8     both ran; detected on 0.4 only            -> a detection difference
  missed_both          both ran, detected on neither
  failed_0.8           0.8 did not run (0.4 ran)
  failed_both          neither side ran
  other                any other combination (should not occur; listed so nothing is hidden)

Output  e0/x4_slither.csv          one row per unit x version (31 x 2), with statuses, layer 2 and the
                                   Reentrancy findings in the labelled function
        e0/x4_slither_summary.csv  per version x side: tasks, ran, detected among ran, detected overall;
                                   per version: pattern counts and the exact McNemar test 0.4 vs 0.8
                                   (failure counted as not detected), plus 0.9.3 vs 0.11.6 on each side
Run     python3 e0/x4_slither.py [--raw results/raw/x4]
"""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "scripts"))
import parse_results as P  # noqa: E402
import metrics as M  # noqa: E402
from rq2_analysis import reent_sets, slug  # noqa: E402

VERSIONS = ("0.9.3", "0.11.6")
SIDES = ("sol04", "sol08")
N_UNITS = 31


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value from the discordant counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def pattern(r4, d4, r8, d8):
    if r4 and r8:
        if d4 and d8:
            return "detected_both"
        if d8:
            return "not_detected_0.4"
        if d4:
            return "not_detected_0.8"
        return "missed_both"
    if not r4 and r8:
        return "syntax_only" if d8 else "other"
    if r4 and not r8:
        return "failed_0.8"
    return "failed_both"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "results" / "raw" / "x4"))
    ap.add_argument("--out", default=str(ROOT / "e0" / "x4_slither.csv"))
    ap.add_argument("--summary", default=str(ROOT / "e0" / "x4_slither_summary.csv"))
    a = ap.parse_args()
    raw = Path(a.raw)
    if not raw.exists():
        sys.exit(f"{raw} not found: run bash scripts/x4_run.sh first")

    units = list(csv.DictReader(open(ROOT / "twins" / "units.csv", encoding="utf-8")))
    if len(units) != N_UNITS:
        sys.exit(f"twins/units.csv has {len(units)} units, expected {N_UNITS}")
    dets, _ = reent_sets()
    names = P.load_tool_names()
    locator = P.FunctionLocator(functions_csv=raw / "no-functions.csv", dataset=raw)

    tasks = {}   # (version, side, file) -> (status_row, reentrancy findings)
    for log in sorted(raw.rglob("smartbugs.json")):
        s, findings = P.parse_task(log.parent, names, locator)
        if not s or s["tool"].lower() != "slither" or s["version"] not in VERSIONS:
            continue
        side, _, rel = s["file"].partition("/")
        if side not in SIDES:
            continue
        if s["run"] != "1":
            sys.exit(f"unexpected run id {s['run']} in {log}")
        reent = [f for f in findings if slug(f["detector"]) in dets[("slither", s["version"])]]
        key = (s["version"], side, rel)
        if key in tasks:
            sys.exit(f"duplicate task {key}")
        tasks[key] = (s, reent)

    rows, missing = [], []
    for u in sorted(units, key=lambda x: int(x["unit_id"])):
        label = M.norm_unit(u["file"], u["contract"], u["function"])
        for ver in VERSIONS:
            row = {"unit_id": u["unit_id"], "file": u["file"], "contract": u["contract"], "function": u["function"],
                   "label_lines": u["label_lines"], "version": ver}
            flags = {}
            for side in SIDES:
                t = tasks.get((ver, side, u["file"]))
                if t is None:
                    missing.append((ver, side, u["file"]))
                    row.update({f"{side}_status": "missing", f"{side}_detected": "", f"{side}_time_s": "",
                                f"{side}_fails": "", f"{side}_findings": ""})
                    flags[side] = (False, False)
                    continue
                s, reent = t
                ran = s["status"] == "success"
                hits = [f for f in reent if M.norm_unit(u["file"], f["contract"], f["function"]) == label]
                det = ran and bool(hits)
                flags[side] = (ran, det)
                row.update({
                    f"{side}_status": s["status"],
                    f"{side}_detected": ("yes" if det else "no") if ran else "",
                    f"{side}_time_s": s["time_s"],
                    f"{side}_fails": s["fails"],
                    f"{side}_findings": "; ".join(sorted({f"{f['line']}:{f['detector']}" for f in hits})),
                })
            row["pattern"] = pattern(*flags["sol04"], *flags["sol08"])
            rows.append(row)
    if missing:
        print(f"WARNING: {len(missing)} task(s) missing, e.g. {missing[:3]}; re-run scripts/x4_run.sh", file=sys.stderr)

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    summary = []
    by_ver = defaultdict(list)
    for r in rows:
        by_ver[r["version"]].append(r)
    for ver in VERSIONS:
        rs = by_ver[ver]
        for side in SIDES:
            ran = [r for r in rs if r[f"{side}_status"] == "success"]
            det = [r for r in ran if r[f"{side}_detected"] == "yes"]
            st = Counter(r[f"{side}_status"] for r in rs)
            summary.append({"version": ver, "item": side, "units": len(rs), "ran": len(ran),
                            "detected_of_ran": f"{len(det)}/{len(ran)}", "detected_overall": f"{len(det)}/{len(rs)}",
                            "value": "; ".join(f"{k}={v}" for k, v in sorted(st.items())), "p_value": ""})
        pc = Counter(r["pattern"] for r in rs)
        summary.append({"version": ver, "item": "patterns", "units": len(rs), "ran": "", "detected_of_ran": "",
                        "detected_overall": "", "value": "; ".join(f"{k}={v}" for k, v in sorted(pc.items())),
                        "p_value": ""})
        d4 = {r["unit_id"]: r["sol04_detected"] == "yes" for r in rs}
        d8 = {r["unit_id"]: r["sol08_detected"] == "yes" for r in rs}
        b = sum(1 for k in d4 if d4[k] and not d8[k])
        c = sum(1 for k in d4 if d8[k] and not d4[k])
        summary.append({"version": ver, "item": "mcnemar_0.4_vs_0.8", "units": len(rs), "ran": "",
                        "detected_of_ran": "", "detected_overall": "",
                        "value": f"only_0.4={b}; only_0.8={c}", "p_value": f"{mcnemar_exact(b, c):.4f}"})
    for side in SIDES:   # 0.9.3 vs 0.11.6 on the same side
        o = {r["unit_id"]: r[f"{side}_detected"] == "yes" for r in by_ver["0.9.3"]}
        n = {r["unit_id"]: r[f"{side}_detected"] == "yes" for r in by_ver["0.11.6"]}
        b = sum(1 for k in o if o[k] and not n.get(k, False))
        c = sum(1 for k in o if n.get(k, False) and not o[k])
        summary.append({"version": "0.9.3 vs 0.11.6", "item": f"mcnemar_{side}", "units": len(o), "ran": "",
                        "detected_of_ran": "", "detected_overall": "",
                        "value": f"only_0.9.3={b}; only_0.11.6={c}", "p_value": f"{mcnemar_exact(b, c):.4f}"})
    with open(a.summary, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)

    print("One run (X4). Layer 1 = ran, layer 2 = labelled unit detected among ran.")
    for s in summary:
        print(f"{s['version']:<16}{s['item']:<20}{s['units']!s:>4}  ran={s['ran']!s:<4} det/ran={s['detected_of_ran']:<7} "
              f"det/all={s['detected_overall']:<7} {s['value']} {('p=' + s['p_value']) if s['p_value'] else ''}")
    print(f"-> {a.out}, {a.summary}")


if __name__ == "__main__":
    main()
