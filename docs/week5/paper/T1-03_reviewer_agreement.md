# T1-03 · Agreement between the two FP/FN reviewers

Items: the 10 FP/FN items chosen by Nhi (`T1-03_second_reviewer_items.csv`). Reviewer 2 (Nguyên) judged them from the source code (SmartBugs-Curated 230e649) without seeing Nhi's verdicts; verdicts committed in 8213700 before Nhi's file was opened.

| Item | Nhi | Nguyên | Agree |
|---|---|---|---|
| R01 | true FP | true FP | yes |
| R02 | true FP | true FP | yes |
| R03 | true FP | true FP | yes |
| R04 | missing label | missing label (real reentrancy) | yes |
| R05 | true FP | true FP | yes |
| R06 | unclear | true FP | **no** |
| R07 | true FP | true FP | yes |
| R08 | true FP | true FP | yes |
| R09 | true FP | true FP | yes |
| R10 | crash | true FN caused by tool crash | yes |

**Observed agreement: 9/10 = 90%.** Cohen's κ = 0.76 (categories: true FP, missing label, unclear, crash; p_o = 0.90, p_e = 0.58).

Disagreement R06 (`access_control/parity_wallet_bug_1.sol`, `WalletLibrary.confirm`): both reviewers see the same facts (call to an owner-approved target before `delete m_txs[_h]`, function guarded by `onlymanyowners`). Nhi kept it "unclear" because the owners could approve a malicious target; Nguyên counted it as a true FP because exploitation needs the owners themselves. Proposal: resolve as "true FP under the trusted-owner assumption" and state that assumption in the error analysis.
