"""Unit tests for pipeline/merkle.py (Merkle tree of task logs)."""
import hashlib
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import merkle  # noqa: E402


def leaves(n):
    return [hashlib.sha256(f"log-{i}".encode()).digest() for i in range(n)]


def test_single_leaf_root_is_leaf_hash_and_proof_is_empty():
    ls = leaves(1)
    lv = merkle.build(ls)
    assert merkle.tree_root(lv) == merkle.leaf_hash(ls[0])
    assert merkle.root(lv) == merkle.commit(merkle.leaf_hash(ls[0]), 1)
    assert merkle.proof(lv, 0) == []
    assert merkle.verify(ls[0], 0, [], 1, merkle.root(lv))


@pytest.mark.parametrize("n", list(range(1, 34)) + [64, 100, 2574])
def test_every_leaf_verifies_and_proof_is_short(n):
    ls = leaves(n)
    lv = merkle.build(ls)
    r = merkle.root(lv)
    step = max(1, n // 40)  # all leaves for small n, a sample for 2,574
    for i in range(0, n, step):
        p = merkle.proof(lv, i)
        assert len(p) <= math.ceil(math.log2(n)) if n > 1 else len(p) == 0
        assert merkle.verify(ls[i], i, p, n, r)


def test_2574_leaves_need_at_most_12_hashes_of_32_bytes():
    n = 2574
    lv = merkle.build(leaves(n))
    assert len(lv) - 1 == 12  # levels above the leaves
    assert max(len(merkle.proof(lv, i)) for i in range(n)) == 12
    assert 12 * 32 == 384  # bytes of the longest proof


def test_changed_leaf_wrong_index_wrong_root_and_wrong_size_fail():
    n = 13
    ls = leaves(n)
    lv = merkle.build(ls)
    r = merkle.root(lv)
    p = merkle.proof(lv, 5)
    assert merkle.verify(ls[5], 5, p, n, r)
    assert not merkle.verify(ls[5] + b"x", 5, p, n, r)  # modified log
    assert not merkle.verify(ls[5], 6, p, n, r)  # wrong index
    assert not merkle.verify(ls[5], 5, p, n, b"\x00" * 32)  # wrong root
    assert not merkle.verify(ls[5], 5, p, n + 1, r)  # wrong tree size
    assert not merkle.verify(ls[5], 5, p[:-1], n, r)  # truncated proof
    assert not merkle.verify(ls[5], 5, p + [p[0]], n, r)  # padded proof
    assert not merkle.verify(ls[5], n, p, n, r)  # index out of range


def test_inner_node_cannot_be_presented_as_a_leaf():
    """Second-preimage attack: use the concatenation of two child hashes as a 'leaf'."""
    ls = leaves(4)
    lv = merkle.build(ls)
    r = merkle.root(lv)
    forged = lv[1][0] + lv[1][1]  # the two level-1 nodes, i.e. what the tree root hashes
    assert merkle.node_hash(lv[1][0], lv[1][1]) == merkle.tree_root(lv)  # it is the root's preimage
    assert not merkle.verify(forged, 0, [], 1, r)  # presented as a one-leaf tree it does not verify
    assert not merkle.verify(forged, 0, [], 1, merkle.tree_root(lv))


def test_odd_level_is_promoted_not_duplicated():
    a, b, c = leaves(3)
    assert merkle.root(merkle.build([a, b, c])) != merkle.root(merkle.build([a, b, c, c]))


def test_root_is_deterministic_and_order_sensitive():
    ls = leaves(9)
    assert merkle.root(merkle.build(ls)) == merkle.root(merkle.build(list(ls)))
    assert merkle.root(merkle.build(ls)) != merkle.root(merkle.build(ls[::-1]))


def test_cli_collect_is_sorted_and_reproducible(tmp_path):
    for name in ["b/x/smartbugs.json", "a/y/smartbugs.json", "a/z/smartbugs.json"]:
        f = tmp_path / name
        f.parent.mkdir(parents=True)
        f.write_text(name)
    items = merkle.collect(tmp_path, "smartbugs.json")
    assert [n for n, _ in items] == ["a/y/smartbugs.json", "a/z/smartbugs.json", "b/x/smartbugs.json"]
    assert items == merkle.collect(tmp_path, "smartbugs.json")
