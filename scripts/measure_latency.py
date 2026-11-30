"""T5-02: confirmation latency of `register` on Sepolia, one time window per run.

What it does
  1. connects to the RPC in the environment variable RPC_URL (never printed, never written to a file),
  2. checks that the chain is Sepolia (chain id 11155111) and that the balance covers the plan,
  3. deploys the registry (or reuses --address),
  4. sends --count `register` transactions one after another, each with a new hash, and measures the time from
     sending the signed transaction to the receipt (polling every 0.5 s, so the resolution is about 0.5 s),
  5. appends the rows to results/raw/T5-02_latency.csv in the long format of the Week 5 Results Kit.

Keys: the account is an Ape keystore (default alias `sepolia-owner` in ~/.ape/accounts). The password is asked on the
terminal (getpass). Nothing secret is printed or stored; the file only gets the public address and tx hashes.

Usage (run once per time window; use at least two different windows, 15 transactions each)
  export RPC_URL=...                       # your Sepolia RPC URL; PowerShell: $env:RPC_URL = "..."
  python scripts/measure_latency.py --window 09-11h --rpc-name alchemy --dry-run     # checks only, sends nothing
  python scripts/measure_latency.py --window 09-11h --rpc-name alchemy               # deploy + 15 transactions
  python scripts/measure_latency.py --window 20-22h --rpc-name alchemy --address 0x...   # later window, same contract

Needs: pip install web3 eth-account vyper==0.4.3
"""
import argparse
import csv
import datetime as dt
import getpass
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEPOLIA_CHAIN_ID = 11155111
DEFAULT_OUT = ROOT / "results" / "raw" / "T5-02_latency.csv"
DEPLOYMENT_LOG = ROOT / "results" / "logs" / "T5-02_deployment.json"
FIELDS = ["scenario_id", "function", "window", "tx_hash", "latency_s", "network", "rpc", "git_commit", "run_date",
          "block_number", "gas_used", "effective_gas_price_gwei", "sent_utc", "receipt_utc", "contract", "nonce"]
LABEL_LEN, URI_LEN = 30, 100   # the "typical" size of Week 4 (what hash_results.py writes)


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              timeout=10).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def now_utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


def merge_rows(path, new_rows):
    """Append new rows to the CSV; rows with a tx_hash that is already in the file are not added twice."""
    path = Path(path)
    old = []
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            old = list(csv.DictReader(f))
    seen = {r["tx_hash"] for r in old}
    rows = old + [r for r in new_rows if r["tx_hash"] not in seen]
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return len(rows) - len(old)


def load_account(alias, password=None):
    """Decrypt an Ape keystore (standard Web3 keystore v3 file). The password never leaves this function."""
    from eth_account import Account

    path = Path.home() / ".ape" / "accounts" / f"{alias}.json"
    if not path.exists():
        sys.exit(f"keystore not found: {path} (create it with: ape accounts generate {alias})")
    password = password if password is not None else getpass.getpass(f"password of '{alias}': ")
    try:
        return Account.from_key(Account.decrypt(json.loads(path.read_text(encoding="utf-8")), password))
    except ValueError:
        sys.exit("wrong password for the keystore")


def fees(w3, max_gwei):
    """EIP-1559 fees: tip suggested by the node, max fee = 2 x base fee + tip. Refuses to go above max_gwei."""
    try:
        tip = int(w3.eth.max_priority_fee)
    except Exception:
        tip = w3.to_wei(1, "gwei")
    base = int(w3.eth.get_block("latest")["baseFeePerGas"])
    max_fee = 2 * base + tip
    if max_fee > w3.to_wei(max_gwei, "gwei"):
        sys.exit(f"gas price too high now: max fee {w3.from_wei(max_fee, 'gwei'):.2f} gwei > --max-gwei {max_gwei}")
    return {"maxPriorityFeePerGas": tip, "maxFeePerGas": max_fee}


def compile_contract(path):
    import vyper

    out = vyper.compile_code(Path(path).read_text(encoding="utf-8"), output_formats=["abi", "bytecode"])
    return out["abi"], out["bytecode"]


def send_and_wait(w3, acct, tx, timeout=300):
    """Sign, send and wait for the receipt. Returns (tx_hash, receipt, latency_s, sent_utc, receipt_utc)."""
    signed = acct.sign_transaction(tx)
    raw = getattr(signed, "raw_transaction", None) or signed.rawTransaction   # eth-account >= 0.12 / older
    t0, sent = time.monotonic(), now_utc()
    tx_hash = w3.eth.send_raw_transaction(raw)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout, poll_latency=0.5)
    return w3.to_hex(tx_hash), receipt, time.monotonic() - t0, sent, now_utc()


def deploy(w3, acct, contract_path, max_gwei):
    abi, bytecode = compile_contract(contract_path)
    C = w3.eth.contract(abi=abi, bytecode=bytecode)
    tx = C.constructor().build_transaction({"from": acct.address, "nonce": w3.eth.get_transaction_count(acct.address, "pending"),
                                            "chainId": w3.eth.chain_id, **fees(w3, max_gwei)})
    _, receipt, _, _, _ = send_and_wait(w3, acct, tx)
    if receipt.status != 1:
        sys.exit("deployment failed")
    return receipt.contractAddress, abi, receipt


def measure(w3, acct, address, abi, window, count, contract_name, network, rpc_name, run_date, max_gwei, scenario="T5-02",
            gap_s=0.0, commit="unknown"):
    reg = w3.eth.contract(address=address, abi=abi)
    rows = []
    for i in range(count):
        h = hashlib.sha256(f"{scenario}|{window}|{i}|{run_date}|{address}".encode()).digest()
        label = f"{scenario}-{window}-{i}".ljust(LABEL_LEN, "L")[:LABEL_LEN]
        uri = ("https://example.org/t5-02/" + "u" * URI_LEN)[:URI_LEN]
        nonce = w3.eth.get_transaction_count(acct.address, "pending")
        tx = reg.functions.register(h, label, uri).build_transaction(
            {"from": acct.address, "nonce": nonce, "chainId": w3.eth.chain_id, **fees(w3, max_gwei)})
        tx_hash, receipt, latency, sent, got = send_and_wait(w3, acct, tx)
        if receipt.status != 1:
            print(f"transaction {i + 1} reverted ({tx_hash}); stopping, rows so far are kept")
            break
        price = getattr(receipt, "effectiveGasPrice", None)
        rows.append({"scenario_id": scenario, "function": "register", "window": window, "tx_hash": tx_hash,
                     "latency_s": round(latency, 2), "network": network, "rpc": rpc_name, "git_commit": commit,
                     "run_date": run_date, "block_number": receipt.blockNumber, "gas_used": receipt.gasUsed,
                     "effective_gas_price_gwei": round(float(w3.from_wei(price, "gwei")), 4) if price else "",
                     "sent_utc": sent, "receipt_utc": got, "contract": contract_name, "nonce": nonce})
        print(f"[{i + 1}/{count}] {latency:6.2f} s  block {receipt.blockNumber}  gas {receipt.gasUsed}")
        if gap_s:
            time.sleep(gap_s)
    return rows


def summary(rows):
    x = sorted(float(r["latency_s"]) for r in rows)
    if not x:
        return "no rows"
    p95 = x[min(len(x) - 1, int(round(0.95 * (len(x) - 1))))]
    return f"n={len(x)}  median {statistics.median(x):.2f} s  p95 {p95:.2f} s  max {x[-1]:.2f} s"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--window", required=True, help="time window label, e.g. 09-11h (local time)")
    ap.add_argument("--count", type=int, default=15)
    ap.add_argument("--contract", default=str(ROOT / "contracts" / "ResultRegistry.vy"))
    ap.add_argument("--address", default=None, help="reuse a deployed contract (a later window)")
    ap.add_argument("--alias", default=os.environ.get("OWNER_ALIAS", "sepolia-owner"))
    ap.add_argument("--rpc-name", default="unknown", help="provider name only; never the URL with the API key")
    ap.add_argument("--max-gwei", type=float, default=50.0, help="refuse to send above this max fee")
    ap.add_argument("--gap", type=float, default=0.0, help="seconds to wait between transactions")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--dry-run", action="store_true", help="check connection, chain and balance; send nothing")
    a = ap.parse_args(argv)

    try:
        from web3 import Web3
    except ImportError:
        sys.exit("install the dependencies first: pip install web3 eth-account vyper==0.4.3")

    rpc = os.environ.get("RPC_URL")
    if not rpc:
        sys.exit("set RPC_URL first (your Sepolia RPC URL); it is not printed or stored")
    w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 60}))
    try:
        chain = w3.eth.chain_id
    except Exception as e:
        sys.exit(f"cannot reach the RPC ({type(e).__name__})")
    if chain != SEPOLIA_CHAIN_ID:
        sys.exit(f"chain id {chain} is not Sepolia ({SEPOLIA_CHAIN_ID}); nothing sent")

    acct = load_account(a.alias)
    bal = w3.eth.get_balance(acct.address)
    f = fees(w3, a.max_gwei)
    est_gas = (0 if a.address else 350_000) + a.count * 270_000          # deployment + calls, upper estimate
    est_eth = est_gas * f["maxFeePerGas"] / 1e18
    print(f"account {acct.address}  balance {w3.from_wei(bal, 'ether'):.5f} ETH  max fee {w3.from_wei(f['maxFeePerGas'], 'gwei'):.3f} gwei")
    print(f"upper estimate for this run: {est_gas:,} gas = {est_eth:.5f} ETH")
    if bal < est_gas * f["maxFeePerGas"]:
        sys.exit("balance is below the upper estimate; get more Sepolia ETH first")
    if a.dry_run:
        print("dry run: nothing sent")
        return

    run_date = dt.date.today().isoformat()
    abi, _ = compile_contract(a.contract)
    if a.address:
        address = Web3.to_checksum_address(a.address)
    else:
        address, abi, rc = deploy(w3, acct, a.contract, a.max_gwei)
        DEPLOYMENT_LOG.parent.mkdir(parents=True, exist_ok=True)
        DEPLOYMENT_LOG.write_text(json.dumps({"address": address, "owner": acct.address, "network": "sepolia",
                                              "contract": Path(a.contract).name, "block": rc.blockNumber,
                                              "contract_sha256": hashlib.sha256(Path(a.contract).read_bytes()).hexdigest(),
                                              "date": run_date}, indent=2), encoding="utf-8")
        print(f"deployed {Path(a.contract).name} at {address}")
    rows = measure(w3, acct, address, abi, a.window, a.count, Path(a.contract).stem, "sepolia", a.rpc_name, run_date,
                   a.max_gwei, gap_s=a.gap, commit=git_commit())
    added = merge_rows(a.out, rows)
    print(f"wrote {added} rows to {a.out}\n{summary(rows)}")


if __name__ == "__main__":
    main()
