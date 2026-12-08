"""RQ2 analysis: T1-03 (Reentrancy R/P/F1, function level), T2-01 (matching-rule sensitivity),
FP/FN lists for manual review, H5 (agreement between runs, when runs 2-3 are present).

Inputs  results/findings.csv, results/status.csv (Step 4), data/ground_truth.csv, tools/detector_map.csv
Outputs results/tables/Tab_T1-03_reentrancy_metrics.csv, Tab_T1-03_reentrancy_delta.csv,
        results/raw/T2-01_runs.csv, results/tables/Tab_T2-01_delta_f1.csv,
        results/processed/T1-03_fp_fn_slither.csv (manual review sheet), results/tables/Tab_H5_run_agreement.csv
Run     python3 scripts/rq2_analysis.py [--B 10000]

Detector names: tools/detector_map.csv stores Mythril names in snake case
('state_access_after_external_call_swc_107') while SmartBugs findings use the title
('State access after external call (SWC 107)'). Names are compared after slug().
2026 rows are in tools/detector_map.csv since the T1-02 reconciliation (DEVIATIONS 14);
PROVISIONAL_2026 is only a fallback for a detector map without them.
"""
import argparse
import csv
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import metrics as M  # noqa: E402

SEED = 355
OLD_NEW = [("slither", "0.9.3", "0.11.6"), ("mythril", "0.23.15", "0.24.8")]
# Reentrancy detectors of the 2026 versions (T1-02 rater 1, provisional until reconciled with rater 2)
PROVISIONAL_2026 = {
    ("slither", "0.11.6"): {"reentrancy-benign", "reentrancy-eth", "reentrancy-events", "reentrancy-no-eth",
                            "reentrancy-unlimited-gas", "reentrancy-balance"},
    ("mythril", "0.24.8"): {"external_call_to_user_supplied_address_swc_107",
                            "state_access_after_external_call_swc_107"},
    ("aderyn", "0.6.8"): {"reentrancy-state-change"},
}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_")


def reent_sets():
    sets = defaultdict(set)
    for r in M.read_csv(ROOT / "tools" / "detector_map.csv"):
        if r.get("category", "").strip().lower() == "reentrancy":
            sets[(r["tool"].strip().lower(), r["version"].strip())].add(slug(r["detector"]))
    source = {k: "tools/detector_map.csv" for k in sets}
    for k, v in PROVISIONAL_2026.items():
        if k not in sets:
            sets[k] = {slug(d) for d in v}
            source[k] = "T1-02 rater 1 (provisional)"
    return sets, source


def ok_files(status, tool, ver, run):
    return {M.norm_file(s["file"]) for s in status
            if s["tool"].lower() == tool and s["version"] == ver and str(s["run"]) == str(run)
            and s["status"].strip().lower() == "success"}


def reported_units(findings, status, tool, ver, run, dets, any_detector=False):
    ok = ok_files(status, tool, ver, run)
    out = set()
    for f in findings:
        if f["tool"].lower() == tool and f["version"] == ver and str(f["run"]) == str(run) \
                and (any_detector or slug(f["detector"]) in dets):
            u = M.norm_unit(f["file"], f["contract"], f["function"])
            if u[0] in ok:
                out.add(u)
    return out


def reported_lines(findings, status, tool, ver, run, dets):
    ok = ok_files(status, tool, ver, run)
    return {(M.norm_file(f["file"]), int(f["line"])) for f in findings
            if f["tool"].lower() == tool and f["version"] == ver and str(f["run"]) == str(run)
            and slug(f["detector"]) in dets and f["line"].strip().isdigit()
            and M.norm_file(f["file"]) in ok}


def score(gt, rep, files):
    tp, fp, fn = M.confusion(gt, rep)
    r, p, f1 = M.prf(tp, fp, fn)
    return tp, fp, fn, r, p, f1, M.per_file_counts(gt, rep, files)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=M.B_DEFAULT)
    ap.add_argument("--mythril-scope", choices=["swc107", "state"], default="swc107",
                    help="swc107 = both SWC-107 findings as in [1]'s detector map (default); "
                         "state = only 'State access after external call' (mapper 2 of T1-02)")
    args = ap.parse_args()
    B = args.B
    gt_rows = M.read_csv(M.GT_CSV)
    gt = {M.norm_unit(r["file"], r["contract"], r["function"]) for r in gt_rows}
    gt_lines = {(M.norm_file(r["file"]), int(r["line"])) for r in gt_rows}
    findings, status = M.read_csv(M.FINDINGS_CSV), M.read_csv(M.STATUS_CSV)
    files = sorted({M.norm_file(s["file"]) for s in status})
    reent, src = reent_sets()
    sfx = ""
    if args.mythril_scope == "state":
        sfx = "_mythril-state-only"
        for k in list(reent):
            if k[0] == "mythril":
                reent[k] = {"state_access_after_external_call_swc_107"}
                src[k] = "sensitivity: StateChangeAfterCall only"
    tvs = sorted({(s["tool"].lower(), s["version"]) for s in status})
    runs = sorted({str(s["run"]) for s in status})
    tables, raw, proc = ROOT / "results" / "tables", ROOT / "results" / "raw", ROOT / "results" / "processed"
    for d in (tables, raw, proc):
        d.mkdir(parents=True, exist_ok=True)
    f3 = M.fmt

    # ---------- T1-03: function level, run 1 ----------
    counts, res = {}, {}
    with open(tables / f"Tab_T1-03_reentrancy_metrics{sfx}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "units", "TP", "FP", "FN", "recall", "recall_lo", "recall_hi",
                    "precision", "precision_lo", "precision_hi", "f1", "f1_lo", "f1_hi", "detectors", "detector_source"])
        for tv in tvs:
            dets = reent.get(tv, set())
            rep = reported_units(findings, status, tv[0], tv[1], 1, dets)
            tp, fp, fn, r, p, f1, c = score(gt, rep, files)
            counts[tv], res[tv] = c, (tp, fp, fn, rep)
            rl, rh = M.wilson(tp, tp + fn)
            pl, ph = M.wilson(tp, tp + fp)
            fl, fh = M.bootstrap({"x": c}, files, "f1", B)["x"]
            w.writerow([tv[0], tv[1], len(gt), tp, fp, fn, f3(r), f3(rl), f3(rh), f3(p), f3(pl), f3(ph),
                        f3(f1), f3(fl), f3(fh), " ".join(sorted(dets)) or "(none)", src.get(tv, "none")])
    with open(tables / f"Tab_T1-03_reentrancy_delta{sfx}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "v_2024", "v_2026", "metric", "value_2024", "value_2026", "delta", "ci_lo", "ci_hi",
                    "ci_excludes_0"])
        for tool, vo, vn in OLD_NEW:
            pair = {vo: counts[(tool, vo)], vn: counts[(tool, vn)]}
            for m in ("recall", "precision", "f1"):
                a, b = M._metric_from(pair[vo], files, m), M._metric_from(pair[vn], files, m)
                lo, hi = M.bootstrap(pair, files, m, B)["delta"]
                d = None if a is None or b is None else b - a
                w.writerow([tool, vo, vn, m, f3(a), f3(b), f3(d), f3(lo), f3(hi),
                            "" if lo is None else ("yes" if lo > 0 or hi < 0 else "no")])

    # ---------- T2-01: three matching rules ----------
    rows, summary = [], []
    for tool, vo, vn in OLD_NEW:
        per = {}
        for v in (vo, vn):
            dets = reent[(tool, v)]
            per[("a", v)] = score(gt, reported_units(findings, status, tool, v, 1, dets), files)
            rl = reported_lines(findings, status, tool, v, 1, dets)
            per[("b", v)] = score(gt_lines, rl, files)
            per[("c", v)] = score(gt, reported_units(findings, status, tool, v, 1, dets, any_detector=True), files)
        for rule, name in [("a", "function-level, Reentrancy detectors (default)"),
                           ("b", "line-level, Reentrancy detectors (Durieux 2020)"),
                           ("c", "function-level, any detector")]:
            for v in (vo, vn):
                tp, fp, fn, r, p, f1, _ = per[(rule, v)]
                rows.append([tool, v, rule, name, tp, fp, fn, f3(r), f3(p), f3(f1)])
            pair = {vo: per[(rule, vo)][6], vn: per[(rule, vn)][6]}
            lo, hi = M.bootstrap(pair, files, "f1", B)["delta"]
            a, b = per[(rule, vo)][5], per[(rule, vn)][5]
            d = None if a is None or b is None else b - a
            summary.append([tool, vo, vn, rule, name, f3(a), f3(b), f3(d), f3(lo), f3(hi),
                            "" if d is None else ("+" if d > 0 else "-" if d < 0 else "0")])
    with open(raw / f"T2-01_runs{sfx}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "rule", "rule_name", "TP", "FP", "FN", "recall", "precision", "f1"])
        w.writerows(rows)
    with open(tables / f"Tab_T2-01_delta_f1{sfx}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "v_2024", "v_2026", "rule", "rule_name", "f1_2024", "f1_2026", "delta_f1",
                    "ci_lo", "ci_hi", "sign"])
        w.writerows(summary)

    # ---------- FP / FN for manual review (Slither) ----------
    st = {(s["tool"].lower(), s["version"], M.norm_file(s["file"])): s for s in status if str(s["run"]) == "1"}
    rng = random.Random(SEED)
    rev = []
    for v in ("0.9.3", "0.11.6"):
        tp, fp, fn, rep = res[("slither", v)]
        dets = reent[("slither", v)]
        fps = sorted(rep - gt)
        sample = fps if len(fps) <= 20 else sorted(rng.sample(fps, 20))
        for u in sorted(gt - rep):
            s = st.get(("slither", v, u[0]), {})
            rev.append(["slither", v, "FN", u[0], u[1], u[2], "",
                        s.get("status", "?"), s.get("crash", ""), "", "crash / ran but missed", ""])
        for u in sample:
            dl = sorted({(f["detector"], f["line"]) for f in findings if f["tool"] == "slither" and f["version"] == v
                         and f["run"] == "1" and slug(f["detector"]) in dets
                         and M.norm_unit(f["file"], f["contract"], f["function"]) == u})
            rev.append(["slither", v, "FP", u[0], u[1], u[2], "; ".join(f"{d}@{l}" for d, l in dl),
                        "success", "", f"{len(fps)} FP, {'all' if len(fps) <= 20 else '20 sampled, seed 355'}",
                        "true false alarm / missing label / unclear", ""])
    with open(proc / f"T1-03_fp_fn_slither{sfx}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "kind", "file", "contract", "function", "detector@line", "status", "crash",
                    "sampling", "categories", "verdict"])
        w.writerows(rev)

    # ---------- FP breakdown for the error analysis (Slither, run 1, all FP units) ----------
    with open(tables / f"Tab_T1-03_fp_breakdown_slither{sfx}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["version", "fp_units", "fp_only_unlimited_gas", "fp_by_detector", "fp_by_folder",
                    "TP_wo_unlimited_gas", "FP_wo_unlimited_gas", "FN_wo_unlimited_gas", "precision_wo_unlimited_gas",
                    "f1_wo_unlimited_gas"])
        for v in ("0.9.3", "0.11.6"):
            dets = reent[("slither", v)]
            ok = ok_files(status, "slither", v, 1)
            by = defaultdict(set)
            for x in findings:
                if x["tool"] == "slither" and x["version"] == v and x["run"] == "1" and slug(x["detector"]) in dets:
                    u = M.norm_unit(x["file"], x["contract"], x["function"])
                    if u[0] in ok and u not in gt:
                        by[u].add(x["detector"])
            det = defaultdict(int); fol = defaultdict(int)
            for u, ds in by.items():
                fol[u[0].split("/")[0]] += 1
                for d in ds:
                    det[d] += 1
            only = sum(1 for ds in by.values() if ds == {"reentrancy-unlimited-gas"})
            rep = reported_units(findings, status, "slither", v, 1, dets - {"reentrancy_unlimited_gas"})
            tp, fp, fn = M.confusion(gt, rep)
            _, p2, f2 = M.prf(tp, fp, fn)
            w.writerow([v, len(by), only, "; ".join(f"{k}={det[k]}" for k in sorted(det)),
                        "; ".join(f"{k}={fol[k]}" for k in sorted(fol)), tp, fp, fn, f3(p2), f3(f2)])

    # ---------- H5: agreement of reported sets between runs ----------
    with open(tables / f"Tab_H5_run_agreement{sfx}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "runs_present", "jaccard_r1_r2", "jaccard_r1_r3", "TP_FP_FN_by_run"])
        for tv in tvs:
            have = [r for r in ("1", "2", "3") if r in runs]
            sets = {r: reported_units(findings, status, tv[0], tv[1], r, reent.get(tv, set())) for r in have}
            j = lambda x, y: f3(M.jaccard(sets[x], sets[y])) if x in sets and y in sets else ""
            conf = " | ".join(f"r{r}:{'/'.join(map(str, M.confusion(gt, sets[r])))}" for r in have)
            w.writerow([tv[0], tv[1], ",".join(have), j("1", "2"), j("1", "3"), conf])
    print("runs present:", runs, "| detector sources:", src)


if __name__ == "__main__":
    main()
