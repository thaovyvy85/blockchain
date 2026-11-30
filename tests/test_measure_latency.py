"""Tests for scripts/measure_latency.py. The end-to-end test runs on an in-memory test chain (web3 + eth-tester), never on
Sepolia; it is skipped when web3, eth-tester or vyper are not installed."""
import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import measure_latency as ml  # noqa: E402


def test_merge_rows_appends_and_never_duplicates(tmp_path):
    p = tmp_path / "lat.csv"
    r1 = {"scenario_id": "T5-02", "function": "register", "window": "09-11h", "tx_hash": "0xaa", "latency_s": 11.5}
    r2 = dict(r1, window="20-22h", tx_hash="0xbb", latency_s=9.0)
    assert ml.merge_rows(p, [r1]) == 1
    assert ml.merge_rows(p, [r1, r2]) == 1            # r1 is already in the file
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    assert [r["window"] for r in rows] == ["09-11h", "20-22h"]
    assert list(rows[0]) == ml.FIELDS


def test_summary_text():
    assert "median 2.00" in ml.summary([{"latency_s": 1}, {"latency_s": 2}, {"latency_s": 3}])
    assert ml.summary([]) == "no rows"


def test_no_secret_or_url_fields_in_the_output_columns():
    assert not {"rpc_url", "private_key", "password", "keystore"} & set(ml.FIELDS)


def test_end_to_end_on_a_test_chain(tmp_path):
    web3 = pytest.importorskip("web3")
    pytest.importorskip("eth_tester")
    pytest.importorskip("vyper")
    from eth_account import Account

    w3 = web3.Web3(web3.EthereumTesterProvider())
    funder = w3.eth.accounts[0]
    acct = Account.create()
    w3.eth.wait_for_transaction_receipt(w3.eth.send_transaction({"from": funder, "to": acct.address, "value": w3.to_wei(5, "ether")}))

    contract = ROOT / "contracts" / "ResultRegistry.vy"
    address, abi, rc = ml.deploy(w3, acct, contract, max_gwei=1000)
    rows = ml.measure(w3, acct, address, abi, "test-window", 3, "ResultRegistry", "testchain", "none", "2026-12-01", 1000, commit="test")
    assert len(rows) == 3
    assert len({r["tx_hash"] for r in rows}) == 3
    assert all(r["tx_hash"].startswith("0x") and r["gas_used"] > 100_000 and r["latency_s"] >= 0 for r in rows)
    assert [r["nonce"] for r in rows] == sorted(r["nonce"] for r in rows)
    reg = w3.eth.contract(address=address, abi=abi)
    assert reg.functions.count().call() == 3          # three different hashes were registered

    out = tmp_path / "lat.csv"
    assert ml.merge_rows(out, rows) == 3
    assert ml.merge_rows(out, rows) == 0               # a re-run of the same transactions adds nothing
