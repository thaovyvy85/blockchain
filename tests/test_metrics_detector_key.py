"""Regression test: Mythril finding titles must match the snake-case names in tools/detector_map.csv."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import metrics  # noqa: E402


def test_mythril_title_matches_map_name():
    assert metrics.detector_key("State access after external call (SWC 107)") == \
        metrics.detector_key("state_access_after_external_call_swc_107")


def test_reported_set_uses_normalised_names():
    status = [{"tool": "mythril", "version": "0.24.8", "run": "1", "file": "reentrancy/a.sol", "status": "success"}]
    findings = [{"tool": "mythril", "version": "0.24.8", "run": "1", "file": "reentrancy/a.sol", "contract": "A",
                 "function": "withdraw", "detector": "External Call To User-Supplied Address (SWC 107)"}]
    got = metrics.reported_set(findings, status, "mythril", "0.24.8", 1,
                               {"external_call_to_user_supplied_address_swc_107"})
    assert got == {("reentrancy/a.sol", "A", "withdraw")}


def test_slither_names_unchanged():
    assert metrics.detector_key("reentrancy-eth") == metrics.detector_key("reentrancy_eth")
