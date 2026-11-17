"""
Step 9 - Register result-file hashes on-chain (ResultRegistry.register).

Input
  results/final/manifest.json    [{file, sha256, label, uri, bytes}, ...]  (Step 8)
  results/final/deployment.json  {address, owner, network}                 (scripts/deploy.py)
  OWNER_ALIAS env var             keystore alias to sign with (omit for local test accounts)
Output
  results/final/registry_log.csv  file,sha256,tx_hash,block,gas_used,latency_s,status

Usage
  ape run register_results --network ethereum:local:foundry
  ape run register_results --network ethereum:sepolia:<provider>
"""
import csv
import json
import os
import time
from pathlib import Path

from ape import accounts, project

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "results" / "final" / "manifest.json"
DEPLOYMENT_FILE = ROOT / "results" / "final" / "deployment.json"
LOG_CSV = ROOT / "results" / "final" / "registry_log.csv"
FIELDS = ["file", "sha256", "tx_hash", "block", "gas_used", "latency_s", "status"]


def get_owner():
    alias = os.environ.get("OWNER_ALIAS")
    return accounts.load(alias) if alias else accounts.test_accounts[0]


def load_contract():
    info = json.loads(DEPLOYMENT_FILE.read_text())
    return project.ResultRegistry.at(info["address"])


def main():
    owner = get_owner()
    contract = load_contract()
    manifest = json.loads(MANIFEST.read_text())

    rows = []
    for entry in manifest:
        file_hash, label, uri = entry["sha256"], entry["label"], entry["uri"]

        if contract.verify(file_hash):
            rows.append({"file": entry["file"], "sha256": file_hash, "tx_hash": "",
                         "block": "", "gas_used": "", "latency_s": "",
                         "status": "already_registered"})
            continue

        start = time.monotonic()
        try:
            receipt = contract.register(file_hash, label, uri, sender=owner)
            latency = time.monotonic() - start
            rows.append({"file": entry["file"], "sha256": file_hash,
                         "tx_hash": receipt.txn_hash, "block": receipt.block_number,
                         "gas_used": receipt.gas_used, "latency_s": f"{latency:.2f}",
                         "status": "registered"})
        except Exception as e:  # keep going, log the failure for this one file
            rows.append({"file": entry["file"], "sha256": file_hash, "tx_hash": "",
                         "block": "", "gas_used": "", "latency_s": "",
                         "status": f"failed: {e}"})

    LOG_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    ok = sum(1 for r in rows if r["status"] == "registered")
    print(f"{ok}/{len(rows)} newly registered -> {LOG_CSV}")
