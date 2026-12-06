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

T6-02 (--network sepolia): one run on Sepolia, same clean clone and Steps 4-8, then a NEW ResultRegistry is deployed
from the owner keystore, config_m2.json is registered first and the other manifest files after it (H9), and Step 10
runs as above (calls read at the block of the last registration). Keys and RPC as in scripts/measure_latency.py: Ape
keystore ~/.ape/accounts/<alias>.json, password asked once on the terminal, RPC_URL only in the environment; nothing
secret is printed or written. Every output stays in the clone and in results/logs/T6-02/, so the T5-06 and Step 9
evidence in the repository is not touched.
  export RPC_URL=...
  python scripts/t6_end_to_end.py --network sepolia --raw <logs> --dataset <curated> --work <dir> --dry-run
  python scripts/t6_end_to_end.py --network sepolia --raw <logs> --dataset <curated> --work <dir>
Output: results/raw/T6-02_runs.csv, results/logs/T6-02/run-1/ (manifest.json, deployment.json, registry_log.csv,
verify_test.csv, h9_evidence.json, steps.log)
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


SEPOLIA_FIELDS = ["scenario_id", "run", "git_commit", "run_date", "network", "chain_id", "owner", "contract",
                  "deploy_tx", "deploy_block", "config_tx", "config_block", "task_logs", "manifest_files",
                  "onchain_count", "registered_ok", "verify_rows_correct", "h9_config_before_every_result",
                  "files_same_as_commit", "files_differ_from_commit", "gas_total", "duration_s", "result"]
FROZEN_CONFIG_HASH = "0x0a2bad0e2e06636082f0940bc4dc91daa962bdeb648fbafad16cf84d632e4051"


def prepare_clone(clone, a, commit, log):
    """Clean clone at commit + T1 logs + dataset, then Steps 4-8. Returns (manifest, same, differ, task_logs)."""
    call(["git", "-c", "safe.directory=*", "clone", "-q", ROOT, clone], a.work, log)
    call(["git", "checkout", "-q", commit], clone, log)
    final = clone / "results" / "final"
    committed = {p.name: p.read_bytes() for p in final.iterdir() if not p.name.startswith(".")}
    shutil.copytree(a.raw, clone / "results" / "raw", dirs_exist_ok=True)
    shutil.copytree(a.dataset, clone / "data" / "smartbugs-curated", dirs_exist_ok=True)
    logs = sum(1 for _ in (clone / "results" / "raw").rglob("smartbugs.json"))
    for step in STEPS:
        call([sys.executable, f"pipeline/{step}.py"], clone, log)
    manifest = json.loads((final / "manifest.json").read_text())
    names = [e["file"] for e in manifest]
    same = [f for f in names if committed.get(f) == (final / f).read_bytes()]
    return manifest, same, [f for f in names if f not in same], logs


def sepolia_run(a, commit):
    sys.path.insert(0, str(ROOT / "scripts"))
    import measure_latency as ml       # noqa: E402  (Ape keystore, fees, deploy, send_and_wait)
    import register_manifest as rm     # noqa: E402  (register_all, evidence)

    rpc = __import__("os").environ.get("RPC_URL")
    if not rpc:
        sys.exit("set RPC_URL first (your Sepolia RPC URL); it is not printed or stored")
    w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 60}))
    try:
        chain = w3.eth.chain_id
    except Exception as e:
        sys.exit(f"cannot reach the RPC ({type(e).__name__})")
    if chain != ml.SEPOLIA_CHAIN_ID:
        sys.exit(f"chain id {chain} is not Sepolia; nothing sent")
    acct = ml.load_account(a.alias)                                       # password asked once
    abi, bytecode = ml.compile_contract(ROOT / "contracts" / "ResultRegistry.vy")
    fee = ml.fees(w3, a.max_gwei)["maxFeePerGas"]
    deploy_gas = w3.eth.estimate_gas({"from": acct.address, "data": bytecode})
    balance = w3.eth.get_balance(acct.address)
    print(f"Sepolia ok, account {acct.address}, balance {w3.from_wei(balance, 'ether'):.5f} ETH")

    started = time.monotonic()
    clone = Path(a.work) / ("dry-run" if a.dry_run else "run-1")
    if clone.exists():
        sys.exit(f"{clone} exists: delete it or give another --work directory (the run needs a clean clone)")
    out = ROOT / "results" / "logs" / "T6-02" / "run-1"
    log_path = (Path(a.work) / "dry-run-steps.log") if a.dry_run else (out / "steps.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as log:
        manifest, same, differ, logs = prepare_clone(clone, a, commit, log)
    final = clone / "results" / "final"
    cfg = [e for e in manifest if e["file"] == "config_m2.json"]
    if len(cfg) != 1 or cfg[0]["sha256"] != FROZEN_CONFIG_HASH:
        sys.exit("config_m2.json in the new manifest is not the frozen M2 configuration; nothing sent")
    for e in manifest:
        if sha((final / e["file"]).read_bytes()) != e["sha256"]:
            sys.exit(f"{e['file']} does not match manifest.json; nothing sent")
    est = (deploy_gas + len(manifest) * 1_100_000) * fee
    print(f"Steps 4-8 ok: {logs} task logs, {len(manifest)} files in manifest.json "
          f"({len(same)} identical to the commit; differ: {', '.join(differ) or 'none'})")
    print(f"plan: deploy (~{deploy_gas:,} gas) + {len(manifest)} register (<= 1,100,000 gas each); "
          f"upper estimate {est / 1e18:.6f} ETH at max fee {w3.from_wei(fee, 'gwei'):.4f} gwei")
    if balance < est:
        sys.exit("balance below the upper estimate: top up the owner account first; nothing sent")
    if a.dry_run:
        print(f"dry run: nothing sent (clone kept in {clone}; the real run uses {Path(a.work) / 'run-1'})")
        return None

    address, abi, deploy_rc = ml.deploy(w3, acct, ROOT / "contracts" / "ResultRegistry.vy", a.max_gwei)
    print(f"deployed ResultRegistry at {address} (block {deploy_rc.blockNumber})")
    ordered = cfg + [e for e in manifest if e["file"] != "config_m2.json"]   # H9: configuration first
    rows = rm.register_all(w3, acct, address, abi, ordered, a.max_gwei)
    by_file = {r["file"]: r for r in rows}
    cfg_row = by_file.get("config_m2.json", {})
    if cfg_row.get("status") != "registered":
        sys.exit("the configuration hash was not registered; see the output above")
    cfg_ts = int(w3.eth.get_block(cfg_row["block"])["timestamp"])
    ev = rm.evidence(w3, [r for r in rows if r["file"] != "config_m2.json"], address, cfg_ts)
    last_block = max(int(r["block"]) for r in rows if r["block"] != "")

    reg = w3.eth.contract(address=address, abi=abi)                       # Step 10, local files
    vrows = []
    for e in manifest:
        data = (final / e["file"]).read_bytes()
        changed = data[:-1] + bytes([data[-1] ^ 1])
        digest = sha(data)
        rec = reg.functions.get_record(digest).call(block_identifier=last_block)
        r = {"file": e["file"], "source": "local", "sha256": digest, "in_manifest": digest == e["sha256"],
             "record_matches": rec[0] == acct.address and rec[2] == e["label"] and rec[3] == e["uri"],
             "verify_original": reg.functions.verify(digest).call(block_identifier=last_block),
             "verify_modified": reg.functions.verify(sha(changed)).call(block_identifier=last_block)}
        r["correct"] = r["in_manifest"] and r["record_matches"] and r["verify_original"] and not r["verify_modified"]
        vrows.append(r)
    count = reg.functions.count().call(block_identifier=last_block)

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "verify_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, VERIFY_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(vrows)
    with open(out / "registry_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rm.FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    shutil.copy(final / "manifest.json", out / "manifest.json")
    deploy_tx = deploy_rc.transactionHash.to_0x_hex()
    (out / "deployment.json").write_text(json.dumps(
        {"address": address, "owner": acct.address, "network": "sepolia", "contract": "ResultRegistry.vy",
         "block": deploy_rc.blockNumber, "deploy_tx": deploy_tx, "gas_used": deploy_rc.gasUsed,
         "date": dt.date.today().isoformat()}, indent=2), encoding="utf-8")
    ev["config_tx"] = cfg_row["tx_hash"]
    (out / "h9_evidence.json").write_text(json.dumps(ev, indent=2), encoding="utf-8")

    registered = sum(r["status"] == "registered" for r in rows)
    ok = sum(r["correct"] for r in vrows)
    gas = deploy_rc.gasUsed + sum(int(r["gas_used"]) for r in rows if r["gas_used"] != "")
    passed = count == registered == ok == len(manifest) and ev["h9_config_before_every_result"]
    return {"scenario_id": "T6-02", "run": 1, "git_commit": commit[:7], "run_date": dt.date.today().isoformat(),
            "network": "sepolia", "chain_id": chain, "owner": acct.address, "contract": address,
            "deploy_tx": deploy_tx, "deploy_block": deploy_rc.blockNumber, "config_tx": cfg_row["tx_hash"],
            "config_block": cfg_row["block"], "task_logs": logs, "manifest_files": len(manifest),
            "onchain_count": count, "registered_ok": registered, "verify_rows_correct": ok,
            "h9_config_before_every_result": ev["h9_config_before_every_result"], "files_same_as_commit": len(same),
            "files_differ_from_commit": ";".join(differ), "gas_total": gas,
            "duration_s": round(time.monotonic() - started, 1), "result": "pass" if passed else "FAIL"}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", required=True)
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--ape", default="ape")
    ap.add_argument("--commit", default="HEAD")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--network", choices=["anvil", "sepolia"], default="anvil")
    ap.add_argument("--alias", default="sepolia-owner", help="Ape keystore alias (Sepolia only)")
    ap.add_argument("--max-gwei", type=float, default=50.0, help="refuse to send above this max fee (Sepolia only)")
    ap.add_argument("--dry-run", action="store_true", help="Sepolia: check everything, send nothing")
    a = ap.parse_args()
    Path(a.work).mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(["git", "-c", "safe.directory=*", "rev-parse", a.commit], cwd=ROOT, text=True).strip()
    if a.network == "sepolia":
        row = sepolia_run(a, commit)
        if row is None:
            return
        print(row)
        with open(ROOT / "results" / "raw" / "T6-02_runs.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, SEPOLIA_FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerow(row)
        if row["result"] != "pass":
            sys.exit("T6-02 FAIL: see results/logs/T6-02/run-1/")
        return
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
