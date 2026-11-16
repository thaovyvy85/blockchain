"""Step 7 - Comparison: 2026 vs 2024 tool versions, and our 2024 results vs Li et al. 2024 (E0).

Input (results/final/, from Steps 5-6)
  coverage.csv            tool,version,supported,coverage,types
  reentrancy_metrics.csv  tool,version,TP,FP,FN,recall,recall_lo,recall_hi,precision,...,f1,f1_lo,f1_hi
  reentrancy_delta.csv    tool,v_old,v_new,metric,delta,ci_lo,ci_hi,significant
  efficiency.csv          tool,version,success_rate,success_lo,success_hi,timeout_rate,
                          compile_fail_rate,other_fail_rate,avg_time_s
  data/reference_li2024/li2024_numbers.csv   tool,version,metric,value,unit,note  (numbers of [1])
Output (results/final/)
  comparison.csv  one row per (tool, metric, 2026 version):
      tool,metric,v_2024,value_2024,v_2026,value_2026,delta,ci_lo,ci_hi,clear_change,
      li2024,dev_from_li2024,within_tolerance
  coverage.png, rpf1_reentrancy.png, time_success.png

Rules
  2024 versions = the versions of [1] (map_taxonomy.EXPECTED_2024); every other version is "2026".
  delta = 2026 - 2024. clear_change: R/P/F1 -> "significant" of reentrancy_delta.csv (paired
    bootstrap 95% CI excludes 0); coverage -> yes if delta != 0 (deterministic); success rate ->
    yes if the two Wilson intervals do not overlap; time -> blank (3 runs only, see Section 2.4).
  E0 tolerances (pre-registered, test-plan H0): coverage must be equal; success rate within
    +-10 percentage points; average time within 0.5x-2x of [1] (other machine, 143 vs 788 files).
  A tool with one version (SmartCheck) has no 2026 value; it is the control for E0.
  Missing or undefined values stay empty, never 0.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from map_taxonomy import EXPECTED_2024  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FINAL = ROOT / "results" / "final"
REFERENCE = ROOT / "data" / "reference_li2024" / "li2024_numbers.csv"

SUCCESS_TOL_PP = 10.0
TIME_RATIO = (0.5, 2.0)
FIELDS = ["tool", "metric", "v_2024", "value_2024", "v_2026", "value_2026", "delta", "ci_lo",
          "ci_hi", "clear_change", "li2024", "dev_from_li2024", "within_tolerance"]


def read(path):
    path = Path(path)
    if not path.exists() or not path.stat().st_size:
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def fmt(x, nd=4):
    return "" if x is None else f"{x:.{nd}f}"


def is_2024(tool, version):
    return (tool, version) in EXPECTED_2024


def tolerance(metric, ours, ref):
    """(deviation, within) of our 2024 value vs the value in [1]."""
    if ours is None or ref is None:
        return None, ""
    if metric == "coverage_types":
        return ours - ref, "yes" if ours == ref else "no"
    if metric == "success_rate":       # ours is a fraction, [1] is in percent
        dev = ours * 100 - ref
        return dev, "yes" if abs(dev) <= SUCCESS_TOL_PP else "no"
    if metric == "avg_time_s":
        ratio = ours / ref if ref else None
        return (ours - ref), "yes" if ratio and TIME_RATIO[0] <= ratio <= TIME_RATIO[1] else "no"
    return None, ""


def build_rows(final=FINAL, reference=REFERENCE):
    final = Path(final)
    values = defaultdict(dict)   # (tool, version) -> metric -> value
    intervals = defaultdict(dict)
    for r in read(final / "coverage.csv"):
        values[(r["tool"], r["version"])]["coverage_types"] = num(r["supported"])
    for r in read(final / "reentrancy_metrics.csv"):
        k = (r["tool"], r["version"])
        for m in ("recall", "precision", "f1"):
            values[k][m] = num(r.get(m))
            intervals[k][m] = (num(r.get(m + "_lo")), num(r.get(m + "_hi")))
    for r in read(final / "efficiency.csv"):
        k = (r["tool"], r["version"])
        values[k]["success_rate"] = num(r.get("success_rate"))
        values[k]["avg_time_s"] = num(r.get("avg_time_s"))
        intervals[k]["success_rate"] = (num(r.get("success_lo")), num(r.get("success_hi")))
    deltas = {(r["tool"], r["v_old"], r["v_new"], r["metric"]): r
              for r in read(final / "reentrancy_delta.csv")}
    ref = {(r["tool"], r["version"], r["metric"]): num(r["value"]) for r in read(reference)}

    versions = defaultdict(list)
    for tool, ver in values:
        versions[tool].append(ver)

    rows = []
    metrics = ["coverage_types", "recall", "precision", "f1", "success_rate", "avg_time_s"]
    for tool in sorted(versions):
        old = sorted(v for v in versions[tool] if is_2024(tool, v))
        new = sorted(v for v in versions[tool] if not is_2024(tool, v))
        pairs = [(vo, vn) for vo in old for vn in new] or [(vo, "") for vo in old] \
            or [("", vn) for vn in new]
        for vo, vn in pairs:
            for m in metrics:
                a = values[(tool, vo)].get(m) if vo else None
                b = values[(tool, vn)].get(m) if vn else None
                if a is None and b is None:
                    continue
                d = None if a is None or b is None else b - a
                lo = hi = None
                clear = ""
                if m in ("recall", "precision", "f1") and (tool, vo, vn, m) in deltas:
                    dr = deltas[(tool, vo, vn, m)]
                    lo, hi, clear = num(dr["ci_lo"]), num(dr["ci_hi"]), dr["significant"]
                elif m == "coverage_types" and d is not None:
                    clear = "yes" if d != 0 else "no"
                elif m == "success_rate" and d is not None:
                    ia, ib = intervals[(tool, vo)].get(m), intervals[(tool, vn)].get(m)
                    if ia and ib and None not in ia + ib:
                        clear = "yes" if ia[1] < ib[0] or ib[1] < ia[0] else "no"
                r1 = ref.get((tool, vo, m)) if vo else None
                dev, within = tolerance(m, a, r1)
                nd = 2 if m == "avg_time_s" else (0 if m == "coverage_types" else 4)
                rows.append({
                    "tool": tool, "metric": m, "v_2024": vo, "value_2024": fmt(a, nd),
                    "v_2026": vn, "value_2026": fmt(b, nd), "delta": fmt(d, nd),
                    "ci_lo": fmt(lo), "ci_hi": fmt(hi), "clear_change": clear,
                    "li2024": "" if r1 is None else f"{r1:g}", "dev_from_li2024": fmt(dev, 2),
                    "within_tolerance": within,
                })
    return rows, (values, intervals)


def draw_charts(data, final=FINAL):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as e:
        print(f"WARNING: matplotlib could not be loaded ({e}); charts skipped")
        return []
    from matplotlib.patches import Patch
    values, intervals = data
    final = Path(final)
    keys = sorted(values, key=lambda k: (k[0], not is_2024(*k), k[1]))  # per tool: 2024 first
    labels = [f"{t}\n{v}" for t, v in keys]
    colors = ["#4C72B0" if is_2024(t, v) else "#DD8452" for t, v in keys]
    legend = [Patch(color="#4C72B0", label="2024 version (as in [1])"),
              Patch(color="#DD8452", label="2026 version")]
    meta = {"Software": None}
    written = []

    def bar(ax, metric, title, ylabel, log=False):
        xs = list(range(len(keys)))
        ys = [values[k].get(metric) for k in keys]
        ok = [i for i, y in enumerate(ys) if y is not None]
        err = None
        ci = [intervals[keys[i]].get(metric) for i in ok]
        if ci and all(c and None not in c for c in ci):
            err = [[ys[i] - c[0] for i, c in zip(ok, ci)], [c[1] - ys[i] for i, c in zip(ok, ci)]]
        ax.bar([xs[i] for i in ok], [ys[i] for i in ok], color=[colors[i] for i in ok],
               yerr=err, capsize=3, ecolor="#333333")
        for i, y in enumerate(ys):
            if y is None:
                ax.text(i, 0.02, "n/a", ha="center", va="bottom", fontsize=8, color="#666666",
                        transform=ax.get_xaxis_transform())
        ax.set_xlim(-0.6, len(keys) - 0.4)
        ax.set_xticks(xs, labels, fontsize=8)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        if log:
            ax.set_yscale("log")

    fig, ax = plt.subplots(figsize=(8, 4))
    bar(ax, "coverage_types", "RQ1 coverage", "types supported (of 45)")
    ax.set_ylim(0, 45)
    ax.legend(handles=legend, fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(final / "coverage.png", dpi=200, metadata=meta)
    written.append("coverage.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), sharey=True)
    for ax, m in zip(axes, ("recall", "precision", "f1")):
        bar(ax, m, f"Reentrancy {m} (95% CI)", "value")
        ax.set_ylim(0, 1)
    fig.legend(handles=legend, fontsize=8, loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(final / "rpf1_reentrancy.png", dpi=200, metadata=meta)
    written.append("rpf1_reentrancy.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    bar(axes[0], "avg_time_s", "RQ3 average time", "seconds per contract (log scale)", log=True)
    bar(axes[1], "success_rate", "RQ3 success rate (95% Wilson CI)", "fraction of 143 files")
    axes[1].set_ylim(0, 1)
    axes[1].legend(handles=legend, fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(final / "time_success.png", dpi=200, metadata=meta)
    written.append("time_success.png")
    plt.close(fig)
    return written


def main(final=FINAL, reference=REFERENCE, charts=True):
    rows, data = build_rows(final, reference)
    with open(Path(final) / "comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    written = draw_charts(data, final) if charts and data[0] else []
    off = [r for r in rows if r["within_tolerance"] == "no"]
    print(f"comparison.csv: {len(rows)} rows; charts: {written}")
    for r in off:
        print(f"E0 outside tolerance: {r['tool']} {r['v_2024']} {r['metric']} = {r['value_2024']} "
              f"vs [1] {r['li2024']} -> explain in the report")
    return rows


if __name__ == "__main__":
    main()
