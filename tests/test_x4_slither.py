"""Unit tests for the X4 two-layer patterns and the exact McNemar test (e0/x4_slither.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "e0"))
import x4_slither as X  # noqa: E402


def test_patterns():
    # (ran 0.4, detected 0.4, ran 0.8, detected 0.8)
    assert X.pattern(True, True, True, True) == "detected_both"
    assert X.pattern(False, False, True, True) == "syntax_only"
    assert X.pattern(True, False, True, True) == "not_detected_0.4"
    assert X.pattern(True, True, True, False) == "not_detected_0.8"
    assert X.pattern(True, False, True, False) == "missed_both"
    assert X.pattern(True, True, False, False) == "failed_0.8"
    assert X.pattern(False, False, False, False) == "failed_both"
    assert X.pattern(False, False, True, False) == "other"


def test_mcnemar_exact():
    assert X.mcnemar_exact(0, 0) == 1.0
    assert X.mcnemar_exact(0, 2) == 0.5          # 2 * (1/4)
    assert X.mcnemar_exact(2, 0) == 0.5
    assert abs(X.mcnemar_exact(0, 6) - 0.03125) < 1e-12   # 2 * (1/64)
    assert abs(X.mcnemar_exact(1, 5) - 0.21875) < 1e-12  # 2 * (1 + 6) / 64
