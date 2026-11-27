"""Unit tests for scripts/to_results_kit.py (pipeline outputs -> Week 5 Results Kit long format).

The fixtures are tiny hand-made tables (not measurements)."""
import csv
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "pipeline"))
import to_results_kit as kit  # noqa: E402

EXPECTED_2024 = {("slither", "0.9.3"): 43}
FILES = ["reentrancy/a.sol", "reentrancy/b.sol", "access_control/c.sol"]
GT = {("reentrancy/a.sol", "A", "withdraw"), ("reentrancy/b.sol", "B", "pay")}
REENT = {("slither", "0.9.3"): {"reentrancy-eth"}, ("slither", "0.11.6"): {"reentrancy-eth"}}


def status_rows():
    rows = []
    for run in (1, 2):
        for ver in ("0.9.3", "0.11.6"):
            for f in FILES:
                ok = not (ver == "0.11.6" and f == "reentrancy/b.sol")  # the newer version crashes on b.sol
                rows.append({"tool": "slither", "version": ver, "run": str(run), "file": f,
                             "status": "success" if ok else "other_error", "time_s": "2.5" if ok else "1.0"})
    return rows


def findings_rows():
    rows = []
    for ver in ("0.9.3", "0.11.6"):
        rows.append({"tool": "slither", "version": ver, "run": "1", "file": "reentrancy/a.sol", "contract": "A",
                     "function": "withdraw", "line": "5", "detector": "reentrancy-eth"})
    rows.append({"tool": "slither", "version": "0.9.3", "run": "1", "file": "reentrancy/b.sol", "contract": "B",
                 "function": "pay", "line": "9", "detector": "reentrancy-eth"})
    rows.append({"tool": "slither", "version": "0.9.3", "run": "1", "file": "access_control/c.sol", "contract": "C",
                 "function": "f", "line": "3", "detector": "reentrancy-eth"})  # an FP
    return rows


@pytest.fixture
def out():
    return kit.t1_rows(status_rows(), findings_rows(), GT, REENT, EXPECTED_2024, {"1": "nhi", "2": "tram-anh"}, "abc1234", "2026-12-01")


def df(out, name):
    fields, rows = out[name]
    return pd.DataFrame(rows, columns=fields)


def test_expected_files(out):
    assert set(out) == {"T1-01_runs.csv", "T1-04_runs.csv", "T1-04_slither_runs.csv", "T1-03_slither_runs.csv"}


def test_t1_01_is_one_row_per_run_and_metric_for_the_2024_version_only(out):
    d = df(out, "T1-01_runs.csv")
    assert set(d["method"]) == {"slither-0.9.3"}
    assert sorted(d["seed"].unique()) == [1, 2]
    s = d[(d["metric"] == "success_rate_pct") & (d["seed"] == 1)]["value"].iloc[0]
    assert s == 100.0
    assert set(d["machine"]) == {"nhi", "tram-anh"}
    assert (d["git_commit"] == "abc1234").all()


def test_t1_04_has_a_row_per_task_and_no_time_for_failed_tasks(out):
    d = df(out, "T1-04_slither_runs.csv")
    succ = d[d["metric"] == "success"]
    assert len(succ) == 2 * 2 * 3                          # 2 runs x 2 versions x 3 files
    assert succ[(succ["method"] == "slither-0.11.6") & (succ["file"] == "reentrancy/b.sol")]["value"].sum() == 0
    t = d[d["metric"] == "time_s"]
    assert len(t) == 2 * 2 * 3 - 2                          # the two crashed tasks (run 1 and 2) have no time


def test_paired_keys_match_between_versions(out):
    d = df(out, "T1-04_slither_runs.csv")
    d = d[d["metric"] == "success"]
    a = d[d["method"] == "slither-0.9.3"][["seed", "fold"]].apply(tuple, axis=1)
    b = d[d["method"] == "slither-0.11.6"][["seed", "fold"]].apply(tuple, axis=1)
    assert set(a) == set(b)


def test_t1_03_detected_and_counts(out):
    d = df(out, "T1-03_slither_runs.csv")
    old = d[(d["method"] == "slither-0.9.3") & (d["metric"] == "detected")]
    new = d[(d["method"] == "slither-0.11.6") & (d["metric"] == "detected")]
    assert old["value"].sum() == 2 and new["value"].sum() == 1   # the newer version loses the unit in b.sol
    assert set(d["seed"]) == {1}                                  # RQ2 uses run 1 only
    fp_old = d[(d["method"] == "slither-0.9.3") & (d["metric"] == "fp")]["value"].sum()
    assert fp_old == 1


def test_t1_03_per_file_rows_have_the_same_fold_index_for_both_versions(out):
    d = df(out, "T1-03_slither_runs.csv")
    for metric in ("tp", "fp", "detected"):
        a = sorted(d[(d["method"] == "slither-0.9.3") & (d["metric"] == metric)]["fold"])
        b = sorted(d[(d["method"] == "slither-0.11.6") & (d["metric"] == metric)]["fold"])
        assert a == b, metric


def test_aggregate_accepts_the_converted_files(out, tmp_path, monkeypatch):
    import aggregate

    monkeypatch.setattr(aggregate, "TABLE_DIR", tmp_path)
    fields, rows = out["T1-04_slither_runs.csv"]
    p = tmp_path / "T1-04_slither_runs.csv"
    kit.write_csv(p, rows, fields)

    class A:  # same attributes as the argparse namespace of `aggregate.py runs`
        file = str(p)
        stem = "T1-04_slither"
        baseline = "slither-0.9.3"
        nb_ratio = 0.0

    aggregate.cmd_runs(A)
    assert (tmp_path / "Tab_T1-04_slither_summary.csv").exists()
    assert (tmp_path / "Tab_T1-04_slither_paired_vs_slither-0.9.3.csv").exists()


def test_gas_rows_use_the_kit_columns():
    src = [{"config": "small", "label_len": "10", "uri_len": "20", "call": "2", "first_write": "no",
            "gas_used": "166251", "estimate": "170152", "ratio": "0.977", "status": "1"}]
    r = kit.gas_rows(src, "T5-01", "ResultRegistry", "register (storage)", "anvil", "abc1234", "2026-12-01")[0]
    for col in ("scenario_id", "contract", "function", "input_size", "state", "gas_used", "estimated_gas", "network",
                "git_commit", "run_date"):
        assert col in r
    assert r["input_size"] == 30 and r["state"] == "new" and r["estimated_gas"] == 170152


def test_latency_keeps_only_registered_rows_and_does_not_duplicate(tmp_path):
    src = [{"file": "a", "sha256": "0x1", "tx_hash": "0xaa", "block": "1", "gas_used": "100", "latency_s": "12.50", "status": "registered"},
           {"file": "b", "sha256": "0x2", "tx_hash": "", "block": "", "gas_used": "", "latency_s": "", "status": "failed: nonce"}]
    rows = kit.latency_rows(src, "T5-02", "register", "09-11h", "sepolia", "alchemy", "abc1234", "2026-12-01")
    assert len(rows) == 1 and rows[0]["latency_s"] == 12.5 and rows[0]["rpc"] == "alchemy"
    p = tmp_path / "lat.csv"
    kit.write_csv(p, rows, kit.LAT_FIELDS)
    a = type("A", (), dict(file=str(tmp_path / "log.csv"), scenario="T5-02", function="register", window="09-11h",
                           network="sepolia", rpc_name="alchemy", out=str(p), run_date="2026-12-01"))
    with open(tmp_path / "log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(src[0]))
        w.writeheader()
        w.writerows(src)
    kit.cmd_latency(a)
    assert len(pd.read_csv(p)) == 1
