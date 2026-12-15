"""
Deploy ResultRegistry.vy to a local node (Anvil) with web3 only, no Ape needed.

Meant for the dashboard demo: it prints the contract address to paste into
"Local contract address" on the On-chain verification page. The first account of
the node (unlocked on Anvil) becomes the owner. It writes nothing to results/final.

Setup (once, in a virtual environment of your choice):
    pip install "vyper==0.4.3" web3

Run a local node, for example with Docker:
    docker run -d --name sast-anvil -p 127.0.0.1:8545:8545 ghcr.io/foundry-rs/foundry:latest "anvil --host 0.0.0.0"

Then, from the repository root:
    python scripts/deploy_local.py
    python scripts/deploy_local.py --rpc http://127.0.0.1:8545

On a fresh Anvil the address is always 0x5FbDB2315678afecb367f032d93F642f64180aa3
(first transaction of the first account). Only use a local node: the script refuses
any other host.
"""
import argparse
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = ROOT / "contracts" / "ResultRegistry.vy"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rpc", default="http://127.0.0.1:8545")
    args = ap.parse_args()

    host = urllib.parse.urlparse(args.rpc).hostname
    if host not in ("localhost", "127.0.0.1", "::1"):
        sys.exit(f"Refusing to deploy to {host}: this script is for a local node only.")

    try:
        import vyper
        from web3 import Web3
    except ImportError:
        sys.exit('Missing packages. Run: pip install "vyper==0.4.3" web3')

    w3 = Web3(Web3.HTTPProvider(args.rpc))
    if not w3.is_connected():
        sys.exit(f"Cannot reach {args.rpc}. Is Anvil running?")
    if not w3.eth.accounts:
        sys.exit("The node has no unlocked account (is it Anvil?).")

    out = vyper.compile_code(CONTRACT.read_text(encoding="utf-8"), output_formats=["abi", "bytecode"])
    owner = w3.eth.accounts[0]
    contract = w3.eth.contract(abi=out["abi"], bytecode=out["bytecode"])
    receipt = w3.eth.wait_for_transaction_receipt(contract.constructor().transact({"from": owner}))
    deployed = w3.eth.contract(address=receipt.contractAddress, abi=out["abi"])
    assert deployed.functions.owner().call() == owner

    print(f"ResultRegistry deployed at {receipt.contractAddress} (owner={owner}, chain {w3.eth.chain_id})")
    print("Paste the address into 'Local contract address' on the dashboard (Local registry).")


if __name__ == "__main__":
    main()
