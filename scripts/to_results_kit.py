"""Convert the group's pipeline outputs into the long format of the Week 5 Results Kit.

One row = one observation. The converted files go to results/raw/<ScenarioID>_<content>.csv and are read by
scripts/aggregate.py and scripts/make_figures.py (see docs/week5/results-kit-README.md).

Sub-commands
  t1       results/status.csv + results/findings.csv (Steps 3-4)  ->  T1-01, T1-03, T1-04 files
  gas      results/pilot/gas_register*.csv (scripts/pilot_gas.py)  ->  T5-01 / T5-04 gas file
  latency  results/final/registry_log.csv (scripts/register_results.py on Sepolia) -> T5-02 latency file

Naming used by t1 (method = "<tool>-<version>", baseline = the 2024 version of the same tool, see
pipeline/map_taxonomy.EXPECTED_2024):
  T1-01_runs.csv                 2024 versions, one row per run and metric (success_rate_pct, mean_time_s)
  T1-04_runs.csv                 all versions, one row per task (seed = run, fold = file index): success, time_s
  T1-04_<tool>_runs.csv          the two versions of one tool, for the paired comparison
  T1-03_<tool>_runs.csv          Reentrancy, run 1: detected (per ground-truth unit), tp and fp (per file)

Examples
  python scripts/to_results_kit.py t1 --machines 1=nhi,2=tram-anh,3=nguyen
  python scripts/to_results_kit.py gas results/pilot/gas_register.csv --scenario T5-01 --contract ResultRegistry --function "register (storage)"
  python scripts/to_results_kit.py gas results/pilot/gas_register_ResultRegistryLite.csv --scenario T5-04 --contract ResultRegistryLite --function "register (event-only)" --append
  python scripts/to_results_kit.py latency results/final/registry_log.csv --window 09-11h --rpc-name alchemy
"""
import argparse
import csv
import datetime as dt
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import metrics as mx  # noqa: E402

RAW = ROOT / "results" / "raw"
CONFIG_ID = "m2-config-freeze"
DATASET = "SmartBugs-Curated 230e649"
COMMON = ["scenario_id", "hypothesis", "method", "config_id", "seed", "fold", "metric", "value",
          "dataset", "split", "git_commit", "run_date", "machine"]


def git_commit():
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, timeout=10).stdout.strip()
        return out or "unknown"
    except Exception:
        return "unknown"


def write_csv(path, rows, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path} ({len(rows)} rows)")


def parse_machines(text):
    """'1=nhi,2=tram-anh' -> {'1': 'nhi', '2': 'tram-anh'}"""
    out = {}
    for part in filter(None, (text or "").split(",")):
        k, _, v = part.partition("=")
        out[k.strip()] = v.strip()
    return out


def method_name(tool, version):
    return f"{tool.lower()}-{version}"


# ---------------------------------------------------------------- T1
def t1_rows(status, findings, gt, reent, expected_2024, machines=None, commit="unknown", run_date=None):
    """Return {file_name: (fields, rows)} for the T1 files. Pure function (no file access)."""
    machines = machines or {}
    run_date = run_date or dt.date.today().isoformat()
    base = dict(config_id=CONFIG_ID, dataset=DATASET, split="all", git_commit=commit, run_date=run_date)
    files = sorted({mx.norm_file(s["file"]) for s in status})
    findex = {f: i for i, f in enumerate(files)}
    n_files = len(files)
    tvs = sorted({(s["tool"].lower(), s["version"]) for s in status})
    runs = sorted({str(s["run"]) for s in status})

    def mach(run):
        return machines.get(str(run), "unknown")

    out = {}

    # --- T1-01: per run, 2024 versions
    rows = []
    for tool, ver in tvs:
        if (tool, ver) not in expected_2024:
            continue
        for run in runs:
            tasks = [s for s in status if s["tool"].lower() == tool and s["version"] == ver and str(s["run"]) == run]
            if not tasks:
                continue
            ok = [s for s in tasks if s["status"].strip().lower() == "success"]
            vals = {"success_rate_pct": 100.0 * len(ok) / n_files}
            if ok:
                vals["mean_time_s"] = sum(float(s["time_s"]) for s in ok) / len(ok)
            for metric, value in vals.items():
                rows.append(dict(base, scenario_id="T1-01", hypothesis="H0", method=method_name(tool, ver),
                                 seed=int(run), metric=metric, value=round(value, 4), machine=mach(run)))
    out["T1-01_runs.csv"] = (COMMON, rows)

    # --- T1-04: per task
    def task_rows(selected):
        rr = []
        for s in status:
            tv = (s["tool"].lower(), s["version"])
            if tv not in selected:
                continue
            f = mx.norm_file(s["file"])
            run = str(s["run"])
            ok = s["status"].strip().lower() == "success"
            common = dict(base, scenario_id="T1-04", hypothesis="H3", method=method_name(*tv), seed=int(run),
                          fold=findex[f], machine=mach(run), file=f)
            rr.append(dict(common, metric="success", value=1 if ok else 0, status=s["status"]))
            if ok:
                rr.append(dict(common, metric="time_s", value=float(s["time_s"]), status=s["status"]))
        return rr

    fields04 = COMMON + ["file", "status"]
    out["T1-04_runs.csv"] = (fields04, task_rows(set(tvs)))

    tools = sorted({t for t, _ in tvs})
    for tool in tools:
        vers = [v for t, v in tvs if t == tool]
        old = [v for v in vers if (tool, v) in expected_2024]
        if len(vers) < 2 or not old:
            continue
        sel = {(tool, v) for v in vers}
        out[f"T1-04_{tool}_runs.csv"] = (fields04, task_rows(sel))

        # --- T1-03: Reentrancy, run 1 (RQ2 uses run 1 only)
        reported = {v: mx.reported_set(findings, status, tool, v, 1, reent.get((tool, v), set())) for v in vers}
        units = sorted(gt)
        universe = sorted({u[0] for u in gt} | {u[0] for r in reported.values() for u in r})
        rr = []
        for v in vers:
            r = reported[v]
            common = dict(base, scenario_id="T1-03", hypothesis="H2", method=method_name(tool, v), seed=1,
                          machine=mach(1))
            for i, u in enumerate(units):
                rr.append(dict(common, fold=i, metric="detected", value=1 if u in r else 0, unit="|".join(u)))
            counts = mx.per_file_counts(gt, r, universe)
            for f in universe:  # same files and same fold index for every version, so that pairs can be matched
                tp, fp, fn = counts.get(f, (0, 0, 0))
                rr.append(dict(common, fold=findex[f], metric="tp", value=tp, unit=f))
                rr.append(dict(common, fold=findex[f], metric="fp", value=fp, unit=f))
        out[f"T1-03_{tool}_runs.csv"] = (COMMON + ["unit"], rr)
    return out


def cmd_t1(a):
    import map_taxonomy as mt

    gt = {mx.norm_unit(r["file"], r["contract"], r["function"]) for r in mx.read_csv(mx.GT_CSV)}
    findings = mx.read_csv(mx.FINDINGS_CSV)
    status = mx.read_csv(mx.STATUS_CSV)
    reent = mt.reentrancy_detectors(mt.load_map())
    out = t1_rows(status, findings, gt, reent, mt.EXPECTED_2024, parse_machines(a.machines), git_commit(), a.run_date)
    for name, (fields, rows) in out.items():
        write_csv(RAW / name, rows, fields)


# ---------------------------------------------------------------- gas
def gas_rows(src_rows, scenario, contract, function, network, commit, run_date):
    """pilot_gas.py rows -> kit gas rows. Every call registers a new hash, so its slots are empty (state "new");
    the very first call also moves `count` from 0 to 1 and is kept apart (state "first-call") so that the
    estimate of a group is the estimate of every call in it."""
    out = []
    for r in src_rows:
        out.append(dict(scenario_id=scenario, contract=contract, function=function,
                        input_size=int(r["label_len"]) + int(r["uri_len"]),
                        state="first-call" if r["first_write"] == "yes" else "new",
                        gas_used=int(r["gas_used"]), estimated_gas=int(r["estimate"]), network=network,
                        git_commit=commit, run_date=run_date, config=r["config"], call=r["call"],
                        first_write=r["first_write"], tx_status=r["status"]))
    return out


GAS_FIELDS = ["scenario_id", "contract", "function", "input_size", "state", "gas_used", "estimated_gas", "network",
              "git_commit", "run_date", "config", "call", "first_write", "tx_status"]


def cmd_gas(a):
    src = mx.read_csv(Path(a.file))
    rows = gas_rows(src, a.scenario, a.contract, a.function, a.network, git_commit(), a.run_date or dt.date.today().isoformat())
    out = Path(a.out) if a.out else RAW / f"{a.scenario.split('+')[0]}_gas.csv"
    if a.append and out.exists():
        rows = mx.read_csv(out) + rows
    write_csv(out, rows, GAS_FIELDS)


# ---------------------------------------------------------------- latency
LAT_FIELDS = ["scenario_id", "function", "window", "tx_hash", "latency_s", "network", "rpc", "git_commit",
              "run_date", "block_number", "gas_used"]


def latency_rows(src_rows, scenario, function, window, network, rpc_name, commit, run_date):
    out = []
    for r in src_rows:
        if r.get("status", "").strip().lower() not in ("registered", "ok", "success"):
            continue
        if not r.get("latency_s"):
            continue
        out.append(dict(scenario_id=scenario, function=function, window=window, tx_hash=r["tx_hash"],
                        latency_s=float(r["latency_s"]), network=network, rpc=rpc_name, git_commit=commit,
                        run_date=run_date, block_number=r.get("block", ""), gas_used=r.get("gas_used", "")))
    return out


def cmd_latency(a):
    src = mx.read_csv(Path(a.file))
    rows = latency_rows(src, a.scenario, a.function, a.window, a.network, a.rpc_name, git_commit(),
                        a.run_date or dt.date.today().isoformat())
    out = Path(a.out) if a.out else RAW / f"{a.scenario}_latency.csv"
    if out.exists():
        old = mx.read_csv(out)  # windows are added one after another; never overwrite earlier ones
        seen = {r["tx_hash"] for r in old}
        rows = old + [r for r in rows if r["tx_hash"] not in seen]  # re-running a window adds nothing twice
    write_csv(out, rows, LAT_FIELDS)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("t1")
    t.add_argument("--machines", default="", help="run=machine pairs, e.g. 1=nhi,2=tram-anh,3=nguyen")
    t.add_argument("--run-date", default=None)
    g = sub.add_parser("gas")
    g.add_argument("file")
    g.add_argument("--scenario", default="T5-01")
    g.add_argument("--contract", default="ResultRegistry")
    g.add_argument("--function", default="register")
    g.add_argument("--network", default="anvil")
    g.add_argument("--out", default=None)
    g.add_argument("--append", action="store_true")
    g.add_argument("--run-date", default=None)
    lt = sub.add_parser("latency")
    lt.add_argument("file")
    lt.add_argument("--scenario", default="T5-02")
    lt.add_argument("--function", default="register")
    lt.add_argument("--window", required=True, help="time window label, e.g. 09-11h")
    lt.add_argument("--network", default="sepolia")
    lt.add_argument("--rpc-name", default="unknown", help="provider name only; never an URL with an API key")
    lt.add_argument("--out", default=None)
    lt.add_argument("--run-date", default=None)
    a = p.parse_args(argv)
    {"t1": cmd_t1, "gas": cmd_gas, "latency": cmd_latency}[a.cmd](a)


if __name__ == "__main__":
    main()
