# Week 4 Report · Section 2.6 · Test schedule from Week 5 to the defence, milestones M1–M4

## Assumptions

- **Weeks.** The Week 4 report is due on Thu 19/11/2026, so each project week below runs from Friday to Thursday: Week 5 = 20/11–26/11, Week 6 = 27/11–03/12, Week 7 = 04/12–10/12, Week 8 = 11/12–17/12, Week 9 = 18/12–24/12, Week 10 = 25/12–31/12. The defence date has not been announced yet: **[date to be confirmed by the lecturer]**.
- **Run counts** come from Section 2.4 (Table 3). They are not repeated here, only multiplied by the time per run.
- **Time per run** comes from the pilots on the group's machine (Intel Core i7-1355U, WSL2 with 10 GB RAM, Docker 29.5.3, SmartBugs 2.2.0), not from [1], wherever a pilot exists:
  - Slither 0.9.3, Slither 0.11.6, SmartCheck and Aderyn on all 143 files, 4 tasks in parallel: 572 tasks in **8 min 56 s** wall time (pilot 18/11/2026, 1 run).
  - Mythril 0.23.15 and 0.24.8 on the 31 Reentrancy files, 2 tasks in parallel: 62 tasks in **8 h 9 min** wall time, i.e. 0.132 h of wall time per task (pilot 18/11/2026, 1 run). Mean analysis time 691.8 s (0.23.15) and 971.8 s (0.24.8), both above the 579.0 s of [1] used in Section 2.4.
  - `register` on Anvil and Sepolia: gas from the Anvil pilot (18/11/2026); Sepolia confirmation time ≈ 15 s per transaction (estimate, one block ≈ 12 s plus sending; to be measured in T5-02).
- **Parallelism.** With 10 GB for WSL2 and 4 GB per container, Mythril runs with P = 2 and the other tools with P = 4 (Section 2.4; the choice is fixed at M2).
- **Owners** are a proposal for the group to confirm. The split follows who wrote the matching Week 4 section.

## Machine time of one registered T1 run (3 runs, 6 tool versions)

| Part | Calculation | Wall time |
| --- | --- | --- |
| Slither ×2, SmartCheck, Aderyn (P = 4) | 3 runs × 8 min 56 s | ≈ 0.45 h |
| Mythril 0.23.15 + 0.24.8 (P = 2) | 3 runs × 143 files × 2 versions × 0.132 h per task = 858 × 0.132 h | ≈ 113 h |
| Total, one T1 run | | **≈ 113 h ≈ 4.7 days** |
| With 20% buffer | 1.2 × 113 h | ≈ 136 h ≈ 5.7 days |

Table 6. Machine time of the registered run, from the pilots.

This is about 1.5 times the 76 h in Section 2.4, which used the 579.0 s per contract of [1]. The Mythril pilot covered only the Reentrancy files, so the true figure can be lower or higher. The schedule therefore uses the pilot-based 113 h and gives the run a full week (168 h). The worst case (every Mythril task stops at its limit, ≈ 122 h per run at P = 2) does not fit. If the first Mythril run is not finished within 48 h, we apply the fallback of the risk table (Section 2.7): reduce Mythril to 1 run and record the change.

T1-06 needs two full `make all` runs from a clean clone. To avoid paying 113 h three times, the registered T1 run is started with `make all` from a clean clone and counts as T1-06 run 1. T1-06 run 2 is repeated in Week 7, while the analysis of run 1 is done from the CSV files.

## Schedule

| Week | Dates | Task | Calculation | Duration | Owner | Depends on | Output |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 20/11–23/11 | Write the registry tests T3 (2 cases per external function) and T4 (T4-01…T4-07, Hypothesis ≥ 200 inputs) in `tests/test_registry_functional.py` and `tests/test_registry_security.py` | ≈ 20–25 cases × ≈ 20 min to write; running them on Anvil takes < 1 min | 2 person-days | Ý | `ResultRegistry.vy` (done, gas pilot 18/11) | Tests that pass on Anvil |
| 5 | 20/11–24/11 | T1-02: detector mapping of all 6 versions, two members independently, then reconcile | 6 versions; self-check Slither 0.9.3 = 43, Mythril 0.23.15 = 17, SmartCheck = 14 of 45 | 2 person-days each | Nguyên, Nhi | Detector lists in `tools/detectors/` | `tools/detector_map.csv` (committed), `results/final/coverage*.csv` |
| 5 | 20/11–26/11 | Request SepoliaETH from faucets | Target ≥ 0.21 SepoliaETH (10.5 M gas at 20 gwei, Section 2.4); ≥ 0.54 if T5-02 goes to 100 tx | 1–2 days of waiting (test plan §5) | Trâm Anh | – | Owner account funded; amount written in Section 2.4 |
| 5 | 23/11–24/11 | Dry run of Steps 1–10 on Anvil: 1 run of the 4 fast versions on 143 files + Mythril on 1 file, then Steps 4–10 | 8 min 56 s + ≈ 1.5 min (Mythril, 1 file, 2 versions) + Steps 4–10 in minutes | 1 day incl. fixing | Thảo Vy | T3 tests, detector map | Log of a complete pipeline run |
| **5** | **24/11** | **M1 Implementation done** | – | – | Thảo Vy | rows above | Pipeline and contract run end to end on Anvil; every T3 case passes; coverage self-check passes |
| 5 | 25/11 | **Aderyn decision** (T1-05, I2/E4): is Aderyn integrated in `run_smartbugs.sh` and parsed by `parse_results.py`? | Pilot 18/11: 125/143 = 87.4% success, above the 50% stop rule of H4 | 0.5 day | Nguyên | M1 | Keep I2/E4, or drop them and write the reason in the Limitations; RQ1–RQ3 are not affected |
| 5 | 25/11–26/11 | Freeze the configuration: image digests in `tools/tool_versions.csv`, versions checked against the upstream release pages, P and RAM per container, all **[CHỐT]** items of the test plan (bootstrap B, FP/FN sample size, success-rate tolerance, size of the T7-02 set) | – | 1 day | Thảo Vy | Aderyn decision | Git tag `m2-config-freeze` |
| **5** | **26/11** | **M2 Configuration frozen** | – | – | Thảo Vy | rows above | From here, only the scenarios and run counts of Section 2.4 are run; any change is recorded |
| 6 | 27/11–02/12 | Registered T1 run (Step 3), started with `make all` from a clean clone (= T1-06 run 1) | Table 6: ≈ 113 h | ≈ 4.7 days of machine time | Thảo Vy | M2 | `results/raw/` for 6 versions × 3 runs; `status.csv` with 143 × 6 × 3 = 2,574 tasks |
| 6 | 27/11–28/11 | T5-01 registered gas measurement on Anvil (can run on another member's machine) | 3 sizes × 10 calls; seconds per call | 0.5 day | Ý | M2 | `results/final/registry_log.csv` (gas rows) |
| 6 | 30/11 and 02/12 | T5-02 Sepolia latency, two time windows (e.g. morning and evening) | 30 tx = 2 × 15 tx × ≈ 15 s ≈ 8 min of sending, plus deployment | 2 × 0.5 day | Trâm Anh | M2, faucet ETH | Latency rows in `registry_log.csv`: median, p95, min, max |
| 6 | 03/12 | **Buffer** (T1 run overrun; rerun failed tasks) | 168 h slot vs 113 h estimate | 1 day | – | – | – |
| 7 | 04/12–06/12 | Steps 4–7 on the full raw results: T1-01 (baseline vs [1]), T1-04 (time, success rate), T1-05 (Aderyn, if kept) | Steps 4–7 take minutes; comparison with [1] and writing the explanations of deviations | 2 person-days | Nguyên | T1 run | `results/final/comparison.csv`, `efficiency.csv`, charts |
| 7 | 05/12–08/12 | T1-03 Reentrancy R/P/F1 with Wilson CI and paired bootstrap (B as frozen at M2), manual review of a sample of FP/FN; T2-01 with the 3 matching rules | Bootstrap: seconds to minutes; manual review ≈ 1 day | 3 person-days | Nhi | T1 run, `ground_truth.csv` | `reentrancy_metrics.csv`, `reentrancy_delta.csv`, ΔF1 per rule |
| 7 | 04/12–09/12 | T1-06 run 2: `make all` from a second clean clone | ≈ 113 h (Table 6) | ≈ 4.7 days of machine time | Thảo Vy | T1 run | Second set of results, then identical yes/no and time within ±10% |
| 7 | 08/12–09/12 | T6-01 end to end on Anvil, 3 runs on a fresh chain each time, reusing `results/raw` of T1 | 3 × (Steps 4–10 in minutes + ≈ 12 registrations) | 1.5 days | Trâm Anh | Steps 4–8 on full results | 3 × `verify_test.csv` with `correct` = true on every row |
| 7 | 10/12 | **Buffer** | – | 1 day | – | – | – |
| 8 | 11/12 | T6-02 end to end on Sepolia, 1 run | ≈ 12 files × 234,320 gas ≈ 2.8 M gas; ≈ 12 × 15 s ≈ 3 min + deployment | 0.5 day | Trâm Anh | T6-01 passed, faucet ETH | Contract address and tx hashes; `verify_test.csv` |
| 8 | 11/12–12/12 | Compare the two T1-06 runs; T7 only if there is time left (optional) | Python, minutes | 1 day | Thảo Vy | T1-06 run 2 | T1-06 result (H5) |
| 8 | 13/12–16/12 | **Buffer** (reruns of failed scenarios, faucet delay, late Mythril tasks) | – | 4 days | – | – | – |
| **8** | **17/12** | **M3 All runs done** | – | – | Thảo Vy | T1–T6 rows | T1–T6 done with the run counts of Section 2.4; raw CSV and logs for every scenario |
| 9 | 18/12–22/12 | Analysis: tables and charts for RQ1–RQ3, H0–H7 accepted or rejected, comparison with [1], limitations | – | 3 person-days | Nguyên, Nhi | M3 | Results and Discussion sections |
| **9** | **22/12** | **M4 Analysis done** | – | – | Thảo Vy | row above | Every hypothesis has a verdict and a number with its CI |
| 9 | 23/12–24/12 | Hash the final results (Step 8) and register them on Sepolia (Step 9); draft the final report | ≈ 12 registrations | 2 days | Trâm Anh, Thảo Vy | M4 | On-chain records of the final files; report draft |
| 10 | 25/12–31/12 | Final report, slides, demo (verify a result file on-chain), rehearsal; defence **[date TBC]** | – | 1 week | All | Report draft | Submitted report, slides, demo |

Table 7. Test schedule from Week 5 to the defence. Owners are proposed and must be confirmed by the group.

## Milestones

| Milestone | Date | Done when |
| --- | --- | --- |
| M1 Implementation | Tue 24/11 | Steps 1–10 run end to end on Anvil; every T3 case passes; coverage self-check 43/17/14 passes |
| M2 Configuration frozen | Thu 26/11 | Git tag `m2-config-freeze` with digests, P/RAM and every [CHỐT] item; Aderyn kept or dropped |
| M3 Runs done | Thu 17/12 | T1–T6 finished with the registered run counts; raw data saved |
| M4 Analysis done | Tue 22/12 | Every hypothesis H0–H7 has a verdict |

Table 8. Milestones.

## Buffer and load

- **Buffer.** From the start of Week 5 to M3 there are 28 days, of which 6 are pure buffer (03/12, 10/12, 13/12–16/12), i.e. 21%. In addition, each machine-time block has a slot of 168 h for an estimate of 113 h (49% margin).
- **No testing in the last week.** All registered runs end at M3 (17/12), two weeks before the end of the project. Weeks 9–10 contain only analysis, the final on-chain registration of the result files and the report.
- **Parallel work.** While the machine runs T1 (Week 6) and T1-06 run 2 (Week 7), the registry scenarios (T5, T6) run on Anvil or Sepolia, which need almost no CPU, and the analysis is done from CSV files. This keeps the machine-bound path at about 2 × 113 h.

## Gantt (optional)

```mermaid
gantt
    dateFormat  DD/MM/YYYY
    axisFormat  %d/%m
    section Week 5
    T3/T4 tests (Ý)                 :a1, 20/11/2026, 4d
    Detector mapping T1-02          :a2, 20/11/2026, 5d
    Faucet SepoliaETH               :a3, 20/11/2026, 7d
    Dry run Steps 1-10              :a4, 23/11/2026, 2d
    M1                              :milestone, m1, 24/11/2026, 0d
    Aderyn decision + config freeze :a5, 25/11/2026, 2d
    M2                              :milestone, m2, 26/11/2026, 0d
    section Machine
    T1 registered run (= T1-06 #1)  :b1, 27/11/2026, 6d
    Buffer                          :crit, 03/12/2026, 1d
    T1-06 run 2                     :b2, 04/12/2026, 6d
    section Registry
    T5-01 gas                       :c1, 27/11/2026, 2d
    T5-02 Sepolia latency           :c2, 30/11/2026, 3d
    T6-01 Anvil x3                  :c3, 08/12/2026, 2d
    T6-02 Sepolia                   :c4, 11/12/2026, 1d
    section Analysis
    T1-01 / T1-04 / T1-05           :d1, 04/12/2026, 3d
    T1-03 / T2-01                   :d2, 05/12/2026, 4d
    Buffer                          :crit, 13/12/2026, 4d
    M3                              :milestone, m3, 17/12/2026, 0d
    RQ analysis                     :d3, 18/12/2026, 5d
    M4                              :milestone, m4, 22/12/2026, 0d
    Final report, slides, demo      :d4, 23/12/2026, 9d
```
