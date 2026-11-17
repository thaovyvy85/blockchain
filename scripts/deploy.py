"""
Deploy ResultRegistry.vy via Ape. The deploying account becomes `owner`.

Usage
  ape run deploy --network ethereum:local:foundry
  ape run deploy --network ethereum:sepolia:<provider>   # set OWNER_ALIAS in .env first

Output
  results/final/deployment.json   {address, owner, network}
"""
import json
import os
from pathlib import Path

from ape import accounts, networks, project

ROOT = Path(__file__).resolve().parent.parent
DEPLOYMENT_FILE = ROOT / "results" / "final" / "deployment.json"


def get_owner():
    alias = os.environ.get("OWNER_ALIAS")
    return accounts.load(alias) if alias else accounts.test_accounts[0]


def main():
    owner = get_owner()
    contract = owner.deploy(project.ResultRegistry)

    DEPLOYMENT_FILE.parent.mkdir(parents=True, exist_ok=True)
    DEPLOYMENT_FILE.write_text(json.dumps({
        "address": contract.address,
        "owner": owner.address,
        "network": networks.active_provider.network.name,
    }, indent=2))

    print(f"ResultRegistry deployed at {contract.address} (owner={owner.address})")
    return contract
