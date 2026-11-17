"""Unit tests for Steps 5-6 (map_taxonomy.py, metrics.py). Run: pytest tests/test_pipeline_unit.py"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import map_taxonomy as mt  # noqa: E402
import metrics as m  # noqa: E402


# ---------- Step 6: counts & metrics ----------
def test_toy_confusion_and_prf():
    G = {"a", "b", "c"}
    R = {"b", "c", "d"}
    tp, fp, fn = m.confusion(G, R)
    assert (tp, fp, fn) == (2, 1, 1)
    r, p, f1 = m.prf(tp, fp, fn)
    assert r == pytest.approx(2 / 3) and p == pytest.approx(2 / 3) and f1 == pytest.approx(2 / 3)


def test_prf_edge_cases():
    assert m.prf(0, 0, 5) == (0.0, None, 0.0)   # nothing reported: P undefined, F1 = 0
    assert m.prf(0, 3, 0) == (None, 0.0, 0.0)   # empty ground truth


def test_wilson_known_value():
    lo, hi = m.wilson(2, 3)
    assert lo == pytest.approx(0.208, abs=1e-3)
    assert hi == pytest.approx(0.938, abs=1e-3)


def test_wilson_bounds():
    assert m.wilson(0, 10)[0] == 0.0
    assert m.wilson(10, 10)[1] == pytest.approx(1.0)
    assert m.wilson(0, 0) == (None, None)


def test_norm_unit():
    # the category folder stays in the key, with or without the "dataset/" prefix
    assert m.norm_unit("dataset/reentrancy/simple_dao.sol", "SimpleDAO", "withdraw") == \
        ("reentrancy/simple_dao.sol", "SimpleDAO", "withdraw")
    assert m.norm_unit("reentrancy\\simple_dao.sol", "SimpleDAO", "withdraw")[0] == "reentrancy/simple_dao.sol"
    assert m.norm_unit("x.sol", "C", "")[2] == "fallback"
    assert m.norm_unit("x.sol", "C", "C")[2] == "constructor"


def test_same_basename_in_two_categories_stays_distinct():
    # 0x627fa62c...839.sol exists in reentrancy/ and unchecked_low_level_calls/
    a = m.norm_unit("reentrancy/0x627f.sol", "T", "w")
    b = m.norm_unit("unchecked_low_level_calls/0x627f.sol", "T", "w")
    assert a != b


def _status(file, st, run=1):
    return {"tool": "slither", "version": "0.9.3", "run": run, "file": file, "status": st, "time_s": "1"}


def _finding(file, fn, det="reentrancy-eth", run=1):
    return {"tool": "slither", "version": "0.9.3", "run": run, "file": file,
            "contract": "C", "function": fn, "line": "1", "detector": det}


def test_failed_scan_counts_as_fn():
    G = {("a.sol", "C", "withdraw")}
    status = [_status("a.sol", "timeout")]
    findings = [_finding("a.sol", "withdraw")]           # dropped: file not analysed successfully
    R = m.reported_set(findings, status, "slither", "0.9.3", 1, {"reentrancy-eth"})
    assert R == set()
    assert m.confusion(G, R) == (0, 0, 1)


def test_reported_set_filters_detector_and_dedups():
    status = [_status("a.sol", "success")]
    findings = [_finding("a.sol", "withdraw"), _finding("a.sol", "withdraw"),  # duplicate
                _finding("a.sol", "other", det="naming-convention")]           # not Reentrancy
    R = m.reported_set(findings, status, "slither", "0.9.3", 1, {"reentrancy-eth"})
    assert R == {("a.sol", "C", "withdraw")}


def test_outside_function_is_fp():
    G = {("a.sol", "C", "withdraw")}
    status = [_status("a.sol", "success")]
    R = m.reported_set([_finding("a.sol", "<none>")], status, "slither", "0.9.3", 1, {"reentrancy-eth"})
    assert m.confusion(G, R) == (0, 1, 1)


def test_jaccard():
    assert m.jaccard({1, 2}, {1, 2}) == 1.0
    assert m.jaccard({1, 2}, {2, 3}) == pytest.approx(1 / 3)
    assert m.jaccard(set(), set()) == 1.0


def test_bootstrap_identical_versions_delta_zero():
    files = [f"f{i}.sol" for i in range(10)]
    G = {(f, "C", "w") for f in files}
    R = {(f, "C", "w") for f in files[:6]} | {(f, "C", "x") for f in files[:3]}
    c = m.per_file_counts(G, R, files)
    ci = m.bootstrap({"old": c, "new": c}, files, "f1", B=500)
    assert ci["delta"] == (0.0, 0.0)
    lo, hi = ci["old"]
    f1 = m.prf(*m.confusion(G, R))[2]
    assert lo <= f1 <= hi


def test_bootstrap_deterministic():
    files = [f"f{i}.sol" for i in range(8)]
    G = {(f, "C", "w") for f in files}
    c = m.per_file_counts(G, {(f, "C", "w") for f in files[:4]}, files)
    assert m.bootstrap({"x": c}, files, "recall", B=300) == m.bootstrap({"x": c}, files, "recall", B=300)


# ---------- Step 5: coverage ----------
def _rows(tool, ver, n, start=0, extra=()):
    rows = [{"tool": tool, "version": ver, "detector": f"d{i}", "type_id": f"T{i:02d}",
             "type_name": f"type{i}", "category": "Other"} for i in range(start, start + n)]
    return rows + list(extra)


def test_coverage_counts_unique_types():
    rows = _rows("slither", "0.9.3", 3)
    rows.append({"tool": "slither", "version": "0.9.3", "detector": "dup", "type_id": "T00",
                 "type_name": "type0", "category": "Other"})              # same type twice
    rows.append({"tool": "slither", "version": "0.9.3", "detector": "none", "type_id": "",
                 "type_name": "", "category": ""})                        # unmapped detector
    sup = mt.supported_types(rows)
    assert len(sup[("slither", "0.9.3")]) == 3
    assert mt.coverage(sup[("slither", "0.9.3")]) == pytest.approx(3 / 45)


def test_baseline_check_passes_on_43_17_14():
    rows = _rows("slither", "0.9.3", 43) + _rows("mythril", "0.23.15", 17) + _rows("smartcheck", "2.0", 14)
    assert mt.check_baseline(mt.supported_types(rows), mt.type_names(rows)) == []


def test_baseline_check_fails_on_mismatch():
    rows = _rows("slither", "0.9.3", 42) + _rows("mythril", "0.23.15", 17) + _rows("smartcheck", "2.0", 14)
    errs = mt.check_baseline(mt.supported_types(rows), mt.type_names(rows))
    assert len(errs) == 1 and "slither" in errs[0]


def test_baseline_check_flags_slither_missing_types():
    rows = _rows("slither", "0.9.3", 42) + [{"tool": "slither", "version": "0.9.3", "detector": "x",
            "type_id": "T99", "type_name": "Integer Overflow/Underflow", "category": "Arithmetic"}]
    rows += _rows("mythril", "0.23.15", 17) + _rows("smartcheck", "2.0", 14)
    errs = mt.check_baseline(mt.supported_types(rows), mt.type_names(rows))
    assert any("should NOT support" in e for e in errs)


def test_reentrancy_detectors():
    rows = [{"tool": "Slither", "version": "0.9.3", "detector": "reentrancy-eth", "type_id": "T01",
             "type_name": "Reentrancy", "category": "Reentrancy"},
            {"tool": "Slither", "version": "0.9.3", "detector": "tx-origin", "type_id": "T02",
             "type_name": "tx.origin", "category": "Access Control"}]
    assert mt.reentrancy_detectors(rows) == {("slither", "0.9.3"): {"reentrancy-eth"}}


def test_real_type_support_reproduces_li2024():
    rows = mt.load_support()
    sup = mt.supported_types(rows)
    assert mt.check_baseline(sup, mt.type_names(rows)) == []
    assert len({r["type_id"] for r in rows}) <= 45


def test_real_detector_map_reentrancy():
    reent = mt.reentrancy_detectors(mt.load_map())
    assert {"reentrancy-eth", "reentrancy-no-eth"} <= reent[("slither", "0.9.3")]
    assert ("mythril", "0.23.15") in reent
