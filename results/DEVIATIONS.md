# Deviations from the registered Week 4 plan

Every change after milestone M2 (configuration frozen) gets one row, written on the day it happens. Changes are
allowed; unrecorded changes are not. M2 = tag `m2-config-freeze` (commit `ad5fd58`, 27/11/2026).

| # | Date | Scenario / item | Registered in Week 4 | What we did instead | Why | Effect on conclusions |
|---|------|-----------------|----------------------|---------------------|-----|-----------------------|
| 1 | 27/11 | M2 (configuration freeze) | Thu 26/11 | Fri 27/11 | the group started the freeze one day late | none: the configuration hash was registered before any run started |
| 2 | 27/11 | T1 schedule | M3 on 17/12, M4 on 22/12; one machine, about 113 h | three runs in parallel on three machines (run 1 Nhi, run 2 Trâm Anh, run 3 Nguyên); cut-off 01/12 20:00 | the Week 5 results report is due on 04/12/2026 at 20:00 | time of a run is measured on one machine per run; stability across runs also contains machine differences (speed factor from a Slither 0.9.3 calibration on 31 files) |
| 3 | 27/11 | T1-06 (reproducibility) | a second full run from a clean clone, repeated in Week 7 | runs 2 and 3 start from clean clones on two other machines | same as above | H5 is judged on runs 1-3 |
| 4 | 27/11 | T7-01 (robustness, optional) | optional | not done | no time before the deadline | none (optional scenario) |
| 5 | 27/11 | T7-02 (Aderyn on recent Solidity, optional) | set fixed at M2 | optional; set pinned and hashed before the T7-02 run, at the latest 04/12; dropped if not pinned | selecting self-contained Solidity >= 0.8 files takes time | Aderyn is evaluated on SmartBugs-Curated only if T7-02 is dropped |
| 6 | 27/11 | Hypothesis margins | H1b/H2b/H2c without margin | H1b non-inferiority with margin 0.15 on coverage; H2b and H2c descriptive | lecturer's feedback of 20/11 | recorded before M2 and inside the configuration hash |
| 7 | 30/11 | T1 run 2, mythril-0.23.15, `reentrancy/spank_chain_payment.sol` | each task stopped at the 3,600 s timeout | the task was recorded with 5,206.8 s (about 1,607 s over the limit; every other task of runs 1 and 2 stayed below 3,612 s) | cause not confirmed: the machine did not sleep according to the run owner; most likely SmartBugs or Docker hung while stopping the container after the timeout (no log to confirm) | none: the task is a timeout in run 1 and in run 2 for both Mythril versions, timeouts are not used in `avg_time_s`, and RQ2 uses run 1 |
| 8 | 01/12 | T3 error messages (`ResultRegistry`, `ResultRegistryLite`, `MerkleRegistry`) | "Only owner", "Already registered", "Empty hash" (names marked as proposals, to be fixed when the contract is written) | the contracts use "not owner", "already registered", "empty hash"; tests check these exact strings | the spec's own note says names and messages are finalised with the contract; contracts were not changed after deployment for T5-02 on Sepolia | none: same checks, only the message text differs |
| 9 | 01/12 | T3 / T4-03 missing reverts (`ResultRegistry`) | empty URI must revert "Empty URI"; `get_record` of an unregistered hash must revert "Not registered" | not implemented; the tests for these two cases are marked as expected failures (strict xfail) and stay in the suite | the deployed `ResultRegistry` on Sepolia (T5-02, contract `0xbf79Fba7…`) must match the source in the repo; changing it before T5-01 and T5-04 would need new measurements | minor: no effect on RQ1–RQ3 or H6–H9; three test cases (two behaviours, the empty URI is checked in both T3 and T4-03) are marked as expected failures |

Add a row here as soon as a registered number of runs, tool version, timeout, parameter or scenario changes (for
example a Mythril run that does not finish before the cut-off, fewer Sepolia transactions because of faucet limits,
or a design chosen by the rule of H7).
