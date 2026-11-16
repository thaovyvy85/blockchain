"""Unit tests for Step 7 (pipeline/compare.py), on made-up input (not real results)."""
import csv
import sys

import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import compare  # noqa: E402

REF = Path(__file__).resolve().parent.parent / "data" / "reference_li2024" / "li2024_numbers.csv"


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def make_final(d):
    write(d / "coverage.csv", ["tool", "version", "supported", "coverage", "types"],
          [["slither", "0.9.3", 43, 0.9556, ""], ["slither", "0.11.6", 44, 0.9778, ""],
           ["smartcheck", "2.0", 14, 0.3111, ""], ["aderyn", "0.6.8", 20, 0.4444, ""]])
    write(d / "reentrancy_metrics.csv",
          ["tool", "version", "TP", "FP", "FN", "recall", "recall_lo", "recall_hi", "precision",
           "precision_lo", "precision_hi", "f1", "f1_lo", "f1_hi"],
          [["slither", "0.9.3", 27, 40, 5, 0.8438, "", "", 0.4030, "", "", 0.5455, "", ""],
           ["slither", "0.11.6", 28, 30, 4, 0.8750, "", "", 0.4828, "", "", 0.6222, "", ""]])
    write(d / "reentrancy_delta.csv", ["tool", "v_old", "v_new", "metric", "delta", "ci_lo", "ci_hi", "significant"],
          [["slither", "0.9.3", "0.11.6", "recall", 0.0312, -0.06, 0.12, "no"],
           ["slither", "0.9.3", "0.11.6", "f1", 0.0767, 0.01, 0.15, "yes"]])
    write(d / "efficiency.csv", ["tool", "version", "success_rate", "success_lo", "success_hi", "timeout_rate",
                                 "compile_fail_rate", "other_fail_rate", "avg_time_s"],
          [["slither", "0.9.3", 0.9790, 0.94, 0.99, 0, 0.021, 0, 5.1],
           ["slither", "0.11.6", 0.80, 0.73, 0.86, 0, 0.2, 0, 6.0],
           ["smartcheck", "2.0", 1.0, 0.97, 1.0, 0, 0, 0, 300.0]])


def rows_by(rows):
    return {(r["tool"], r["metric"], r["v_2026"]): r for r in rows}


def test_deltas_and_clear_change(tmp_path):
    make_final(tmp_path)
    rows = rows_by(compare.main(tmp_path, REF, charts=False))
    cov = rows[("slither", "coverage_types", "0.11.6")]
    assert cov["delta"] == "1" and cov["clear_change"] == "yes"
    assert rows[("slither", "recall", "0.11.6")]["clear_change"] == "no"
    assert rows[("slither", "f1", "0.11.6")]["clear_change"] == "yes"
    # Wilson intervals 0.94-0.99 and 0.73-0.86 do not overlap
    assert rows[("slither", "success_rate", "0.11.6")]["clear_change"] == "yes"


def test_e0_tolerances(tmp_path):
    make_final(tmp_path)
    rows = rows_by(compare.main(tmp_path, REF, charts=False))
    assert rows[("slither", "coverage_types", "0.11.6")]["within_tolerance"] == "yes"   # 43 = 43
    assert rows[("slither", "success_rate", "0.11.6")]["within_tolerance"] == "yes"     # 97.9 vs 97.34
    assert rows[("slither", "avg_time_s", "0.11.6")]["within_tolerance"] == "no"        # 5.1 s vs 16.6 s < 0.5x
    assert rows[("smartcheck", "avg_time_s", "")]["within_tolerance"] == "no"           # 300 vs 112.7 > 2x
    assert rows[("smartcheck", "coverage_types", "")]["delta"] == ""                    # one version: no delta


def test_new_tool_only_and_missing_values_stay_empty(tmp_path):
    make_final(tmp_path)
    rows = rows_by(compare.main(tmp_path, REF, charts=False))
    ad = rows[("aderyn", "coverage_types", "0.6.8")]
    assert ad["v_2024"] == "" and ad["value_2026"] == "20" and ad["delta"] == ""
    assert ("aderyn", "recall", "0.6.8") not in rows


def test_charts_written(tmp_path):
    pytest.importorskip("matplotlib.pyplot", exc_type=ImportError)  # skip if matplotlib cannot load (e.g. DLL blocked)
    make_final(tmp_path)
    compare.main(tmp_path, REF, charts=True)
    for name in ("coverage.png", "rpf1_reentrancy.png", "time_success.png"):
        assert (tmp_path / name).stat().st_size > 0
