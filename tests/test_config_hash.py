"""Unit tests for pipeline/config_hash.py (pre-registered configuration hash)."""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import config_hash as ch  # noqa: E402

CSV = "tool,version,smartbugs_id,image,digest\n" \
      "slither,0.9.3,slither-0.9.3,smartbugs/slither:0.9.3,sha256:aaa\n" \
      "mythril,0.24.8,mythril-0.24.8,smartbugs/mythril:0.24.8,sha256:bbb\n"


@pytest.fixture
def files(tmp_path):
    tools = tmp_path / "tools.csv"
    tools.write_text(CSV, encoding="utf-8")
    hyp = tmp_path / "hyp.md"
    hyp.write_text("H0: baseline\n", encoding="utf-8")
    return tools, hyp


def test_hash_is_stable_and_is_bytes32(files):
    tools, hyp = files
    a = ch.config_hash(ch.build_config(tools, hyp))
    b = ch.config_hash(ch.build_config(tools, hyp))
    assert a == b and a.startswith("0x") and len(a) == 66


def test_changing_an_image_digest_changes_the_hash(files):
    tools, hyp = files
    before = ch.config_hash(ch.build_config(tools, hyp))
    tools.write_text(CSV.replace("sha256:bbb", "sha256:ccc"), encoding="utf-8")
    assert ch.config_hash(ch.build_config(tools, hyp)) != before


def test_changing_the_hypotheses_file_or_a_parameter_changes_the_hash(files):
    tools, hyp = files
    before = ch.config_hash(ch.build_config(tools, hyp))
    hyp.write_text("H0: baseline (edited)\n", encoding="utf-8")
    assert ch.config_hash(ch.build_config(tools, hyp)) != before
    hyp.write_text("H0: baseline\n", encoding="utf-8")
    params = copy.deepcopy(ch.PARAMETERS)
    params["timeout_s"] = 300
    assert ch.config_hash(ch.build_config(tools, hyp, params)) != before


def test_row_order_and_line_endings_do_not_matter(files):
    tools, hyp = files
    before = ch.config_hash(ch.build_config(tools, hyp))
    lines = CSV.splitlines()
    tools.write_text("\n".join([lines[0], lines[2], lines[1]]) + "\n", encoding="utf-8")
    hyp.write_bytes(b"H0: baseline\r\n")  # CRLF checkout on Windows
    assert ch.config_hash(ch.build_config(tools, hyp)) == before


def test_canonical_json_is_sorted_and_compact():
    data = ch.canonical({"b": 1, "a": {"d": 2, "c": 3}})
    assert data == b'{"a":{"c":3,"d":2},"b":1}\n'
    assert json.loads(data) == {"a": {"c": 3, "d": 2}, "b": 1}


def test_check_detects_a_changed_repository(files, tmp_path, capsys):
    tools, hyp = files
    out = tmp_path / "config_m2.json"
    ch.main(["--tools", str(tools), "--hyp", str(hyp), "--out", str(out)])
    ch.main(["--tools", str(tools), "--hyp", str(hyp), "--out", str(out), "--check"])
    assert "OK" in capsys.readouterr().out
    tools.write_text(CSV.replace("sha256:aaa", "sha256:zzz"), encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        ch.main(["--tools", str(tools), "--hyp", str(hyp), "--out", str(out), "--check"])
    assert e.value.code == 1


def test_changing_a_hypothesis_margin_changes_the_hash(files):
    tools, hyp = files
    before = ch.config_hash(ch.build_config(tools, hyp))
    params = copy.deepcopy(ch.PARAMETERS)
    assert params["hypothesis_margins"]["H1b"]["delta"] == 0.15
    assert params["hypothesis_margins"]["H2b"] == {"type": "descriptive"}
    params["hypothesis_margins"]["H1b"]["delta"] = 0.10
    assert ch.config_hash(ch.build_config(tools, hyp, params)) != before
