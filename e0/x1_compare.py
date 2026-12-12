"""X1 (RQ-C): do our 2024-version findings reproduce Li et al.'s published per-finding results on the same files?

Inputs
  data/reference_li2024/lietal_smartbugs_curated.csv   Li et al.'s Smartbugs-Curated.csv (see e0/lietal_csv_schema.md)
  results/findings.csv, results/status.csv              our T1 runs (Step 4)
  data/functions.csv, data/ground_truth.csv             Step 1 (function line ranges, 31 labelled units)
  tools/detector_map.csv                                Reentrancy detector sets (scripts/rq2_analysis.reent_sets)

Compared tool versions: Slither 0.9.3, Mythril 0.23.15, SmartCheck 2.0 (the versions Li et al. name).
Main comparison: our run 1 (Li et al. ran each tool once). Runs 2 and 3 are reported as a sensitivity check.
"Same files": only files where both Li et al.'s task and our task succeeded; the others are listed separately.

Three levels, each a set comparison (both / group only / Li only):
  finding    (file, detector, line)
  function   (file, contract, function, detector); the function is found from the line on BOTH sides with
             data/functions.csv (innermost function holding the line; none -> "<none>"), so the two sides use
             one attribution rule (results/findings.csv keeps the function the tool reports, which can differ)
  reentrancy the 31 labelled units reported by a Reentrancy detector of that version (function level as above)
Detector names are compared after metrics.detector_key (lower case, non-alphanumerics -> "_").

Every difference at finding level gets one cause:
  same_line_other_detector  the other side reports the same file and line under another detector name
  same_detector_other_line  the other side reports the same detector in the same file, at other lines only
  detector_not_in_file      the other side reports this detector nowhere in the file
  detector_never_reported   the other side never reports this detector on any compared file

Outputs (e0/)
  x1_findings.csv     one row per finding (union of both sides, run 1, compared files) with its category and cause
  x1_summary.csv      per tool x level x run: counts, Jaccard, share of Li et al.'s findings we reproduce
                      (95% cluster-bootstrap CI over files, B = 10,000, seed 355)
  x1_by_detector.csv  per tool x detector (run 1, finding level): both / group only / Li only
  x1_causes.csv       per tool x side x cause (run 1, finding level): counts
  x1_renames.csv      likely renames (run 1): a detector name only Li et al. report and a name only we report,
                      on the same file and line
  x1_files.csv        per tool x file: status on both sides, compared or not, counts (run 1)
  x1_reentrancy.csv   per tool x labelled unit: reported by Li et al. / by us (runs 1-3)

Run: python3 e0/x1_compare.py
"""
import csv
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "scripts"))
import metrics as M  # noqa: E402
from rq2_analysis import reent_sets  # noqa: E402

LI_CSV = ROOT / "data" / "reference_li2024" / "lietal_smartbugs_curated.csv"
LI_SHA256 = "3436cb1d1e19e5531ec221815c30b11a37fe4530fb8727c8592f93f75d6c03d4"
OUT = ROOT / "e0"
TOOLS = [("slither", "0.9.3", "slither"), ("mythril", "0.23.15", "mythril-0.23.15"), ("smartcheck", "2.0", "smartcheck")]
RUNS = ("1", "2", "3")
B, SEED = M.B_DEFAULT, M.SEED
PAIR = re.compile(r"\(([^,()]+),(\d+)\)")
MARK = "/smartbugs-curated/dataset/"


def key(name):
    return M.detector_key(name)


# ---------- inputs ----------
def check_li_file():
    import hashlib
    h = hashlib.sha256(LI_CSV.read_bytes()).hexdigest()
    if h != LI_SHA256:
        sys.exit(f"{LI_CSV} has SHA-256 {h}, expected {LI_SHA256} (see e0/lietal_csv_schema.md)")


def li_status(row):
    fails = row["fails"].strip("{}")
    if "DOCKER_TIMEOUT" in fails:
        return "timeout"
    if fails or row["exit_code"] == "":
        return "other_error"
    return "success"


def load_li():
    """{toolid: {file: (status, {(detector_key, line, raw_name)})}}"""
    out = defaultdict(dict)
    for r in csv.DictReader(open(LI_CSV, encoding="utf-8-sig")):
        f = r["filename"].split(MARK, 1)[1]
        out[r["toolid"]][f] = (li_status(r), {(key(d), int(l), d) for d, l in PAIR.findall(r["findings"])})
    return out


def load_ours():
    """{(tool, version, run): {file: (status, {(detector_key, line, raw_name)})}}"""
    want = {(t, v) for t, v, _ in TOOLS}
    out = defaultdict(dict)
    for s in M.read_csv(M.STATUS_CSV):
        tv = (s["tool"].lower(), s["version"])
        if tv in want:
            out[tv + (str(s["run"]),)][M.norm_file(s["file"])] = (s["status"].strip().lower(), set())
    for f in M.read_csv(M.FINDINGS_CSV):
        k = (f["tool"].lower(), f["version"], str(f["run"]))
        if k in out:
            fl = M.norm_file(f["file"])
            line = int(f["line"]) if str(f["line"]).strip().lstrip("-").isdigit() else 0
            out[k][fl][1].add((key(f["detector"]), line, f["detector"]))
    return out


class Locator:
    def __init__(self):
        self.funcs = defaultdict(list)
        for r in M.read_csv(ROOT / "data" / "functions.csv"):
            self.funcs[r["file"]].append((int(r["start_line"]), int(r["end_line"]), r["contract"], r["function"]))

    def __call__(self, file, line):
        hits = [f for f in self.funcs[file] if f[0] <= line <= f[1]]
        if not hits:
            return file, "", "<none>"
        s, e, c, fn = min(hits, key=lambda f: f[1] - f[0])
        return M.norm_unit(file, c, fn)


# ---------- comparison ----------
def bootstrap_share(per_file, rng):
    """per_file: list of (both, li). Share = sum(both) / sum(li); 95% percentile CI, resampling files."""
    files = [p for p in per_file if p[1] > 0] or per_file
    tot_li = sum(p[1] for p in per_file)
    point = sum(p[0] for p in per_file) / tot_li if tot_li else None
    if not tot_li:
        return point, None, None
    vals = []
    n = len(files)
    for _ in range(B):
        smp = [files[rng.randrange(n)] for _ in range(n)]
        li = sum(p[1] for p in smp)
        vals.append(sum(p[0] for p in smp) / li if li else 0.0)
    vals.sort()
    return point, vals[int(0.025 * B)], vals[int(0.975 * B) - 1]


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 1.0


def level_sets(findings_by_file, files, level, loc, reent=None):
    """findings_by_file: {file: set((det, line, raw))} -> {file: set(level keys)}"""
    out = {}
    for f in files:
        items = set()
        for det, line, _raw in findings_by_file.get(f, set()):
            if level == "finding":
                items.add((f, det, line))
            elif level == "function":
                u = loc(f, line)
                items.add(u + (det,))
            elif level == "reentrancy":
                if det in reent:
                    items.add(loc(f, line))
        out[f] = items
    return out


def cause(item_det, item_line, file, other_by_file, other_dets_all):
    other = other_by_file.get(file, set())
    if any(line == item_line and det != item_det for det, line, _ in other):
        return "same_line_other_detector"
    if any(det == item_det for det, _, _ in other):
        return "same_detector_other_line"
    if item_det in other_dets_all:
        return "detector_not_in_file"
    return "detector_never_reported"


def fmt(x, nd=3):
    return "" if x is None else f"{x:.{nd}f}"


def main():
    check_li_file()
    li_all, ours_all, loc = load_li(), load_ours(), Locator()
    reent, _ = reent_sets()
    gt = {M.norm_unit(r["file"], r["contract"], r["function"]) for r in M.read_csv(M.GT_CSV)}
    rng = random.Random(SEED)
    OUT.mkdir(exist_ok=True)

    summary, findings_rows, by_det, causes, renames, file_rows, reent_rows = [], [], [], [], Counter(), [], []
    for tool, ver, toolid in TOOLS:
        li = li_all[toolid]
        li_files = {f: v[1] for f, v in li.items()}
        reent_dets = reent.get((tool, ver), set())
        unit_hits = defaultdict(dict)   # unit -> {side: bool}
        for run in RUNS:
            ours = ours_all[(tool, ver, run)]
            ours_files = {f: v[1] for f, v in ours.items()}
            all_files = sorted(set(li) | set(ours))
            compared = [f for f in all_files if li.get(f, ("missing",))[0] == "success"
                        and ours.get(f, ("missing",))[0] == "success"]
            for level in ("finding", "function", "reentrancy"):
                L = level_sets(li_files, compared, level, loc, reent_dets)
                O = level_sets(ours_files, compared, level, loc, reent_dets)
                if level == "reentrancy":   # labelled units only (true positives)
                    L = {f: s & gt for f, s in L.items()}
                    O = {f: s & gt for f, s in O.items()}
                lu = set().union(*L.values()) if L else set()
                ou = set().union(*O.values()) if O else set()
                share, lo, hi = bootstrap_share([(len(L[f] & O[f]), len(L[f])) for f in compared], rng)
                summary.append({
                    "tool": tool, "version": ver, "run": run, "level": level,
                    "files_compared": len(compared), "files_excluded": len(all_files) - len(compared),
                    "li": len(lu), "group": len(ou), "both": len(lu & ou),
                    "group_only": len(ou - lu), "li_only": len(lu - ou), "jaccard": fmt(jaccard(lu, ou)),
                    "li_reproduced": fmt(share), "li_reproduced_ci_low": fmt(lo), "li_reproduced_ci_high": fmt(hi),
                    "group_found_by_li": fmt(len(lu & ou) / len(ou) if ou else None),
                })
                if level == "reentrancy":
                    for u in gt:
                        if u[0] in compared:
                            unit_hits[u]["li"] = u in lu
                            unit_hits[u][f"run{run}"] = u in ou

            if run != "1":
                continue
            # ---------- run 1 detail ----------
            li_dets_all = {d for f in compared for d, _, _ in li_files.get(f, ())}
            our_dets_all = {d for f in compared for d, _, _ in ours_files.get(f, ())}
            det_counts = defaultdict(Counter)
            for f in all_files:
                ls, os_ = li.get(f, ("missing", set()))[0], ours.get(f, ("missing", set()))[0]
                is_cmp = f in compared
                lset = {(d, ln) for d, ln, _ in li_files.get(f, ())}
                oset = {(d, ln) for d, ln, _ in ours_files.get(f, ())}
                file_rows.append({"tool": tool, "version": ver, "file": f, "li_status": ls, "group_status": os_,
                                  "compared": "yes" if is_cmp else "no", "li": len(lset), "group": len(oset),
                                  "both": len(lset & oset) if is_cmp else "",
                                  "group_only": len(oset - lset) if is_cmp else "",
                                  "li_only": len(lset - oset) if is_cmp else ""})
                if not is_cmp:
                    continue
                raw_name = {}
                for d, ln, r in li_files.get(f, ()):
                    raw_name.setdefault(("li", d, ln), r)
                for d, ln, r in ours_files.get(f, ()):
                    raw_name.setdefault(("group", d, ln), r)
                for d, ln in sorted(lset | oset, key=lambda x: (x[1], x[0])):
                    cat = "both" if (d, ln) in lset and (d, ln) in oset else ("li_only" if (d, ln) in lset else "group_only")
                    if cat == "li_only":
                        cz = cause(d, ln, f, ours_files, our_dets_all)
                    elif cat == "group_only":
                        cz = cause(d, ln, f, li_files, li_dets_all)
                    else:
                        cz = ""
                    c, fn = loc(f, ln)[1:]
                    findings_rows.append({
                        "tool": tool, "version": ver, "file": f, "contract": c, "function": fn, "line": ln,
                        "detector": d, "li_name": raw_name.get(("li", d, ln), ""),
                        "group_name": raw_name.get(("group", d, ln), ""), "category": cat, "cause": cz})
                    det_counts[d][cat] += 1
                    if cz:
                        causes.append((tool, ver, cat, cz))
                    # a rename: Li et al.'s name never appears in our output, ours never in theirs, same line
                    if cz == "same_line_other_detector" and cat == "li_only" and d not in our_dets_all:
                        for od, oln, _ in ours_files.get(f, ()):
                            if oln == ln and od not in li_dets_all:
                                renames[(tool, ver, d, od)] += 1
            for d in sorted(det_counts):
                c = det_counts[d]
                by_det.append({"tool": tool, "version": ver, "detector": d, "li": c["both"] + c["li_only"],
                               "group": c["both"] + c["group_only"], "both": c["both"],
                               "group_only": c["group_only"], "li_only": c["li_only"],
                               "reentrancy_detector": "yes" if d in reent_dets else ""})
        # sensitivity: a Li et al. finding counts as reproduced if any of our three runs reports it
        ours_any = defaultdict(set)
        ok_all = None
        for run in RUNS:
            o = ours_all[(tool, ver, run)]
            ok = {f for f, v in o.items() if v[0] == "success"}
            ok_all = ok if ok_all is None else ok_all & ok
            for f, v in o.items():
                ours_any[f] |= {(d, ln) for d, ln, _ in v[1]}
        compared = sorted(f for f in ok_all if li.get(f, ("missing",))[0] == "success")
        L = {f: {(d, ln) for d, ln, _ in li_files.get(f, ())} for f in compared}
        O = {f: ours_any.get(f, set()) for f in compared}
        lu = {(f,) + x for f in compared for x in L[f]}
        ou = {(f,) + x for f in compared for x in O[f]}
        share, lo, hi = bootstrap_share([(len(L[f] & O[f]), len(L[f])) for f in compared], rng)
        summary.append({
            "tool": tool, "version": ver, "run": "any of 1-3", "level": "finding",
            "files_compared": len(compared), "files_excluded": len(set(li) | set(ours_any)) - len(compared),
            "li": len(lu), "group": len(ou), "both": len(lu & ou), "group_only": len(ou - lu),
            "li_only": len(lu - ou), "jaccard": fmt(jaccard(lu, ou)), "li_reproduced": fmt(share),
            "li_reproduced_ci_low": fmt(lo), "li_reproduced_ci_high": fmt(hi),
            "group_found_by_li": fmt(len(lu & ou) / len(ou) if ou else None),
        })
        for u in sorted(unit_hits):
            h = unit_hits[u]
            reent_rows.append({"tool": tool, "version": ver, "file": u[0], "contract": u[1], "function": u[2],
                               "li": int(h.get("li", False)),
                               **{f"group_run{r}": int(h.get(f"run{r}", False)) for r in RUNS}})

    def write(name, rows, fields=None):
        with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields or list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    write("x1_summary.csv", summary)
    write("x1_findings.csv", findings_rows)
    write("x1_by_detector.csv", by_det)
    cc = Counter(causes)
    write("x1_causes.csv", [{"tool": t, "version": v, "category": cat, "cause": cz, "n": n}
                            for (t, v, cat, cz), n in sorted(cc.items())])
    write("x1_renames.csv", [{"tool": t, "version": v, "li_detector": a, "group_detector": b, "n": n}
                             for (t, v, a, b), n in sorted(renames.items(), key=lambda x: -x[1])],
          ["tool", "version", "li_detector", "group_detector", "n"])
    write("x1_files.csv", file_rows)
    write("x1_reentrancy.csv", reent_rows)

    print(f"{'tool':<11}{'run':<4}{'level':<11}{'files':>6}{'li':>7}{'group':>7}{'both':>7}{'J':>7}  li reproduced [95% CI]")
    for s in summary:
        print(f"{s['tool']:<11}{s['run']:<4}{s['level']:<11}{s['files_compared']:>6}{s['li']:>7}{s['group']:>7}"
              f"{s['both']:>7}{s['jaccard']:>7}  {s['li_reproduced']} [{s['li_reproduced_ci_low']}, {s['li_reproduced_ci_high']}]")
    print("-> e0/x1_summary.csv, x1_findings.csv, x1_by_detector.csv, x1_causes.csv, x1_renames.csv, x1_files.csv, x1_reentrancy.csv")


if __name__ == "__main__":
    main()
