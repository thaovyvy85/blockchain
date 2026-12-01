# Week 5: fixes for the lecturer's feedback on the Week 4 report (20/11/2026)

Status on 21/11/2026. Nothing here is committed yet. "Draft" means the group still has to decide or review it.
The [Cao] item must be finished before M2 (26/11).

| # | Priority | Feedback | State | What exists in the repo |
|---|----------|----------|-------|-------------------------|
| 1 | Cao | Measurable on-chain improvement for I4 | Code done, **direction to be chosen** | `pipeline/config_hash.py`, `pipeline/merkle.py`, `contracts/MerkleRegistry.vy` and their tests |
| 2 | TB | label/uri only in the event; estimate, then measure both designs | Estimate and local pilot done, **Anvil measurement pending** | `contracts/ResultRegistryLite.vy`, `scripts/pilot_gas.py <contract>` |
| 3 | TB | Non-inferiority margin for H1b, H2b, H2c, or label them descriptive | Analysis done, **margin to be decided** | section 3 below |
| 4 | TB | Reconcile schedule with the final-report date and the machine split | **Blocked**: final-report date unknown | section 4 below |
| 5 | Thấp | Report at most 18 pages | Done in the revised report (main text = 18 pages) | `IS355_Week4_Project_Report_JojoSteelBallRun_rev21Nov.docx` / `.pdf` in this folder |

## 1. Measurable on-chain improvement for I4

Two independent improvements, both measured against the baseline "one `register` call per result file".

### 1a. Config-hash anchoring at M2 (hypothesis H9)

- `python pipeline/config_hash.py` builds a canonical JSON of tool versions with image digests, run parameters
  (timeout, runs, memory, parallelism, bootstrap B and seed, dataset commit) and the SHA-256 of the hypotheses file.
  It writes `results/final/config_m2.json` and prints the hash to register with label `IS355-config-m2`.
- `--check` exits 1 if the repository no longer matches the stored file, so anyone can see whether the run used the frozen configuration.
- Row order and CRLF/LF do not change the hash (tested).
- **H9**: the on-chain timestamp of the config hash is earlier than the timestamp of every result hash, and
  `--check` passes at the time of the registered run. Supported if both hold; rejected if either fails.
- Cost: one transaction (about 170k gas with the current contract). Needs Sepolia ETH, not yet requested.
- To do before the hash is final: update `docs/test-plan.md` (still has the old H0-H7 numbering), because the hash covers that file.

### 1b. One Merkle root instead of one hash per file (hypothesis H8)

- `pipeline/merkle.py`: leaves `sha256(0x00 || file_hash)`, inner nodes `sha256(0x01 || left || right)`, odd node promoted,
  commitment `sha256(0x02 || n || root)` so a proof cannot be replayed against a tree of another size.
  CLI: `root`, `proof`, `verify`. 43 tests.
- `contracts/MerkleRegistry.vy`: `register_root`, `verify_proof` (recomputes the path on-chain, depth at most 32), same owner-only,
  append-only model as `ResultRegistry`.
- Cross-check: the on-chain verifier agrees with the Python implementation on 644 proofs (n from 1 to 2,574), and
  rejects forged leaves and wrong `n`.
- **H8**: for the 2,574 task logs of the registered T1 run, registering one Merkle root costs at least 99% less total gas than
  registering each log, and any single log can be verified with a proof of ceil(log2 n) = 12 hashes.
- Estimate: one root is about 120-125k gas in total. Per-file registration is about 603M gas with the current contract
  and about 207M with the event-only contract.
- Trade-off to state in the report: the Merkle root proves a log existed and was not changed, but a reader needs the proof
  or the full log list to check one file; per-file registration lets anyone call `verify` directly.

### Scenarios (draft)

- **T1** (registered run): after the run, hash all 2,574 task logs, build the tree, register the root.
  Pass if the root is registered, the proof of 10 random logs verifies on-chain, and a modified log fails.
- **T5** (on-chain): register the config hash and the Merkle root on Anvil, then on Sepolia; record gas of each call;
  compare with per-file registration on the same inputs. Pass if H8 and H9 hold.
- **T4, harder cases to add**: (i) duplicate registration of a root, (ii) a proof with one sibling removed or added,
  (iii) a proof for index n (out of range), (iv) leaf presented as an inner node (domain separation),
  (v) a proof valid for n but checked with n+1, (vi) registration by a non-owner.

### Decision (21/11/2026, Vy): do **both** a and b

Recorded in `docs/test-plan.md`: hypotheses H8 and H9, hard T4 cases T4-09 to T4-15, scenarios T5-04 (two designs), T5-05 (Merkle root),
T5-06 (config hash). `make config-hash` and `make merkle` run the two new steps. The final registry design (storage vs event-only)
is chosen by a rule written before measuring (see H7 in the test plan).

## 2. label/uri only in the event

Written before measuring. Each stored string costs one length slot plus one slot per 32 characters, at 22,100 gas per new slot.

| Case (label, uri chars) | Current design (estimate) | Event-only (estimate) | Estimated saving |
|---|---|---|---|
| small (10, 20) | 170,152 | 82,444 | 51.5% |
| typical (30, 100) | 238,036 | 84,796 | 64.4% |
| max (64, 128) | 261,008 | 85,924 | 67.1% |

My encoder reproduces the 18/11 Anvil pilot within 5 gas for the current design (170,148 / 238,035 / 261,007).

Local pilot with py-evm (Titanoboa), calibrated against the Anvil pilot, not an Anvil measurement:
the saving is 53.9% to 69.0% depending on string length.

- `contracts/ResultRegistryLite.vy` keeps `submitter` and `timestamp` in storage; `label` and `uri` are only in the `ResultRegistered` log.
  `verify` and `get_record` behave as before, except that `get_record` no longer returns label and uri.
- Run the real measurement with `python scripts/pilot_gas.py contracts/ResultRegistryLite.vy` on Anvil; it writes
  `gas_register_ResultRegistryLite.csv` and `gas_env_ResultRegistryLite.txt` next to the existing files.
- **H7 (existing I4 gas hypothesis, revised wording)**: event-only saves at least 50% gas per call for typical strings, and the label and uri are still recoverable from the log. Compare the estimate above with the Anvil result and report the difference.

## 3. Non-inferiority margins (H1b, H2b, H2c)

The feedback accepts either a margin or the label "descriptive". The margin must be written before M2.

- Proposed form: H1b/H2b/H2c are supported if the lower end of the 95% paired-cluster-bootstrap interval of
  (new - reference) is above -delta; they are rejected otherwise; if the interval contains both -delta and 0 the result is "inconclusive".
- A margin of delta = 0.10 (10 percentage points) looks likely to reject H2b on pilot-like data: Slither 0.11.6 crashes on some files
  and loses 2 of the 31 Reentrancy units, which is already about 6.5 points of recall.
  With n = 31 units the interval is wide, so a narrow margin cannot be supported in either direction.
- Options: (1) delta = 0.15 and keep the three hypotheses as tests; (2) keep delta = 0.10 and mark H2b and H2c as descriptive
  because n = 31 cannot support them; (3) descriptive for all three. Recommendation: option 1 for H1b, descriptive for H2b and H2c,
  with the reason (31 units) stated in the report.
- Whatever is chosen goes into the config hash (section 1a) so it cannot be changed after the results are seen.

### Decision (21/11/2026, Vy): H1b non-inferiority with margin 0.15; H2b and H2c descriptive

Written into `docs/test-plan.md` and into `PARAMETERS["hypothesis_margins"]` of `pipeline/config_hash.py`, so it is frozen by the M2 hash.
Two things to state in the report:
- H1b is a deterministic coverage comparison with no sampling, so the margin is applied to ΔCoverage directly (0.15 of 45 types = up to 6 types lost), not to a bootstrap interval.
  The margin is generous for a quantity that is exactly known; the strict result "no type lost" is still reported as a descriptive line.
- The bootstrap rule in the proposal above applies to none of the three hypotheses after this decision.

## 4. Schedule and machine split

Done on 27/11 in the revised report (Table 5, Table 6, Gantt, R3): the final report is due **Fri 11/12/2026**. M2 28/11 (assumed not yet done), three T1 runs in
parallel 28/11-03/12 on Nhi (run 1), Trâm Anh (run 2) and Nguyên (run 3), cut-off Fri 04/12 12:00, M3 04/12, M4 10/12; Vy is the spare, Ý (Apple M4, ARM) does Anvil only.
Buffer is about 13% of the days, below the 20% target, which the report says. Original notes below, kept for reference.

Blocked until the group knows the **final-report date**. Needed to finish this item:

1. Final-report date and any deadline between M3 (17/12) and M4 (22/12).
2. Which machine runs which tool group (SmartBugs runs with 4 parallel tasks, Mythril with 2, 4 GB per container, 3 runs each).
3. Buffer for a rerun if one machine fails.

Once the date is known, redraw the Gantt chart in the report and add a "machine / run" column to the schedule table.

## 5. Shortening the report to 18 pages

Done on 21/11: the revised report counts 18 pages from Part A to Section 3 (template rule: cover, References and appendices excluded),
28 pages in total. It already includes the new H1b/H2b/H2c wording, H7-H9, T4-09 to T4-15, T5-04 to T5-06 and the feedback responses.
Moved to Appendix B: cards T1-01, T4-01, T6-01, the T3 table (Table 2) and Table 4b; step cards use 7.5 pt text.
Table 5 still has no final-report date or machine split (item 4). Original plan, kept for reference: To reach 18: move the long tables (tool list, test counts) to an appendix
only if the lecturer counts appendices outside the limit (ask), otherwise cut the duplicated hypothesis tables and shrink the Gantt figure.
Add sections 1 to 3 above (about 1.5 pages) after cutting, so the order is: cut first, add second, count pages in Word.

## Open items

- [ ] Group decides 1a / 1b / both
- [ ] Group decides the margin (section 3)
- [ ] Final-report date (section 4)
- [ ] Request Sepolia ETH
- [ ] Anvil measurement for `ResultRegistryLite` and `MerkleRegistry`
- [ ] Contract tests (`tests/test_registry_*.py`, Ý) for the two new contracts
- [ ] Update `docs/test-plan.md` to the new hypothesis numbering before M2
