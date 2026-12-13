# S2 / N5: on-chain part as a replication package

Owner: Ý. Status 13/12/2026: section drafted and every number checked against its source file; line list updated
to `main.tex` at commit 4eaa039; Zenodo bundle built and checked on 11/12, **deposit not yet made**.

New section: `docs/week6/paper/section_replication_package.tex` (about half a page, one `\section`).
Rules applied (from `research_questions.md` and the Week 6 sheet): the registry is not a research
question; no "pre-registered" claim rests on the chain; no Sepolia gas; the three failing tests are
specification deviations; H7 reclassified; Merkle is a cost description; data archived with a DOI.

## 1. Edits to `docs/week5/paper/main.tex` (state of commit 4eaa039)

Line numbers are those of the file at 4eaa039 (535 lines); check them against Overleaf before editing. Vy integrates them while cutting the paper to 8-12 pages.

| Where | Now | Change |
|---|---|---|
| Title (l. 46) | "... with Hash-Anchored Results on Sepolia" | drop the on-chain part of the title |
| Abstract (l. 60) | "we compare three Vyper registry designs on Anvil and Sepolia" ... "One Merkle root ... saves over 99% ...; on Sepolia a registration took a median of 11.2 s ... registered after the configuration hash" | replace by one sentence: "The hashes of the results and of the 2,574 task logs are anchored on Sepolia as part of the replication package." |
| Intro, RQ4 (l. 83) and the registry contribution (l. 90) | RQ4 on gas trade-offs; contribution "comparison of three Vyper registry designs" | remove RQ4; contribution becomes "a replication package with hash-anchored results (Sect. package)" |
| Related Work, "Difference" (l. 102) | "register the hypotheses before the runs, and anchor the hashes ..." | keep "hypotheses written before the runs (Git tag)", do not link it to the chain |
| Sect. 3.4 Smart Contract Design (l. 171-212) | four subsubsections, gas table `tab:variants` | delete; content is in the new section |
| Sect. 4.4 Blockchain Environment (l. 258-259) | Anvil and Sepolia set-up | delete |
| Sect. 4.5 Hypotheses (l. 264) | "its hash reached Sepolia on 1 December ... the on-chain timestamp supports only H9" | keep the freeze date and tag; drop the Sepolia sentence (now in the new section) |
| Results 5.x On-chain Cost and Latency, Functional and Security Tests, End-to-End (l. 454-478) | latency table, Sepolia gas, tests, T6 | delete; T6 summary is one sentence of the new section |
| Verdict table `tab:verdict`, rows H6-H9 (l. 501-504) | four rows "Supported" (still so at 4eaa039) | replace by the rows in Sect. 2 below, or move H6-H9 out of the table into the new section |
| Discussion "Is the Result Good?" (l. 510) | "Reference bound: ... 1,026,901 gas (49x) and 11.18 s"; "Trade-offs: one Merkle root ..."; "Conditional for the registry (H8 holds, H7 is Inconclusive ...)" | delete the Sepolia gas, the trade-off sentence and the registry self-rating |
| Threats, "Chain" (l. 513) | Sepolia gas 4.4x; latency transfer; owner key | keep one clause: "the registry proves integrity and time, not correctness; the owner key is a single point of trust" |
| Conclusion, "Chain" (l. 519) | latency 11 s, ResultRegistryLite on Sepolia, gas gap | delete; keep "a Step 10 that downloads the files from the archive" as future work |
| Code and Data Availability (l. 522-523) | repo URL and release tag | add the Zenodo DOI |
| Author Contributions (l. 525) | "Ý: contract design, T3/T4 tests, gas (T5-01, T5-04), Merkle root (T5-05)" | add "replication package (S2)" |

Inconsistency found in the current paper: the verdict table says H7 **Supported**, the Discussion says H7
is **Inconclusive**. The sheet (B1/B2/B5/N2) asks for Inconclusive.

## 2. Proposed verdict rows H6-H9

| H | Observed | Verdict |
|---|---|---|
| H6 | 45 tests (`results/logs/T3_T4_tests.xml`): 42 pass, 3 expected failures that are specification deviations (empty URI tested twice, `get_record` of an unknown hash; DEVIATIONS 8-9); T6 verify 11/11 in 4 runs | Supported |
| H7 | Anvil gas 1.6% (storage) and 5.0% (event-only) below the estimate; the design rule was not followed (event-only design not deployed, DEVIATIONS 17); Sepolia gas not reported (factor 4.4 unexplained, DEVIATIONS 16) | Inconclusive |
| H8 | 117,847 gas for one root against about 598 million for one stored registration per log; 10/10 proofs accepted, a log hash with one flipped bit rejected | Descriptive (cost) |
| H9 | configuration hash in block 12248648, result hashes from block 12270072; order of the two registrations only, not a proof of the freeze before the runs | Supported (order only) |

Changing H8 from a tested hypothesis to a description and H7 to Inconclusive after the runs is a deviation
from the Week 4 plan. Proposed row for `results/DEVIATIONS.md` once the paper uses these verdicts (row 22 is already taken by X3):

> 23 | 13/12 | H7, H8 verdicts and the on-chain RQ4 (Week 6) | H7, H8 as tested hypotheses; RQ4 on registry trade-offs | the registry is reported as part of the replication package; H7 Inconclusive (design rule not followed, Sepolia gas unexplained); H8 reported as a cost description; Sepolia gas removed from the paper | lecturer's feedback S2 and N5 on the Week 5 report | none on RQ-A to RQ-C; the measured values are unchanged and stay in `results/`

## 3. Zenodo deposit (needs a Zenodo account; do it only after the team agrees)

The repository is **private**, so a Zenodo deposit makes the code and logs public. The team must agree first.
The GitHub-Zenodo integration needs admin rights on `thaovyvy85/blockchain` (Vy), so the plan below uses a
manual upload.

Build and check the files (about 16 MB):

```bash
bash scripts/make_zenodo_bundle.sh v1.0-report .. ../zenodo-bundle
```

Checked on 11/12/2026: the script recomputes the Merkle commitment from the three tarballs and gets
`0x507ed727…b34d` (2,574 logs), equal to the value registered on Sepolia in block 12268880. So the
archived logs are exactly the logs anchored on-chain. Use the final tag of the Week 6 paper instead of
`v1.0-report` if the team creates one before the deposit.

Upload: zenodo.org → New upload → the four files plus `SHA256SUMS.txt` and `merkle_check.txt`.

| Field | Value |
|---|---|
| Resource type | Dataset |
| Title | Replication package: SAST tools for smart contracts, 2024 vs 2026 versions on SmartBugs-Curated |
| Creators | as in `CITATION.cff` (Tran, Pham, Nguyen, Do, Dang), affiliation University of Information Technology, VNU-HCM |
| Description | pipeline code and frozen configuration; 2,574 SmartBugs task logs (3 runs x 6 tool versions x 143 files); result files; SHA-256 manifest; the Merkle commitment of the logs and the result hashes registered on Sepolia (contracts 0x5093…0025 and 0xbf79…ADDD) |
| License | MIT for code (as in `LICENSE`); check the licence of SmartBugs-Curated before including any dataset file (the zip contains only our outputs, not the dataset) |
| Related identifier | "is supplement to" Li et al. 2024, DOI 10.1145/3660772 |
| Version | the git tag used |

After publishing: put the DOI in place of `\textbf{[DOI pending]}` in the new section and in Code and Data Availability.
Note: the URIs in `results/final/manifest.json` point to
`github.com/thaovyvy85/blockchain/releases/download/v1.0-report/...`, but no GitHub release exists (only the
tag) and the repository is private, so these links do not resolve. The paper should name the Zenodo DOI as
the place to download the files.
