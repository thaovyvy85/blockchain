"""T5-05 - deploy MerkleRegistry and register the Merkle root of the task logs on a public network.

Reads RPC_URL and PRIVATE_KEY from the environment (copy .env.example to .env).
Does nothing if the root is already registered in the output file.

Usage
  set -a; source .env; set +a
  python3 scripts/register_merkle.py                    # Sepolia (chain id 11155111)
  MERKLE_RAW=/path/to/raw CHAIN_ID=31337 OUT=/tmp/x.json python3 scripts/register_merkle.py   # local test

Output
  results/logs/T5-05_merkle_sepolia.json   contract, owner, root, transactions, gas, block timestamp
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from eth_account import Account
from web3 import Web3

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import merkle  # noqa: E402

CONTRACT = ROOT / "contracts" / "MerkleRegistry.vy"
RAW = Path(os.environ.get("MERKLE_RAW", ROOT / "results" / "raw"))
CHAIN_ID = int(os.environ.get("CHAIN_ID", "11155111"))
OUT = Path(os.environ.get("OUT", ROOT / "results" / "logs" / "T5-05_merkle_sepolia.json"))
LABEL = "IS355 T1 runs 1-3 (2574 logs)"
URI = "https://github.com/thaovyvy85/blockchain"


def compile_vyper():
    vyper = Path(sys.executable).parent / "vyper"
    abi = json.loads(subprocess.run([vyper, "-f", "abi", str(CONTRACT)], capture_output=True, text=True,
                                    check=True).stdout)
    bytecode = subprocess.run([vyper, "-f", "bytecode", str(CONTRACT)], capture_output=True, text=True,
                              check=True).stdout.strip()
    return abi, bytecode


def main():
    items = merkle.collect(RAW, "smartbugs.json")
    if not items:
        sys.exit(f"no smartbugs.json under {RAW}")
    leaves = [h for _, h in items]
    n = len(leaves)
    commitment = merkle.root(merkle.build(leaves))

    if OUT.exists():
        prev = json.loads(OUT.read_text())
        if prev.get("commitment") == "0x" + commitment.hex() and prev.get("is_registered"):
            print(f"already registered at {prev['contract']}; nothing to do")
            return

    rpc = os.environ["RPC_URL"]
    key = os.environ["PRIVATE_KEY"]
    w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 60}))
    if w3.eth.chain_id != CHAIN_ID:
        sys.exit(f"RPC chain id {w3.eth.chain_id} != CHAIN_ID {CHAIN_ID}")
    acct = Account.from_key(key)
    balance = w3.eth.get_balance(acct.address)
    print(f"owner {acct.address}, balance {balance / 1e18:.6f} ETH")
    if balance < 10**15:
        sys.exit("not enough ETH for two transactions")

    def send(builder):
        tx = builder.build_transaction({
            "from": acct.address,
            "nonce": w3.eth.get_transaction_count(acct.address, "pending"),
            "chainId": CHAIN_ID,
            "gasPrice": w3.eth.gas_price,
        })
        h = w3.eth.send_raw_transaction(acct.sign_transaction(tx).raw_transaction)
        rec = w3.eth.wait_for_transaction_receipt(h, timeout=300)
        if rec.status != 1:
            sys.exit(f"transaction {h.hex()} reverted")
        return h.hex(), rec

    abi, bytecode = compile_vyper()
    deploy_hash, deploy_rec = send(w3.eth.contract(abi=abi, bytecode=bytecode).constructor())
    contract = w3.eth.contract(address=deploy_rec.contractAddress, abi=abi)
    print(f"deployed {contract.address}, gas {deploy_rec.gasUsed}")

    reg_hash, reg_rec = send(contract.functions.register_root(commitment, n, LABEL, URI))
    registered = contract.functions.is_registered(commitment).call()
    entry = contract.functions.get_entry(commitment).call()
    block = w3.eth.get_block(reg_rec.blockNumber)
    print(f"register_root gas {reg_rec.gasUsed}, is_registered {registered}")

    out = {
        "network_chain_id": CHAIN_ID,
        "contract": contract.address,
        "owner": acct.address,
        "commitment": "0x" + commitment.hex(),
        "leaf_count": n,
        "label": LABEL,
        "uri": URI,
        "deploy": {"tx_hash": deploy_hash, "block": deploy_rec.blockNumber, "gas_used": deploy_rec.gasUsed},
        "register_root": {"tx_hash": reg_hash, "block": reg_rec.blockNumber, "gas_used": reg_rec.gasUsed,
                          "block_timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(block.timestamp))},
        "is_registered": registered,
        "entry_leaf_count": entry[2],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
