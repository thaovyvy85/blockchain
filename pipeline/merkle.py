"""Merkle tree over the task logs (feedback of 20/11/2026, point 1, option b).

Idea: instead of registering every result file on-chain (baseline: one `register` call per file),
register ONE Merkle root for all task logs (2,574 tasks in the registered T1 run) and let anyone
verify a single log with a short proof (ceil(log2 n) hashes of 32 bytes each).

Design choices
  * SHA-256, the same hash as Step 8 and the EVM `sha256` precompile (Vyper `sha256()`).
  * Domain separation: leaf = SHA-256(0x00 || data), node = SHA-256(0x01 || left || right).
    Without it, an inner node could be presented as a leaf (second-preimage attack).
  * Odd node at the end of a level is promoted unchanged (no duplication), so the tree for n leaves is
    unique and [a, b, c] and [a, b, c, c] have different roots.
  * The leaf count n is bound into the committed root: root = SHA-256(0x02 || n as 8 bytes || tree_root).
    Otherwise a proof for index i could be replayed against a tree of a different size.
  * Leaf order = sorted relative path of the log, so the root is reproducible.

Usage
  python pipeline/merkle.py root   [--raw results/raw] [--pattern smartbugs.json]
  python pipeline/merkle.py proof  <relative path of one log> [--raw results/raw]
  python pipeline/merkle.py verify <relative path> <proof.json> <root hex>

Library
  levels = build(leaves)          # leaves: list of bytes (the raw leaf data)
  r = root(levels)
  p = proof(levels, index)        # list of sibling hashes, bottom-up (promoted levels add no sibling)
  verify(data, index, p, n, r)    # -> bool
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

LEAF = b"\x00"
NODE = b"\x01"
SIZE = b"\x02"
ROOT_DIR = Path(__file__).resolve().parent.parent


def _h(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()


def leaf_hash(data: bytes) -> bytes:
    return _h(LEAF + data)


def node_hash(left: bytes, right: bytes) -> bytes:
    return _h(NODE + left + right)


def build(leaves):
    """Return all levels, levels[0] = leaf hashes, levels[-1] = [root]."""
    if not leaves:
        raise ValueError("at least one leaf is needed")
    level = [leaf_hash(x) for x in leaves]
    levels = [level]
    while len(level) > 1:
        nxt = [node_hash(level[i], level[i + 1]) for i in range(0, len(level) - 1, 2)]
        if len(level) % 2 == 1:
            nxt.append(level[-1])  # promote the odd node
        levels.append(nxt)
        level = nxt
    return levels


def tree_root(levels) -> bytes:
    return levels[-1][0]


def commit(tree_root_: bytes, n_leaves: int) -> bytes:
    """The value registered on-chain: the tree root bound to the number of leaves."""
    return _h(SIZE + n_leaves.to_bytes(8, "big") + tree_root_)


def root(levels) -> bytes:
    return commit(tree_root(levels), len(levels[0]))


def proof(levels, index):
    """Sibling hashes from the leaf level up to (not including) the root."""
    if not 0 <= index < len(levels[0]):
        raise IndexError("leaf index out of range")
    out = []
    for level in levels[:-1]:
        sib = index ^ 1
        if sib < len(level):
            out.append(level[sib])
        index //= 2
    return out


def verify(data: bytes, index: int, siblings, n_leaves: int, expected_root: bytes) -> bool:
    """Recompute the root from one leaf and its proof; n_leaves fixes the tree shape."""
    if not 0 <= index < n_leaves:
        return False
    h = leaf_hash(data)
    size = n_leaves
    sib_iter = iter(siblings)
    while size > 1:
        sib_idx = index ^ 1
        if sib_idx < size:
            try:
                s = next(sib_iter)
            except StopIteration:
                return False
            h = node_hash(s, h) if index % 2 else node_hash(h, s)
        index //= 2
        size = (size + 1) // 2
    if next(sib_iter, None) is not None:
        return False  # proof too long
    return commit(h, n_leaves) == expected_root


# ------------------------------------------------------------------ CLI helpers
def collect(raw: Path, pattern: str):
    """Sorted (relative path, SHA-256 of file bytes) for every log matching pattern."""
    files = sorted(p for p in raw.rglob(pattern) if p.is_file())
    return [(p.relative_to(raw).as_posix(), _h(p.read_bytes())) for p in files]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("root", "proof"):
        p = sub.add_parser(name)
        p.add_argument("--raw", default=str(ROOT_DIR / "results" / "raw"))
        p.add_argument("--pattern", default="smartbugs.json")
        if name == "proof":
            p.add_argument("path")
    v = sub.add_parser("verify")
    v.add_argument("path")
    v.add_argument("proof_json")
    v.add_argument("root_hex")
    v.add_argument("--raw", default=str(ROOT_DIR / "results" / "raw"))
    a = ap.parse_args(argv)

    if a.cmd in ("root", "proof"):
        items = collect(Path(a.raw), a.pattern)
        if not items:
            sys.exit(f"no file matching {a.pattern} under {a.raw}")
        t0 = time.perf_counter()
        levels = build([h for _, h in items])
        t_build = time.perf_counter() - t0
        r = root(levels)
        if a.cmd == "root":
            print(json.dumps({"leaves": len(items), "root": "0x" + r.hex(), "levels": len(levels) - 1,
                              "proof_bytes": 32 * (len(levels) - 1), "build_seconds": round(t_build, 4)}, indent=2))
        else:
            names = [n for n, _ in items]
            if a.path not in names:
                sys.exit(f"{a.path} not found among the {len(names)} leaves")
            i = names.index(a.path)
            sib = proof(levels, i)
            print(json.dumps({"path": a.path, "index": i, "leaves": len(items), "root": "0x" + r.hex(),
                              "siblings": ["0x" + s.hex() for s in sib]}, indent=2))
    else:
        items = collect(Path(a.raw), "smartbugs.json")
        names = [n for n, _ in items]
        data = dict(items)[a.path]
        pj = json.loads(Path(a.proof_json).read_text())
        t0 = time.perf_counter()
        ok = verify(data, names.index(a.path), [bytes.fromhex(s[2:]) for s in pj["siblings"]],
                    pj["leaves"], bytes.fromhex(a.root_hex[2:]))
        print(json.dumps({"valid": ok, "verify_seconds": round(time.perf_counter() - t0, 6)}))
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
