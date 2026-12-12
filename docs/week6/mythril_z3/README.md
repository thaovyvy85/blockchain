# Why Mythril 0.24.8 no longer reports 5 `Collect` functions (X3, cause analysis)

Date: 12/12/2026 (Nguyên). Inputs: `results/findings.csv`, `results/status.csv`, SmartBugs-Curated `230e649`,
images `smartbugs/mythril:0.23.15` (`sha256:f56587d2…02f667`) and `smartbugs/mythril:0.24.8` (`sha256:c55b76c0…745a1a`),
the same digests as `tools/tool_versions.csv`.

## The flips

Reentrancy units detected by Mythril 0.23.15 but not by 0.24.8 (function level, Reentrancy detectors, same as `metrics.py`):

| Unit | Runs | Status 0.23.15 / 0.24.8 | Cause class |
|---|---|---|---|
| `0x7541b76c….sol` U_BANK.Collect | 1, 2, 3 | success / success | solver dependency (z3-solver 4.12.1 → 4.12.5) |
| `0x7b368c4e….sol` W_WALLET.Collect | 1, 2, 3 | success / success | solver dependency |
| `0x93c32845….sol` X_WALLET.Collect | 1, 2, 3 | success / success | solver dependency |
| `0xcead721e….sol` WALLET.Collect | 1, 2, 3 | success / success | solver dependency |
| `0xf015c356….sol` MY_BANK.Collect | 1, 2, 3 | success / success | solver dependency |
| `0x561eac93….sol` BANK_SAFE.Collect | 3 only | success / `other_error` (`DOCKER_SEGV`) | task failure on the run-3 machine |

Gained by 0.24.8 (runs 1–3): `reentrancy_bonus.sol` Reentrancy_bonus.getFirstWithdrawalBonus, cause class
**modelling change in Mythril 0.24.8** (see the last section).

The 5 lost files are the 5 copies of one honeypot template (`pragma ^0.4.25`, 84 lines, `Put(uint _unlockTime)`,
`Collect` guarded by `acc.balance>=MinSum && acc.balance>=_am && now>acc.unlockTime`, a `Log` contract). The other
`Collect` contracts of the dataset (different template) are still detected by 0.24.8. In SmartBugs both versions
finish these files normally (0.23.15 ≈ 1,000–1,100 s, 0.24.8 ≈ 1,700–2,060 s, below their 2,880 s / 3,240 s
limits), so the loss is not a timeout.

## Reproduction

`U_BANK` of `0x7541b76c….sol` compiled with solc 0.4.26 (solcjs from npm, `compile.js`), then
`myth analyze -f U_BANK.bin -o json --execution-timeout 900` in the SmartBugs images (`run.sh`, `runv.sh` swaps in
another Mythril release from PyPI, `runz.sh` swaps in another z3-solver wheel). Collect's external call is at
bytecode address 557; the issues at 557–579 are the SWC-107 findings that make the unit a true positive.
All 15 runs: `results.csv`.

| Mythril code | z3-solver | Collect found | Wall time |
|---|---|---|---|
| 0.23.15 (own image) | 4.12.1 | **yes** | 471 s |
| 0.24.8 (own image) | 4.12.5 | no | 905 s (limit) |
| 0.24.8, `--solver-timeout 10000` (0.23.15 default) | 4.12.5 | no | 816 s |
| 0.24.8, limit 2,700 s | 4.12.5 | no | 1,448 s (finished) |
| 0.24.8, `--disable-dependency-pruning` / `--disable-mutation-pruner` | 4.12.5 | no / no | 904 / 905 s |
| 0.23.20, 0.23.23, 0.23.25 (0.23.15 image) | 4.12.1 | yes, yes, yes | 481–626 s |
| 0.24.0 (0.24.8 image) | 4.12.5 | no | 909 s |
| **0.24.8 (own image)** | **4.12.1** | **yes** | 641 s |
| **0.23.15 (own image)** | **4.12.5** | **no** | 908 s |
| 0.24.8 | 4.12.2 / 4.12.3 / 4.12.4 | no / no / no | 909–910 s |

**Conclusion.** The loss follows the z3-solver version, not the Mythril version: Mythril 0.24.8 finds the
function with z3 4.12.1, and Mythril 0.23.15 loses it with z3 4.12.5. The change happens between z3 4.12.1 and
4.12.2. The Mythril maintainers pinned `z3-solver<4.12.2.0` in 0.23.23 (requirements of 0.23.23–0.24.5) and relaxed
it to `<=4.12.5.0` in 0.24.7; the `smartbugs/mythril:0.24.8` image ships z3 4.12.5, the 0.23.15 image z3 4.12.1.
The source diff 0.23.15 → 0.24.8 of `state_change_external_calls.py`, `external_calls.py`, the dependency and
mutation pruners is only type annotations. We did not find which z3 change causes it (with 4.12.2+ the call in
`Collect` is never reached in the second transaction, while the `now` check before it is).

Consequence for RQ2: the Mythril ΔRecall (−0.13) of run 1 is a tool-**environment** change, not a change in
Mythril's detection logic. With z3 4.12.1, 0.24.8 would keep these 5 units.

## The gained unit

`reentrancy_bonus.sol` (bytecode, limit 300 s): 0.23.15–0.24.7 report only SWC-107 "External call to user-supplied
address" (address 395); 0.24.8 also reports "State access after external call" (319, 328), with z3 4.12.1 and
4.12.5 alike. The only semantic change between 0.24.7 and 0.24.8 is in
`laser/ethereum/transaction/transaction_models.py`: a newly created contract starts with a symbolic balance
(`None`, "to allow for pre-existing ether") instead of 0. The contract has no payable function, so before 0.24.8
Mythril could not make it send ether, and the state-change-after-call check requires a value transfer.
