"""Unit tests for Step 4 (pipeline/parse_results.py). Run: pytest tests/test_parse_results.py"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import parse_results as pr  # noqa: E402

SIMPLE_DAO = """/*
 * @source: http://blockchain.unica.it/projects/ethereum-survey/attacks.html#simpledao
 * @author: -
 * @vulnerable_at_lines: 19
 */

pragma solidity ^0.4.2;

contract SimpleDAO {
  mapping (address => uint) public credit;

  function donate(address to) payable {
    credit[to] += msg.value;
  }

  function withdraw(uint amount) {
    if (credit[msg.sender]>= amount) {
      // <yes> <report> REENTRANCY
      bool res = msg.sender.call.value(amount)();
      credit[msg.sender]-=amount;
    }
  }

  function queryCredit(address to) returns (uint){
    return credit[to];
  }
}
"""


def make_task(raw, tool_id, run, relfn, duration, exit_code, findings=None,
              fails=(), errors=(), log_text="", with_result=True):
    d = raw / tool_id / str(run) / relfn
    d.mkdir(parents=True)
    json.dump({"filename": relfn, "runid": str(run),
               "result": {"start": 0, "duration": duration, "exit_code": exit_code},
               "solc": "0.4.26", "tool": {"id": tool_id, "mode": "solidity"}},
              open(d / "smartbugs.json", "w"))
    if with_result:
        json.dump({"findings": findings or [], "infos": [], "errors": list(errors),
                   "fails": list(fails), "parser": {}}, open(d / "result.json", "w"))
    (d / "result.log").write_text(log_text)
    return d


def setup(tmp_path):
    dataset = tmp_path / "dataset"
    (dataset / "reentrancy").mkdir(parents=True)
    (dataset / "reentrancy" / "simple_dao.sol").write_text(SIMPLE_DAO)
    raw = tmp_path / "raw"
    return dataset, raw


def run_main(tmp_path, dataset, raw):
    out_f, out_s = tmp_path / "findings.csv", tmp_path / "status.csv"
    pr.main(raw_dir=raw, out_findings=out_f, out_status=out_s,
            tool_versions=tmp_path / "none.csv", functions_csv=tmp_path / "none.csv", dataset=dataset)
    read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
    return read(out_s), read(out_f), out_f, out_s


def test_status_labels(tmp_path):
    dataset, raw = setup(tmp_path)
    f = "reentrancy/simple_dao.sol"
    make_task(raw, "slither-0.9.3", 1, f, 3.0, 0, [{"name": "reentrancy-eth", "function": "withdraw",
                                                     "contract": "SimpleDAO", "line": 16}])
    make_task(raw, "mythril-0.23.15", 1, f, 3600.0, None, fails=["DOCKER_TIMEOUT"])
    make_task(raw, "slither-0.11.6", 1, f, 50.0, 137, fails=["DOCKER_KILL_OOM"])
    make_task(raw, "smartcheck", 1, f, 2.0, 1, errors=["Solc experienced a fatal error"])
    make_task(raw, "aderyn-0.6.8", 1, f, 1.0, 1, fails=["aderyn crashed: boom"])
    make_task(raw, "mythril-0.24.8", 1, f, 5.0, 0, with_result=False)
    status, _, _, _ = run_main(tmp_path, dataset, raw)
    got = {(s["tool"], s["version"]): s["status"] for s in status}
    assert got[("slither", "0.9.3")] == "success"
    assert got[("mythril", "0.23.15")] == "timeout"
    assert got[("slither", "0.11.6")] == "out_of_memory"
    assert got[("smartcheck", "")] == "compile_fail"
    assert got[("aderyn", "0.6.8")] == "other_error"
    assert got[("mythril", "0.24.8")] == "other_error"
    assert all(s["status"] for s in status)


def test_tool_unsupported_input_in_errors_is_other_error(tmp_path):
    # Aderyn on Solidity 0.4.x: SmartBugs puts the message in `errors` (not `fails`), exit code 1,
    # no findings. It must not count as a successful scan (pilot 18/11: 18 of 143 files).
    dataset, raw = setup(tmp_path)
    make_task(raw, "aderyn-0.6.8", 1, "reentrancy/simple_dao.sol", 1.0, 1,
              errors=["EXIT_CODE_1", "unsupported AST: data did not match any variant of untagged enum BlockOrStatement"])
    make_task(raw, "aderyn-0.6.8", 1, "reentrancy/etherbank.sol", 1.0, 1,
              errors=["EXIT_CODE_1", "solc too old for aderyn (does not support --allow-paths)"])
    make_task(raw, "mythril-0.24.8", 1, "reentrancy/simple_dao.sol", 5.0, 1,       # exit 1 with findings is normal
              findings=[{"name": "State access after external call (SWC 107)", "function": "withdraw",
                         "contract": "SimpleDAO", "line": 20}], errors=["EXIT_CODE_1"])
    status, findings, _, _ = run_main(tmp_path, dataset, raw)
    got = {(s["tool"], s["file"]): s["status"] for s in status}
    assert got[("aderyn", "reentrancy/simple_dao.sol")] == "other_error"
    assert got[("aderyn", "reentrancy/etherbank.sol")] == "other_error"
    assert got[("mythril", "reentrancy/simple_dao.sol")] == "success"


def test_findings_only_from_success_and_function_lookup(tmp_path):
    dataset, raw = setup(tmp_path)
    f = "reentrancy/simple_dao.sol"
    # SmartCheck/Aderyn give only a line: line 19 must map to withdraw, line 10 to <none>
    make_task(raw, "smartcheck", 1, f, 2.0, 0, [{"name": "SOLIDITY_CALL_WITHOUT_DATA", "line": 19},
                                                {"name": "SOLIDITY_VISIBILITY", "line": 10}])
    # Mythril gives a signature
    make_task(raw, "mythril-0.23.15", 1, f, 40.0, 0, [{"name": "State access after external call (SWC 107)",
                                                       "function": "withdraw(uint256)", "contract": "SimpleDAO",
                                                       "line": 20}])
    # findings of a failed task must be dropped
    make_task(raw, "slither-0.9.3", 1, f, 3600.0, None, [{"name": "reentrancy-eth", "function": "withdraw",
                                                         "line": 16}], fails=["DOCKER_TIMEOUT"])
    _, findings, _, _ = run_main(tmp_path, dataset, raw)
    rows = {(r["tool"], r["line"]): (r["contract"], r["function"]) for r in findings}
    assert rows[("smartcheck", "19")] == ("SimpleDAO", "withdraw")
    assert rows[("smartcheck", "10")] == ("SimpleDAO", "<none>")
    assert rows[("mythril", "20")] == ("SimpleDAO", "withdraw")
    assert not [r for r in findings if r["tool"] == "slither"]


def test_duplicates_removed_and_idempotent(tmp_path):
    dataset, raw = setup(tmp_path)
    f = "reentrancy/simple_dao.sol"
    dup = {"name": "reentrancy-eth", "function": "withdraw", "contract": "SimpleDAO", "line": 16}
    make_task(raw, "slither-0.9.3", 1, f, 3.0, 0, [dup, dup, dict(dup, name="low-level-calls")])
    _, findings, out_f, out_s = run_main(tmp_path, dataset, raw)
    assert len(findings) == 2
    first = out_f.read_bytes() + out_s.read_bytes()
    run_main(tmp_path, dataset, raw)
    assert out_f.read_bytes() + out_s.read_bytes() == first


def test_schema_matches_metrics(tmp_path):
    """Columns that pipeline/metrics.py reads must exist."""
    dataset, raw = setup(tmp_path)
    make_task(raw, "slither-0.9.3", 1, "reentrancy/simple_dao.sol", 3.0, 0, [])
    _, _, out_f, out_s = run_main(tmp_path, dataset, raw)
    s_cols = open(out_s).readline().strip().split(",")
    f_cols = open(out_f).readline().strip().split(",")
    assert {"tool", "version", "run", "file", "status", "time_s"} <= set(s_cols)
    assert f_cols == ["tool", "version", "run", "file", "contract", "function", "line", "detector"]


def test_mythril_tool_timeout_flag(tmp_path):
    dataset, raw = setup(tmp_path)
    make_task(raw, "mythril-0.23.15", 1, "reentrancy/simple_dao.sol", 2900.0, 0, [])
    status, _, _, _ = run_main(tmp_path, dataset, raw)
    assert status[0]["status"] == "success" and status[0]["tool_timeout"] == "yes"


def test_split_tool_id():
    assert pr.split_tool_id("slither-0.9.3", {}) == ("slither", "0.9.3")
    assert pr.split_tool_id("mythril-0.24.8", {}) == ("mythril", "0.24.8")
    assert pr.split_tool_id("smartcheck", {"smartcheck": ("smartcheck", "2.0")}) == ("smartcheck", "2.0")


SLITHER_CRASH_LOG = """  File "/usr/local/lib/python3.13/site-packages/slither/visitors/slithir/expression_to_slithir.py", line 213, in _post_assignement_operation
    assert isinstance(right, TupleVariable)
AssertionError
'solc /sb/reentrancy_bonus.sol --combined-json abi,ast,bin running
Compilation warnings/errors on /sb/reentrancy_bonus.sol:
/sb/reentrancy_bonus.sol:19:9: Warning: Different number of components on the left hand side (2) than on the right hand side (1).
"""


def test_solc_warning_plus_crash_is_other_error_not_compile_fail(tmp_path):
    """Real pilot case 16/11: Slither 0.11.6 crashed (AssertionError) after solc compiled with a warning."""
    dataset, raw = setup(tmp_path)
    make_task(raw, "slither-0.11.6", 1, "reentrancy/simple_dao.sol", 1.66, 1,
              fails=["analysis unsuccessful, check output.json",
                     "error parsing results: file could not be opened successfully:\n  x"],
              log_text="Traceback (most recent call last):\n" + SLITHER_CRASH_LOG)
    status, _, _, _ = run_main(tmp_path, dataset, raw)
    assert status[0]["status"] == "other_error"
    assert status[0]["crash"] == "yes"
    assert "\n" not in status[0]["fails"]


def test_real_solc_error_is_compile_fail(tmp_path):
    dataset, raw = setup(tmp_path)
    make_task(raw, "slither-0.11.6", 1, "reentrancy/simple_dao.sol", 1.0, 1,
              fails=["analysis unsuccessful, check output.json"],
              log_text="/sb/simple_dao.sol:12:3: ParserError: Expected token Semicolon got 'Identifier'\n")
    status, _, _, _ = run_main(tmp_path, dataset, raw)
    assert status[0]["status"] == "compile_fail" and status[0]["crash"] == "no"
