"""Hash of the pre-registered configuration (feedback of 20/11/2026, point 1, option a).

At M2 (configuration freeze) the group registers this hash on-chain BEFORE the registered run starts;
at M3 it registers the hashes of the results. A reader can then check that the results were produced
after the configuration was frozen, and that the run used exactly the registered configuration.

The configuration is a canonical JSON object (sorted keys, no spaces, UTF-8, LF) holding:
  * every tool version with its image digest (tools/tool_versions.csv)
  * the run parameters (timeout, number of runs, parallelism, memory, bootstrap B and seed, dataset commit)
  * the SHA-256 of the file that lists the hypotheses and scenarios (docs/test-plan.md by default)

Usage
  python pipeline/config_hash.py                       # print the hash, write results/final/config_m2.json
  python pipeline/config_hash.py --check               # exit 1 if config_m2.json no longer matches the repo
  python pipeline/config_hash.py --hyp docs/week5/hypotheses.md

Check of the run itself (H9): every smartbugs.json of the registered run must carry the image digest and
timeout recorded here; compare with pipeline/parse_results.py output.
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS_CSV = ROOT / "tools" / "tool_versions.csv"
OUT = ROOT / "results" / "final" / "config_m2.json"
HYP = ROOT / "docs" / "test-plan.md"

# Update at M2 if the group changes a value; every change must be recorded in the report.
PARAMETERS = {
    "dataset": {"name": "SmartBugs-Curated", "commit": "230e649", "files": 143},
    "smartbugs": {"version": "2.2.0", "commit": "a2460036"},
    "timeout_s": 3600,
    "runs": 3,
    "memory_per_container": "4g",
    "wsl2_ram_gb": 10,
    # Decided 22-27/11/2026: one run per machine, all six versions (Nhi run 1, Tram Anh run 2, Nguyen run 3).
    "run_split": {"unit": "run", "machines": 3, "versions_per_machine": 6},
    "parallel_tasks": {"default": 4, "mythril": 2},
    "statistics": {"wilson_z": 1.96, "bootstrap_B": 10000, "bootstrap_seed": 355},
    "e0_tolerance": {"coverage": "equal", "success_rate_pp": 10, "time": "ranking"},
    # Decided 27/11/2026, see docs/test-plan.md (T1-03, T1-05, T7-02).
    "aderyn": {"decision": "kept, optional (I2)"},
    "manual_review": {"versions": ["slither-0.9.3", "slither-0.11.6"], "fn": "all", "fp_max": 20, "seed": 355, "second_reviewer_items": 10},
    "t7_02": {"status": "optional", "set": "pinned and hashed before the T7-02 run (by 04/12), not at M2"},
    # Decided 21/11/2026 (lecturer's feedback of 20/11, point 3); see docs/test-plan.md.
    "hypothesis_margins": {
        "H1b": {"type": "non_inferiority", "metric": "delta_coverage", "delta": 0.15, "denominator": 45},
        "H2b": {"type": "descriptive"},
        "H2c": {"type": "descriptive"},
    },
}


def sha256_file(path: Path) -> str:
    return "0x" + hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def tools(path: Path = TOOLS_CSV):
    with open(path, newline="", encoding="utf-8") as f:
        rows = [dict(r) for r in csv.DictReader(f)]
    return sorted(rows, key=lambda r: r["smartbugs_id"])


def build_config(tools_csv: Path = TOOLS_CSV, hyp: Path = HYP, params: dict = None) -> dict:
    return {
        "tools": tools(tools_csv),
        "parameters": params if params is not None else PARAMETERS,
        "hypotheses_file": {"path": hyp.name, "sha256": sha256_file(hyp)},
    }


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"


def config_hash(cfg: dict) -> str:
    return "0x" + hashlib.sha256(canonical(cfg)).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tools", default=str(TOOLS_CSV))
    ap.add_argument("--hyp", default=str(HYP))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)

    cfg = build_config(Path(a.tools), Path(a.hyp))
    data = canonical(cfg)
    h = "0x" + hashlib.sha256(data).hexdigest()
    out = Path(a.out)
    if a.check:
        if not out.exists() or out.read_bytes() != data:
            print(f"MISMATCH: {out} differs from the repository (hash would now be {h})")
            sys.exit(1)
        print(f"OK {h}")
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"config -> {out}\nsha256 = {h}\nlabel  = IS355-config-m2")


if __name__ == "__main__":
    main()
