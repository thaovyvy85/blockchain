"""X3 - function-level flip matrix (RQ-A).

For every labelled Reentrancy unit (31) and every tool that has a 2024 and a newer version
(Slither 0.9.3 -> 0.11.6, Mythril 0.23.15 -> 0.24.8) this records whether each version reported the unit
(same matching rule and run-1 rule as pipeline/metrics.py: rule (a), function level, Reentrancy detectors,
findings of failed tasks dropped), and classifies the unit as

    kept_detected  both versions report it
    kept_missed    neither version reports it
    lost           old reports it, new does not   ("flip to worse")
    gained         new reports it, old does not   ("flip to better")

Output
  e0/x3_flip.csv          one row per tool pair x unit x run (runs 1-3; run 1 is the registered one)
  e0/x3_flip_summary.csv  one row per tool pair x run: counts, exact McNemar p, Holm-adjusted p (over the two
                          run-1 tests), delta recall with the paired cluster-bootstrap CI of
                          results/final/reentrancy_delta.csv, and the sentence we may write

Exact McNemar: two-sided binomial test of b (lost) vs c (gained) on the n = b + c discordant units, p = 0.5.
Holm: step-down over the two registered tests (run 1, Slither and Mythril). Runs 2 and 3 are reported as
consistency checks and are not part of the Holm family.
Conclusion rule: a direction is stated only if the CI of delta recall excludes 0.

Usage (from the repo root): python scripts/x3_flip.py
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import map_taxonomy as mt  # noqa: E402
import metrics as m  # noqa: E402

PAIRS = [("slither", "0.9.3", "0.11.6"), ("mythril", "0.23.15", "0.24.8")]
RUNS = ("1", "2", "3")
OUT = ROOT / "e0"


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def holm(pvals):
    """Holm step-down adjusted p-values, same order as the input."""
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    adj = [None] * len(pvals)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvals) - rank) * pvals[i]))
        adj[i] = running
    return adj


def status_of(status, tool, ver, run, file):
    for s in status:
        if (s["tool"].lower() == tool and s["version"] == ver and str(s["run"]) == run
                and m.norm_file(s["file"]) == file):
            return s["status"].strip().lower()
    return "missing"


def main():
    gt = sorted({m.norm_unit(r["file"], r["contract"], r["function"]) for r in m.read_csv(m.GT_CSV)})
    findings = m.read_csv(m.FINDINGS_CSV)
    status = m.read_csv(m.STATUS_CSV)
    reent = mt.reentrancy_detectors(mt.load_map())
    delta = {(r["tool"], r["metric"]): r for r in m.read_csv(ROOT / "results" / "final" / "reentrancy_delta.csv")}

    rows, summary = [], []
    for tool, vo, vn in PAIRS:
        for run in RUNS:
            Ro = m.reported_set(findings, status, tool, vo, run, reent.get((tool, vo), set()))
            Rn = m.reported_set(findings, status, tool, vn, run, reent.get((tool, vn), set()))
            cnt = {"kept_detected": 0, "kept_missed": 0, "lost": 0, "gained": 0}
            for u in gt:
                do, dn = u in Ro, u in Rn
                cls = ("kept_detected" if do and dn else "kept_missed" if not do and not dn
                       else "lost" if do else "gained")
                cnt[cls] += 1
                rows.append({"tool": tool, "v_old": vo, "v_new": vn, "run": run, "file": u[0], "contract": u[1],
                             "function": u[2], "status_old": status_of(status, tool, vo, run, u[0]),
                             "status_new": status_of(status, tool, vn, run, u[0]),
                             "detected_old": int(do), "detected_new": int(dn), "flip": cls})
            summary.append({"tool": tool, "v_old": vo, "v_new": vn, "run": run, "n_units": len(gt), **cnt,
                            "mcnemar_p": mcnemar_exact(cnt["lost"], cnt["gained"])})

    # Holm over the registered family (run 1, both tools)
    fam = [s for s in summary if s["run"] == "1"]
    for s, a in zip(fam, holm([s["mcnemar_p"] for s in fam])):
        s["holm_p"] = a
    for s in summary:
        s.setdefault("holm_p", "")
        d = delta.get((s["tool"], "recall"))
        if s["run"] == "1" and d:
            s["delta_recall"], s["ci_lo"], s["ci_hi"] = d["delta"], d["ci_lo"], d["ci_hi"]
            lo, hi = float(d["ci_lo"]), float(d["ci_hi"])
            s["may_conclude_direction"] = "yes" if lo > 0 or hi < 0 else "no (CI contains 0 or touches it)"
        else:
            s["delta_recall"] = s["ci_lo"] = s["ci_hi"] = ""
            s["may_conclude_direction"] = "consistency check only"

    OUT.mkdir(exist_ok=True)
    for name, data in (("x3_flip.csv", rows), ("x3_flip_summary.csv", summary)):
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            for r in data:
                w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})
    for s in summary:
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()})


if __name__ == "__main__":
    main()
