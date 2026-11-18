"""Step 4 - Parse & normalise SmartBugs 2.2.0 results.

Input
  results/raw/<smartbugs_id>/<run>/<category>/<file>/smartbugs.json, result.json, result.log
                            (Step 3, pipeline/run_smartbugs.sh)
  tools/tool_versions.csv   tool,version,smartbugs_id[,image,digest]   (Step 2)
  data/functions.csv        file,contract,function,start_line,end_line  (Step 1, optional;
                            if missing, function ranges are read from the .sol files)
Output
  results/findings.csv      tool,version,run,file,contract,function,line,detector
  results/status.csv        tool,version,run,file,status,time_s,exit_code,tool_timeout,crash,fails

Rules
  file    = path relative to the dataset folder, e.g. "reentrancy/simple_dao.sol"
            (two different files share the name 0x627fa62c...839.sol, so the bare name is not unique)
  run     = SmartBugs run id ("1", "2", "3")
  status  = first match of: timeout (exit code null, DOCKER_TIMEOUT)
                            out_of_memory (DOCKER_KILL_OOM)
                            compile_fail (a real solc error in errors/fails/log and no finding;
                                          solc warnings do not count)
                            other_error (any other fail incl. tool crash, or result.json missing)
  crash   = "yes" if result.log holds a Python traceback / Rust panic / segfault
                            success
  tool_timeout = "yes" for a successful Mythril task that ran >= 80% of the timeout
            (SmartBugs gives Mythril --execution-timeout = 80% of the task timeout for mythril-0.23.15,
            90% for mythril-0.24.8; the 80% threshold is used for both)
  findings are kept only for status = success; exact duplicates are removed
  function: Mythril signature "withdraw(uint256)" -> "withdraw"; missing -> looked up by line;
            line outside every function -> "<none>" (same convention as metrics.py)
"""
import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "results" / "raw"
DATASET = ROOT / "data" / "smartbugs-curated" / "dataset"
TOOL_VERSIONS = ROOT / "tools" / "tool_versions.csv"
FUNCTIONS_CSV = ROOT / "data" / "functions.csv"
FINDINGS_CSV = ROOT / "results" / "findings.csv"
STATUS_CSV = ROOT / "results" / "status.csv"

TIMEOUT_S = 3600
MYTHRIL_SHARE = 0.8
# A real compiler error: solc "<file>.sol:<line>:<col>: XxxError: ...", crytic-compile's
# InvalidCompilation, or Mythril's "Solc experienced a fatal error". Plain "Compilation warnings/errors"
# headers and "Warning:" lines are NOT errors (Slither prints them even when solc succeeds).
COMPILE = re.compile(
    r"\.sol:\d+:\d+: \w*Error:|^\w*Error: .*(?:solc|compil)|InvalidCompilation|solc experienced"
    r"|Compilation failed|compilation error",
    re.IGNORECASE | re.MULTILINE,
)
# The tool itself cannot handle the input although solc succeeded. SmartBugs records these in `errors`
# (not `fails`), exit code 1, no findings: Aderyn 0.6.8 on Solidity 0.4.x (observed in the pilot of 18/11:
# 18 of 143 files) says "unsupported AST: ..." or "solc too old for aderyn ...".
TOOL_UNSUPPORTED = re.compile(r"unsupported AST|solc too old for aderyn", re.IGNORECASE)
CRASH = re.compile(r"Traceback \(most recent call last\)|panicked at|Segmentation fault")
FINDING_FIELDS = ["tool", "version", "run", "file", "contract", "function", "line", "detector"]
STATUS_FIELDS = ["tool", "version", "run", "file", "status", "time_s", "exit_code", "tool_timeout",
                 "crash", "fails"]

DECL = re.compile(r"^\s*(function|modifier|constructor)\b\s*(\w*)")
CONTRACT = re.compile(r"^\s*(contract|library|interface)\s+(\w+)")


# ---------- tool names ----------
def load_tool_names(path=TOOL_VERSIONS):
    """smartbugs_id -> (tool, version) from tools/tool_versions.csv (empty dict if absent)."""
    names = {}
    if Path(path).exists() and Path(path).stat().st_size:
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("smartbugs_id", "").strip():
                    names[r["smartbugs_id"].strip()] = (r["tool"].strip().lower(), r["version"].strip())
    return names


def split_tool_id(tool_id, names):
    """'slither-0.9.3' -> ('slither', '0.9.3'); uses tool_versions.csv first."""
    if tool_id in names:
        return names[tool_id]
    m = re.match(r"^(.*?)-(\d[\w.+]*)$", tool_id)
    return (m[1].lower(), m[2]) if m else (tool_id.lower(), "")


# ---------- source index: line -> (contract, function) ----------
def _block_end(lines, start):
    """Last line (1-based) of the {...} block that opens at or after line `start` (1-based)."""
    depth, opened = 0, False
    for i in range(start - 1, len(lines)):
        code = re.sub(r"//.*", "", lines[i])
        for ch in code:
            if ch == "{":
                depth, opened = depth + 1, True
            elif ch == "}":
                depth -= 1
                if opened and depth == 0:
                    return i + 1
        if not opened and code.rstrip().endswith(";"):
            return i + 1  # declaration without body
    return len(lines)


def index_source(sol_path):
    """List of (contract, function, start, end) read from a .sol file (fallback for functions.csv)."""
    lines = Path(sol_path).read_text(encoding="utf-8", errors="replace").splitlines()
    contracts = []
    for i, line in enumerate(lines, 1):
        m = CONTRACT.match(line)
        if m:
            contracts.append((m[2], i, _block_end(lines, i)))
    units = []
    for i, line in enumerate(lines, 1):
        m = DECL.match(line)
        if not m:
            continue
        kind, name = m[1], m[2]
        name = "constructor" if kind == "constructor" else (name or "fallback")
        owner = next((c for c, s, e in contracts if s <= i <= e), "")
        units.append((owner, name, i, _block_end(lines, i)))
    return units, contracts


class FunctionLocator:
    def __init__(self, functions_csv=FUNCTIONS_CSV, dataset=DATASET):
        self.dataset = Path(dataset)
        self.by_file = {}
        self.contracts = {}
        if Path(functions_csv).exists() and Path(functions_csv).stat().st_size:
            with open(functions_csv, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    self.by_file.setdefault(r["file"], []).append(
                        (r["contract"], r["function"], int(r["start_line"]), int(r["end_line"])))

    def _load(self, file):
        if file not in self.by_file or file not in self.contracts:
            path = self.dataset / file
            units, contracts = index_source(path) if path.exists() else ([], [])
            self.by_file.setdefault(file, units)
            self.contracts[file] = contracts

    def locate(self, file, line):
        """(contract, function) of the innermost unit containing `line`; function '<none>' if none."""
        self._load(file)
        if line is None:
            return "", "<none>"
        hits = [u for u in self.by_file[file] if u[2] <= line <= u[3]]
        if hits:
            c, fn, s, e = min(hits, key=lambda u: u[3] - u[2])
            return c, fn
        owner = next((c for c, s, e in self.contracts[file] if s <= line <= e), "")
        return owner, "<none>"


def clean_function(name):
    """Mythril reports signatures, e.g. 'withdraw(uint256)' -> 'withdraw'; '' stays ''."""
    if name is None:
        return None
    name = str(name).strip()
    if name.startswith("fallback") or name.startswith("_fallback"):
        return "fallback"
    return name.split("(")[0].strip()


# ---------- status ----------
def classify(log, rep, log_text, timeout_s=TIMEOUT_S):
    """Return (status, tool_timeout) for one task."""
    res = log.get("result", {})
    exit_code = res.get("exit_code")
    fails = list(rep.get("fails", [])) if rep else []
    errors = list(rep.get("errors", [])) if rep else []
    tool_id = log.get("tool", {}).get("id", "")
    duration = res.get("duration") or 0

    if exit_code is None or "DOCKER_TIMEOUT" in fails:
        status = "timeout"
    elif "DOCKER_KILL_OOM" in fails:
        status = "out_of_memory"
    elif not rep:
        status = "other_error"
    elif not rep.get("findings") and (fails or errors) and (
        any(COMPILE.search(m) for m in fails + errors) or COMPILE.search(log_text or "")
    ):
        status = "compile_fail"
    elif not rep.get("findings") and any(TOOL_UNSUPPORTED.search(m) for m in errors):
        status = "other_error"   # tool cannot read this input (not a solc error)
    elif fails:
        status = "other_error"   # includes tool crashes (e.g. Python traceback in result.log)
    else:
        status = "success"
    tool_timeout = "yes" if (status == "success" and tool_id.startswith("mythril")
                             and duration >= MYTHRIL_SHARE * timeout_s) else "no"
    return status, tool_timeout


# ---------- main ----------
def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def parse_task(task_dir, names, locator, timeout_s=TIMEOUT_S):
    """One task folder -> (status_row, finding_rows)."""
    task_dir = Path(task_dir)
    log = read_json(task_dir / "smartbugs.json")
    if log is None:
        return None, []
    rep = read_json(task_dir / "result.json")
    log_path = task_dir / "result.log"
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    tool, version = split_tool_id(log["tool"]["id"], names)
    run = str(log.get("runid", ""))
    file = Path(log["filename"]).as_posix()
    status, tool_timeout = classify(log, rep, log_text, timeout_s)
    res = log.get("result", {})
    duration = res.get("duration")
    status_row = {
        "tool": tool, "version": version, "run": run, "file": file, "status": status,
        "time_s": f"{duration:.2f}" if duration is not None else "",
        "exit_code": "" if res.get("exit_code") is None else res.get("exit_code"),
        "tool_timeout": tool_timeout,
        "fails": " ".join(";".join(sorted(rep.get("fails", []))).split())[:300] if rep
                 else "result.json missing",
        "crash": "yes" if CRASH.search(log_text or "") else "no",
    }
    findings = []
    if status == "success":
        for f in rep.get("findings", []):
            line = f.get("line")
            line = int(line) if line not in (None, "") else None
            fn = clean_function(f.get("function"))
            contract = (f.get("contract") or "").strip()
            if not fn:
                c2, fn = locator.locate(file, line)
                contract = contract or c2
            elif not contract:
                contract = locator.locate(file, line)[0]
            findings.append({
                "tool": tool, "version": version, "run": run, "file": file,
                "contract": contract, "function": fn,
                "line": "" if line is None else line, "detector": f.get("name", "").strip(),
            })
    return status_row, findings


def main(raw_dir=RAW_DIR, out_findings=FINDINGS_CSV, out_status=STATUS_CSV,
         tool_versions=TOOL_VERSIONS, functions_csv=FUNCTIONS_CSV, dataset=DATASET,
         timeout_s=TIMEOUT_S):
    names = load_tool_names(tool_versions)
    locator = FunctionLocator(functions_csv, dataset)
    status_rows, finding_rows = [], []
    for task_log in sorted(Path(raw_dir).rglob("smartbugs.json")):
        s, fs = parse_task(task_log.parent, names, locator, timeout_s)
        if s:
            status_rows.append(s)
            finding_rows.extend(fs)

    key = lambda r: tuple(str(r[k]) for k in FINDING_FIELDS)
    unique = sorted({key(r): r for r in finding_rows}.values(), key=key)
    status_rows.sort(key=lambda r: (r["tool"], r["version"], r["run"], r["file"]))

    for path, fields, rows in ((out_status, STATUS_FIELDS, status_rows),
                               (out_findings, FINDING_FIELDS, unique)):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    # Correctness check: every (tool, version, run) has the same number of files
    per = {}
    for r in status_rows:
        per.setdefault((r["tool"], r["version"], r["run"]), set()).add(r["file"])
    sizes = {k: len(v) for k, v in per.items()}
    if len(set(sizes.values())) > 1:
        print("WARNING: tasks per (tool, version, run) differ:", sizes)
    counts = {}
    for r in status_rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print(f"{len(status_rows)} tasks {counts}; {len(unique)} findings "
          f"({len(finding_rows) - len(unique)} duplicates removed)")
    return status_rows, unique


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", default=RAW_DIR)
    ap.add_argument("--timeout", type=int, default=TIMEOUT_S)
    a = ap.parse_args()
    main(raw_dir=a.raw, timeout_s=a.timeout)
