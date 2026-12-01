"""T3 - functional tests for ResultRegistry, ResultRegistryLite and MerkleRegistry (docs/test-plan.md).

Run: ape test tests/test_registry_functional.py --network ethereum:local:foundry

Cases marked xfail(strict=True) are behaviours written in the T3 spec that the contract does not
implement yet. They turn into failures when the contract is fixed, so the marker must then be removed.
"""
import hashlib
import sys
from pathlib import Path

import pytest
from ape import accounts, project
from ape.exceptions import ContractLogicError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import merkle  # noqa: E402


def sha(text: str) -> bytes:
    return hashlib.sha256(text.encode()).digest()


H = sha("result-file-1")
H2 = sha("result-file-2")


@pytest.fixture
def owner():
    return accounts.test_accounts[0]


@pytest.fixture
def other():
    return accounts.test_accounts[1]


@pytest.fixture
def registry(owner):
    return owner.deploy(project.ResultRegistry)


@pytest.fixture
def lite(owner):
    return owner.deploy(project.ResultRegistryLite)


@pytest.fixture
def merkle_reg(owner):
    return owner.deploy(project.MerkleRegistry)


# ---- ResultRegistry (T3) ----

def test_deploy_sets_owner_and_zero_count(registry, owner):
    assert registry.owner() == owner.address
    assert registry.count() == 0


def test_register_stores_record_and_counts(registry, owner):
    registry.register(H, "label", "uri", sender=owner)
    rec = registry.get_record(H)
    assert rec.submitter == owner.address
    assert rec.timestamp > 0
    assert rec.label == "label"
    assert rec.uri == "uri"
    assert registry.count() == 1


def test_register_emits_event(registry, owner):
    receipt = registry.register(H, "label", "uri", sender=owner)
    events = [e for e in receipt.events if e.event_name == "ResultRegistered"]
    assert len(events) == 1
    assert events[0].file_hash == H
    assert events[0].submitter == owner.address


def test_verify_true_after_register_false_before(registry, owner):
    assert registry.verify(H) is False
    registry.register(H, "label", "uri", sender=owner)
    assert registry.verify(H) is True
    assert registry.verify(H2) is False


def test_verify_needs_no_permission(registry, owner, other):
    registry.register(H, "label", "uri", sender=owner)
    assert registry.verify(H, sender=other) is True


def test_empty_label_is_accepted(registry, owner):
    registry.register(H, "", "uri", sender=owner)
    assert registry.verify(H) is True


def test_register_by_non_owner_reverts(registry, other):
    with pytest.raises(ContractLogicError, match="not owner"):
        registry.register(H, "label", "uri", sender=other)


def test_register_duplicate_reverts(registry, owner):
    registry.register(H, "label", "uri", sender=owner)
    with pytest.raises(ContractLogicError, match="already registered"):
        registry.register(H, "label", "uri", sender=owner)


def test_register_empty_hash_reverts(registry, owner):
    with pytest.raises(ContractLogicError, match="empty hash"):
        registry.register(bytes(32), "label", "uri", sender=owner)


@pytest.mark.xfail(strict=True, reason="T3 spec: empty URI must revert 'Empty URI'; contract has no such check")
def test_register_empty_uri_reverts(registry, owner):
    with pytest.raises(ContractLogicError, match="Empty URI"):
        registry.register(H, "label", "", sender=owner)


@pytest.mark.xfail(strict=True, reason="T3 spec: get_record of an unknown hash must revert 'Not registered'; contract returns a zero record")
def test_get_record_unregistered_reverts(registry):
    with pytest.raises(ContractLogicError, match="Not registered"):
        registry.get_record(H)


# ---- ResultRegistryLite: same storage rules, label/uri only in the event ----

def test_lite_register_stores_submitter_and_counts(lite, owner):
    lite.register(H, "label", "uri", sender=owner)
    rec = lite.get_record(H)
    assert rec.submitter == owner.address
    assert rec.timestamp > 0
    assert lite.count() == 1
    assert lite.verify(H) is True
    assert lite.verify(H2) is False


def test_lite_register_emits_label_and_uri(lite, owner):
    receipt = lite.register(H, "label", "uri", sender=owner)
    events = [e for e in receipt.events if e.event_name == "ResultRegistered"]
    assert len(events) == 1
    assert events[0].label == "label"
    assert events[0].uri == "uri"


def test_lite_non_owner_reverts(lite, other):
    with pytest.raises(ContractLogicError, match="not owner"):
        lite.register(H, "label", "uri", sender=other)


def test_lite_duplicate_reverts(lite, owner):
    lite.register(H, "label", "uri", sender=owner)
    with pytest.raises(ContractLogicError, match="already registered"):
        lite.register(H, "label", "uri", sender=owner)


def test_lite_empty_hash_reverts(lite, owner):
    with pytest.raises(ContractLogicError, match="empty hash"):
        lite.register(bytes(32), "label", "uri", sender=owner)


# ---- MerkleRegistry: one root per batch of logs ----

def test_merkle_register_root_and_lookup(merkle_reg, owner):
    logs = [sha(f"log-{i}") for i in range(5)]
    levels = merkle.build(logs)
    commitment = merkle.root(levels)
    merkle_reg.register_root(commitment, 5, "T1 run", "https://example.org/t1", sender=owner)
    assert merkle_reg.is_registered(commitment) is True
    entry = merkle_reg.get_entry(commitment)
    assert entry.submitter == owner.address
    assert entry.leaf_count == 5
    assert merkle_reg.count() == 1


def test_merkle_verify_proof_accepts_each_leaf(merkle_reg, owner):
    logs = [sha(f"log-{i}") for i in range(5)]
    levels = merkle.build(logs)
    commitment = merkle.root(levels)
    merkle_reg.register_root(commitment, 5, "T1 run", "uri", sender=owner)
    for i, log_hash in enumerate(logs):
        assert merkle_reg.verify_proof(commitment, log_hash, i, 5, merkle.proof(levels, i)) is True
