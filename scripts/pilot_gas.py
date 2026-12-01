"""Pilot: gas of ResultRegistry.register on a local Anvil chain (scenario T5-01, pilot only).

What it does
  1. starts Anvil (unless one is already listening on 127.0.0.1:8545)
  2. compiles contracts/ResultRegistry.vy with Vyper and deploys it from Anvil account 0 (= owner)
  3. calls register(hash, label, uri) 10 times for each of 3 label/URI sizes, every call with a new hash
  4. checks three rejected calls: duplicate hash, empty hash, caller who is not the owner
  5. writes results/pilot/gas_register.csv and prints a summary

Usage (Ubuntu / WSL2, from the repository root)
  python3 scripts/pilot_gas.py                                   # ResultRegistry (storage design)
  python3 scripts/pilot_gas.py contracts/ResultRegistryLite.vy   # event-only design, other estimate model

Needs: anvil (Foundry), pip packages vyper==0.4.3 and web3.
"""
import csv
import datetime as dt
import hashlib
import platform
import shutil
import socket
import statistics as st
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "contracts" / "ResultRegistry.vy"
EVENT_ONLY = "Lite" in CONTRACT.name  # ResultRegistryLite: label/uri only in the event (feedback of 20/11, point 2)
SUFFIX = "" if CONTRACT.name == "ResultRegistry.vy" else "_" + CONTRACT.stem
OUT_DIR = ROOT / "results" / "pilot"
RPC = "http://127.0.0.1:8545"
CALLS_PER_CONFIG = 10

# (name, label length, uri length): small, typical (as written by hash_results.py), maximum allowed
CONFIGS = [("small", 10, 20), ("typical", 30, 100), ("max", 64, 128)]


def port_open(host="127.0.0.1", port=8545):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def start_anvil():
    if port_open():
        print("Anvil already running on 8545, using it")
        return None
    if not shutil.which("anvil"):
        sys.exit("anvil not found: install Foundry first (curl -L https://foundry.paradigm.xyz | bash; foundryup)")
    proc = subprocess.Popen(["anvil", "--port", "8545", "--silent"])
    for _ in range(50):
        if port_open():
            return proc
        time.sleep(0.2)
    proc.terminate()
    sys.exit("Anvil did not start")


def version(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0]
    except Exception:
        return "unknown"


def estimate(label_len, uri_len, calldata, first_write):
    """Gas estimate from the EVM gas schedule (same method as Section 2.4)."""
    words = lambda n: (n + 31) // 32
    data_cost = sum(16 if b else 4 for b in calldata)
    count_update = 22_100 if first_write else 5_000                 # 0 -> 1, or nonzero -> nonzero
    if EVENT_ONLY:
        # storage: submitter, timestamp. Event data: label, uri, timestamp (3 head words + length word and
        # padded data of each string); LOG = 375 + 375 per topic (3 topics) + 8 per data byte
        event_bytes = 3 * 32 + 32 * (1 + words(label_len)) + 32 * (1 + words(uri_len))
        event = 375 + 3 * 375 + 8 * event_bytes
        return 21_000 + 2 * 22_100 + count_update + 4_200 + data_cost + event + 3_000
    new_slots = 2 + (1 + words(label_len)) + (1 + words(uri_len))   # submitter, timestamp, label, uri
    return 21_000 + new_slots * 22_100 + count_update + 4_200 + data_cost + 2_600 + 3_000


def main():
    import vyper
    from web3 import Web3

    anvil = start_anvil()
    try:
        w3 = Web3(Web3.HTTPProvider(RPC))
        owner, other = w3.eth.accounts[0], w3.eth.accounts[1]

        out = vyper.compile_code(CONTRACT.read_text(), output_formats=["abi", "bytecode"])
        Registry = w3.eth.contract(abi=out["abi"], bytecode=out["bytecode"])
        tx = Registry.constructor().transact({"from": owner})
        rc = w3.eth.wait_for_transaction_receipt(tx)
        reg = w3.eth.contract(address=rc.contractAddress, abi=out["abi"])
        deploy_gas = rc.gasUsed
        print(f"deployed at {rc.contractAddress}, deployment gas = {deploy_gas}")

        rows, n = [], 0
        for name, ll, ul in CONFIGS:
            for i in range(CALLS_PER_CONFIG):
                n += 1
                h = hashlib.sha256(f"{name}-{i}".encode()).digest()
                label = ("L" * ll)[:ll]
                uri = ("https://example.org/" + "u" * ul)[:ul]
                tx = reg.functions.register(h, label, uri).transact({"from": owner})
                r = w3.eth.wait_for_transaction_receipt(tx)
                data = bytes(w3.eth.get_transaction(tx)["input"])
                est = estimate(ll, ul, data, first_write=(n == 1))
                rows.append({"config": name, "label_len": ll, "uri_len": ul, "call": i + 1,
                             "first_write": "yes" if n == 1 else "no", "gas_used": r.gasUsed,
                             "estimate": est, "ratio": f"{r.gasUsed / est:.3f}", "status": r.status})

        assert reg.functions.count().call() == n, "count does not match the number of registrations"
        assert reg.functions.verify(hashlib.sha256(b"small-0").digest()).call() is True
        assert reg.functions.verify(hashlib.sha256(b"never").digest()).call() is False

        rejected = []
        for case, args, sender in [
            ("duplicate hash", (hashlib.sha256(b"small-0").digest(), "x", "y"), owner),
            ("empty hash", (b"\x00" * 32, "x", "y"), owner),
            ("not owner", (hashlib.sha256(b"other").digest(), "x", "y"), other),
        ]:
            try:
                reg.functions.register(*args).transact({"from": sender})
                rejected.append((case, "NOT REJECTED"))
            except Exception as e:
                rejected.append((case, str(e).splitlines()[0][:80]))

        OUT_DIR.mkdir(parents=True, exist_ok=True)
        path = OUT_DIR / f"gas_register{SUFFIX}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

        info = {
            "date": dt.date.today().isoformat(),
            "anvil": version(["anvil", "--version"]),
            "vyper": vyper.__version__,
            "web3": __import__("web3").__version__,
            "python": platform.python_version(),
            "deploy_gas": deploy_gas,
        }
        (OUT_DIR / f"gas_env{SUFFIX}.txt").write_text("\n".join(f"{k}: {v}" for k, v in info.items()) + "\n")

        print("\n" + "\n".join(f"{k}: {v}" for k, v in info.items()))
        print(f"\n{'config':8} {'label':>5} {'uri':>4} {'mean':>8} {'min':>8} {'max':>8} {'estimate':>9}")
        for name, ll, ul in CONFIGS:
            g = [r["gas_used"] for r in rows if r["config"] == name]
            e = [r["estimate"] for r in rows if r["config"] == name and r["first_write"] == "no"]
            print(f"{name:8} {ll:>5} {ul:>4} {st.mean(g):>8.0f} {min(g):>8} {max(g):>8} {st.mean(e):>9.0f}")
        print("\nrejected calls:")
        for case, msg in rejected:
            print(f"  {case:15} -> {msg}")
        print(f"\nwritten: {path}")
    finally:
        if anvil:
            anvil.terminate()


if __name__ == "__main__":
    main()
