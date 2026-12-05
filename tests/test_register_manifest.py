"""Tests for scripts/register_manifest.py. The chain test uses an in-memory test chain (web3 + eth-tester), never Sepolia."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import register_manifest as rm  # noqa: E402


def make_final(tmp_path, names):
    entries = []
    for n in names:
        (tmp_path / n).write_text(f"content of {n}\n", encoding="utf-8")
        h = "0x" + hashlib.sha256((tmp_path / n).read_bytes()).hexdigest()
        entries.append({"file": n, "sha256": h, "label": f"IS355-{Path(n).stem}-v1.0-report",
                        "uri": f"https://example.org/{n}", "bytes": 10})
    (tmp_path / "manifest.json").write_text(json.dumps(entries), encoding="utf-8")
    return entries


def test_check_manifest_accepts_a_current_manifest(tmp_path):
    entries = make_final(tmp_path, ["a.csv", "b.csv"])
    assert rm.check_manifest(tmp_path / "manifest.json", tmp_path) == entries


def test_check_manifest_refuses_a_file_changed_after_hashing(tmp_path):
    make_final(tmp_path, ["a.csv"])
    (tmp_path / "a.csv").write_text("changed\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        rm.check_manifest(tmp_path / "manifest.json", tmp_path)


def test_check_manifest_refuses_a_missing_file(tmp_path):
    make_final(tmp_path, ["a.csv"])
    (tmp_path / "a.csv").unlink()
    with pytest.raises(SystemExit):
        rm.check_manifest(tmp_path / "manifest.json", tmp_path)


def test_register_all_on_a_test_chain_skips_what_is_registered(tmp_path):
    web3 = pytest.importorskip("web3")
    pytest.importorskip("eth_tester")
    pytest.importorskip("vyper")
    from eth_account import Account

    import measure_latency as ml

    entries = make_final(tmp_path, ["a.csv", "b.csv", "c.csv"])
    w3 = web3.Web3(web3.EthereumTesterProvider())
    acct = Account.create()
    w3.eth.wait_for_transaction_receipt(
        w3.eth.send_transaction({"from": w3.eth.accounts[0], "to": acct.address, "value": w3.to_wei(5, "ether")}))
    address, abi, _ = ml.deploy(w3, acct, ROOT / "contracts" / "ResultRegistry.vy", max_gwei=1000)
    reg = w3.eth.contract(address=address, abi=abi)
    w3.eth.wait_for_transaction_receipt(reg.functions.register(bytes.fromhex(entries[0]["sha256"][2:]), "x", "y").transact({"from": acct.address}) if False else
                                        w3.eth.send_raw_transaction(acct.sign_transaction(
                                            reg.functions.register(bytes.fromhex(entries[0]["sha256"][2:]), "pre", "pre").build_transaction(
                                                {"from": acct.address, "nonce": w3.eth.get_transaction_count(acct.address),
                                                 "chainId": w3.eth.chain_id, **ml.fees(w3, 1000)})).raw_transaction))
    rows = rm.register_all(w3, acct, address, abi, entries, max_gwei=1000)
    assert [r["status"] for r in rows] == ["already_registered", "registered", "registered"]
    assert reg.functions.count().call() == 3
    ev = rm.evidence(w3, rows, address, cfg_ts=0)
    assert ev["registered"] == 2 and ev["h9_config_before_every_result"] is True
    assert rm.evidence(w3, rows, address, cfg_ts=10**12)["h9_config_before_every_result"] is False


def test_a_transaction_of_an_earlier_run_is_kept_when_the_hash_is_already_registered(tmp_path):
    web3 = pytest.importorskip("web3")
    pytest.importorskip("eth_tester")
    pytest.importorskip("vyper")
    from eth_account import Account

    import measure_latency as ml

    entries = make_final(tmp_path, ["a.csv", "b.csv"])
    w3 = web3.Web3(web3.EthereumTesterProvider())
    acct = Account.create()
    w3.eth.wait_for_transaction_receipt(
        w3.eth.send_transaction({"from": w3.eth.accounts[0], "to": acct.address, "value": w3.to_wei(5, "ether")}))
    address, abi, _ = ml.deploy(w3, acct, ROOT / "contracts" / "ResultRegistry.vy", max_gwei=1000)
    first = rm.register_all(w3, acct, address, abi, entries[:1], max_gwei=1000)            # the "earlier run"
    prior = {first[0]["file"]: dict(first[0], status="failed")}                            # logged as failed by mistake
    rows = rm.register_all(w3, acct, address, abi, entries, max_gwei=1000, prior=prior)
    assert [r["status"] for r in rows] == ["registered", "registered"]
    assert rows[0]["tx_hash"] == first[0]["tx_hash"] and rows[0]["block"] == first[0]["block"]
    assert rm.evidence(w3, rows, address, cfg_ts=0)["registered"] == 2
