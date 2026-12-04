"""T5-06 / H9: register the hash of the frozen configuration (M2) on Sepolia, before any result hash.

Checks before sending (it refuses to send if one fails)
  * results/final/config_m2.json is byte-identical to what pipeline/config_hash.py builds from the repository now,
  * its SHA-256 equals the hash frozen at M2 (FROZEN_HASH below, also written in docs and the Week 5 sheet),
  * the chain is Sepolia and the hash is not registered yet on the target contract.
Then it sends `register(hash, "IS355-config-m2", uri)` once and writes results/logs/T5-06_config_tx.json with the
transaction hash, block number and block timestamp (the evidence for H9: config timestamp < every result timestamp).

Keys and RPC are handled as in scripts/measure_latency.py (Ape keystore, password asked on the terminal, RPC_URL only in the
environment, nothing secret printed or stored).

Usage
  export RPC_URL=...
  python scripts/register_config_hash.py --address 0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD --dry-run
  python scripts/register_config_hash.py --address 0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD
  # without --address a new registry is deployed first (use this if the final results go to a fresh contract)
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "pipeline"))
import measure_latency as ml  # noqa: E402

FROZEN_HASH = "0x0a2bad0e2e06636082f0940bc4dc91daa962bdeb648fbafad16cf84d632e4051"
LABEL = "IS355-config-m2"
URI = "https://github.com/thaovyvy85/blockchain/blob/m2-config-freeze/results/final/config_m2.json"
CONFIG_FILE = ROOT / "results" / "final" / "config_m2.json"
LOG = ROOT / "results" / "logs" / "T5-06_config_tx.json"


def check_config():
    """Return the hash of config_m2.json after checking it against the repository and the frozen value."""
    import config_hash as ch

    data = ch.canonical(ch.build_config())
    stored = CONFIG_FILE.read_bytes()
    if stored != data:
        sys.exit("config_m2.json differs from the repository (run: python pipeline/config_hash.py --check); nothing sent")
    h = "0x" + hashlib.sha256(stored).hexdigest()
    if h != FROZEN_HASH:
        sys.exit(f"hash {h} is not the frozen M2 hash {FROZEN_HASH}; nothing sent")
    return h


def register_config(w3, acct, address, abi, hash_hex, label, uri, max_gwei):
    """Send one register() and return the evidence record. Refuses if the hash is already registered."""
    reg = w3.eth.contract(address=address, abi=abi)
    h = bytes.fromhex(hash_hex[2:])
    if reg.functions.verify(h).call():
        sys.exit("this hash is already registered on that contract; nothing sent")
    tx = reg.functions.register(h, label, uri).build_transaction(
        {"from": acct.address, "nonce": w3.eth.get_transaction_count(acct.address, "pending"),
         "chainId": w3.eth.chain_id, **ml.fees(w3, max_gwei)})
    tx_hash, receipt, latency, sent, got = ml.send_and_wait(w3, acct, tx)
    if receipt.status != 1:
        sys.exit(f"transaction reverted ({tx_hash}); nothing registered")
    block = w3.eth.get_block(receipt.blockNumber)
    if not reg.functions.verify(h).call(block_identifier=receipt.blockNumber):
        sys.exit("registered, but verify() is false: check the transaction on Etherscan")
    ts = int(block["timestamp"])
    return {"label": label, "config_hash": hash_hex, "uri": uri, "contract": address, "owner": acct.address,
            "tx_hash": tx_hash, "block_number": receipt.blockNumber, "block_timestamp_unix": ts,
            "block_timestamp_utc": dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(),
            "gas_used": receipt.gasUsed, "latency_s": round(latency, 2), "sent_utc": sent, "receipt_utc": got}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--address", default=None, help="registry to use; omitted: deploy a new one first")
    ap.add_argument("--contract", default=str(ROOT / "contracts" / "ResultRegistry.vy"))
    ap.add_argument("--alias", default=os.environ.get("OWNER_ALIAS", "sepolia-owner"))
    ap.add_argument("--max-gwei", type=float, default=50.0)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    h = check_config()
    print(f"config_m2.json matches the repository; hash {h}")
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
    print(f"account {acct.address}  balance {w3.from_wei(w3.eth.get_balance(acct.address), 'ether'):.5f} ETH")
    if a.address:
        address = Web3.to_checksum_address(a.address)
        if w3.eth.contract(address=address, abi=abi).functions.verify(bytes.fromhex(h[2:])).call():
            sys.exit("this hash is already registered on that contract; nothing sent")
        print(f"target registry {address}: hash not registered yet")
    if a.dry_run:
        print(f"dry run: would register label '{LABEL}' ({'on the given registry' if a.address else 'on a new registry'}); nothing sent")
        return
    if not a.address:
        address, abi, rc = ml.deploy(w3, acct, a.contract, a.max_gwei)
        print(f"deployed {Path(a.contract).name} at {address} (block {rc.blockNumber})")
    rec = register_config(w3, acct, address, abi, h, LABEL, URI, a.max_gwei)
    try:
        rec["git"] = subprocess.run(["git", "describe", "--tags", "--always"], cwd=ROOT, capture_output=True, text=True,
                                    timeout=10).stdout.strip()
    except Exception:
        rec["git"] = "unknown"
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ("tx_hash", "block_number", "block_timestamp_utc", "contract")}, indent=2))
    print(f"evidence written to {LOG}")


if __name__ == "__main__":
    main()
