"""X4 (RQ-B), Mythril part: Mythril 0.23.15 and 0.24.8 on the 31 twin pairs, same internal limit (N3).

Input   results/raw/x4-mythril/<tool-id>/1/<sol04|sol08>/reentrancy/<file>/  (scripts/x4_mythril_run.sh, ONE run)
        results/raw/x4-mythril/<sol04|sol08>/reentrancy/<file>                analysed sources (line lookup)
        twins/units.csv                                                       31 labelled units and their twins
        e0/x3_flip.csv                                                        detection in T1 run 2 (sanity check)
Both versions ran with --execution-timeout 2,880 s (80% of 3,600 s). The tool id mythril-0.24.8+l80 marks this;
in the output it is written as version 0.24.8 with internal_limit_s = 2880.

Layer 1 (ran?)       task status from pipeline/parse_results.classify
Layer 2 (detected?)  only for successful tasks: the labelled unit (file, contract, function) is reported by a
                     Reentrancy detector of that version (tools/detector_map.csv, as in RQ2 and x4_slither.py).
hit_limit            the task succeeded but lasted >= 2,880 s: Mythril may have stopped at its internal limit,
                     so "not detected" there means "not found within the limit".

Pattern per unit and version: detected_both, missed_both, only_0.4, only_0.8 (both sides ran);
failed_0.4, failed_0.8, failed_both (a task did not succeed); incomplete (a task has not been run).

Repaired tasks: solc 0.8 code contains generated Yul, and Mythril gives such findings the file name "#utility.yul".
SmartBugs' parser for mythril-0.24.8 drops that file name and line; its parser for mythril-0.23.15 does not, so
SmartBugs rejects the whole result and writes no result.json although Mythril finished. For these tasks (and only
when result.log ends with Mythril's complete JSON report) the report is read here with the rule of the 0.24.8 parser.
The raw folder is not changed; sol04_reparsed / sol08_reparsed = yes marks these tasks. On every task that has a
result.json, the same reading must give the same findings, otherwise the script stops.

The run may stop before all units are done. Every summary count uses only COMPLETE units (all 4 tasks have a
log); the number of complete units is in the "units" column and is printed.

Output  e0/x4_mythril.csv          one row per unit x version
        e0/x4_mythril_summary.csv  per version x side: ran, detected, hit limit, median time; patterns;
                                   exact McNemar 0.4 vs 0.8 per version and 0.23.15 vs 0.24.8 per side
                                   (a failed task counts as not detected); units that differ from T1 run 2
Run     python3 e0/x4_mythril.py [--raw results/raw/x4-mythril]
"""
import argparse
import csv
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "e0"))
import metrics as M  # noqa: E402
import parse_results as P  # noqa: E402
from rq2_analysis import reent_sets, slug  # noqa: E402
from x4_slither import N_UNITS, SIDES, mcnemar_exact  # noqa: E402

TOOL_IDS = {"mythril-0.23.15": "0.23.15", "mythril-0.24.8+l80": "0.24.8"}
VERSIONS = tuple(TOOL_IDS.values())
LIMIT_S = 2880


def pattern(s4, d4, s8, d8):
    """s = task status ('missing' if not run), d = detected (bool)."""
    if "missing" in (s4, s8):
        return "incomplete"
    r4, r8 = s4 == "success", s8 == "success"
    if r4 and r8:
        return {(True, True): "detected_both", (False, False): "missed_both",
                (True, False): "only_0.4", (False, True): "only_0.8"}[(d4, d8)]
    return "failed_both" if not r4 and not r8 else "failed_0.4" if not r4 else "failed_0.8"


def read_report(task_dir):
    """Findings from the JSON report at the end of result.log, or None if there is no complete report."""
    path = task_dir / "result.log"
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
    try:
        report = json.loads(lines[-1])
    except (IndexError, json.JSONDecodeError):
        return None
    if report.get("error") or not report.get("success") or any("Traceback" in x or "aborting analysis" in x for x in lines):
        return None
    out = []
    for i in report["issues"]:
        yul = (i.get("filename") or "").endswith("#utility.yul")
        out.append({"name": i["title"] + (f" (SWC {i['swc-id']})" if "swc-id" in i else ""),
                    "contract": i.get("contract"), "function": i.get("function"),
                    "line": None if yul else i.get("lineno")})
    return out


def parse_task(task_dir, names, locator):
    """parse_results.parse_task, plus the repair of the module docstring -> (status row, findings, repaired)."""
    found = read_report(task_dir)
    if (task_dir / "result.json").exists():
        if found is not None:
            rep = json.loads((task_dir / "result.json").read_text(encoding="utf-8"))
            old = [{k: f.get(k) for k in ("name", "contract", "function", "line")} for f in rep["findings"]]
            if old != found:
                sys.exit(f"repair rule and SmartBugs disagree on {task_dir}")
        return *P.parse_task(task_dir, names, locator), False
    if found is None:
        return *P.parse_task(task_dir, names, locator), False
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("smartbugs.json", "result.log"):
            shutil.copy(task_dir / name, tmp)
        (Path(tmp) / "result.json").write_text(json.dumps({"findings": found, "errors": [], "fails": []}))
        return *P.parse_task(tmp, names, locator), True


def load_tasks(raw, dets):
    """(version, side, file) -> (status row, Reentrancy findings)."""
    names = P.load_tool_names()
    locator = P.FunctionLocator(functions_csv=raw / "no-functions.csv", dataset=raw)
    tasks = {}
    for tool_id, ver in TOOL_IDS.items():
        for log in sorted((raw / tool_id).rglob("smartbugs.json")):
            s, findings, repaired = parse_task(log.parent, names, locator)
            if not s:
                print(f"WARNING: unreadable task {log}", file=sys.stderr)
                continue
            s["reparsed"] = "yes" if repaired else "no"
            side, _, rel = s["file"].partition("/")
            if side not in SIDES or s["run"] != "1":
                sys.exit(f"unexpected side or run in {log}")
            reent = [f for f in findings if slug(f["detector"]) in dets[("mythril", ver)]]
            tasks[(ver, side, rel)] = (s, reent)
    return tasks


def build_rows(units, tasks):
    rows = []
    for u in sorted(units, key=lambda x: int(x["unit_id"])):
        label = M.norm_unit(u["file"], u["contract"], u["function"])
        for ver in VERSIONS:
            row = {"unit_id": u["unit_id"], "file": u["file"], "contract": u["contract"], "function": u["function"],
                   "label_lines": u["label_lines"], "version": ver, "internal_limit_s": LIMIT_S}
            st, dt = {}, {}
            for side in SIDES:
                s, reent = tasks.get((ver, side, u["file"]), (None, []))
                st[side] = s["status"] if s else "missing"
                ran = st[side] == "success"
                hits = [f for f in reent if M.norm_unit(u["file"], f["contract"], f["function"]) == label]
                dt[side] = ran and bool(hits)
                row.update({
                    f"{side}_status": st[side],
                    f"{side}_detected": ("yes" if dt[side] else "no") if ran else "",
                    f"{side}_time_s": s["time_s"] if s else "",
                    f"{side}_hit_limit": ("yes" if float(s["time_s"]) >= LIMIT_S else "no") if ran else "",
                    f"{side}_fails": s["fails"] if s else "",
                    f"{side}_reparsed": s["reparsed"] if s else "",
                    f"{side}_findings": "; ".join(sorted({f"{f['line']}:{f['detector']}" for f in hits})) if ran else "",
                })
            row["pattern"] = pattern(st["sol04"], dt["sol04"], st["sol08"], dt["sol08"])
            rows.append(row)
    return rows


def summarise(rows, t1):
    """t1: (version, file) -> detected in T1 run 2 (bool)."""
    done = {r["unit_id"] for r in rows} - {r["unit_id"] for r in rows if r["pattern"] == "incomplete"}
    by_ver = {v: [r for r in rows if r["version"] == v and r["unit_id"] in done] for v in VERSIONS}
    n = len(done)
    out = []

    def add(version, item, value="", p="", ran="", of_ran="", overall=""):
        out.append({"version": version, "item": item, "units": n, "ran": ran, "detected_of_ran": of_ran,
                    "detected_overall": overall, "value": value, "p_value": p})

    for ver, rs in by_ver.items():
        for side in SIDES:
            ran = [r for r in rs if r[f"{side}_status"] == "success"]
            det = sum(r[f"{side}_detected"] == "yes" for r in ran)
            times = [float(r[f"{side}_time_s"]) for r in ran]
            st = Counter(r[f"{side}_status"] for r in rs)
            add(ver, side, "; ".join([f"{k}={v}" for k, v in sorted(st.items())]
                                     + [f"hit_limit={sum(r[f'{side}_hit_limit'] == 'yes' for r in ran)}",
                                        f"reparsed={sum(r[f'{side}_reparsed'] == 'yes' for r in rs)}",
                                        f"median_time_s={median(times):.1f}" if times else "median_time_s=n/a"]),
                ran=len(ran), of_ran=f"{det}/{len(ran)}", overall=f"{det}/{n}")
        add(ver, "patterns", "; ".join(f"{k}={v}" for k, v in sorted(Counter(r["pattern"] for r in rs).items())))
        b = sum(r["sol04_detected"] == "yes" != r["sol08_detected"] for r in rs)
        c = sum(r["sol08_detected"] == "yes" != r["sol04_detected"] for r in rs)
        add(ver, "mcnemar_0.4_vs_0.8", f"only_0.4={b}; only_0.8={c}", f"{mcnemar_exact(b, c):.4f}")
        diff = [r["file"].split("/")[-1] for r in rs
                if (ver, r["file"]) in t1 and t1[(ver, r["file"])] != (r["sol04_detected"] == "yes")]
        add(ver, "sol04_differs_from_T1_run2", f"{len(diff)}" + (": " + ", ".join(diff) if diff else ""))
    old, new = VERSIONS
    for side in SIDES:
        o = {r["unit_id"]: r[f"{side}_detected"] == "yes" for r in by_ver[old]}
        w = {r["unit_id"]: r[f"{side}_detected"] == "yes" for r in by_ver[new]}
        b, c = sum(o[k] and not w[k] for k in o), sum(w[k] and not o[k] for k in o)
        add(f"{old} vs {new}", f"mcnemar_{side}", f"only_{old}={b}; only_{new}={c}", f"{mcnemar_exact(b, c):.4f}")
    return out


def load_t1(path):
    t1 = {}
    if Path(path).exists():
        for r in csv.DictReader(open(path, encoding="utf-8")):
            if r["tool"] == "mythril" and r["run"] == "2":
                t1[(r["v_old"], r["file"])] = r["detected_old"] == "1"
                t1[(r["v_new"], r["file"])] = r["detected_new"] == "1"
    return t1


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "results" / "raw" / "x4-mythril"))
    ap.add_argument("--out", default=str(ROOT / "e0" / "x4_mythril.csv"))
    ap.add_argument("--summary", default=str(ROOT / "e0" / "x4_mythril_summary.csv"))
    a = ap.parse_args()
    raw = Path(a.raw)
    if not raw.exists():
        sys.exit(f"{raw} not found: run bash scripts/x4_mythril_run.sh first")
    units = list(csv.DictReader(open(ROOT / "twins" / "units.csv", encoding="utf-8")))
    if len(units) != N_UNITS:
        sys.exit(f"twins/units.csv has {len(units)} units, expected {N_UNITS}")

    tasks = load_tasks(raw, reent_sets()[0])
    rows = build_rows(units, tasks)
    summary = summarise(rows, load_t1(ROOT / "e0" / "x3_flip.csv"))
    write_csv(a.out, rows)
    write_csv(a.summary, summary)

    n = summary[0]["units"]
    print(f"{len(tasks)}/{4 * N_UNITS} tasks, {n}/{N_UNITS} complete units; both versions: internal limit {LIMIT_S} s.")
    if n < N_UNITS:
        print("PARTIAL RUN: the summary covers the complete units only; say so wherever it is quoted.")
    for s in summary:
        print(f"{s['version']:<20}{s['item']:<28}ran={s['ran']!s:<4}det/ran={s['detected_of_ran']:<7}"
              f"det/all={s['detected_overall']:<7}{s['value']}{'  p=' + s['p_value'] if s['p_value'] else ''}")
    print(f"-> {a.out}, {a.summary}")


if __name__ == "__main__":
    main()
