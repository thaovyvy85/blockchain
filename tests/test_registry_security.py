"""T4 - security and abuse tests for the registries (docs/test-plan.md).

Run: ape test tests/test_registry_security.py --network ethereum:local:foundry

T4-06 to T4-08 are design limits (owner key leak, wrong hash registered, file deleted); the
contract cannot block them, so they are documented in the report and not tested here.
"""
import hashlib
import sys
from pathlib import Path

import pytest
from ape import accounts, project
from ape.exceptions import ContractLogicError
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import merkle  # noqa: E402


def sha(text: str) -> bytes:
    return hashlib.sha256(text.encode()).digest()


H = sha("result-file-1")
NONZERO_32 = st.binary(min_size=32, max_size=32).filter(lambda b: b != bytes(32))


@pytest.fixture
def owner():
    return accounts.test_accounts[0]


@pytest.fixture
def other():
    return accounts.test_accounts[1]


@pytest.fixture
def registry(owner):
    return owner.deploy(project.ResultRegistry)


@pytest.fixture(params=["ResultRegistry", "ResultRegistryLite"])
def simple_registry(request, owner):
    return owner.deploy(getattr(project, request.param))


@pytest.fixture
def merkle_reg(owner):
    return owner.deploy(project.MerkleRegistry)


# ---- T4-01, T4-02: both single-hash registries ----

def test_t4_01_non_owner_register_reverts_and_leaves_state(simple_registry, other):
    count_before = simple_registry.count()
    with pytest.raises(ContractLogicError, match="not owner"):
        simple_registry.register(H, "label", "uri", sender=other)
    assert simple_registry.verify(H) is False
    assert simple_registry.count() == count_before


def test_t4_02_duplicate_hash_keeps_original_record(simple_registry, owner, other):
    simple_registry.register(H, "original", "https://a.example/1", sender=owner)
    before = simple_registry.get_record(H)
    with pytest.raises(ContractLogicError, match="already registered"):
        simple_registry.register(H, "replacement", "https://evil.example/2", sender=owner)
    after = simple_registry.get_record(H)
    assert after.submitter == before.submitter == owner.address
    assert after.timestamp == before.timestamp
    assert simple_registry.count() == 1


# ---- T4-03: boundaries of ResultRegistry (label String[64], uri String[128], bytes) ----

def test_t4_03_zero_hash_rejected(registry, owner):
    with pytest.raises(ContractLogicError, match="empty hash"):
        registry.register(bytes(32), "label", "uri", sender=owner)


def test_t4_03_label_at_limit_accepted(registry, owner):
    registry.register(H, "a" * 64, "uri", sender=owner)
    assert registry.verify(H) is True


def test_t4_03_label_over_limit_rejected(registry, owner):
    with pytest.raises(Exception):
        registry.register(H, "a" * 65, "uri", sender=owner)
    assert registry.verify(H) is False


def test_t4_03_uri_at_limit_accepted(registry, owner):
    registry.register(H, "label", "u" * 128, sender=owner)
    assert registry.verify(H) is True


def test_t4_03_uri_over_limit_rejected(registry, owner):
    with pytest.raises(Exception):
        registry.register(H, "label", "u" * 129, sender=owner)
    assert registry.verify(H) is False


def test_t4_03_vietnamese_label_limit_counts_bytes(registry, owner):
    # 32 x "Đ" = 32 characters but 64 UTF-8 bytes: exactly at the String[64] limit
    registry.register(H, "Đ" * 32, "uri", sender=owner)
    assert registry.verify(H) is True


def test_t4_03_vietnamese_label_over_byte_limit_rejected(registry, owner):
    # 33 x "Đ" = 33 characters but 66 bytes: under 64 characters yet over the byte limit
    with pytest.raises(Exception):
        registry.register(sha("result-file-2"), "Đ" * 33, "uri", sender=owner)


@pytest.mark.xfail(strict=True, reason="T3/T4 spec: empty URI must revert 'Empty URI'; contract has no such check")
def test_t4_03_empty_uri_rejected(registry, owner):
    with pytest.raises(ContractLogicError, match="Empty URI"):
        registry.register(H, "label", "", sender=owner)


# ---- T4-04: a file changed after registration must fail verification ----

def test_t4_04_one_flipped_byte_fails_verify(registry, owner):
    original = b"result,count\nreentrancy,42\n"
    registry.register(hashlib.sha256(original).digest(), "t1-run1", "uri", sender=owner)
    tampered = bytes([original[0] ^ 0x01]) + original[1:]
    assert registry.verify(hashlib.sha256(original).digest()) is True
    assert registry.verify(hashlib.sha256(tampered).digest()) is False


# ---- T4-05: property test, at least 200 random hashes ----

@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(file_hash=NONZERO_32, unrelated=NONZERO_32)
def test_t4_05_registry_properties(file_hash, unrelated):
    owner = accounts.test_accounts[0]
    registry = owner.deploy(project.ResultRegistry)

    assert registry.verify(file_hash) is False
    assert registry.count() == 0

    registry.register(file_hash, "label", "uri", sender=owner)
    assert registry.verify(file_hash) is True
    assert registry.count() == 1
    assert registry.verify(unrelated) is (unrelated == file_hash)


# ---- T4-09 to T4-15: MerkleRegistry ----

def make_tree(n):
    logs = [sha(f"log-{i}") for i in range(n)]
    levels = merkle.build(logs)
    return logs, levels, merkle.root(levels)


def test_t4_09_duplicate_root_reverts_and_keeps_entry(merkle_reg, owner):
    _, _, commitment = make_tree(4)
    merkle_reg.register_root(commitment, 4, "T1", "uri", sender=owner)
    before = merkle_reg.get_entry(commitment)
    with pytest.raises(ContractLogicError, match="already registered"):
        merkle_reg.register_root(commitment, 4, "other", "other", sender=owner)
    after = merkle_reg.get_entry(commitment)
    assert after.timestamp == before.timestamp
    assert after.leaf_count == 4


def test_t4_10_missing_or_extra_sibling_rejected(merkle_reg, owner):
    logs, levels, commitment = make_tree(5)
    merkle_reg.register_root(commitment, 5, "T1", "uri", sender=owner)
    siblings = merkle.proof(levels, 2)
    assert merkle_reg.verify_proof(commitment, logs[2], 2, 5, siblings) is True
    assert merkle_reg.verify_proof(commitment, logs[2], 2, 5, siblings[:-1]) is False
    assert merkle_reg.verify_proof(commitment, logs[2], 2, 5, siblings + [bytes(32)]) is False


def test_t4_11_index_out_of_range_rejected(merkle_reg, owner):
    logs, levels, commitment = make_tree(5)
    merkle_reg.register_root(commitment, 5, "T1", "uri", sender=owner)
    assert merkle_reg.verify_proof(commitment, logs[0], 5, 5, merkle.proof(levels, 0)) is False


def test_t4_12_inner_node_cannot_pass_as_leaf(merkle_reg, owner):
    _, levels, commitment = make_tree(4)
    merkle_reg.register_root(commitment, 4, "T1", "uri", sender=owner)
    inner = levels[1][0]  # node(leaf0, leaf1), presented as if it were a log hash at index 0
    assert merkle_reg.verify_proof(commitment, inner, 0, 4, [levels[1][1]]) is False


def test_t4_13_proof_bound_to_leaf_count(merkle_reg, owner):
    logs, levels, commitment = make_tree(3)
    merkle_reg.register_root(commitment, 3, "T1", "uri", sender=owner)
    assert merkle_reg.verify_proof(commitment, logs[0], 0, 3, merkle.proof(levels, 0)) is True
    assert merkle_reg.verify_proof(commitment, logs[0], 0, 4, merkle.proof(levels, 0)) is False


def test_t4_14_non_owner_register_root_reverts(merkle_reg, other):
    _, _, commitment = make_tree(3)
    with pytest.raises(ContractLogicError, match="not owner"):
        merkle_reg.register_root(commitment, 3, "T1", "uri", sender=other)
    assert merkle_reg.is_registered(commitment) is False


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 8, 9])
def test_t4_15_every_leaf_verifies_for_each_tree_shape(merkle_reg, owner, n):
    logs, levels, commitment = make_tree(n)
    if not merkle_reg.is_registered(commitment):
        merkle_reg.register_root(commitment, n, "shape", "uri", sender=owner)
    for i in range(n):
        assert merkle_reg.verify_proof(commitment, logs[i], i, n, merkle.proof(levels, i)) is True
