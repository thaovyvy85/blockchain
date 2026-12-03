"""Step 6 - Matching & metrics (RQ2 Reentrancy effectiveness, RQ3 efficiency).

Inputs
  data/ground_truth.csv     file,contract,function[,line]     (Step 1, Reentrancy only)
  results/findings.csv      tool,version,run,file,contract,function,line,detector  (Step 4)
  results/status.csv        tool,version,run,file,status,time_s                    (Step 4)
  tools/detector_map.csv    used to pick detectors whose category is Reentrancy
Outputs (results/final/)
  reentrancy_metrics.csv    per tool-version: TP FP FN R P F1 + Wilson / bootstrap CIs
  reentrancy_delta.csv      paired-bootstrap CI of 2026 - 2024 differences
  efficiency.csv            success / timeout / compile-fail rate (+Wilson), avg time
  stability.csv             Jaccard of reported sets r1 vs r2, r3

Rules
  unit = (file, contract, function); sets, so duplicates count once
  function "" -> "fallback"; function == contract name -> "constructor"
  finding outside any function -> function "<none>" (never in G -> FP)
  status != success for (tool, version, run, file) -> its findings are dropped,
    so every ground-truth unit in that file becomes FN
  RQ2 metrics use run 1; runs 2-3 only for stability
"""
import csv
import math
import re
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GT_CSV = ROOT / "data" / "ground_truth.csv"
FINDINGS_CSV = ROOT / "results" / "findings.csv"
STATUS_CSV = ROOT / "results" / "status.csv"
OUT_DIR = ROOT / "results" / "final"

Z95 = 1.959963984540054
B_DEFAULT = 10_000
SEED = 355


# ---------- basic helpers ----------
def norm_file(file):
    """Path relative to the dataset folder, forward slashes ('reentrancy/simple_dao.sol').
    The folder is part of the key: 0x627fa62c...839.sol exists in two categories with different content."""
    file = file.strip().replace("\\", "/")
    return file[len("dataset/"):] if file.startswith("dataset/") else file


def norm_unit(file, contract, function):
    contract, function = contract.strip(), function.strip()
    if function in ("", "()"):
        function = "fallback"
    elif function == contract:
        function = "constructor"
    return (norm_file(file), contract, function)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def safe_div(a, b):
    return a / b if b else None


def prf(tp, fp, fn):
    """Recall, Precision (None if nothing reported), F1 (0 if P+R=0)."""
    r = safe_div(tp, tp + fn)
    p = safe_div(tp, tp + fp)
    if not p or not r:
        f1 = 0.0
    else:
        f1 = 2 * p * r / (p + r)
    return r, p, f1


def confusion(gt, reported):
    return len(reported & gt), len(reported - gt), len(gt - reported)


def wilson(x, n, z=Z95):
    """Wilson score interval for x successes out of n. Returns (lo, hi) or (None, None)."""
    if n == 0:
        return None, None
    p = x / n
    z2 = z * z
    denom = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denom
    half = z / denom * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return max(0.0, center - half), min(1.0, center + half)


def jaccard(a, b):
    u = a | b
    return 1.0 if not u else len(a & b) / len(u)


def percentile(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


# ---------- reported set R ----------
def detector_key(name):
    """Compare detector names case- and punctuation-insensitively: tools/detector_map.csv stores Mythril names in
    snake case ('state_access_after_external_call_swc_107') while SmartBugs writes the title
    ('State access after external call (SWC 107)'). Without this, every Mythril Reentrancy finding is missed."""
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def reported_set(findings, status, tool, version, run, reent_detectors):
    """Units flagged by Reentrancy detectors; findings in failed files are dropped."""
    reent_detectors = {detector_key(d) for d in reent_detectors}
    ok_files = {norm_file(s["file"]) for s in status
                if s["tool"].lower() == tool and s["version"] == version
                and str(s["run"]) == str(run) and s["status"].strip().lower() == "success"}
    out = set()
    for f in findings:
        if (f["tool"].lower() == tool and f["version"] == version and str(f["run"]) == str(run)
                and detector_key(f["detector"]) in reent_detectors):
            u = norm_unit(f["file"], f["contract"], f["function"])
            if u[0] in ok_files:
                out.add(u)
    return out


# ---------- bootstrap (cluster = file, paired across versions) ----------
def per_file_counts(gt, reported, files):
    """{file: (tp, fp, fn)}"""
    c = {f: [0, 0, 0] for f in files}
    for u in reported:
        c.setdefault(u[0], [0, 0, 0])[0 if u in gt else 1] += 1
    for u in gt - reported:
        c.setdefault(u[0], [0, 0, 0])[2] += 1
    return {k: tuple(v) for k, v in c.items()}


def _metric_from(counts, sample, name):
    tp = sum(counts[f][0] for f in sample)
    fp = sum(counts[f][1] for f in sample)
    fn = sum(counts[f][2] for f in sample)
    r, p, f1 = prf(tp, fp, fn)
    return {"recall": r, "precision": p, "f1": f1}[name]


def bootstrap(counts_by_version, files, metric="f1", B=B_DEFAULT, seed=SEED):
    """Paired cluster bootstrap over files.
    counts_by_version: {label: per_file_counts}. Same resampled files for every label.
    Returns {label: (lo, hi)} and, if exactly 2 labels (old, new), also 'delta': (lo, hi)."""
    rng = random.Random(seed)
    files = list(files)
    labels = list(counts_by_version)
    samples = {l: [] for l in labels}
    deltas = []
    for _ in range(B):
        s = [files[rng.randrange(len(files))] for _ in files]
        vals = {l: _metric_from(counts_by_version[l], s, metric) for l in labels}
        for l in labels:
            if vals[l] is not None:
                samples[l].append(vals[l])
        if len(labels) == 2 and None not in vals.values():
            deltas.append(vals[labels[1]] - vals[labels[0]])
    out = {l: (percentile(v, 0.025), percentile(v, 0.975)) for l, v in samples.items()}
    if len(labels) == 2:
        out["delta"] = (percentile(deltas, 0.025), percentile(deltas, 0.975))
    return out


# ---------- efficiency ----------
# Run 3 was executed on a machine where every task carries about 105 s of extra start-up time
# (results/DEVIATIONS.md, row 11), so run times come from runs 1 and 2; statuses and findings use all runs.
TIME_RUNS = ("1", "2")


def efficiency(status, tool, version, n_files, time_runs=TIME_RUNS):
    rows = [s for s in status if s["tool"].lower() == tool and s["version"] == version]
    r1 = [s for s in rows if str(s["run"]) == "1"]
    cnt = defaultdict(int)
    for s in r1:
        cnt[s["status"].strip().lower()] += 1
    ok = [s for s in rows if s["status"].strip().lower() == "success"]
    ok_times = [float(s["time_s"]) for s in ok if str(s["run"]) in time_runs]
    all_times = [float(s["time_s"]) for s in ok]
    succ = cnt["success"]
    lo, hi = wilson(succ, n_files)
    return {
        "success_rate": succ / n_files, "success_lo": lo, "success_hi": hi,
        "timeout_rate": cnt["timeout"] / n_files,
        "compile_fail_rate": cnt["compile_fail"] / n_files,
        "other_fail_rate": (n_files - succ - cnt["timeout"] - cnt["compile_fail"]) / n_files,
        "avg_time_s": sum(ok_times) / len(ok_times) if ok_times else None,
        "avg_time_all_runs_s": sum(all_times) / len(all_times) if all_times else None,
    }


# ---------- main ----------
def fmt(x):
    return "" if x is None else f"{x:.4f}"


def main(B=B_DEFAULT):
    import map_taxonomy as mt

    gt = {norm_unit(r["file"], r["contract"], r["function"]) for r in read_csv(GT_CSV)}
    findings = read_csv(FINDINGS_CSV)
    status = read_csv(STATUS_CSV)
    reent = mt.reentrancy_detectors(mt.load_map())
    files = sorted({norm_file(s["file"]) for s in status})
    n_files = len(files)
    tvs = sorted({(s["tool"].lower(), s["version"]) for s in status})
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    counts = {}
    with open(OUT_DIR / "reentrancy_metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "TP", "FP", "FN", "recall", "recall_lo", "recall_hi",
                    "precision", "precision_lo", "precision_hi", "f1", "f1_lo", "f1_hi"])
        for tool, ver in tvs:
            R = reported_set(findings, status, tool, ver, 1, reent.get((tool, ver), set()))
            tp, fp, fn = confusion(gt, R)
            r, p, f1 = prf(tp, fp, fn)
            rl, rh = wilson(tp, tp + fn)
            pl, ph = wilson(tp, tp + fp)
            counts[(tool, ver)] = per_file_counts(gt, R, files)
            fl, fh = bootstrap({"x": counts[(tool, ver)]}, files, "f1", B)["x"]
            w.writerow([tool, ver, tp, fp, fn, fmt(r), fmt(rl), fmt(rh),
                        fmt(p), fmt(pl), fmt(ph), fmt(f1), fmt(fl), fmt(fh)])

    with open(OUT_DIR / "reentrancy_delta.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "v_old", "v_new", "metric", "delta", "ci_lo", "ci_hi", "significant"])
        for (tool, vo) in mt.EXPECTED_2024:
            for (t2, vn) in tvs:
                if t2 != tool or vn == vo or (tool, vo) not in counts:
                    continue
                pair = {vo: counts[(tool, vo)], vn: counts[(tool, vn)]}
                for m in ("recall", "precision", "f1"):
                    a = _metric_from(pair[vo], files, m)
                    b = _metric_from(pair[vn], files, m)
                    d = None if a is None or b is None else b - a
                    lo, hi = bootstrap(pair, files, m, B)["delta"]
                    sig = "" if lo is None else ("yes" if lo > 0 or hi < 0 else "no")
                    w.writerow([tool, vo, vn, m, fmt(d), fmt(lo), fmt(hi), sig])

    with open(OUT_DIR / "efficiency.csv", "w", newline="", encoding="utf-8") as f:
        keys = ["success_rate", "success_lo", "success_hi", "timeout_rate",
                "compile_fail_rate", "other_fail_rate", "avg_time_s", "avg_time_all_runs_s"]
        w = csv.writer(f)
        w.writerow(["tool", "version"] + keys)
        for tool, ver in tvs:
            e = efficiency(status, tool, ver, n_files)
            w.writerow([tool, ver] + [fmt(e[k]) for k in keys])

    with open(OUT_DIR / "stability.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tool", "version", "jaccard_r1_r2", "jaccard_r1_r3"])
        for tool, ver in tvs:
            d = reent.get((tool, ver), set())
            R = [reported_set(findings, status, tool, ver, r, d) for r in (1, 2, 3)]
            w.writerow([tool, ver, fmt(jaccard(R[0], R[1])), fmt(jaccard(R[0], R[2]))])

    print(f"Wrote metrics for {len(tvs)} tool-versions, |G| = {len(gt)}, files = {n_files}")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
