"""Step 1 - Dataset preparation.

Input : data/smartbugs-curated/  (commit 230e649)
          dataset/<category>/<file>.sol, vulnerabilities.json
Output: data/contracts.csv     file,category,pragma,solc_version,md5
        data/functions.csv     file,contract,function,start_line,end_line   (all 143 files)
        data/ground_truth.csv  file,contract,function,line                  (Reentrancy labels only)

Rules (docs/week4/step1-2_spec.md is authoritative)
  file       path relative to dataset/, forward slashes (reentrancy/simple_dao.sol)
  md5        MD5 of the bytes after CRLF -> LF, so it is the same on Windows and Linux
  pragma     regex  pragma\\s+solidity\\s*(.*?);  on the source without comments/strings
  solc       newest release (solc-select online + installed) that satisfies every pragma;
             the same rule SmartBugs 2.2.0 uses to inject the compiler in Step 3
             (sb/semantic_version.py). vulnerabilities.json / versions.csv are NOT used.
  functions  Slither Python API (0.9.3, the 2024 baseline), functions + modifiers declared
             in the file; names normalised to constructor / fallback / receive / <name>
  labels     each Reentrancy line -> innermost function containing it; a line outside every
             function is an error (never written as <none>)

Usage:  python pipeline/prepare_data.py [--curated data/smartbugs-curated] [--out data]
Run it in the same environment as SmartBugs (WSL2/Linux): the solc list differs by platform.
Deterministic: a second run gives byte-identical CSV files.
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CURATED_COMMIT = "230e649"
SLITHER_VERSION = "0.9.3"
GT_CATEGORY = "reentrancy"
N_FILES = 143

PRAGMA = re.compile(r"pragma\s+solidity\s*(.*?);")
_VOID = re.compile(r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'", re.S)
_STRING = re.compile(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'")


# ---------- hashing, pragma, solc rule ----------
def md5_lf(data: bytes) -> str:
    return hashlib.md5(data.replace(b"\r\n", b"\n")).hexdigest()


def extract_pragmas(source: str) -> list:
    """Pragma texts ('^0.4.2') found outside comments and strings; if none, the first one
    found inside a comment (as SmartBugs does)."""
    clean = _VOID.sub(lambda m: "\n" * m.group().count("\n") or " ", source)
    found = PRAGMA.findall(clean)
    if not found:
        found = PRAGMA.findall(_STRING.sub(" ", source))[:1]
    return [p.strip() for p in found]


# Same normalisation as SmartBugs 2.2.0 sb/semantic_version.py (a2460036)
_OPERATOR_SPACE = re.compile(r"(<=|>=|<|>|=|\^|~)\s+(?=\d|[xX*])")
_VERSION_CORE = re.compile(r"(?<![\w.+-])\d+(?:\.\d+){0,2}(?![\w.-])")
_UNBOUNDED_ZERO_LOWER = re.compile(r"(?<!\S)>=0\.\d+\.\d+(?![\w.+-])")


def _normalize(spec: str) -> str:
    spec = re.sub(r"\s*\.\s*", ".", spec.strip())
    spec = re.sub(r"\s+", " ", spec)
    spec = _OPERATOR_SPACE.sub(r"\1", spec)
    spec = _VERSION_CORE.sub(lambda m: ".".join(str(int(p)) for p in m.group().split(".")), spec)
    branches = []
    for branch in spec.split("||"):
        if "<" not in branch:
            branch = _UNBOUNDED_ZERO_LOWER.sub(lambda m: "^" + m.group()[2:], branch)
        branches.append(branch)
    return "||".join(branches)


def select_solc(pragmas, available):
    """Newest release in `available` that satisfies every pragma, or None."""
    import semantic_version
    if not pragmas:
        return None
    try:
        specs = [semantic_version.NpmSpec(_normalize(p)) for p in pragmas]
    except ValueError:
        return None
    ok = [semantic_version.Version(v) for v in available]
    ok = [v for v in ok if all(s.match(v) for s in specs)]
    return str(max(ok)) if ok else None


# ---------- solc-select ----------
def _solc_select():
    exe = shutil.which("solc-select")
    if exe:
        return [exe]
    for name in ("solc-select", "solc-select.exe"):
        p = Path(sys.executable).parent / name
        if p.exists():
            return [str(p)]
    raise SystemExit("solc-select not found (pip install solc-select)")


def _versions_in(text):
    return set(re.findall(r"^\s*(\d+\.\d+\.\d+)\b", text, re.M))


def available_solc():
    """Online list UNION installed versions, like SmartBugs. `solc-select install` without an
    argument lists only versions that are not installed yet, so installed ones must be added."""
    cmd = _solc_select()
    online = subprocess.run(cmd + ["install"], capture_output=True, text=True).stdout
    installed = subprocess.run(cmd + ["versions"], capture_output=True, text=True).stdout
    return _versions_in(online) | _versions_in(installed)


def artifacts_dir():
    """Where solc-select keeps its compilers. solc-select 1.2.0 uses $VIRTUAL_ENV/.solc-select
    when a virtualenv is active and ~/.solc-select otherwise, so ask it instead of guessing."""
    try:
        from solc_select.constants import ARTIFACTS_DIR
        return Path(ARTIFACTS_DIR)
    except ImportError:
        return Path.home() / ".solc-select" / "artifacts"


def solc_binary(version):
    path = artifacts_dir() / f"solc-{version}" / f"solc-{version}"
    if not path.exists():
        r = subprocess.run(_solc_select() + ["install", version], capture_output=True, text=True)
        if not path.exists():
            raise SystemExit(f"solc {version} not found at {path} after `solc-select install`:\n"
                             f"{r.stdout}{r.stderr}")
    return str(path)


# ---------- function index (Slither API) ----------
def index_functions(sol_path, solc_path):
    """[(contract, function, start_line, end_line)] for every function/modifier declared in the file."""
    from slither import Slither
    sl = Slither(str(sol_path), solc=solc_path)
    # Compare file *names*: the dataset has no imports (SmartBugs analyses single files), and the
    # form of `filename.absolute` differs between platforms/solc versions (with solc 0.4.9 on Linux
    # a path comparison dropped every function of parity_wallet_bug_1.sol without any error).
    target = Path(sol_path).name
    rows = []
    for c in sl.contracts:
        for f in c.functions_and_modifiers_declared:
            sm = f.source_mapping
            if not sm.lines or getattr(f, "is_constructor_variables", False):
                continue
            if Path(str(sm.filename.absolute).replace("\\", "/")).name != target:
                continue
            if f.is_constructor:
                name = "constructor"
            elif f.is_fallback:
                name = "fallback"
            elif f.is_receive:
                name = "receive"
            else:
                name = f.name
            rows.append((c.name, name, min(sm.lines), max(sm.lines)))
    return sorted(set(rows), key=lambda r: (r[2], r[3], r[0], r[1]))


def regex_index(sol_path):
    """Heuristic index from the source text (parse_results.index_source), same row format.
    Used only when Slither returns functions without source positions (solc 0.4.9 on Linux)."""
    import parse_results
    units, _ = parse_results.index_source(sol_path)
    rows = {(c, "constructor" if fn == c else fn, s, e) for c, fn, s, e in units}
    return sorted(rows, key=lambda r: (r[2], r[3], r[0], r[1]))


def locate(functions, line):
    """Innermost (contract, function) whose range contains `line`, or None."""
    hits = [f for f in functions if f[2] <= line <= f[3]]
    if not hits:
        return None
    c, fn, _, _ = min(hits, key=lambda f: (f[3] - f[2], f[2]))
    return c, fn


# ---------- build ----------
def build(curated, available, get_solc=solc_binary, indexer=index_functions, fallback=regex_index,
          log=print):
    """-> (contracts, functions, ground_truth, fallback_files) as lists of rows / paths."""
    curated = Path(curated)
    dataset = curated / "dataset"
    labels = json.loads((curated / "vulnerabilities.json").read_text(encoding="utf-8"))
    label_by_file = {v["path"].removeprefix("dataset/"): v for v in labels}
    files = sorted(dataset.rglob("*.sol"))
    if len(files) != N_FILES:
        raise SystemExit(f"expected {N_FILES} .sol files in {dataset}, found {len(files)}")

    contracts, functions, truth, fell_back = [], [], [], []
    for sol in files:
        rel = sol.relative_to(dataset).as_posix()
        raw = sol.read_bytes()
        pragmas = extract_pragmas(raw.decode("utf-8", errors="replace"))
        if not pragmas:
            raise SystemExit(f"{rel}: no pragma found")
        version = select_solc(pragmas, available)
        if version is None:
            raise SystemExit(f"{rel}: no solc release satisfies {pragmas}")
        contracts.append((rel, rel.split("/")[0], " ".join(pragmas), version, md5_lf(raw)))

        try:
            funcs = indexer(sol, get_solc(version))
        except Exception as e:                      # ground truth must not rest on a fallback
            raise SystemExit(f"{rel}: Slither could not load the file with solc {version}: {e}")
        reentrancy = [(a, ln) for a in label_by_file.get(rel, {}).get("vulnerabilities", [])
                      if a["category"] == GT_CATEGORY for ln in a["lines"]]
        if not funcs:
            # Slither found no function with a source position. functions.csv may fall back to the
            # text heuristic, the ground truth never: a labelled file must stop here.
            if reentrancy:
                raise SystemExit(f"{rel}: Slither returned no functions with solc {version}, "
                                 "and the file carries Reentrancy labels (no fallback allowed)")
            funcs = fallback(sol)
            if not funcs:
                raise SystemExit(f"{rel}: no functions found by Slither or by the text fallback")
            fell_back.append(rel)
            log(f"  WARNING {rel}: Slither (solc {version}) gave no source positions; "
                "function ranges come from the text heuristic")
        functions += [(rel, *f) for f in funcs]

        for _, line in reentrancy:
            hit = locate(funcs, line)
            if hit is None:
                raise SystemExit(f"{rel}:{line}: labelled line is outside every function")
            truth.append((rel, hit[0], hit[1], line))
        log(f"  {rel}: solc {version}, {len(funcs)} functions")

    if len({c[4] for c in contracts}) != len(contracts):
        raise SystemExit("duplicate MD5 among dataset files")
    return contracts, functions, truth, fell_back


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(sorted(rows))


def check_commit(curated):
    r = subprocess.run(["git", "-C", str(curated), "rev-parse", "--short", "HEAD"],
                       capture_output=True, text=True)
    head = r.stdout.strip()
    if r.returncode != 0:
        print(f"WARNING: {curated} is not a git checkout; cannot verify commit {CURATED_COMMIT}")
    elif not head.startswith(CURATED_COMMIT[:7]):
        raise SystemExit(f"{curated} is at {head}, expected {CURATED_COMMIT}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--curated", default=str(ROOT / "data" / "smartbugs-curated"))
    ap.add_argument("--out", default=str(ROOT / "data"))
    a = ap.parse_args(argv)

    from importlib.metadata import PackageNotFoundError, version as pkg_version
    try:
        got = pkg_version("slither-analyzer")
    except PackageNotFoundError:
        raise SystemExit(f"slither-analyzer {SLITHER_VERSION} not installed")
    if got != SLITHER_VERSION:
        raise SystemExit(f"slither-analyzer {SLITHER_VERSION} required (2024 baseline), found {got}")

    check_commit(a.curated)
    t0 = time.time()
    contracts, functions, truth, fell_back = build(a.curated, available_solc())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "contracts.csv", ["file", "category", "pragma", "solc_version", "md5"], contracts)
    write_csv(out / "functions.csv", ["file", "contract", "function", "start_line", "end_line"], functions)
    write_csv(out / "ground_truth.csv", ["file", "contract", "function", "line"], truth)
    units = {t[:3] for t in truth}
    if fell_back:
        print(f"WARNING: {len(fell_back)} file(s) indexed by the text heuristic instead of Slither: "
              + ", ".join(fell_back))
    print(f"contracts.csv {len(contracts)} rows | functions.csv {len(functions)} rows | "
          f"ground_truth.csv {len(truth)} labels = {len(units)} units | {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
