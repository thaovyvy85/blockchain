"""Step 9 on Sepolia: register the SHA-256 of every file listed in results/final/manifest.json (H9 evidence, T6-02).

Same safety rules as scripts/register_config_hash.py: Ape keystore (password asked on the terminal), RPC_URL only in the
environment, nothing secret printed or stored, Sepolia only. Before it sends anything it checks that
  * manifest.json is current: every listed file exists in results/final/ and its SHA-256 equals the manifest entry,
  * the M2 configuration hash was registered earlier (results/logs/T5-06_config_tx.json), so every result hash is
    registered after it (H9),
and it skips every hash that is already registered (for example config_m2.json, registered at M2 on the same contract).

Output: results/final/registry_log.csv (file, sha256, tx_hash, block, gas_used, latency_s, status) and
results/logs/step9_registration.json (block timestamps of the registrations, for the H9 check).

Usage (after: python pipeline/hash_results.py --release v1.0-report)
  export RPC_URL=...
  python scripts/register_manifest.py --address 0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD --dry-run
  python scripts/register_manifest.py --address 0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_latency as ml  # noqa: E402

FINAL = ROOT / "results" / "final"
MANIFEST = FINAL / "manifest.json"
CONFIG_TX = ROOT / "results" / "logs" / "T5-06_config_tx.json"
LOG_CSV = FINAL / "registry_log.csv"
EVIDENCE = ROOT / "results" / "logs" / "step9_registration.json"
FIELDS = ["file", "sha256", "tx_hash", "block", "gas_used", "latency_s", "status"]


def check_manifest(manifest_path=MANIFEST, final_dir=FINAL):
    entries = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if not entries:
        sys.exit("manifest.json is empty")
    for e in entries:
        p = Path(final_dir) / e["file"]
        if not p.exists():
            sys.exit(f"{e['file']} is in the manifest but not in results/final/; run hash_results.py again")
        if "0x" + hashlib.sha256(p.read_bytes()).hexdigest() != e["sha256"]:
            sys.exit(f"{e['file']} changed after hash_results.py; run hash_results.py again (nothing sent)")
        if len(e["label"].encode()) > 64 or len(e["uri"].encode()) > 128:
            sys.exit(f"label or uri of {e['file']} is longer than the contract allows")
    return entries


def config_timestamp(path=CONFIG_TX):
    if not Path(path).exists():
        sys.exit("results/logs/T5-06_config_tx.json is missing: the M2 hash must be registered first (H9)")
    return int(json.loads(Path(path).read_text(encoding="utf-8"))["block_timestamp_unix"])


def recovered_row(w3, e, prior):
    """A hash that is registered although this run did not send it: if a previous run sent a transaction for it and that
    transaction succeeded on-chain, keep it as a registered row (its receipt is the evidence), otherwise it is skipped."""
    p = (prior or {}).get(e["file"])
    if p and p.get("tx_hash"):
        rc = w3.eth.get_transaction_receipt(p["tx_hash"])
        if rc.status == 1:
            return {"file": e["file"], "sha256": e["sha256"], "tx_hash": p["tx_hash"], "block": rc.blockNumber,
                    "gas_used": rc.gasUsed, "latency_s": p.get("latency_s", ""), "status": "registered"}
    return {"file": e["file"], "sha256": e["sha256"], "tx_hash": "", "block": "", "gas_used": "",
            "latency_s": "", "status": "already_registered"}


def register_all(w3, acct, address, abi, entries, max_gwei, prior=None):
    reg = w3.eth.contract(address=address, abi=abi)
    rows = []
    for e in entries:
        h = bytes.fromhex(e["sha256"][2:])
        if reg.functions.verify(h).call():
            row = recovered_row(w3, e, prior)
            rows.append(row)
            print(f"skip {e['file']}: already registered" + (" (transaction of an earlier run kept)" if row["tx_hash"] else ""))
            continue
        tx = reg.functions.register(h, e["label"], e["uri"]).build_transaction(
            {"from": acct.address, "nonce": w3.eth.get_transaction_count(acct.address, "pending"),
             "chainId": w3.eth.chain_id, **ml.fees(w3, max_gwei)})
        tx_hash, receipt, latency, _, _ = ml.send_and_wait(w3, acct, tx)
        # the receipt is the evidence; verify() is read at the block of the receipt because the RPC node that answers a
        # call right after the receipt may still serve the previous block
        ok = receipt.status == 1 and reg.functions.verify(h).call(block_identifier=receipt.blockNumber)
        rows.append({"file": e["file"], "sha256": e["sha256"], "tx_hash": tx_hash, "block": receipt.blockNumber,
                     "gas_used": receipt.gasUsed, "latency_s": round(latency, 2),
                     "status": "registered" if ok else "failed"})
        print(f"{'ok  ' if ok else 'FAIL'} {e['file']}  block {receipt.blockNumber}  gas {receipt.gasUsed}  {latency:.1f} s")
        if not ok:
            break
    return rows


def evidence(w3, rows, address, cfg_ts):
    blocks = [r["block"] for r in rows if r["status"] == "registered"]
    ts = sorted(int(w3.eth.get_block(b)["timestamp"]) for b in set(blocks))
    return {"contract": address, "registered": len(blocks),
            "already_registered": [r["file"] for r in rows if r["status"] == "already_registered"],
            "config_block_timestamp_unix": cfg_ts,
            "first_result_block_timestamp_unix": ts[0] if ts else None,
            "last_result_block_timestamp_unix": ts[-1] if ts else None,
            "first_result_utc": dt.datetime.fromtimestamp(ts[0], dt.timezone.utc).isoformat() if ts else None,
            "h9_config_before_every_result": bool(ts) and cfg_ts < ts[0]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--address", required=True, help="registry that already holds the M2 configuration hash")
    ap.add_argument("--contract", default=str(ROOT / "contracts" / "ResultRegistry.vy"))
    ap.add_argument("--alias", default=os.environ.get("OWNER_ALIAS", "sepolia-owner"))
    ap.add_argument("--max-gwei", type=float, default=50.0)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    entries = check_manifest()
    cfg_ts = config_timestamp()
    print(f"manifest ok: {len(entries)} files; M2 hash registered at unix {cfg_ts}")
    try:
        from web3 import Web3
    except ImportError:
        sys.exit("install the dependencies first: pip install web3 eth-account vyper==0.4.3")
    rpc = os.environ.get("RPC_URL")
    if not rpc:
        sys.exit("set RPC_URL first; it is not printed or stored")
    w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 60}))
    try:
        chain = w3.eth.chain_id
    except Exception as e:
        sys.exit(f"cannot reach the RPC ({type(e).__name__})")
    if chain != ml.SEPOLIA_CHAIN_ID:
        sys.exit(f"chain id {chain} is not Sepolia; nothing sent")
    acct = ml.load_account(a.alias)
    abi, _ = ml.compile_contract(a.contract)
    address = Web3.to_checksum_address(a.address)
    reg = w3.eth.contract(address=address, abi=abi)
    todo = [e for e in entries if not reg.functions.verify(bytes.fromhex(e["sha256"][2:])).call()]
    est = len(todo) * 1_100_000 * ml.fees(w3, a.max_gwei)["maxFeePerGas"] / 1e18
    print(f"account {acct.address}  balance {w3.from_wei(w3.eth.get_balance(acct.address), 'ether'):.5f} ETH")
    print(f"{len(todo)} of {len(entries)} hashes to register, upper estimate {est:.6f} ETH")
    if a.dry_run:
        print("dry run: nothing sent")
        return
    prior = {}
    if LOG_CSV.exists():
        with open(LOG_CSV, newline="", encoding="utf-8") as f:
            prior = {r["file"]: r for r in csv.DictReader(f)}
    rows = register_all(w3, acct, address, abi, entries, a.max_gwei, prior)
    LOG_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    ev = evidence(w3, rows, address, cfg_ts)
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(ev, indent=2), encoding="utf-8")
    print(json.dumps(ev, indent=2))
    if any(r["status"] == "failed" for r in rows):
        sys.exit("a registration failed: see registry_log.csv")


if __name__ == "__main__":
    main()
