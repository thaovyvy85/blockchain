"""T5-05 - gas of one Merkle root vs one registration per log, on local Anvil.

Usage
  ape run measure_merkle --network ethereum:local:foundry
  MERKLE_RAW=/path/to/raw ape run measure_merkle --network ethereum:local:foundry   # default results/raw

Output
  results/pilot/merkle_gas.json   root, leaf count, gas of register_root, 30-call samples
                                  for ResultRegistry and ResultRegistryLite (extrapolated to n),
                                  10 proofs that must verify, one tampered log that must fail
"""
import json
import os
import random
import sys
from pathlib import Path

from ape import accounts, project

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import merkle  # noqa: E402

SEED = 355
RAW = Path(os.environ.get("MERKLE_RAW", ROOT / "results" / "raw"))
OUT = ROOT / "results" / "pilot" / "merkle_gas.json"


def main():
    items = merkle.collect(RAW, "smartbugs.json")
    if not items:
        sys.exit(f"no smartbugs.json under {RAW}")
    names = [n for n, _ in items]
    leaves = [h for _, h in items]
    n = len(leaves)
    levels = merkle.build(leaves)
    commitment = merkle.root(levels)
    owner = accounts.test_accounts[0]
    rng = random.Random(SEED)

    merkle_reg = owner.deploy(project.MerkleRegistry)
    receipt = merkle_reg.register_root(commitment, n, "T1 runs 1-3", "local-measurement", sender=owner)

    check_idx = rng.sample(range(n), 10)
    proofs_ok = all(
        merkle_reg.verify_proof(commitment, leaves[i], i, n, merkle.proof(levels, i)) for i in check_idx
    )
    bad = bytearray(leaves[check_idx[0]])
    bad[0] ^= 0x01
    tampered_rejected = not merkle_reg.verify_proof(
        commitment, bytes(bad), check_idx[0], n, merkle.proof(levels, check_idx[0])
    )

    sample_idx = rng.sample(range(n), 30)
    per_file = {}
    for name in ("ResultRegistry", "ResultRegistryLite"):
        reg = owner.deploy(getattr(project, name))
        gas = [reg.register(leaves[i], names[i][:64], names[i][:128], sender=owner).gas_used for i in sample_idx]
        mean = sum(gas) / len(gas)
        per_file[name] = {"mean": round(mean), "min": min(gas), "max": max(gas),
                          "extrapolated_to_n": round(mean * n)}

    result = {
        "leaves": n,
        "commitment": "0x" + commitment.hex(),
        "register_root_gas": receipt.gas_used,
        "proofs_checked": 10,
        "proofs_all_verified": proofs_ok,
        "tampered_log_rejected": tampered_rejected,
        "per_file_samples": per_file,
        "seed": SEED,
        "network": "anvil (local)",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
