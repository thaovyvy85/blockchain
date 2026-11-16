"""Unit tests for Step 8 (pipeline/hash_results.py). Run: pytest tests/test_hash_results.py"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import hash_results as hr  # noqa: E402

EMPTY_SHA256 = "0xe3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def test_known_vector_empty_file(tmp_path):
    p = tmp_path / "empty.csv"
    p.write_bytes(b"")
    assert hr.sha256_file(p) == EMPTY_SHA256


def test_matches_hashlib_and_is_bytes32(tmp_path):
    p = tmp_path / "metrics.csv"
    p.write_bytes(b"tool,version\nslither,0.9.3\n")
    h = hr.sha256_file(p)
    assert h == "0x" + hashlib.sha256(p.read_bytes()).hexdigest()
    assert len(h) == 66 and int(h, 16) >= 0


def test_one_byte_change_changes_hash(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    a.write_bytes(b"recall,0.84\n")
    b.write_bytes(b"recall,0.85\n")
    assert hr.sha256_file(a) != hr.sha256_file(b)


def test_manifest_sorted_limits_and_stable(tmp_path):
    (tmp_path / "b.csv").write_text("x\n")
    (tmp_path / "a.png").write_bytes(b"\x89PNG")
    (tmp_path / ".gitkeep").write_text("")
    entries = hr.main(tmp_path, "v1.0")
    assert [e["file"] for e in entries] == ["a.png", "b.csv"]
    for e in entries:
        assert len(e["label"]) <= hr.LABEL_MAX and len(e["uri"]) <= hr.URI_MAX
        assert e["uri"].endswith("/v1.0/" + e["file"])
    first = (tmp_path / "manifest.json").read_bytes()
    hr.main(tmp_path, "v1.0")  # manifest.json itself is not hashed, so re-running is stable
    assert (tmp_path / "manifest.json").read_bytes() == first
    assert json.loads(first)[1]["sha256"] == hr.sha256_file(tmp_path / "b.csv")


def test_uri_too_long_is_rejected(tmp_path):
    (tmp_path / "x.csv").write_text("x\n")
    with pytest.raises(ValueError):
        hr.build_manifest(tmp_path, "v1.0", "https://example.com/" + "a" * 120)
