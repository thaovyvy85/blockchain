# Appendix · Pilot run results

Two pilots were run: (A) Slither 2024 vs 2026 on the Reentrancy files, (B) gas of `register` on Anvil. Neither is the registered run of Section 2.

## A. Slither 0.9.3 and 0.11.6 on the Reentrancy files

**What was run.** Slither 0.9.3 (version used in [1]) and Slither 0.11.6 (2026), on the 31 files of the Reentrancy category of SmartBugs-Curated (commit 230e649), 1 run, with our own pipeline (`pipeline/run_smartbugs.sh`, then `pipeline/parse_results.py`). This is a pilot, not the registered run of Section 2.

**When and where.** 16/11/2026. Intel Core i7-1355U (12 threads), 7 GB RAM available to WSL2 (Ubuntu), Docker 29.5.3, SmartBugs 2.2.0 (commit a2460036), timeout 3,600 s per task.

| | Slither 0.9.3 (2024) | Slither 0.11.6 (2026) |
| --- | --- | --- |
| Tasks | 31 | 31 |
| Analysed successfully | 31 (100%; Wilson 95% CI 0.890–1.000) | 29 (93.5%; Wilson 95% CI 0.793–0.982) |
| Failed | 0 | 2 (tool crash, `AssertionError`) |
| Time per task: mean (SD) | 2.94 s (2.22 s) | 2.14 s (0.50 s) |
| Time per task: median, min, max | 2.38 s, 2.01 s, 14.71 s | 1.98 s, 1.56 s, 3.57 s |
| Time in [1] (per contract, 788 files) | 16.6 s | – |

Table A1. Pilot run of Slither 0.9.3 and 0.11.6 on the 31 Reentrancy files.

**Observations**
- The pipeline works end to end on real SmartBugs output: 62 tasks were run and each received exactly one status in `results/status.csv`, as required by the correctness check of Step 4.
- Slither 0.11.6 crashed on `reentrancy_bonus.sol` and `reentrancy_cross_function.sol`, both of which use the Solidity 0.4.x call syntax `(bool success, ) = recipient.call.value(x)("")`. Slither 0.9.3 analysed both files. On legacy code the newer version is less robust, a first sign for H3.
- The first version of the parser labelled the two crashes as compile_fail, because the log also contained solc warnings. We corrected the rule: a real solc error is required for compile_fail, and a tool crash is labelled other_error with crash = yes. A regression test built from this log was added (`tests/test_parse_results.py`).
- Slither is about 6–8 times faster on our machine than the 16.6 s per contract reported in [1]. The measured SD is used in Section 2.4. Mythril, SmartCheck and Aderyn were not part of this pilot.

## B. Gas of `ResultRegistry.register` on Anvil

**What was run.** `scripts/pilot_gas.py`: compile `contracts/ResultRegistry.vy`, deploy it on a fresh Anvil chain from account 0 (owner), call `register(hash, label, uri)` 10 times for each of three label/URI lengths with a new SHA-256 hash each time, then try three calls that must be rejected. Gas is `gasUsed` from the transaction receipt. Raw data: `results/pilot/gas_register.csv`.

**When and where.** 18/11/2026, same machine as pilot A. Anvil 1.9.0, Vyper 0.4.3, web3.py 8.0.0, Python 3.14.4.

| Label / URI length (characters) | Calls | Gas: mean | Gas: min – max | Estimate from the EVM gas schedule | Measured / estimate |
| --- | --- | --- | --- | --- | --- |
| 10 / 20 (small) | 10 | 167,957 (166,247 without the first call) | 166,239 – 183,351 | 170,148 | 0.98 |
| 30 / 100 (typical, as written by Step 8) | 10 | 234,320 | 234,309 – 234,321 | 238,035 | 0.98 |
| 64 / 128 (maximum allowed) | 10 | 257,601 | 257,590 – 257,602 | 261,007 | 0.99 |
| Deployment | 1 | 341,817 | – | – | – |

Table A2. Gas of `register` on Anvil (pilot B).

| Rejected call | Expected | Observed |
| --- | --- | --- |
| Same hash registered twice | revert "already registered" | revert "already registered" |
| Hash = 0x00…00 | revert "empty hash" | revert "empty hash" |
| Caller is not the owner | revert "not owner" | revert "not owner" |

Table A3. Rejected calls (pilot B).

**Observations**
- Gas grows with the length of label and URI, because each 32 characters take one more storage slot (22,100 gas each). Within one size the spread is a few gas, since only the hash differs.
- The first registration costs 17,104 gas more: `count` goes from 0 to 1, which is a new slot (22,100) instead of an update (5,000).
- Measured gas is 98–99% of the estimate from the gas schedule, far inside the "less than 2 times the estimate" rule of the Week 4 requirements, so the storage layout has no hidden cost.
- After 30 registrations `count` = 30, `verify` returns true for a registered hash and false for an unknown one, and all three invalid calls revert with the expected message.
- These are local Anvil numbers. Latency on Anvil is not meaningful (blocks are mined instantly); it will be measured on Sepolia (T5-02).
