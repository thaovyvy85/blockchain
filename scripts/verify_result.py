"""
Step 10 - Verify published result files against the on-chain registry.

Input
  results/final/manifest.json    [{file, sha256, label, uri}, ...]
  results/final/deployment.json  {address, owner, network}
Output
  results/final/verify_test.csv   file,uri,expected_sha256,downloaded_sha256,on_chain,match

Usage
  ape run verify_result --network ethereum:local:foundry
"""
import csv
import hashlib
import json
import urllib.request
from pathlib import Path

from ape import project

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "results" / "final" / "manifest.json"
DEPLOYMENT_FILE = ROOT / "results" / "final" / "deployment.json"
OUT_CSV = ROOT / "results" / "final" / "verify_test.csv"
FIELDS = ["file", "uri", "expected_sha256", "downloaded_sha256", "on_chain", "match"]


def sha256_bytes(data: bytes) -> str:
    return "0x" + hashlib.sha256(data).hexdigest()


def load_contract():
    info = json.loads(DEPLOYMENT_FILE.read_text())
    return project.ResultRegistry.at(info["address"])


def main():
    contract = load_contract()
    manifest = json.loads(MANIFEST.read_text())

    rows = []
    for entry in manifest:
        with urllib.request.urlopen(entry["uri"]) as resp:
            data = resp.read()
        downloaded_hash = sha256_bytes(data)
        on_chain = contract.verify(downloaded_hash)
        rows.append({
            "file": entry["file"], "uri": entry["uri"],
            "expected_sha256": entry["sha256"], "downloaded_sha256": downloaded_hash,
            "on_chain": on_chain, "match": downloaded_hash == entry["sha256"] and on_chain,
        })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    ok = sum(1 for r in rows if r["match"])
    print(f"{ok}/{len(rows)} verified -> {OUT_CSV}")
