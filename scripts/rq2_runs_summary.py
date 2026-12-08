"""RQ2 supplement: R/P/F1 per run (runs 1-3) with mean +- SD, and the cause of every false negative.

Inputs  results/findings.csv, results/status.csv, data/ground_truth.csv, tools/detector_map.csv
Outputs results/tables/Tab_T1-03_runs_mean_sd.csv   (tool, version, n_runs, R/P/F1 per run, mean, SD)
        results/tables/Tab_T1-03_fn_causes.csv      (tool, version, FN, of which task failed / analysed but missed)
        results/tables/Tab_T1-03_smartcheck_sensitivity.csv (SmartCheck if SOLIDITY_CALL_WITHOUT_DATA counted, run 1)
Run     python3 scripts/rq2_runs_summary.py
"""
import csv
import statistics as st
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "scripts"))
import metrics as M  # noqa: E402
import rq2_analysis as A  # noqa: E402


def main():
    gt = {M.norm_unit(r["file"], r["contract"], r["function"]) for r in M.read_csv(M.GT_CSV)}
    findings, status = M.read_csv(M.FINDINGS_CSV), M.read_csv(M.STATUS_CSV)
    reent, _ = A.reent_sets()
    tvs = sorted({(s["tool"].lower(), s["version"]) for s in status})
    runs = sorted({str(s["run"]) for s in status})
    tables = ROOT / "results" / "tables"

    with open(tables / "Tab_T1-03_runs_mean_sd.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        head = ["tool", "version", "n_runs"]
        for m in ("recall", "precision", "f1"):
            head += [f"{m}_r{r}" for r in runs] + [f"{m}_mean", f"{m}_sd"]
        w.writerow(head)
        for tv in tvs:
            vals = {m: [] for m in ("recall", "precision", "f1")}
            for r in runs:
                rep = A.reported_units(findings, status, tv[0], tv[1], r, reent.get(tv, set()))
                tp, fp, fn = M.confusion(gt, rep)
                rr, pp, ff = M.prf(tp, fp, fn)
                vals["recall"].append(rr)
                vals["precision"].append(pp)
                vals["f1"].append(ff)
            row = [tv[0], tv[1], len(runs)]
            for m, v in vals.items():
                ok = [x for x in v if x is not None]
                row += [M.fmt(x) if x is not None else "" for x in v]
                row += [M.fmt(st.mean(ok)) if ok else "", M.fmt(st.stdev(ok)) if len(ok) > 1 else ""]
            w.writerow(row)

    with open(tables / "Tab_T1-03_fn_causes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "run", "FN", "task_failed", "failed_by_status", "analysed_but_missed"])
        for tv in tvs:
            st_of = {M.norm_file(s["file"]): s["status"].strip().lower() for s in status
                     if s["tool"].lower() == tv[0] and s["version"] == tv[1] and str(s["run"]) == "1"}
            rep = A.reported_units(findings, status, tv[0], tv[1], 1, reent.get(tv, set()))
            fns = gt - rep
            failed = [u for u in fns if st_of.get(u[0], "missing") != "success"]
            by = Counter(st_of.get(u[0], "missing") for u in failed)
            w.writerow([tv[0], tv[1], 1, len(fns), len(failed),
                        "; ".join(f"{k}:{v}" for k, v in sorted(by.items())), len(fns) - len(failed)])

    rep = A.reported_units(findings, status, "smartcheck", "2.0", 1, {"solidity_call_without_data"})
    tp, fp, fn = M.confusion(gt, rep)
    r, p, f1 = M.prf(tp, fp, fn)
    with open(tables / "Tab_T1-03_smartcheck_sensitivity.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "run", "extra_detector", "TP", "FP", "FN", "recall", "precision", "f1"])
        w.writerow(["smartcheck", "2.0", 1, "SOLIDITY_CALL_WITHOUT_DATA", tp, fp, fn, M.fmt(r), M.fmt(p), M.fmt(f1)])


if __name__ == "__main__":
    main()
