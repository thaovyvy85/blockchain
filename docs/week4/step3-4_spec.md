# Week 4 Report · Section 1.2 · Steps 3–4

## Step 3 · Batch execution with SmartBugs 2.2.0

| Item | Specification |
| --- | --- |
| Purpose | Run every tool version on every contract under identical settings and keep the raw output, run time and failure of each task. Without it there is no data for RQ1–RQ3, and the 2024 vs 2026 comparison (I1) would mix tool changes with setup changes. |
| Input | From Step 1: `data/contracts.csv` (file, category, solc_version, md5; 143 rows; file = path relative to `dataset/`), e.g. `reentrancy/simple_dao.sol, Reentrancy, 0.4.26, 3f2a…`, and the 143 `.sol` files of SmartBugs-Curated (commit 230e649). From Step 2: one SmartBugs tool folder per tool version and `tools/tool_versions.csv` (tool, version, smartbugs_id, image, digest), e.g. `slither, 0.9.3, slither-0.9.3, smartbugs/slither:0.9.3, sha256:…`. V = number of tool versions (5 without Aderyn, 6 with Aderyn). |
| Processing | See pseudo-code below. One task = (tool version × contract). Tasks per run = 143 × V. SmartBugs shuffles the tasks, runs P of them in parallel, each in its own container, and mounts into it the newest solc release that matches the file's pragma. |
| Parameters | Timeout = 3,600 s per task, as in [1]. Runs = 3 (run ids 1, 2, 3), as in [1]. Parallel tasks P = 4, the same for every tool version so that run times stay comparable. Memory limit = 4 GB per container (RAM / P on a 16 GB machine), so that 4 Mythril tasks cannot exhaust the machine. Result path `results/raw/${TOOL}/${RUNID}/${RELDIR}/${FILENAME}`: the category folder is kept because two different files share the name `0x627fa62c…839.sol` (one in reentrancy, one in unchecked_low_level_calls). |
| Libraries / tools | SmartBugs 2.2.0 (commit a2460036, 27 Oct 2026), Docker Engine [version], Python [3.10+]. Tool folders shipped with SmartBugs 2.2.0: `slither-0.11.6`, `mythril-0.23.15`, `mythril-0.24.8`, `smartcheck` (image has no version tag, so we pin its digest), `aderyn-0.6.8`. Not shipped: `slither-0.9.3`, added in our repository (`tools/slither-0.9.3/`, copied from SmartBugs' slither-0.10.0, with a Dockerfile that installs slither-analyzer 0.9.3). |
| Output | One folder per task, `results/raw/<tool-version>/<run>/<category>/<file>/`, holding: `smartbugs.json` (task log: filename, runid, result.start, result.duration, result.exit_code, solc, tool, docker, platform); `result.log` (tool console output); `result.tar` (raw tool output); `result.json` (parsed by SmartBugs with --json: findings, infos, errors, fails, parser). Example: `results/raw/mythril-0.23.15/1/reentrancy/simple_dao.sol/smartbugs.json`. Plus `results/raw/run_log.csv` (run, start, end, tools, files, timeout, processes) and `results/raw/env.json` (CPU, cores, RAM, OS, Docker version, SmartBugs commit). |
| Runs | Off-chain: `pipeline/run_smartbugs.sh` (first command of `make run`). |
| Correctness check | (1) Each run has exactly 143 × V task logs (715 for V = 5, 858 for V = 6); the script warns otherwise. (2) Every task folder has a `smartbugs.json` with a duration. (3) The `solc` field of each task equals `solc_version` in `contracts.csv`; Step 1 uses the same rule as SmartBugs (newest release matching the pragma). (4) The image digest of each task equals `tool_versions.csv`. (5) Smoke test before the full run: Slither 0.9.3 on `reentrancy/simple_dao.sol` must report a reentrancy detector in `withdraw`. |
| Errors & edge cases | Timeout: SmartBugs stops a container still running at 3,600 s; its exit code is recorded as null (fail DOCKER_TIMEOUT). Mythril: SmartBugs passes `--execution-timeout` to Mythril as a share of the task timeout, **80% (2,880 s) for `mythril-0.23.15` and 90% (3,240 s) for `mythril-0.24.8`** (read from the `do_solidity.sh` of each shipped tool folder), so Mythril usually stops itself and exits normally with partial results; Step 4 flags both with the lower threshold of 2,880 s. The 2026 version therefore has a 12.5% larger analysis budget than the 2024 one: a confound for I1, reported as such and not corrected (the shipped scripts are used unchanged). Out of memory: Docker kills the container (exit code 137, fail DOCKER_KILL_OOM). Tool crash or empty output: kept and labelled by Step 4. Machine or Docker crash mid-run: run the same command again; SmartBugs skips every task folder that already has a `smartbugs.json` (unless --overwrite), so only missing tasks run. |
| Est. run time | Measured in the pilot (16/11/2026; Intel Core i7-1355U, 12 threads, 7 GB RAM in WSL2, Docker 29.5.3; Slither 0.9.3 and 0.11.6 on the 31 Reentrancy files, 1 run): 2.94 s per task on average for Slither 0.9.3 (median 2.38 s, max 14.71 s) and 2.14 s for Slither 0.11.6 (median 1.98 s). Not yet measured on our machine, so estimated from [1]: Mythril 579.0 s, SmartCheck 112.7 s per contract. One run of the 6 versions ≈ 143 × (2.94 + 2.14 + 2 × 579.0 + 112.7 + ≈ 3 for Aderyn) s ≈ 50.8 h sequential (Mythril ≈ 90%), ≈ 12.7 h with P = 4 or ≈ 25.4 h with P = 2; 3 runs ≈ 38–76 h. Details in Section 2.4. |
| Improvement | I1 (both versions run on the same files, machine, solc, timeout and P); I3 (one command). |

**Pseudo-code (Step 3)**

```
1. T ← smartbugs_id column of tools/tool_versions.csv;  V ← |T|
2. copy repo tool folders (e.g. tools/slither-0.9.3) into SmartBugs; build missing images
3. N ← number of dataset files (143);  record CPU, RAM, OS, Docker, SmartBugs commit → env.json
4. smoke test: slither-0.9.3 on reentrancy/simple_dao.sol; assert a reentrancy finding in withdraw
5. for run in [1, 2, 3]:
6.     smartbugs -t T -f 'dataset:**/*.sol' --runid run --timeout 3600
                 --processes 4 --mem-limit 4g --json
                 --results 'results/raw/${TOOL}/${RUNID}/${RELDIR}/${FILENAME}'
7.     append (run, start, end, T, N, timeout, P) → run_log.csv
8.     assert count(smartbugs.json of run) = N × V   (else re-run: finished tasks are skipped)
```

## Step 4 · Parse & normalise

| Item | Specification |
| --- | --- |
| Purpose | Turn the different output formats of each tool and version into two common tables: what was found, and whether the task ran. Without it Steps 5–6 cannot compare tools, and a crash (no output) could be mistaken for a clean contract (no finding). |
| Input | The `results/raw/` tree from Step 3 (143 × V × 3 task folders, each with `smartbugs.json`, `result.json`, `result.log`). From Step 2: `tools/tool_versions.csv` (smartbugs_id → tool, version). From Step 1: `data/functions.csv` (file, contract, function, start_line, end_line); if it is missing, function ranges are read from the `.sol` file itself. |
| Processing | See pseudo-code below. Status from the exit code and the fails list that SmartBugs writes, first match wins: exit code null (DOCKER_TIMEOUT) → timeout; DOCKER_KILL_OOM → out_of_memory; a real solc error (e.g. "x.sol:12:3: ParserError: …") in errors, fails or log and no finding → compile_fail (solc warnings do not count); any other fail, including a tool crash, or `result.json` missing → other_error; otherwise success. A successful Mythril task with duration ≥ 2,880 s also gets `tool_timeout = yes`, so it can be counted as a timeout when we compare with [1]. Only findings from successful tasks are kept; files without them become FN in Step 6, as in [1]. Slither and Mythril report the function (Mythril as a signature, e.g. `withdraw(uint256)`, cut to `withdraw`); SmartCheck and Aderyn report only a line, so the innermost function containing it is looked up. |
| Parameters | Timeout 3,600 s (container) and Mythril's own limit of 2,880 s (80%, `mythril-0.23.15`) or 3,240 s (90%, `mythril-0.24.8`); `tool_timeout` uses 2,880 s for both. Compile-error patterns: solc `<file>.sol:<line>:<col>: XxxError:`, crytic-compile `InvalidCompilation`, Mythril `Solc experienced a fatal error`, `Compilation failed` [refine on the pilot logs]. Duplicate key: (tool, version, run, file, contract, function, line, detector). |
| Libraries / tools | Python [3.10+] standard library only (csv, json, re); `pipeline/parse_results.py`; SmartBugs 2.2.0 parsers produce `result.json` (`reparse` re-creates a missing one). |
| Output | `results/findings.csv`: tool, version, run, file, contract, function, line, detector, e.g. `slither, 0.9.3, 1, reentrancy/simple_dao.sol, SimpleDAO, withdraw, 16, reentrancy-eth`. `results/status.csv`: tool, version, run, file, status, time_s, exit_code, tool_timeout, crash (yes if result.log holds a Python traceback, Rust panic or segfault), fails, e.g. `slither, 0.11.6, 1, reentrancy/reentrancy_bonus.sol, other_error, 1.66, 1, no, yes, analysis unsuccessful…` (a real row from the pilot). `findings.csv` goes to Step 5; `status.csv` goes to Step 6. |
| Runs | Off-chain: `pipeline/parse_results.py` (second command of `make run`). |
| Correctness check | Unit tests in `tests/test_parse_results.py` (8 tests, pass): (1) task folders with exit code 0, null, 137, a compiler error, another fail and no `result.json` get success, timeout, out_of_memory, compile_fail, other_error, other_error; (2) findings of a timed-out task are dropped; (3) SmartCheck line 19 of `simple_dao.sol` → (SimpleDAO, withdraw), line 10 → `<none>`; Mythril `withdraw(uint256)` → `withdraw`; (4) exact duplicates removed and a second run gives byte-identical CSV files; (5) column names match what `metrics.py` reads; (6) a solc warning followed by a Slither crash (real pilot log, 16/11) gives other_error with crash = yes, while a real ParserError gives compile_fail. On the real dataset the line lookup places all 32 labelled Reentrancy lines inside a function. Pilot run (16/11/2026, Slither 0.9.3 and 0.11.6 on the 31 Reentrancy files, 1 run): 62 tasks, 62 status rows, none empty. At run time: `status.csv` has 143 × V rows per run, no empty status (the script warns if the counts differ). |
| Errors & edge cases | `result.json` missing or malformed: other_error, logged in the fails column. Line outside every function (state variable, contract header): function = `<none>`, which Step 6 always counts as FP. No line and no function: also `<none>`. Tool crash (observed in the pilot: Slither 0.11.6 raises AssertionError on the Solidity 0.4.x statement `(bool success, ) = recipient.call.value(x)("")` in 2 of 31 files): other_error with crash = yes, findings dropped, the file counts as FN. Same line reported by two detectors: both kept (only exact duplicates are removed). Slither reports a range of lines: the first line is kept. |
| Est. run time | Estimated under 2 min for 2,574 task folders (3 runs × 858 tasks); to be measured in the pilot. |
| Improvement | I3 (automatic, repeatable normalisation and status labels). |

**Pseudo-code (Step 4)**

```
1.  names ← tools/tool_versions.csv (smartbugs_id → tool, version);  F ← data/functions.csv
2.  for each smartbugs.json under results/raw/ (sorted):
3.      log ← smartbugs.json;  rep ← result.json (None if missing);  text ← result.log
4.      status ← timeout        if log.result.exit_code is null
                 out_of_memory  if "DOCKER_KILL_OOM" in rep.fails
                 other_error    if rep is None
                 compile_fail   if no finding and a real solc error in rep.errors, rep.fails or text
                 other_error    if rep.fails is not empty
                 success        otherwise                     (first match wins)
5.      tool_timeout ← (status = success and tool is Mythril and duration ≥ 2880)
6.      append (tool, version, run, file, status, time_s, exit_code, tool_timeout, crash, fails) → status
7.      if status = success:
8.          for f in rep.findings:
9.              fn ← f.function cut at "("  or  innermost function of F containing f.line  or  "<none>"
10.             append (tool, version, run, file, f.contract, fn, f.line, f.name) → findings
11. write status.csv; write findings.csv without exact duplicates (both sorted)
12. warn if the number of files differs between (tool, version, run) groups
```
