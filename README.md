# How Far Are We Now? Revisiting SAST Tools for Smart Contracts

**IS355 – Blockchain Technology · University of Information Technology (UIT), VNU-HCM · Team "Jojo Steel Ball Run" · Class IS355.R11.CTTT.2 · Oct–Dec 2026**

A scoped replication of *"Static Application Security Testing (SAST) Tools for Smart Contracts: How Far Are We?"* (Li et al., FSE 2024, [doi:10.1145/3660772](https://doi.org/10.1145/3660772)) on the **SmartBugs-Curated** benchmark, focused on **Reentrancy**. The question: *two years later, have SAST tools for smart contracts improved?* The project also anchors the SHA-256 hashes of its own result files on-chain, in a Vyper registry on the Sepolia testnet, so that anyone can check later that the published results were not changed.

## Status

The study is complete and released as tag **`v1.0-report`**:

- The 10-step pipeline, three Vyper contracts and all measurement scripts have run.
- The full tool × file matrix was executed three times (858 tasks per run), once on each of three machines.
- Final result files are in `results/final/` (11 files plus `manifest.json` and `registry_log.csv`). Their hashes are registered on Sepolia after the configuration hash.
- Every difference from the pre-registered test plan is listed in [`results/DEVIATIONS.md`](results/DEVIATIONS.md). Every table and figure of the report has one row in [`results/RESULTS_MANIFEST.csv`](results/RESULTS_MANIFEST.csv) (source data, command, commit).
- The report (LaTeX source) is in [`docs/week5/paper/`](docs/week5/paper/). The Week 6 work (below, RQ-A to RQ-C) is in [`e0/`](e0/), [`twins/`](twins/) and [`docs/week6/`](docs/week6/); the paper text there is the version prepared for a conference submission (15 pages including references).
- Numbers labelled "original paper" come from Li et al. (2024), not from our runs.

### Main results

RQ2 values use run 1 as registered; time values use runs 1–2 (run 3 had a start-up overhead on its machine, see DEVIATIONS rows 11–13).

| Topic | Result |
|---|---|
| Coverage, 2024 → 2026 versions (of 45 weakness types) | Slither unchanged (43 → 43); Mythril 17 → 18; Aderyn 27 (26 at detector level) |
| Reentrancy recall, 2026 − 2024 | Slither −0.065 [−0.16, 0.00]; Mythril −0.13 [−0.28, 0.00] (95% intervals) |
| Average time per contract | Slither ≈ 3 s < SmartCheck ≈ 7 s < Mythril 453–599 s |
| Sepolia latency of `register` (n = 30) | median 11.18 s, p95 28.00 s |
| Gas of `register` | Anvil 234,320; Sepolia 1,026,901 (4.4×, cause not found) |
| One Merkle root for 2,574 task logs | 464,612 gas on Sepolia; > 99.9% cheaper than one registration per log |
| Registry tests (Anvil) | 45 tests: 42 pass, 3 expected failures (strict xfail, DEVIATIONS rows 8–9) |
| End-to-end re-run of steps 4–10 | 3 of 3 runs pass on Anvil; 1 run passes on Sepolia (`verify` correct for 11 of 11 files) |
| Order of registrations | the configuration hash (`0x0a2bad0e…4051`) was registered before every result hash |
| RQ-A: functions that flip, 2024 → 2026 (31 Reentrancy units, run 1) | Slither 2 detections lost, 0 gained (exact McNemar p = 0.50, Holm 0.50); Mythril 5 lost, 1 gained (p = 0.22, Holm 0.44). No direction can be concluded. |
| RQ-B: old syntax or detection power (31 units written for Solidity 0.4 and rewritten for 0.8, one run) | Slither 0.11.6 detects 29/31 in 0.4 syntax and 31/31 in 0.8; the two misses are crashes on the old syntax, not missing detectors. Mythril: 0.23.15 detects 29/31 in both syntaxes; 0.24.8 detects 25/31 (0.4) and 22/31 (0.8), and the 3 extra misses are 3,600 s timeouts. |
| RQ-C: per-finding reproduction of Li et al. (run 1) | Mythril 0.23.15 reproduces 99.5% and SmartCheck 99.9% of the published findings; Slither 0.9.3 76.2% (most of the rest are two detectors that were renamed or removed); on Reentrancy both Slither and Mythril reproduce 100%. |

## 1. Background

Smart contracts are almost impossible to patch after deployment, so vulnerabilities must be found before. Li et al. evaluated 8 SAST tools on a benchmark of 788 files with 10,394 vulnerabilities and found that tools miss about half of the vulnerabilities and that precision does not exceed 10%. Their study used Slither 0.9.3, Mythril 0.23.15 and SmartCheck 2.0. Since then these tools have released new versions and new tools such as Aderyn have appeared, so it is unclear whether the old conclusions still hold.

## 2. Research questions

| RQ | Question | Counterpart in the original paper |
|---|---|---|
| RQ1 – Coverage | How many of the 45 weakness types do the 2026 versions of Slither, Mythril, SmartCheck (and Aderyn) cover? Are known gaps (e.g. integer overflow, transaction-order dependence in Slither) closed? | RQ1 |
| RQ2 – Effectiveness | How do function-level recall, precision and F1 on the Reentrancy set (31 files) change between the 2024 and 2026 versions? | RQ2 (reduced to Reentrancy) |
| RQ3 – Efficiency | What are the average time per contract and the rates of success, timeout and compile failure, compared with the original paper? | RQ4 |

Week 6 adds three questions to the study (full text: [`docs/week6/research_questions.md`](docs/week6/research_questions.md)):

| ID | Question | Output |
|---|---|---|
| RQ-A | When a tool is upgraded, which labelled functions flip from detected to missed (and back), and why? | `e0/x3_flip*.csv`, `e0/x3_causes.csv` |
| RQ-B | Is Slither's (and Mythril's) lower recall due to dropped support for old syntax or to a change in detection power? Tested on 31 twin pairs, the same vulnerable function in Solidity 0.4 and 0.8. | `e0/x4_*.csv`, `twins/` |
| RQ-C | Do our 2024-version findings reproduce the per-finding results published by Li et al. on the same files? | `e0/x1_*.csv` |

No "worse" conclusion is drawn when a confidence interval contains 0. The full original benchmark is future work.

Reference values from the original paper: coverage Slither 43/45, Mythril 17/45, SmartCheck 14/45; success rate Slither 97.34%, Mythril 74.87%; time per contract Slither 16.6 s, Mythril 579.0 s.

## 3. Four contributions beyond the original study

| ID | Contribution |
|---|---|
| I1 | Run the **2024 version (as in the paper) and the 2026 version** of each tool on the same data, machine type and timeout, and report Δ = 2026 − 2024. SmartCheck has no new version and serves as a control. |
| I2 | Add **Aderyn** (a recent Rust-based analyser) and map its detectors to the 45-type taxonomy. |
| I3 | A fully scripted pipeline using only open-source tools and a labelled dataset; hypotheses and criteria are registered before the runs ([`docs/test-plan.md`](docs/test-plan.md)). |
| I4 | A **replication package with an on-chain registry** (Vyper): the SHA-256 of every final result file is stored on Sepolia so later modification can be detected. It is a tool for reproducibility, not a research question: the chain shows that a hash existed at a time, not that the results are correct. Three designs were measured (full records, event-only records, one Merkle root per run); the report keeps only the cost description. |

## 4. The 10-step pipeline

Steps 1–8 and 10 run off-chain (Python, Docker); step 9 runs on-chain. The output files of one step are the input of the next; steps communicate only through CSV/JSON files. Diagram: [`docs/figures/workflow.mmd`](docs/figures/workflow.mmd).

| Step | Task | Code | Output |
|---|---|---|---|
| 1 | Prepare data: 143 files, MD5, solc version, function-level Reentrancy labels | `pipeline/prepare_data.py` | `data/contracts.csv`, `data/functions.csv`, `data/ground_truth.csv` |
| 2 | Tool environments: one SmartBugs config per tool version, Docker image pinned by digest | `tools/*/`, `tools/tool_versions.csv` | `tools/tool_versions.csv` |
| 3 | Run every tool version on every file with SmartBugs 2.2.0 (1 h timeout per task) | `pipeline/run_smartbugs.sh` | `results/raw/<tool-version>/<run>/<file>/` |
| 4 | Parse and normalise reports | `pipeline/parse_results.py` | `results/findings.csv`, `results/status.csv` |
| 5 | Map detectors to the 45-type taxonomy (RQ1) | `pipeline/map_taxonomy.py` | `results/final/coverage.csv`, `coverage_delta.csv` |
| 6 | Metrics: function-level R/P/F1 with Wilson and bootstrap intervals, success rate, time (RQ2, RQ3) | `pipeline/metrics.py` | `results/final/reentrancy_metrics.csv`, `reentrancy_delta.csv`, `efficiency.csv`, `stability.csv` |
| 7 | Compare 2026 with 2024 and with the original paper; draw charts | `pipeline/compare.py` | `results/final/comparison.csv`, `*.png` |
| 8 | SHA-256 of every final result file | `pipeline/hash_results.py` | `results/final/manifest.json` |
| 9 | Register the hashes on-chain (local Anvil, then Sepolia); log gas and latency | `contracts/ResultRegistry.vy`, `scripts/deploy.py`, `scripts/register_results.py`, `scripts/register_manifest.py` | `results/final/registry_log.csv` |
| 10 | Verify: re-hash a file and call `verify` / `get_record` | `scripts/verify_result.py` | `verify_test.csv` |

Each run has 143 files × 6 tool versions = 858 tasks; three runs give 2,574 task logs.

## 5. Tools and data

| Tool | 2024 version (as in the paper) | 2026 version |
|---|---|---|
| Slither | 0.9.3 | 0.11.6 |
| Mythril | 0.23.15 | 0.24.8 |
| SmartCheck | 2.0 | unchanged (control) |
| Aderyn | – | 0.6.8 |

"2026" means the newest release bundled with SmartBugs 2.2.0 on the configuration-freeze date. Only `tools/slither-0.9.3` is in this repository (SmartBugs does not ship that version; the folder holds its Dockerfile). The other versions use the tool folders of SmartBugs 2.2.0. Images and digests of all six versions are in `tools/tool_versions.csv`; detector lists are in `tools/detectors/`.

**Dataset:** [SmartBugs-Curated](https://github.com/smartbugs/smartbugs-curated), pinned to commit `230e649` (16 Jun 2024), Apache-2.0. It has 143 Solidity files with 207 line-level vulnerability annotations in 10 DASP categories; 142 of 143 files use solc 0.4.x. RQ2 uses only the Reentrancy set (31 files, 32 labelled vulnerabilities). Line labels are converted to function level in step 1 and compared with the labels published by Li et al.

**Out of scope:** CSA (commercial), Manticore, Securify2, Osiris, Oyente; the 788-file benchmark; the consistency and tool-combination research question of the original paper.

## 6. On-chain registry (`contracts/`)

Each final result file is registered by its hash; the file itself is never stored on-chain.

| Contract | Purpose |
|---|---|
| `ResultRegistry.vy` | `register(hash, label, uri)` (owner only; reverts on a repeated hash), `verify(hash) → bool`, `get_record(hash)`. A record stores the submitter, `block.timestamp`, label and URI, and emits `ResultRegistered`. |
| `ResultRegistryLite.vy` | Same interface, but label and URI live only in the event log (cheaper, about 66% less gas on Anvil). Measured on Anvil only. |
| `MerkleRegistry.vy` | One Merkle root for all task logs of a run, with `verify_proof` for a single log. |

Deployments on Sepolia:

| Contract | Address | Used for |
|---|---|---|
| `ResultRegistry` | `0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD` | configuration hash, 10 result hashes, latency measurements |
| `MerkleRegistry` | `0x5093FFBe501F0dC52ea115c79B2a98eb10794025` | Merkle root of 2,574 task logs (separate owner) |
| `ResultRegistry` | `0xCb501EedA57F8f88d5036E0219995BD9535CBa77` | end-to-end re-run on Sepolia |

Design, gas, trust model and limits are discussed in the report (`docs/week5/paper/section_contract_design.tex`). The registry proves integrity and time of existence of a file, not that its content is correct; the owner key is a single point of trust.

## 7. How to run

**Requirements:** Docker, Python 3.10+, Git. WSL2 / Ubuntu 22.04 is recommended for SmartBugs 2.2.0 (checked out next to this repository, commit `a2460036`). For the chain parts: Anvil (local) and, optionally, a Sepolia RPC endpoint.

**Keys and secrets.** Never put a private key, keystore password or RPC URL with an API key in `.env` or in this repository. The Sepolia scripts read an Ape keystore (`~/.ape/accounts/<alias>.json`), ask for its password on the terminal, and read the RPC endpoint from the environment variable `RPC_URL` (it is not printed or stored).

### 7.1 Full pipeline

```bash
git clone <repo-url> && cd blockchain
git checkout v1.0-report
make setup        # virtual environment + requirements
make run          # steps 1-5; takes many hours (see docs/week5/run-t1-guide.md)
make metrics      # steps 6-8 -> results/final/
make results      # tables and figures of the report (requirements-results.txt)
```

SmartBugs-Curated must be present before `make run`. The folder `data/smartbugs-curated/` already contains a `.gitkeep`, so do not `git clone` into it:

```bash
cd data/smartbugs-curated
git init && git remote add origin https://github.com/smartbugs/smartbugs-curated
git fetch origin 230e649 && git checkout 230e649
```

Raw results of the three runs (`results/raw/<tool>/<run>/`) are not stored in git; they are attached to the GitHub release `v1.0-report`. The guide for the three-machine run is [`docs/week5/run-t1-guide.md`](docs/week5/run-t1-guide.md).

### 7.2 Quick checks (no long run needed)

```bash
python pipeline/config_hash.py --check     # prints OK if the configuration still matches the frozen hash
pytest tests/test_pipeline_unit.py tests/test_parse_results.py tests/test_compare.py tests/test_hash_results.py
pytest tests/test_register_manifest.py tests/test_register_config_hash.py tests/test_measure_latency.py   # in-memory chain, no Sepolia
ape test tests/test_registry_functional.py tests/test_registry_security.py --network ethereum:local:foundry   # needs Ape + Anvil
```

The contract tests need the Ape plugins `vyper` and `foundry` and the Foundry toolchain (for Anvil). The result of the last run is in [`results/raw/T3_T4_tests.xml`](results/raw/T3_T4_tests.xml) (45 tests: 42 passed, 3 expected failures).

### 7.3 Deploy the contracts yourself (no keys of ours needed)

On a local chain no real key is needed; Ape uses a built-in test account:

```bash
anvil &                                                  # local chain
ape run deploy --network ethereum:local:foundry          # deploys ResultRegistry; address -> results/final/deployment.json
ape run verify_result --network ethereum:local:foundry
```

To deploy to Sepolia with your own account, create a keystore (`ape accounts generate <alias>`), fund it from a Sepolia faucet, and set `OWNER_ALIAS=<alias>` and `RPC_URL=<your Sepolia endpoint>`; the password is asked on the terminal.

### 7.4 Verify our published results (read-only, no key)

Anyone can check a result file without any key:

1. Compute `sha256sum results/final/<file>` (or compare with `results/final/manifest.json`).
2. Call `verify(hash)` on `ResultRegistry` at `0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD` (Sepolia) through any public RPC or the "Read Contract" tab on Etherscan. It must return `true`.
3. `results/final/registry_log.csv` lists the transaction hash and block of every registered file.

Steps that write to Sepolia (latency measurement, registering the configuration and result hashes) used the owner's wallet and can only be repeated with your own key and contract.

### 7.5 Dashboard

A static page (HTML, CSS and JavaScript, no install and no build) reads `results/final/` and `e0/` and checks the hashes on Sepolia. From the repository root:

```bash
python app/serve.py
```

Open http://127.0.0.1:8355/ (do not open `index.html` by double-click: the browser blocks reading the CSV files). Two pages:

- **Results**: Reentrancy recall, precision and F1 per tool version, the 2024 → 2026 changes with confidence intervals, the function flip table (RQ-A), the twin-set results (RQ-B), and success rate and time. Long tables are in collapsed sections.
- **On-chain verification**: **Check all** calls `verify` for the 11 files in `manifest.json` on Sepolia through a public RPC (no key). A tamper test flips one bit of a file and asks the chain about both versions. **Register a new hash** builds a `register` transaction that your wallet signs: MetaMask on Sepolia, or the unlocked account of a local Anvil node. The dashboard never holds a private key.

To try registration without touching our records, start Anvil, deploy `ResultRegistry` with `scripts/deploy_local.py` (web3 only, no Ape needed; it needs `pip install "vyper==0.4.3" web3`), choose "Local registry (Anvil)" on the page and paste the printed address. On a fresh Anvil the address is always `0x5FbDB2315678afecb367f032d93F642f64180aa3`. For example: `docker run -d --name sast-anvil -p 127.0.0.1:8545:8545 ghcr.io/foundry-rs/foundry:latest "anvil --host 0.0.0.0"`, then `python scripts/deploy_local.py`. Do not register test hashes on our Sepolia contract: records cannot be removed. The registration flow has been tested against Anvil (Docker image of Foundry), not against MetaMask or Sepolia. Details: [`app/README.md`](app/README.md).

## 8. Data source and hashes

- **Source:** SmartBugs-Curated at commit `230e649` (see section 5). The git commit id fixes the content; the MD5 of every file is in `data/contracts.csv`.
- **Derived files** are produced by `pipeline/prepare_data.py` (first committed on 15 Nov 2026). Check with `sha256sum data/*.csv`:

| File | SHA-256 |
|---|---|
| `data/contracts.csv` | `2a7092cd983beb730b93b32a13a30428e3c490447faf39ebf0c756b47f575a6f` |
| `data/functions.csv` | `18330c5784d8603858ed30ba91d6bf5e90987574a3eaa9cf938103274468a748` |
| `data/ground_truth.csv` | `7a989c128566e2c70004fe8cf868e7dc28c25942a66354e6d929e63fd1e88f78` |

- **Result files:** the SHA-256 of the 11 final files is in `results/final/manifest.json` and registered on Sepolia (`results/final/registry_log.csv`).
- The download date of the dataset was not recorded separately; the earliest evidence is the first commit of the derived files (15 Nov 2026).

## 9. Repository layout

```
README.md  LICENSE  CITATION.cff  Makefile  requirements.txt  requirements-results.txt  ape-config.yaml  .env.example
configs/     one YAML per test scenario (T1-01 ... T7-02), restating the registered plan
data/        smartbugs-curated/ (pinned checkout), contracts.csv, functions.csv, ground_truth.csv, reference_li2024/ (published numbers)
tools/       slither-0.9.3/ (Dockerfile + config), tool_versions.csv, detectors/, detector_map*.csv, type_support.csv
pipeline/    prepare_data, run_smartbugs, parse_results, map_taxonomy, metrics, compare, hash_results, config_hash, merkle
contracts/   ResultRegistry.vy, ResultRegistryLite.vy, MerkleRegistry.vy
scripts/     deploy, register_results, verify_result (Ape); measure_latency, register_config_hash, register_manifest, register_merkle,
             pilot_gas, t6_end_to_end (web3/Sepolia); rq2_analysis, aggregate, to_results_kit, make_figures (tables and figures)
tests/       registry functional (T3) and security (T4) tests, pipeline unit tests, script tests
results/     final/ (11 result files + manifest.json + registry_log.csv), tables/ (Tab_*), figures/, logs/, pilot/,
             raw/ (git-ignored except long-format CSVs and T3_T4_tests.xml; task folders go to the release),
             DEVIATIONS.md, RESULTS_MANIFEST.csv
app/         dashboard (static HTML/JS): results and on-chain verification and registration, see section 7.5
e0/          Week 6 experiments: x1_* (reproduction of Li et al.), x3_* (flip matrix), x4_* (twin sets, Slither and Mythril)
twins/       31 Reentrancy units rewritten from Solidity 0.4 to 0.8 (twins/sol08/reentrancy/) and units.csv (rules, reviewer, agreement)
docs/        test-plan.md (pre-registered plan), figures/, week5/paper/ (report source), week6/ (research questions, twin rules and reviews, drafts), demo_script.md
```

Table files in `results/tables/` follow the pattern `Tab_<ScenarioID>_<content>.csv` (with a matching `.tex` for report tables).

## 10. Testing and pre-registration

[`docs/test-plan.md`](docs/test-plan.md) registered, before the runs, the scenarios T1–T7, the number of runs, hypotheses H0–H9 and their rejection criteria. The tool configuration was frozen at tag `m2-config-freeze` (commit `ad5fd58`), with configuration hash `0x0a2bad0e2e06636082f0940bc4dc91daa962bdeb648fbafad16cf84d632e4051`, registered on-chain before any result. After the freeze only the registered scenarios and run counts were executed; every change is recorded in `results/DEVIATIONS.md`.

## 11. Team

| Name | Student ID |
|---|---|
| Trần Ngọc Thảo Vy (leader) | 23521836 |
| Phạm Khôi Nguyên | 23521055 |
| Nguyễn Trương Yến Nhi | 23521114 |
| Đỗ Thị Như Ý | 23521842 |
| Đặng Thị Trâm Anh | 23520038 |

Individual contributions are listed in the report (section "Author Contributions").

## 12. License and citation

The code of this repository is released under the MIT license ([LICENSE](LICENSE)). SmartBugs-Curated keeps its own Apache-2.0 license. To cite this work use [CITATION.cff](CITATION.cff) and cite the original study as well.

## 13. References

1. K. Li et al., "Static application security testing (SAST) tools for smart contracts: How far are we?", *Proc. ACM Softw. Eng.* 1(FSE), Art. 65, pp. 1447–1470, 2024. [doi:10.1145/3660772](https://doi.org/10.1145/3660772). Study website: https://sites.google.com/view/sc-sast-study-fse2024/home
2. T. Durieux et al., "Empirical review of automated analysis tools on 47,587 Ethereum smart contracts", ICSE 2020. [doi:10.1145/3377811.3380364](https://doi.org/10.1145/3377811.3380364)
3. A. Ghaleb, K. Pattabiraman, "How effective are smart contract analysis tools? Evaluating smart contract static analysis tools using bug injection", ISSTA 2020. [doi:10.1145/3395363.3397385](https://doi.org/10.1145/3395363.3397385)
4. M. di Angelo et al., "SmartBugs 2.0: An execution framework for weakness detection in Ethereum smart contracts", ASE 2023. [doi:10.1109/ASE56229.2023.00060](https://doi.org/10.1109/ASE56229.2023.00060)
5. J. Feist, G. Grieco, A. Groce, "Slither: A static analysis framework for smart contracts", WETSEB 2019. [doi:10.1109/WETSEB.2019.00008](https://doi.org/10.1109/WETSEB.2019.00008)
6. S. Tikhomirov et al., "SmartCheck: Static analysis of Ethereum smart contracts", WETSEB 2018. [doi:10.1145/3194113.3194115](https://doi.org/10.1145/3194113.3194115)
7. Tool and dataset repositories: [Mythril](https://github.com/Consensys/mythril), [Aderyn](https://github.com/Cyfrin/aderyn), [SmartBugs](https://github.com/smartbugs/smartbugs), [SmartBugs-Curated](https://github.com/smartbugs/smartbugs-curated), [Vyper](https://github.com/vyperlang/vyper).
