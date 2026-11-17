"""Unit tests for Step 1 (prepare_data.py). Slither and solc are replaced by fakes.
Run: pytest tests/test_prepare_data.py"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import prepare_data as pd  # noqa: E402

AVAIL = {"0.4.9", "0.4.24", "0.4.25", "0.4.26", "0.5.16", "0.5.17", "0.6.0", "0.8.19"}


def test_md5_is_line_ending_independent():
    lf = b"contract A {\n}\n"
    assert pd.md5_lf(lf) == pd.md5_lf(lf.replace(b"\n", b"\r\n")) == hashlib.md5(lf).hexdigest()


def test_extract_pragmas_ignores_comments_and_strings():
    src = '// pragma solidity ^0.8.0;\npragma solidity ^0.4.2;\nstring s = "pragma solidity 1.0;";\n'
    assert pd.extract_pragmas(src) == ["^0.4.2"]


def test_extract_pragmas_falls_back_to_first_in_comment():
    assert pd.extract_pragmas("/* pragma solidity 0.4.9; */\ncontract A {}") == ["0.4.9"]
    assert pd.extract_pragmas("contract A {}") == []


@pytest.mark.parametrize("pragma,expected", [
    (["^0.4.2"], "0.4.26"),            # newest 0.4.x, not the version in versions.csv (0.4.2)
    (["^0.4.25"], "0.4.26"),
    (["0.4.24"], "0.4.24"),            # exact pragma
    (["0.4.9"], "0.4.9"),
    (["^0.5.0"], "0.5.17"),
    ([">=0.4.24 <0.6.0"], "0.5.17"),
    (["^0.4.0", ">=0.4.24"], "0.4.26"),   # several pragmas = AND
    ([">=0.4.22"], "0.4.26"),          # unbounded lower bound treated as ^0.4.22 (SmartBugs rule)
    (["^0.9.0"], None),
])
def test_select_solc(pragma, expected):
    assert pd.select_solc(pragma, AVAIL) == expected


def test_installed_versions_must_be_in_the_set():
    # `solc-select install` lists only versions NOT installed; without the installed ones
    # a ^0.5.0 file would silently pick 0.5.16
    assert pd.select_solc(["^0.5.0"], AVAIL - {"0.5.17"}) == "0.5.16"
    assert pd._versions_in("0.4.26 (current, set by /x)\n0.5.17\nnot a version\n") == {"0.4.26", "0.5.17"}


def test_solc_binary_uses_the_solc_select_directory(tmp_path, monkeypatch):
    # with an active virtualenv solc-select stores compilers in $VIRTUAL_ENV/.solc-select,
    # not in ~/.solc-select; the path must come from solc-select itself
    exe = tmp_path / "solc-0.4.26" / "solc-0.4.26"
    exe.parent.mkdir()
    exe.write_bytes(b"")
    monkeypatch.setattr(pd, "artifacts_dir", lambda: tmp_path)
    assert pd.solc_binary("0.4.26") == str(exe)
    with pytest.raises(SystemExit, match="not found"):
        monkeypatch.setattr(pd, "_solc_select", lambda: [sys.executable, "-c", "pass"])
        pd.solc_binary("0.4.9")


def test_locate_innermost_function():
    fns = [("C", "outer", 1, 30), ("C", "inner", 10, 15)]
    assert pd.locate(fns, 12) == ("C", "inner")
    assert pd.locate(fns, 20) == ("C", "outer")
    assert pd.locate(fns, 40) is None


# ---------- build() on a tiny fake dataset ----------
def _make_curated(tmp_path, files, labels):
    for rel, text in files.items():
        p = tmp_path / "dataset" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode().replace(b"\n", b"\r\n"))       # CRLF on purpose
    entries = [{"name": Path(r).name, "path": f"dataset/{r}", "pragma": "0.4.2",
                "source": "x", "vulnerabilities": labels.get(r, [])} for r in files]
    (tmp_path / "vulnerabilities.json").write_text(json.dumps(entries), encoding="utf-8")


def _fake_indexer(sol, solc):
    return [("SimpleDAO", "constructor", 3, 4), ("SimpleDAO", "withdraw", 6, 12)]


def _no_fallback(sol):
    return []


def _build(tmp_path, monkeypatch, labels, indexer=_fake_indexer, fallback=_no_fallback):
    monkeypatch.setattr(pd, "N_FILES", 2)
    files = {"reentrancy/a.sol": "pragma solidity ^0.4.2;\ncontract SimpleDAO {}\n",
             "other/a.sol": "pragma solidity 0.4.24;\ncontract Other {}\n"}   # same basename, other category
    _make_curated(tmp_path, files, labels)
    return pd.build(tmp_path, AVAIL, get_solc=lambda v: f"solc-{v}", indexer=indexer, fallback=fallback,
                    log=lambda *a: None)


def test_build_tables(tmp_path, monkeypatch):
    labels = {"reentrancy/a.sol": [{"lines": [9], "category": "reentrancy"},
                                   {"lines": [11], "category": "reentrancy"},     # same function
                                   {"lines": [9], "category": "access_control"}]}  # not Reentrancy
    contracts, functions, truth, fell_back = _build(tmp_path, monkeypatch, labels)
    by_file = {c[0]: c for c in contracts}
    assert by_file["reentrancy/a.sol"][1:4] == ("reentrancy", "^0.4.2", "0.4.26")
    assert by_file["other/a.sol"][3] == "0.4.24"
    assert by_file["reentrancy/a.sol"][4] != by_file["other/a.sol"][4]            # md5 differs
    assert len(functions) == 4
    assert truth == [("reentrancy/a.sol", "SimpleDAO", "withdraw", 9),
                     ("reentrancy/a.sol", "SimpleDAO", "withdraw", 11)]
    assert len({t[:3] for t in truth}) == 1                                          # 2 labels, 1 unit
    assert fell_back == []


def test_label_outside_every_function_is_an_error(tmp_path, monkeypatch):
    labels = {"reentrancy/a.sol": [{"lines": [1], "category": "reentrancy"}]}
    with pytest.raises(SystemExit, match="outside every function"):
        _build(tmp_path, monkeypatch, labels)


def test_slither_failure_is_an_error_not_a_fallback(tmp_path, monkeypatch):
    def boom(sol, solc):
        raise RuntimeError("compile error")
    with pytest.raises(SystemExit, match="could not load"):
        _build(tmp_path, monkeypatch, {}, indexer=boom)


def test_unlabelled_file_without_slither_positions_uses_the_text_fallback(tmp_path, monkeypatch):
    # solc 0.4.9 on Linux: Slither returns no positioned functions
    def empty(sol, solc):
        return []
    def text(sol):
        return [("Wallet", "kill", 5, 8)]
    contracts, functions, truth, fell_back = _build(tmp_path, monkeypatch, {}, indexer=empty, fallback=text)
    assert sorted(fell_back) == ["other/a.sol", "reentrancy/a.sol"]
    assert ("reentrancy/a.sol", "Wallet", "kill", 5, 8) in functions
    assert truth == []


def test_labelled_file_never_uses_the_fallback(tmp_path, monkeypatch):
    labels = {"reentrancy/a.sol": [{"lines": [6], "category": "reentrancy"}]}
    with pytest.raises(SystemExit, match="no fallback allowed"):
        _build(tmp_path, monkeypatch, labels, indexer=lambda sol, solc: [],
               fallback=lambda sol: [("C", "f", 1, 9)])


def test_file_without_functions_anywhere_is_an_error(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="no functions found"):
        _build(tmp_path, monkeypatch, {}, indexer=lambda sol, solc: [])


def test_regex_index_on_a_real_snippet(tmp_path):
    f = tmp_path / "a.sol"
    src = ["contract A {", "  function A() {}", "  function kill() {", "  }", "  function() payable {}", "}"]
    f.write_text(chr(10).join(src) + chr(10))
    rows = pd.regex_index(f)
    assert ("A", "constructor", 2, 2) in rows and ("A", "kill", 3, 4) in rows
    assert any(r[1] == "fallback" for r in rows)


def test_csv_is_byte_stable(tmp_path):
    rows = [("b.sol", "C", "f", 1, 2), ("a.sol", "C", "g", 3, 4)]
    p1, p2 = tmp_path / "1.csv", tmp_path / "2.csv"
    pd.write_csv(p1, ["file", "contract", "function", "start_line", "end_line"], rows)
    pd.write_csv(p2, ["file", "contract", "function", "start_line", "end_line"], rows[::-1])
    assert p1.read_bytes() == p2.read_bytes()
    assert b"\r" not in p1.read_bytes()
    assert p1.read_text().splitlines()[1].startswith("a.sol")
