# IS355 Blockchain Project — Handoff (as of 16/11/2026)

Paste this whole file into a new chat as context. Attach the 4 paper PDFs + the two templates if the new chat needs to verify numbers.

---

## 0. TL;DR
UIT VNU-HCM, course **IS355 – Blockchain Technology**, class **IS355.R11.CTTT.2**, group **Jojo Steel Ball Run** (group number still blank in docs).
Project = **scoped replication of Li et al., FSE 2024 (SAST tools for smart contracts)**: run Slither, Mythril, SmartCheck at **2024 (paper) versions vs latest 2026 versions** (+ optional Aderyn) on **SmartBugs-Curated (143 files)**, measure coverage / Reentrancy R-P-F1 / time & success rate, then **anchor SHA-256 hashes of result files on-chain** via a Vyper `ResultRegistry` contract.
Status: **Week 2 Proposal submitted (30/10/2026)**, **Week 3 Report (related work + method) fully drafted**. Next = implementation (weeks 4–5).

---

## 1. Admin info
- **Title (proposal):** "How Far Are We Now? Revisiting SAST Tools for Smart Contracts on SmartBugs-Curated and Reentrancy Vulnerabilities"
  - Optional updated title (includes on-chain part): "...on SmartBugs-Curated, with On-Chain Result Integrity" → if changed, note it in "Changes since the proposal".
- **Duration:** 10/2026 – 12/2026
- **Members:**
  | # | Name | Student ID | Email |
  |---|---|---|---|
  | 1 | Trần Ngọc Thảo Vy (Leader) | 23521836 | 23521836@gm.uit.edu.vn |
  | 2 | Phạm Khôi Nguyên | 23521055 | 23521055@gm.uit.edu.vn |
  | 3 | Nguyễn Trương Yến Nhi | 23521114 | 23521114@gm.uit.edu.vn |
  | 4 | Đỗ Thị Như Ý | 23521842 | 23521842@gm.uit.edu.vn |
  | 5 | Đặng Thị Trâm Anh | 23520038 | 23520038@gm.uit.edu.vn |
- **Theme bucket chosen/recommended:** Blockchain analytics & AML (closest fit; alt: DeFi–banking).
- **Level:** 3 – Advanced (borderline Research).
- **Format rules:** Times New Roman 12, 1.15 spacing, 2 cm margins; IEEE refs; abstract VN + EN (~200 words each); rest in English.
- **Week 3 file name:** `GroupNo_JojoSteelBallRun_IS355_Week3_Project.docx` (Moodle says `_Week3.docx`; either OK). Fabricated/miscited papers = 0 for related-work part.
- **Registration form short descriptions** (VN + EN) and **5 references by DOI** already given (see §9).

---

## 2. Research questions (own numbering)
| Ours | Paper's | Content |
|---|---|---|
| RQ1 Coverage | RQ1 | # of 45 taxonomy types each tool version supports; did gaps close (e.g. Slither missing Integer Overflow/Underflow, TOD)? |
| RQ2 Effectiveness | reduced RQ2 | Function-level Recall/Precision/F1 on **Reentrancy only** (31 files, 32 annotated vulns), 2024 vs 2026 |
| RQ3 Efficiency | RQ4 | Time per contract + success / timeout / compile-failure rate; consistency with paper (Slither 16.6 s, 97.34%; Mythril 579.0 s, 74.87%) |

Paper's RQ2 full / RQ3 (consistency) skipped — need the 11-person-month labelled benchmark.

---

## 3. The 4 reviewed studies (all verified against PDFs)
| # | Paper | DOI | Role |
|---|---|---|---|
| [1] | K. Li, Y. Xue, S. Chen, H. Liu, K. Sun, M. Hu, H. Wang, Y. Liu, Y. Chen, "Static Application Security Testing (SAST) Tools for Smart Contracts: How Far Are We?", Proc. ACM Softw. Eng. 1(FSE), Art. 65, 24 pp., Jul 2024. Distinguished Paper | 10.1145/3660772 | **Baseline** |
| [2] | T. Durieux, J. F. Ferreira, R. Abreu, P. Cruz, "Empirical Review of Automated Analysis Tools on 47,587 Ethereum Smart Contracts", ICSE 2020, pp. 530–541 | 10.1145/3377811.3380364 | Dataset origin + SmartBugs v1 |
| [3] | A. Ghaleb, K. Pattabiraman, "How Effective Are Smart Contract Analysis Tools? Evaluating ... Using Bug Injection", ISSTA 2020, pp. 415–427 | 10.1145/3395363.3397385 | Reentrancy reference (SolidiFI) |
| [4] | M. di Angelo, T. Durieux, J. F. Ferreira, G. Salzer, "SmartBugs 2.0: An Execution Framework for Weakness Detection in Ethereum Smart Contracts", ASE 2023 (tool demo), pp. 2102–2105 | 10.1109/ASE56229.2023.00060 (arXiv 2306.05057) — **confirm DOI/pages on IEEE Xplore** | Execution engine |

### Key verified numbers
**[1] Li et al. 2024**
- Taxonomy 45 types / 7 categories. Benchmark 788 files, 10,394 function-level vulns (SolidiFI 300 files/9,606 injected; SmartBugs-Curated **143 files / 257 vulns**; NSSC 18/18; SCBS 214/393; BNB 113/120). 11 person-months labelling (7.5 relabel + 3.5 mapping), 3 auditors. Efficiency set 8,981 files. 1-h timeout, 3 timing runs. Extended SmartBugs.
- Tool versions: Securify2 v2.0, **Slither v0.9.3**, **SmartCheck v2.0**, CSA (anonymous commercial), Manticore v0.3.7, **Mythril v0.23.15**, Osiris #d1ecc37, Oyente v0.2.7.
- Coverage /45: CSA 44 (97.78%), **Slither 43 (95.56%)**, Securify2 37 (82.22%), **Mythril 17**, **SmartCheck 14**, Manticore 11, Osiris 8, Oyente 7. Slither lacks Integer Overflow/Underflow + TOD.
- Success rate: SmartCheck 100%, CSA 97.97%, **Slither 97.34%**, **Mythril 74.87%**, Oyente 63.32%, Osiris 57.23%, Securify2 31.35%, Manticore 14.21% (79.44% timeouts).
- F1: CSA 6.40% (R 72.00, P 3.35); **Slither 2.38% (R 36.18, P 1.23)**; Manticore 0. Tools miss ~50%, precision ≤10%.
- Category detection: Access Control 30.31%, Reentrancy 28.03%, S&M 1.88%, Arithmetic 7.05%. Reentrancy: CSA 95.82%, Slither 85.63%.
- Combination CSA+Securify2: Recall 91.5%, Precision 2.67%, +36.77 pp functions flagged. Majority vote: P 36.10%, R 6.90%, F1 11.58%.
- Time avg: Oyente 13.2 s, **Slither 16.6**, CSA 17.5, Securify2 49.7, Osiris 51.7, **SmartCheck 112.7**, **Mythril 579.0**, Manticore 1,547.6; mean 298.5 s.
- Data/code site: https://sites.google.com/view/sc-sast-study-fse2024/home ; runner github.com/MarkLee131/smartbugs ; parsed CSVs per dataset; source zip 186 MB; raw 861 MB.

**[2] Durieux et al. 2020**
- RQ1 effectiveness, RQ2 production, RQ3 performance. 35 tools surveyed → 9 kept (HoneyBadger, Maian, Manticore, Mythril, Osiris, Oyente, Securify, Slither, SmartCheck). 30-min timeout.
- SB Curated: 69 contracts, 115 vulns, DASP 10 (reentrancy 7 contracts/8 vulns). SB Wild: 2,263,096 addresses → 972,975 files → **47,518** unique (title says 47,587; 95% duplicates).
- All tools 48/115 (42%); Mythril 31/115 (27%), avg 12%; Slither 20/115 (17%), 8 unique; Mythril+Slither 42/115 (37%). Reentrancy: Slither 7/8.
- Wild: **93%** flagged (Table 7; abstract says 97% — inconsistency in paper, use 93%); Oyente 73%; consensus ≥4 tools: 937 Arithmetic, 133 Reentrancy.
- 428,337 analyses, ~564 days, €1,513.45. Avg 4m31s; Slither 5 s, SmartCheck 10 s, Mythril 1m24s, Securify 6m37s, Manticore 24m28s.

**[3] Ghaleb & Pattabiraman 2020**
- RQ1 FNs, RQ2 FPs, RQ3 exploitability (Kovan), RQ4 SolidiFI performance.
- 50 Etherscan contracts (39–741 LOC, avg 242), solc ≤0.5.12, 9,369 injected bugs, 7 types. Tools: Oyente 0.2.7, Securify v1.0, Mythril 0.21.20, SmartCheck 2.0, Manticore 0.3.2.1, Slither 0.6.9. 15-min timeout.
- FNs 129–4,137 per tool; Slither fewest, 100% on reentrancy + tx.origin; 71 reentrancy FPs. Reentrancy (1,343 injected) undetected: Oyente 1,008, Securify 232, Mythril 1,085, SmartCheck 1,343, Manticore 1,250. FPs 2–801/type. All sampled missed bugs exploitable. Injection 25 s avg (worst 46 s). ACM Available + Functional badges.

**[4] SmartBugs 2.0 (2023)**
- Task builder → runner → analysers (Docker, compiler injected) → parsers (JSON + SARIF, SWC mapping). 19 tools (8 new), 13 bytecode-capable, 2 creation bytecode. Multi-version tool support. Solidity ≥0.4.11, single-file contracts only.
- Reception: 13 contributors, >400 stars, 81 issues, 110 forks. Use case: 13 tools × ~250,000 bytecodes, >1.3M weaknesses, 31 CPU-years, 30 min/32 GB limits; 8 tools <1% failure, one 25%; HoneyBadger/Maian/Osiris error rise after block 7.5M. No accuracy evaluation.

---

## 4. Gaps → Improvements
| Gap | Improvement | Steps | Measured by |
|---|---|---|---|
| G1 single-snapshot evaluations, no version comparison | **I1** 2024 vs 2026 versions, same data/machine/timeout | 2,3,5,7 | Δ coverage, Δ R/P/F1, Δ success rate, Δ time |
| G2 newer tools (Aderyn) unevaluated | **I2** add Aderyn (optional) | 2,5 | same metrics vs Slither 2026 |
| G3 costly/irreproducible (11 pm, anonymous CSA) | **I3** one-command scripted pipeline, open-source only | 3,4,6 | manual steps (target 1), wall-clock time, run-to-run diff (identical metrics, time ±10%) |
| G4 results stored as mutable files | **I4** on-chain `ResultRegistry.vy` with SHA-256 hashes | 9 (8,10) | gas/register, total gas, latency, verify correctness 100% |

Option chosen for on-chain/off-chain rubric: **(b) add tiny on-chain step** (hash registry). Project otherwise fully off-chain.

---

## 5. Method — 10 steps (match Figure 1 = `docs/figures/workflow_week4.png`, updated Week 4)
Figure legend: yellow = step with improvement (I1–I3), orange = on-chain step (I4), white = standard step, red arrow = off-chain ↔ on-chain flow, dashed black = data reused by a later step. Steps 1–8 and 10 sit in the OFF-CHAIN box ("local machine; Python, Docker, SmartBugs 2.0; **one command: `make all`**"); only Step 9 is in the ON-CHAIN box.

**INPUT:** SmartBugs-Curated (143 .sol) + vulnerabilities.json (line labels) + *(optional)* small set of recent-Solidity contracts for Aderyn + 45-type taxonomy, detector mapping, labels and numbers of [1].

1. **Dataset prep** (off-chain) — solc version per file → contract list + solc versions (CSV); Reentrancy line labels → function-level labels via Slither Python API (file, contract, function); cross-check vs [1] labels. Outputs `function-level ground truth (CSV)` → goes **directly to Step 6**. –
2. **Tool environment** — Docker images: Slither, Mythril, SmartCheck at **2024 (versions of [1])** + **2026 (latest)**; Aderyn (optional); SmartBugs config.yaml, all security detectors, pinned digests, tool_versions.csv. Output: tool configs (YAML) + Docker images. I1, I2
3. **Batch execution (SmartBugs 2.0)** — every tool-version × contract, 1-h timeout, 3 runs (r1–r3); e.g. 143×7 = 1,001 tasks/run; **Aderyn also runs on the recent-Solidity set (optional)**. Output: raw reports + run metadata (JSON). I1, I3
4. **Parse & normalise** — findings.csv (file, function, line, detector, + tool/version/run); status.csv (success/timeout/compile fail/other, time) → **status.csv goes directly to Step 6**. I3
5. **Taxonomy mapping (RQ1)** — detector IDs → 45 types (starts from **detector mapping of [1]**, which is fed in from INPUT; 2 members map new detectors independently); Coverage = supported/45. Outputs mapped_findings.csv + coverage.csv. I1, I2
6. **Matching & metrics (RQ2, RQ3)** — inputs: mapped_findings.csv + coverage.csv, status.csv, function-level ground truth. RQ2: unit (file, contract, function); TP=|R∩G|, FP=|R\G|, FN=|G\R|; Recall/Precision/F1 **+ 95% CI (Wilson)** (Reentrancy, function level). RQ3: time & success rate. Findings from r1, r2/r3 stability; failed scans = no findings (→FN). Output: metrics.csv (per tool-version, with CI). I3
7. **Comparison with [1]** — delta tables (2026 − 2024) **with CI**, + charts (matplotlib); uses **reference numbers of [1]** (from INPUT) for sanity check. I1
8. **Hashing** — SHA-256 of each final result file (CSV/PNG) + manifest.json (file, sha256, label, uri). Standard step. –
9. **Result registration (ON-CHAIN)** — Ape script calls `register(fileHash, label, uri)` on `ResultRegistry.vy` (local devnet, then Sepolia); stores Record, emits `ResultRegistered`; log gas, tx hash, block, latency. **Owner account** signs the tx (private key kept locally, never on-chain). Receives "SHA-256 hash, label, URI (signed tx)" from Step 8. I4
10. **Verification** — result files are published first (GitHub release); any reader re-hashes the downloaded file and calls `verify(hash)` → true/false + Record (view, free). Evaluates I4

**OUTPUT:** result tables & charts for RQ1–RQ3 (2024 vs 2026 vs [1]) + on-chain integrity proof (**tx hash + `ResultRegistered` event, block number** — flows from Step 9 straight to OUTPUT); verified tables & charts come from Step 10.

### `ResultRegistry.vy` interface
- `owner: public(address)` (deployer)
- `struct Record { submitter: address, timestamp: uint256, label: String[64], uri: String[128] }`, `records: HashMap[bytes32, Record]`
- `count: public(uint256)`
- `register(file_hash: bytes32, label: String[64], uri: String[128])` — owner only; revert if already registered; store; count++; emit
- `verify(file_hash: bytes32) -> bool` @view — `timestamp != 0`
- `get_record(file_hash: bytes32) -> Record` @view
- `event ResultRegistered(file_hash: indexed(bytes32), submitter: indexed(address), label: String[64], timestamp: uint256)`
- Off-chain only: result files, metrics, raw reports, .sol contracts, private key.

---

## 6. Dataset (ONLY one dataset: SmartBugs-Curated)
Computed from repo, commit `230e649` (16 Jun 2024), Apache-2.0, https://github.com/smartbugs/smartbugs-curated
- 143 .sol files, 14,516 LOC, 972 KB; 207 annotated vulns on 222 lines; 10 DASP categories; 142/143 pragma 0.4.x, 1 is 0.5.x; sources: 75 Etherscan, 62 GitHub, 6 other; 0 duplicates (whitespace-normalised MD5).
- Files / vulns per category: Unchecked LL Calls 52/75, **Reentrancy 31/32**, Access Control 18/21, Arithmetic 15/23, Bad Randomness 8/31, DoS 6/7, Time Manipulation 5/7, Front Running 4/7, Other 3/3, Short Addresses 1/1.
- Fields: vulnerabilities.json (name, path, pragma, source, vulnerabilities[].lines, .category); versions.csv (file, original pragma, compiled version).
- 207 (SmartBugs annotations) vs 257 (relabelled by [1]) — explain in quality row.
- No train/test split (no model).
- Sample records: simple_dao.sol (reentrancy, 0.4.2, line 19 in `withdraw`), reentrancy_dao.sol (0.4.19, line 18), etherbank.sol (0.4.0, line 21), BECToken.sol (arithmetic, 0.4.16, line 264), 0x07f7ecb6…0f2e.sol (unchecked LL calls, 0.4.24, lines 201, 213).
- In 2.4: one dataset card + two short paragraphs ("Reference data from [1]" and "Test data for the on-chain registry": ~8 result files, 8 modified copies, 5 random hashes; 6 scenarios: owner register ok, duplicate revert, non-owner revert, verify original true, modified false, random false).
- Figure 3 = screenshot of `dataset/access_control` folder; caption: "Contents of the access_control category folder in the SmartBugs-Curated dataset."

---

## 7. Evaluation plan (E0–E7)
- **E0** baseline reproduction vs [1] (coverage identical 43/17/14; Slither ≈97%/≈17 s; Mythril ≈75%/≈579 s; diffs explained: 143 vs 788 files, other machine)
- **E1** coverage 2024 vs 2026 (SmartCheck = control, no new release)
- **E2** Reentrancy R/P/F1 2024 vs 2026 (refs: [1] CSA 95.82%, Slither 85.63%; [3] Slither 100% injected)
- **E3** success rate / timeouts / compile failures / time (solc 0.4.x risk)
- **E4** Aderyn (optional)
- **E5** reproducibility (1 command; identical metrics; time ±10%)
- **E6** registry functional test (100% correct)
- **E7** gas & latency (estimate ~10⁵ gas/register; Sepolia ≈12–24 s; verify free)
- Success criteria: E0 explainable, E1–E3 full table, E5 one command, E6 all pass; E4 optional.

---

## 8. Week 3 report — section status (all drafted in previous chat)
- 1.1 Search method (Google Scholar, ACM DL, IEEE Xplore, arXiv; 2019–2026; "~30 found → 9 read → 4 selected — adjust to reality")
- 1.2 Study cards [1]–[4] + 150–250 word summaries ✅ (verified)
- 1.3 Comparison table (Table 1) incl. "Ours" row ✅
- 1.4 Gap paragraphs + G1–G4 table ✅
- 2.1 Overview paragraph + **Figure 1** (`Figure1_workflow.png` / `.dot`, Graphviz) ✅ — **superseded by the Week 4 version `docs/figures/workflow_week4.png`** (see §5 for what changed); replace the figure in the docx and re-check that §2.1/2.3/2.5 text matches it (data-flow labels, Wilson CI, status.csv/ground-truth → Step 6, Aderyn recent-Solidity set, owner account).
- 2.2 Improvements table I1–I4 ✅
- 2.3 Step-by-step Steps 1–10 + pseudo-code + contract interface ✅
- 2.4 Dataset card + Table 2 samples + **Figure 2** (`Figure2_dataset_distribution.png`) + Figure 3 screenshot ✅
- 2.5 I/O table (Table 3) + on-chain data table (Table 4) ✅
- 2.6 Evaluation plan (Table 5) ✅
- 3 Next steps ✅ ; References [1]–[12] ✅
- Still TODO in the docx: group number, member contribution table (% shares), "Changes since the proposal" (= added on-chain registry I4 + optional title change), delete instruction pages/orange boxes, citation numbering consistency.

### Reference list used in Week 3
[1] Li et al. FSE 2024 · [2] Durieux et al. ICSE 2020 · [3] Ghaleb & Pattabiraman ISSTA 2020 · [4] di Angelo et al. ASE 2023 · [5] Feist et al., Slither, WETSEB 2019, 10.1109/WETSEB.2019.00008 · [6] Tikhomirov et al., SmartCheck, WETSEB 2018, 10.1145/3194113.3194115 · [7] Mythril GitHub · [8] Aderyn GitHub (Cyfrin) · [9] SmartBugs-Curated GitHub (commit 230e649) · [10] SmartBugs GitHub · [11] [1]'s study website · [12] Vyper docs.
Every ref must be cited in text and vice versa; drop [5]/[6]/[12] if uncited. (Note: proposal used a different numbering — [2]=SmartBugs-Curated, [4]=Slither, [5]=SmartCheck, [6]=Mythril, [7]=SmartBugs, [8]=Aderyn.)

---

## 9. Registration form answers
**VN:** Nhóm tái hiện một phần nghiên cứu của Li và cộng sự (FSE 2024) về các công cụ phân tích tĩnh (SAST) cho hợp đồng thông minh. Nhóm chạy Slither, Mythril và SmartCheck ở phiên bản năm 2024 và phiên bản mới nhất năm 2026 trên bộ dữ liệu SmartBugs-Curated (143 hợp đồng), rồi so sánh độ bao phủ lỗ hổng, hiệu quả phát hiện lỗi Reentrancy ở mức hàm (Recall, Precision, F1), thời gian chạy và tỷ lệ phân tích thành công. Mã băm SHA-256 của các file kết quả được ghi lên blockchain bằng hợp đồng Vyper để bất kỳ ai cũng có thể kiểm chứng kết quả không bị chỉnh sửa.
**EN:** We reproduce part of the study by Li et al. (FSE 2024) on static application security testing (SAST) tools for smart contracts. We run Slither, Mythril and SmartCheck in their 2024 versions and their latest 2026 versions on the SmartBugs-Curated dataset (143 contracts), and compare vulnerability coverage, function-level Reentrancy detection (Recall, Precision, F1), execution time and analysis success rate. The SHA-256 hashes of all result files are recorded on-chain with a Vyper contract, so anyone can verify that the published results have not been altered.
**References (DOIs):** Dataset 10.1145/3377811.3380364 · Method 10.1145/3660772 · Method 10.1109/ASE56229.2023.00060 · Related Survey 10.1109/DAPPCON.2019.00018 (di Angelo & Salzer 2019 — details taken from [2]'s ref list, open once to confirm) · Related Work 10.1145/3395363.3397385

---

## 10. Next steps (weeks 4–5) & risks
- Set up SmartBugs 2.0 + Docker images (2024 & 2026 Slither/Mythril/SmartCheck); run Step 1 ground truth; detector mapping (Steps 1, 2, 5); one member writes + unit-tests `ResultRegistry.vy` with Ape locally.
- Repo progress (git log): `ca3d96e` "Steps 5-6: taxonomy coverage, function-level matching, Wilson/bootstrap CIs, unit tests" — `pipeline/metrics.py` already has Wilson CIs (per-version R/P/F1, success rate) and paired cluster bootstrap over files (F1 and 2026−2024 deltas → `reentrancy_delta.csv`). The workflow figure's "Wilson" label covers the per-version CI; delta CI in Step 7 = paired bootstrap.
- Open questions: do 2026 tool versions still handle solc 0.4.x? Can Aderyn analyse 0.4.x at all? → Week 4 design answer: run Aderyn on a separate small **recent-Solidity set** (optional, INPUT + Step 3), not on SmartBugs-Curated only.
- Risks/backups: old-version Docker failures → pinned images from SmartBugs/[1]; Mythril slow (~579 s/contract) → parallelise, start RQ3 runs early; Aderyn fails → drop I2; Sepolia ETH/RPC issues → local-only E6/E7, note limitation.
- Timeline (proposal): W1–2 survey/design; W3–6 build pipeline + data; W7–8 test/evaluate; W9–10 report, slides, demo. Deliverables: demo code, technical report, presentation.

---

## 11. Cautions for the next chat
- Don't invent numbers; experiment cells (gas, latency, 2026 metrics) stay placeholders until measured.
- Only ONE dataset (SmartBugs-Curated). [1]'s taxonomy/labels = reference data, not a dataset. The Week 4 figure adds an *optional* small recent-Solidity contract set used only for Aderyn — describe it as a supplementary/optional test set (no metrics vs ground truth unless labelled), and keep dataset card / "ONE dataset" statements consistent with it (or drop it if Aderyn is dropped).
- Use 93% (not 97%) for [2] SB Wild; 47,518 (not 47,587) contracts.
- Verify CLI flags (SmartBugs, Slither, Mythril) against current repo READMEs before running.
- User prefers concise, direct, informal answers.

---

## 12. Tool execution pipeline and pilot results

**Built**
- **Batch execution** (`pipeline/run_smartbugs.sh`): runs every tool version on every contract with SmartBugs 2.2.0 under the same settings (timeout 3,600 s, 3 runs, 4 parallel tasks, 4 GB per container) and checks that every task produced a log. Slither 0.9.3, which SmartBugs does not ship, was added as `tools/slither-0.9.3/`.
- **Result parsing** (`pipeline/parse_results.py`): converts the raw tool outputs into `results/findings.csv` (each finding with file, contract, function, line, detector) and `results/status.csv` (each task as success, timeout, out_of_memory, compile_fail or other_error, with run time and a crash flag); duplicate findings are removed.
- **Comparison with the paper** (`pipeline/compare.py`): computes the 2026 − 2024 difference for every tool and metric, checks our 2024 results against Li et al. [1] (coverage equal, success rate ±10 pp, time 0.5×–2×) and draws three charts.
- **Hashing** (`pipeline/hash_results.py`): SHA-256 of every final result file and `manifest.json` (file, sha256, label, uri) for on-chain registration.
- **Gas pilot** (`scripts/pilot_gas.py`): deploys `ResultRegistry.vy` on a local Anvil chain, measures the gas of `register` for three label/URI lengths (10 calls each) and checks the rejected calls; output `results/pilot/gas_register.csv`.
- **Report text:** step cards for the Week 4 report (Section 1.2) in `docs/week4/step3-4_spec.md` (Steps 3–4) and `docs/week4/step7-8_spec.md` (Steps 7–8); Section 2.4 (number of runs, justification, compute time and Sepolia budget) in `docs/week4/section2-4.md`; pilot appendix in `docs/week4/pilot_results.md`.

**Results**
- Unit tests: 17 new tests, all passing (33/33 together with the existing tests).
- Pilot run on real data: Slither 0.9.3 (2024) and Slither 0.11.6 (2026) on the 31 Reentrancy files, 1 run → 62 tasks, every task has a status.
  - Slither 0.9.3 analysed **31/31** files.
  - Slither 0.11.6 analysed **29/31** files; it crashed (`AssertionError`) on `reentrancy_bonus.sol` and `reentrancy_cross_function.sol` at the Solidity 0.4.x statement `(bool success, ) = recipient.call.value(x)("")`.
  - The newer Slither is therefore less robust than the 2024 version on legacy Solidity code.
- Measured time per task in this pilot: Slither 0.9.3 2.94 s on average, Slither 0.11.6 2.14 s, about 6–8 times faster than the 16.6 s per contract in [1]. These measurements replace the paper-based estimate for Slither in Section 2.4. Mythril, SmartCheck and Aderyn were not part of this pilot.
- Gas pilot on Anvil (18/11/2026, Anvil 1.9.0, Vyper 0.4.3): `register` costs 166,247 / 234,320 / 257,601 gas for label/URI lengths 10/20, 30/100 and 64/128 characters, and the first registration costs 17,104 more. Deployment costs 341,817 gas. Measured gas is 98–99% of the estimate from the EVM gas schedule. Duplicate hash, empty hash and a non-owner caller all revert with the expected message. With these figures the Sepolia budget is about 10.5 M gas, i.e. 0.021–0.21 SepoliaETH at 2–20 gwei.
- Point for the group: WSL2 on the pilot machine has 7 GB RAM, so 4 parallel tasks with a 4 GB limit each do not fit. Before M2, either raise the WSL2 memory or use 2 tasks with 3 GB each.

---

## 13. T1 registered run — run 2 (Trâm Anh), COMPLETE (30/11/2026)

Guide: `docs/run-t1-guide.md`. Config tag `m2-config-freeze`, hash `0x0a2bad0e2e06636082f0940bc4dc91daa962bdeb648fbafad16cf84d632e4051`. Cut-off for all runs **Tue 01/12/2026 20:00**; results go to Vy (Google Drive link) as `run-2-tramanh.tar.gz` (`results/raw/*/2`, `env.json`, `run_log.csv`).

**Machine:** i7-13700H (20 logical cores), 32 GB RAM, WSL2 capped at 10 GB (`free -g` = 9), Docker 29.1.3, SmartBugs 2.2.0 `a2460036`, dataset `230e649` (143 files). Config hash check `OK`.

**Images:** the 5 Docker Hub images (slither 0.11.6, mythril 0.23.15 / 0.24.8, smartcheck, aderyn 0.6.8) match the digests in `tools/tool_versions.csv`. `slither-0.9.3` = Vy's file (`docs/slither-0.9.3 (1).tar`): Id `sha256:1ff89408…4d7a`, layer-chain hash `496586f0…dfd4` = expected. Nhi's earlier file (Id/index `009d4e49…`, layers `787f39f1…`) did not match and was removed before any registered task ran.

**Calibration** (Slither 0.9.3, 31 Reentrancy files, P=4, Vy's image): 18 s wall-clock (2026-11-28 13:32:47 → 13:33:05 UTC), 31/31 tasks, 0 fails, 640 findings. An earlier calibration with Nhi's image (28 s) was discarded and its `run_log.csv` row deleted.

**Result: 858/858 task logs** (6 versions × 143). Archive `run-2-tramanh.tar.gz` (4.8 MB, SHA-256 `92347b72ad98e4e692d1e3bd8f09172c6e427bc35c550305b23e8ffb6b35053e`), local copy in `SOURCE/`; contents `results/raw/*/2`, `env.json`, `run_log.csv`.

Wall-clock per command (`run_log.csv`, UTC):
| Command | Start → end | Wall-clock |
|---|---|---|
| Mythril 0.23.15 + 0.24.8 (P=2), resumed segment | 2026-11-29 05:08:17 → 20:43:05 | 15 h 35 min (+ ≈7.5 h before the reboot, not logged) |
| Slither 0.11.6 + SmartCheck + Aderyn 0.6.8 (P=4) | 2026-11-30 02:09:29 → 02:13:37 | 4 min 8 s |
| Slither 0.9.3 (P=4) | 2026-11-30 02:20:26 → 02:21:38 | 1 min 12 s |

Per version (raw SmartBugs output counted from `smartbugs.json` / `result.json`; **not yet classified by `parse_results.py`**, so these are not the final status.csv numbers):
| Version | Task logs | Timeout (exit null) | Files with `fails` | Files with `errors` | Findings (raw) | Mean / median task time | Summed task time |
|---|---|---|---|---|---|---|---|
| slither-0.9.3 | 143 | 0 | 0 | 0 | 2,211 | 1.8 s / 1.6 s | 0.07 h |
| slither-0.11.6 | 143 | 0 | 3 | 3 | 2,217 | 1.7 s / 1.5 s | 0.07 h |
| mythril-0.23.15 | 143 | 2 | 3 | 1 | 732 | 464.6 s / 36.4 s | 18.46 h |
| mythril-0.24.8 | 143 | 5 | 6 | 1 | 583 | 693.0 s / 64.9 s | 27.53 h |
| smartcheck | 143 | 0 | 0 | 0 | 1,485 | 4.1 s / 3.6 s | 0.16 h |
| aderyn-0.6.8 | 143 | 0 | 0 | 18 | 1,760 | 0.9 s / 0.8 s | 0.04 h |

- **Mythril timeouts:** `reentrancy/spank_chain_payment.sol`, `unchecked_low_level_calls/0x663e4229…` (both versions); `arithmetic/BECToken.sol`, `unchecked_low_level_calls/0x958a8f59…`, `unchecked_low_level_calls/0xb11b2fed…` (0.24.8 only). `access_control/parity_wallet_bug_1.sol` fails in both versions with a parser `JSONDecodeError`.
- **Slither 0.11.6 fails** ("analysis unsuccessful" + parser exception) on `reentrancy/reentrancy_bonus.sol`, `reentrancy/reentrancy_cross_function.sol` (same 2 files as the 16/11 pilot, both labelled) and additionally `unchecked_low_level_calls/0x89c1b3807d4c67df034fffb62f3509561218d30b.sol`. Slither 0.9.3: no fails.
- **Aderyn:** 18 files with `errors` — same count as the 18/11 pilot (unsupported 0.4.x AST / solc too old → `other_error` `TOOL_UNSUPPORTED`).
- Do not re-run any of these: timeouts and tool failures are data for RQ3 success rate. Times are from one machine; compare across machines using the calibration (18 s for 31 files here).

**Incidents (report to Vy / DEVIATIONS.md):**
- Windows Update rebooted the machine on 29/11 at 04:17 (VN) after 81/286 Mythril tasks (started 28/11 ~20:40 VN). Two in-progress `mythril-0.24.8` tasks left empty dirs and were re-run; the run was resumed with the same command on 29/11 12:08 VN. The pre-reboot segment has no `run_log.csv` row (the script only writes it at the end).
- `run_log.csv` has a second 5-second `run 2` Mythril row (29/11 20:43 UTC): the command was re-run after completion, every task skipped.

**After the run:** the machine was restored (30/11): `.wslconfig` removed (WSL back to 7 GB), SmartBugs images, `~/blockchain`, `~/smartbugs` and the Slither tar files deleted, `postgres` restarted. Re-running run 2 on this machine would need the full setup again (guide §A, Vy's `slither-0.9.3` tar). The only copy of the raw results is the archive above (+ the copy sent to Vy).

**Next (group):** Vy merges runs 1–3 → `parse_results.py` (Step 4) → status.csv / findings.csv; RQ2 uses run 1, runs 2–3 feed `stability.csv`.
