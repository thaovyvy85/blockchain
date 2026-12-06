"""T6-01: end-to-end run (Steps 4-10) on Anvil, N runs, each on a clean clone and a new chain.

Every run
  1. clones the repository at --commit, copies the T1 task logs and the dataset into the clone
  2. Steps 4-8: parse_results, map_taxonomy, metrics, compare, hash_results
  3. starts a new Anvil chain; Step 9: `ape run deploy`, `ape run register_results`
  4. Step 10 on the local files: number of on-chain records = number of files in manifest.json; every on-chain
     record (label, uri) = manifest; verify(original file) is True; verify(copy with one changed byte) is False

Not covered here: downloading the files from the release URI (scripts/verify_result.py). That needs the GitHub
release to exist and to be readable without login. The column `source` of verify_test.csv says "local".

Output
  results/raw/T6-01_runs.csv                one row per run
  results/logs/T6-01/run-<n>/               manifest.json, deployment.json, registry_log.csv, verify_test.csv, steps.log

Usage (Linux / WSL2; interpreter needs vyper==0.4.3, web3 and matplotlib)
  python scripts/t6_end_to_end.py --raw <dir with T1 logs, runs 1-3> --dataset <smartbugs-curated at 230e649> \
      --ape <path to ape> --work <empty scratch dir>
Nothing may listen on port 8545 before the start.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from vyper import compile_code
from web3 import Web3

ROOT = Path(__file__).resolve().parent.parent
RPC = "http://127.0.0.1:8545"
STEPS = ["parse_results", "map_taxonomy", "metrics", "compare", "hash_results"]
VERIFY_FIELDS = ["file", "source", "sha256", "in_manifest", "record_matches", "verify_original",
                 "verify_modified", "correct"]
RUN_FIELDS = ["scenario_id", "run", "git_commit", "run_date", "network", "anvil", "chain_start_block", "contract",
              "deploy_tx", "task_logs", "manifest_files", "onchain_count", "registered_ok", "verify_rows_correct",
              "files_same_as_commit", "files_differ_from_commit", "duration_s", "result"]


def sha(data):
    return "0x" + hashlib.sha256(data).hexdigest()


def port_open():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", 8545)) == 0


def call(cmd, cwd, log):
    log.write(f"\n$ {' '.join(map(str, cmd))}\n")
    log.flush()
    subprocess.run(list(map(str, cmd)), cwd=cwd, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=600)


def one_run(n, a, commit, anvil_version):
    started = time.monotonic()
    clone = Path(a.work) / f"run-{n}"
    out = ROOT / "results" / "logs" / "T6-01" / f"run-{n}"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "steps.log", "w", encoding="utf-8") as log:
        call(["git", "-c", "safe.directory=*", "clone", "-q", ROOT, clone], a.work, log)
        call(["git", "checkout", "-q", commit], clone, log)
        final = clone / "results" / "final"
        committed = {p.name: p.read_bytes() for p in final.iterdir() if not p.name.startswith(".")}
        shutil.copytree(a.raw, clone / "results" / "raw", dirs_exist_ok=True)
        shutil.copytree(a.dataset, clone / "data" / "smartbugs-curated", dirs_exist_ok=True)
        logs = sum(1 for _ in (clone / "results" / "raw").rglob("smartbugs.json"))
        for step in STEPS:                                                  # Steps 4-8
            call([sys.executable, f"pipeline/{step}.py"], clone, log)
        manifest = json.loads((final / "manifest.json").read_text())
        names = [e["file"] for e in manifest]
        same = [f for f in names if committed.get(f) == (final / f).read_bytes()]
        differ = [f for f in names if f not in same]

        if port_open():
            sys.exit("port 8545 is already in use: a new chain is required for every run")
        anvil = subprocess.Popen(["anvil", "--port", "8545", "--silent"])
        try:
            while not port_open():
                time.sleep(0.2)
            w3 = Web3(Web3.HTTPProvider(RPC))
            start_block = w3.eth.block_number
            for script in ("deploy", "register_results"):                   # Step 9
                call([a.ape, "run", script, "--network", "ethereum:local:foundry"], clone, log)
            info = json.loads((final / "deployment.json").read_text())
            abi = compile_code((clone / "contracts" / "ResultRegistry.vy").read_text(), output_formats=["abi"])["abi"]
            reg = w3.eth.contract(address=info["address"], abi=abi)
            deploy_tx = w3.eth.get_block(1)["transactions"][0].to_0x_hex()

            rows = []                                                       # Step 10, local files
            for e in manifest:
                data = (final / e["file"]).read_bytes()
                changed = data[:-1] + bytes([data[-1] ^ 1])
                digest = sha(data)
                rec = reg.functions.get_record(digest).call()
                r = {"file": e["file"], "source": "local", "sha256": digest,
                     "in_manifest": digest == e["sha256"],
                     "record_matches": rec[0] == info["owner"] and rec[2] == e["label"] and rec[3] == e["uri"],
                     "verify_original": reg.functions.verify(digest).call(),
                     "verify_modified": reg.functions.verify(sha(changed)).call()}
                r["correct"] = (r["in_manifest"] and r["record_matches"] and r["verify_original"]
                                and not r["verify_modified"])
                rows.append(r)
            count = reg.functions.count().call()
        finally:
            anvil.terminate()
            anvil.wait()

    with open(out / "verify_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, VERIFY_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for f in ("manifest.json", "deployment.json", "registry_log.csv"):
        shutil.copy(final / f, out / f)
    with open(final / "registry_log.csv", encoding="utf-8") as f:
        registered = sum(r["status"] == "registered" for r in csv.DictReader(f))
    ok = sum(r["correct"] for r in rows)
    passed = bool(rows) and count == registered == ok == len(manifest) and start_block == 0
    return {"scenario_id": "T6-01", "run": n, "git_commit": commit[:7], "run_date": dt.date.today().isoformat(),
            "network": "anvil", "anvil": anvil_version, "chain_start_block": start_block,
            "contract": info["address"], "deploy_tx": deploy_tx, "task_logs": logs,
            "manifest_files": len(manifest), "onchain_count": count, "registered_ok": registered,
            "verify_rows_correct": ok, "files_same_as_commit": len(same),
            "files_differ_from_commit": ";".join(differ), "duration_s": round(time.monotonic() - started, 1),
            "result": "pass" if passed else "FAIL"}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", required=True)
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--ape", default="ape")
    ap.add_argument("--commit", default="HEAD")
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    Path(a.work).mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(["git", "-c", "safe.directory=*", "rev-parse", a.commit], cwd=ROOT, text=True).strip()
    version = subprocess.check_output(["anvil", "--version"], text=True).splitlines()[0].split(":")[-1].strip()
    rows = []
    for n in range(1, a.runs + 1):
        rows.append(one_run(n, a, commit, version))
        print(rows[-1])
    with open(ROOT / "results" / "raw" / "T6-01_runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, RUN_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
