"""Tests for scripts/register_config_hash.py. The chain test uses an in-memory test chain (web3 + eth-tester), never Sepolia."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import register_config_hash as rc  # noqa: E402


def test_frozen_hash_is_a_bytes32_and_label_and_uri_fit_the_contract():
    assert rc.FROZEN_HASH.startswith("0x") and len(rc.FROZEN_HASH) == 66
    assert len(rc.LABEL.encode()) <= 64 and len(rc.URI.encode()) <= 128


def test_the_stored_config_still_matches_the_frozen_hash():
    """Guards the pre-registration: config_m2.json and the repository must still give the M2 hash."""
    assert rc.check_config() == rc.FROZEN_HASH


def test_register_on_a_test_chain_and_refuse_a_second_time():
    web3 = pytest.importorskip("web3")
    pytest.importorskip("eth_tester")
    pytest.importorskip("vyper")
    from eth_account import Account

    import measure_latency as ml

    w3 = web3.Web3(web3.EthereumTesterProvider())
    acct = Account.create()
    w3.eth.wait_for_transaction_receipt(
        w3.eth.send_transaction({"from": w3.eth.accounts[0], "to": acct.address, "value": w3.to_wei(5, "ether")}))
    address, abi, _ = ml.deploy(w3, acct, ROOT / "contracts" / "ResultRegistry.vy", max_gwei=1000)
    rec = rc.register_config(w3, acct, address, abi, rc.FROZEN_HASH, rc.LABEL, rc.URI, max_gwei=1000)
    assert rec["tx_hash"].startswith("0x") and rec["block_timestamp_unix"] > 0 and rec["gas_used"] > 0
    reg = w3.eth.contract(address=address, abi=abi)
    assert reg.functions.verify(bytes.fromhex(rc.FROZEN_HASH[2:])).call() is True
    assert reg.functions.get_record(bytes.fromhex(rc.FROZEN_HASH[2:])).call()[2] == rc.LABEL
    with pytest.raises(SystemExit):                     # a second registration is refused before sending
        rc.register_config(w3, acct, address, abi, rc.FROZEN_HASH, rc.LABEL, rc.URI, max_gwei=1000)
