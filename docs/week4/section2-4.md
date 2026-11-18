# Week 4 Report · Section 2.4 · Number of runs and justification

## Unit of repetition and number of runs

| Scenario | Unit of repetition | Runs | Why this number | Reported as |
| --- | --- | --- | --- | --- |
| T1-01 Baseline 2024 vs [1] (H0) | one run of one 2024 tool version over all 143 files (= 143 tasks) | 3 runs × 3 versions = 1,287 tasks | Same number of runs as [1], so the success rate and time can be compared with the paper. Coverage does not depend on runs. | Coverage (exact); success rate with Wilson 95% CI; mean time per contract ± SD over the 3 runs; deviation from [1] against the tolerance |
| T1-02 Coverage 2024 vs 2026 (H1) | the detector mapping of one tool version | 1 per version | Deterministic: the same detector list always gives the same types | Types supported of 45; Δ types; list of gained and lost types |
| T1-03 Reentrancy R/P/F1 (H2) | one labelled function (31 units, 32 labels) under the findings of run r1 | 1 (+ r2, r3 as a stability check) | Static analysers are deterministic; the uncertainty comes from having only 31 units, not from repeated runs | TP, FP, FN; Recall and Precision with Wilson 95% CI; ΔF1 with paired cluster bootstrap 95% CI (B = 10,000, seed 355) |
| T1-04 Time and success rate (H3) | one task = one tool version × one file | 143 files × 6 versions × 3 runs = 2,574 tasks | Files give the sample size for the mean time (n = 143); 3 runs measure run-to-run variation | Success / timeout / compile_fail / other_error rates with Wilson 95% CI; mean and median time per contract; t-CI over the 3 runs |
| T1-05 Aderyn (H4, optional) | one task, as T1-04 | 143 × 3 | Same design as the other tools so that they can be compared | Success rate; time per contract |
| T1-06 Reproducibility (H5) | one full `make all` run from a clean clone | 2 | Two independent runs are the minimum to show identical outputs | Identical coverage, TP/FP/FN, R/P/F1 (yes/no); time within ±10% |
| T2-01 Matching rule | one matching rule (function, line, Reentrancy-only detectors) | 3 rules on the same findings | Deterministic; checks that the H2 conclusion does not depend on the rule | ΔF1 per rule; "robust" only if all three agree in sign |
| T3 Functional | one test case | 1 per case (deterministic) | Gas and state are deterministic on Anvil | Pass / fail |
| T4 Security | one case; one random input for the property test | 1 per case + ≥ 200 Hypothesis inputs | Property tests find boundary inputs we did not think of | Pass / fail; number of examples |
| T5-01 Gas (Anvil) | one `register` call | 3 label/URI sizes × 10 calls with different hashes | Gas is deterministic for the same input; differences come from input size and new vs written slots | Mean, min, max gas per configuration vs the EVM estimate |
| T5-02 Latency (Sepolia) | one transaction | 30, in ≥ 2 time windows (≈ 100 if a conclusion depends on p95) | Latency is right-skewed; 30 samples give a stable median, but p95 rests on the 2–3 largest values | Median, p95, min, max |
| T6-01 / T6-02 End-to-end | one full pipeline run on a fresh environment | 3 on Anvil + 1 on Sepolia | Detects dependence on old state; Sepolia once because of the ETH budget | Pass / fail per run; on-chain records = files in `manifest.json` |

Table 3. Number of runs per scenario.

## Justification

**Pilot used for the estimates.** On 16/11/2026 we ran Slither 0.9.3 and Slither 0.11.6 on the 31 Reentrancy files of SmartBugs-Curated, 1 run, with SmartBugs 2.2.0 (commit a2460036) on an Intel Core i7-1355U (12 threads) under WSL2 with 7 GB RAM and Docker 29.5.3. Measured time per task: Slither 0.9.3 mean 2.94 s (SD 2.22 s, median 2.38 s, max 14.71 s on `spank_chain_payment.sol`); Slither 0.11.6 mean 2.14 s (SD 0.50 s, median 1.98 s). Slither 0.9.3 analysed 31/31 files; Slither 0.11.6 analysed 29/31 and crashed on two files with Solidity 0.4.x syntax. Mythril, SmartCheck and Aderyn have not been timed on this machine yet, so their figures below come from [1] and are labelled as estimates.

**Time per contract (H0, H3).** With the 95% CI of a mean, x̄ ± t(0.975; n−1) · s/√n, and the pilot SD of Slither 0.9.3 (s = 2.22 s): on the 31 pilot files the half-width is 2.042 × 2.22 / √31 ≈ 0.81 s; on all 143 files it is ≈ 1.977 × 2.22 / √143 ≈ 0.37 s. This is far smaller than the gap we need to see. The E0 tolerance accepts our mean if it lies within 0.5×–2× of the 16.6 s in [1], but on our machine Slither is already about 6–8 times faster than in [1] (2.94 s and 2.14 s vs 16.6 s). We therefore expect H0 to fail on Slither time, while still holding on coverage and success rate. A faster machine and the smaller files of the Reentrancy folder are the likely causes. We will report this deviation and not adjust the tolerance. For the 2024 vs 2026 time difference, the pilot gives a paired SD of s_d = 1.99 s per file. With n ≈ (2.8 · s_d / Δ)², 143 paired files detect a difference of Δ = 2.8 × 1.99 / √143 ≈ 0.47 s. Three runs are not used to detect differences: they check stability. With n = 3, t(0.975; 2) = 4.303, so the run-to-run CI is only informative if the SD between runs is small. H5 therefore asks for time within ±10%, not for equal times.

**Success rate (H0, H3).** The unit is the file, so the sample is 143 per run. If a tool succeeds on every file, the Wilson 95% CI is 0.974–1.000. If it succeeds on 134/143 (the pilot rate of Slither 0.11.6, 93.5%), the CI is 0.885–0.967. The two intervals do not overlap, so a change of this size would be detected on 143 files. It was not detectable in the pilot alone (31/31 → 0.890–1.000 vs 29/31 → 0.793–0.982). The ±10 pp tolerance against [1] (97.34 / 74.87 / 100%) is wider than these half-widths, so sampling error alone should not reject H0.

**Recall, Precision and F1 (H2).** There are only 31 labelled units, and more runs cannot increase this number. With Recall around 0.85 (27/31), the Wilson 95% CI is 0.711–0.949, a half-width of about 0.12. Two independent intervals would therefore have to be about 0.25 apart before they stop overlapping. We use a paired test instead: both versions are scored on the same 31 units, so only the units on which they disagree add variance. If the versions disagree on q of the units, s_d ≈ √q. The smallest difference the paired design detects is Δ = 2.8 · s_d / √31: ≈ 0.16 for q = 10% and ≈ 0.22 for q = 20%. ΔF1 uses a paired cluster bootstrap over files (B = 10,000 resamples, as implemented in `metrics.py`) because F1 has no closed-form CI. Differences smaller than about 0.15 will be reported as "no clear change", not as evidence of no change.

## Compute time and Sepolia budget

| Item | Calculation | Total |
| --- | --- | --- |
| Slither, 2 versions (measured in pilot) | 143 × (2.94 + 2.14) s | ≈ 0.2 h per run |
| SmartCheck (estimate from [1]) | 143 × 112.7 s | ≈ 4.5 h per run |
| Mythril, 2 versions (estimate from [1]) | 143 × 579.0 s × 2 | ≈ 46.0 h per run |
| Aderyn (estimate, assumed close to Slither) | 143 × 3 s | ≈ 0.1 h per run |
| One run, all 6 versions | sum of the above | ≈ 50.8 h sequential |
| T1 full experiment, 3 runs | 3 × 50.8 h; divided by parallel tasks P | ≈ 152 h sequential; ≈ 38 h with P = 4; ≈ 76 h with P = 2 |
| Worst case Mythril | every task stops at its own limit (2,880 s for 0.23.15, 3,240 s for 0.24.8) | 143 × 6,120 s ≈ 243 h per run sequential |
| Gas per `register` (estimated from the EVM gas schedule, then measured on Anvil in the pilot of 18/11/2026) | Estimate: 21,000 base + 22,100 per new slot (submitter, timestamp, label length + data, uri length + data) + count update + 2 cold reads + calldata + event + execution. Measured (10 calls per size): 166,247 gas for a 10/20-character label/URI, 234,320 for 30/100 (the size written by Step 8), 257,601 for the maximum 64/128; the first call ever costs 17,104 more (count 0 → 1). Measured / estimated = 0.98 in every configuration, so the storage layout behaves as designed | ≈ 234,000 gas per typical registration; deployment 341,817 gas |
| Sepolia gas | (T5-02: 30 + T6-02: ≈ 12 files) × 234,320 + 2 deployments × 341,817 | ≈ 10.5 M gas, ≈ 12 M with margin |
| Sepolia ETH | 10.5 M gas × 2 gwei (typical) / × 20 gwei (congested) | ≈ 0.021 / 0.21 SepoliaETH; ≈ 0.054 / 0.54 if T5-02 is raised to 100 transactions |
| Faucet ETH available | [amount the group has obtained] | [ … SepoliaETH] |

Mythril accounts for about 90% of the machine time. The pilot machine gives WSL2 7 GB of RAM, which cannot hold P = 4 containers with a 4 GB limit each. Before milestone M2 we will either raise the WSL2 memory limit, or run with P = 2 and a 3 GB limit per container, and record the choice. With P = 2 the full experiment needs about 76 h of machine time, run overnight across about four nights, with the 20% buffer of the schedule on top.
