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

## 12. Progress log (each member appends after finishing a task)

### 16/11/2026 · Yến Nhi · Steps 3, 4, 7, 8 (Week 4 tasks: Steps 3–4, Steps 7–8, pilot, §2.4)
**Done (code, unit-tested, not yet run on real SmartBugs output):**
- `pipeline/run_smartbugs.sh` (Step 3): reads `smartbugs_id` from `tools/tool_versions.csv`, copies repo tool folders into SmartBugs, runs runs 1–3 with `--timeout 3600 --processes 4 --mem-limit 4g --json`, results to `results/raw/${TOOL}/${RUNID}/${RELDIR}/${FILENAME}`, writes `run_log.csv` + `env.json`, checks 143 × V task logs per run.
- `pipeline/parse_results.py` (Step 4) → `results/findings.csv` (`tool,version,run,file,contract,function,line,detector`) and `results/status.csv` (`tool,version,run,file,status,time_s,exit_code,tool_timeout,fails`). Line → function lookup from `data/functions.csv` if present, else parsed from the .sol file (checked on all 222 labelled lines: 220 land in a function, 2 are state-variable lines; all 32 Reentrancy lines map to a function). Tests: `tests/test_parse_results.py` (6).
- `pipeline/hash_results.py` (Step 8) → `results/final/manifest.json` (`bytes,file,label,sha256,uri`; label ≤ 64, uri ≤ 128 chars). Tests: `tests/test_hash_results.py` (5, incl. SHA-256 empty-file vector).
- `tools/slither-0.9.3/` SmartBugs tool folder (copied from SmartBugs' slither-0.10.0, Dockerfile `pip install slither-analyzer==0.9.3`, image `smartbugs/slither:0.9.3` built locally).
- Week 4 report text for Steps 3, 4, 7, 8 and §2.4 drafted (English step cards) in the shared doc "Week 4 – Hướng dẫn task của Yến Nhi".

**Facts found in SmartBugs 2.2.0 source (commit a2460036, 27/10/2026):**
- Ships `slither-0.11.6` (latest Slither tag), `mythril-0.23.15` (= paper version), `mythril-0.24.8` (latest Mythril tag v0.24.8), `smartcheck` (untagged image → pin digest), `aderyn-0.6.8`. → `tools/mythril-0.23.15/config.yaml` stub is not needed.
- solc = newest release matching the pragma (simple_dao.sol: 0.4.26, `versions.csv` says 0.4.2).
- Timeout → exit code null + fail `DOCKER_TIMEOUT`; OOM → exit 137 `DOCKER_KILL_OOM`; Mythril gets `--execution-timeout` = 80% of timeout.
- Aderyn 0.6.8 parser comment: solc AST of all Solidity 0.4.x does not fit Aderyn → expect failures on SmartBugs-Curated.

**Needs others:**
- **Vy (Steps 1–2):** fill `tools/tool_versions.csv` (`tool,version,smartbugs_id,image,digest`); decide V = 5 or 6 (Week 3 says 143 × 7, list has 6); use the pragma-newest solc rule in Step 1; export `data/functions.csv` (`file,contract,function,start_line,end_line`, all 143 files); use relative paths (`reentrancy/x.sol`) in `contracts.csv` / `ground_truth.csv`.
- **Nguyên (Steps 5–6):** `metrics.py` uses `Path(file).name` → change to the relative path (duplicate file name `0x627fa62c…839.sol` in reentrancy/ and unchecked_low_level_calls/, different content). Status values now also include `out_of_memory` (counted as other fail – fine). Confirm E0 tolerances used in Step 7 / Table 4.
- **Ý (Step 9):** confirm `label: String[64]`, `uri: String[128]` (hash_results.py enforces these).

- `pipeline/compare.py` (Step 7) → `results/final/comparison.csv` (`tool,metric,v_2024,value_2024,v_2026,value_2026,delta,ci_lo,ci_hi,clear_change,li2024,dev_from_li2024,within_tolerance`) + 3 PNG charts. Reads Nguyên's `reentrancy_metrics.csv`, `reentrancy_delta.csv`, `efficiency.csv`, `coverage.csv`; paper numbers in `data/reference_li2024/li2024_numbers.csv` (coverage 43/17/14, success 97.34/74.87/100 %, time 16.6/579.0/112.7 s). E0 tolerances: coverage equal, success ±10 pp (as test-plan H0), time 0.5×–2×. Tests: `tests/test_compare.py` (4, made-up inputs).

- `.gitattributes` (`*.csv -text`, `*.json -text`) so hashed files keep the same bytes on Windows/Linux; `data/reference_li2024/li2024_numbers.csv` (paper numbers used by Step 7).
- Week 4 §2.4 table aligned with `docs/test-plan.md` §4 (T6 = 3 Anvil + 1 Sepolia, T2 = 3 matching rules). Open: test-plan says bootstrap 1,000 [CHỐT] but `metrics.py` uses B = 10,000 → pick one.

**Pilot run 16/11/2026 (Nhi's laptop, WSL2 Ubuntu + Docker Desktop, SmartBugs 2.2.0 a2460036, dataset 230e649):** Slither 0.9.3 and 0.11.6 on the 31 Reentrancy files, 1 run, timeout 3,600 s, P = 2 → 62 tasks, all task logs present. Slither 0.9.3: 31/31 success. Slither 0.11.6: 29 success, 2 failures (`reentrancy_bonus.sol`, `reentrancy_cross_function.sol`): solc compiled with only a warning, then Slither 0.11.6 crashed with `AssertionError` in `expression_to_slithir.py` (`assert isinstance(right, TupleVariable)`) on the 0.4.x pattern `(bool success, ) = recipient.call.value(x)("")`. → a 2026-version regression on old code (relevant to H3/E3). First parse labelled these compile_fail; `parse_results.py` fixed the same day so solc warnings no longer count as compile errors (now other_error + `crash=yes`), with regression tests.

**Not done yet:** full pilot (Mythril, SmartCheck, Aderyn) (cloud sandbox had no Docker/PyPI; must run on a member's machine with WSL2 + Docker; kit = `is355-pilot-kit.zip`). No measured numbers exist yet — §2.4 times are estimates from [1].
