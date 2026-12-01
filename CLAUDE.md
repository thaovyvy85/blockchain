# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

IS355 (UIT, VNU-HCM) course project: a scoped replication of Li et al., FSE 2024 ("SAST tools for smart contracts: how far are we?"). It runs Slither / Mythril / SmartCheck at their 2024 versions (as in the paper) vs latest 2026 versions (+ optional Aderyn) on SmartBugs-Curated (143 `.sol` files, pinned commit `230e649`), measures coverage / Reentrancy function-level R-P-F1 / time & success rate, then anchors SHA-256 hashes of the final result files on-chain in a Vyper `ResultRegistry` contract.

Project prose (README, docs) is in Vietnamese; the formal reports (Week 3/4) are in English. `IS355_project_handoff.md` is the best single-file context dump (verified numbers from the 4 reference papers, RQ definitions, 10-step method, cautions) — read it before touching methodology or numbers. The current workflow figure is `docs/figures/workflow_week4.png` (source `docs/figures/workflow.mmd` may lag behind it).

## Commands

```bash
make setup      # venv + pip install -r requirements.txt   (Makefile hardcodes .venv/bin/pip → use Git Bash/WSL, not cmd/PowerShell)
make run        # run_smartbugs.sh → parse_results.py → map_taxonomy.py   (Steps 3–5)
make metrics    # metrics.py → compare.py → hash_results.py               (Steps 6–8)
make register   # ape run scripts/deploy.py, scripts/register_results.py  (Step 9)
make verify     # ape run scripts/verify_result.py                        (Step 10)
make all        # setup run metrics register verify
```

Tests (pytest + hypothesis):
```bash
pytest tests/test_pipeline_unit.py tests/test_parse_results.py tests/test_compare.py tests/test_hash_results.py   # Steps 4–8 unit tests
pytest tests/test_pipeline_unit.py::test_wilson_known_value   # single test
ape test tests/test_registry_functional.py              # registry tests need Ape + Foundry/Anvil
```

Config: `ape-config.yaml` (vyper + foundry plugins; `local` = Anvil, `sepolia`), `.env` with `RPC_URL`, `PRIVATE_KEY`, `ETHERSCAN_API_KEY` (copy `.env.example`; never commit). SmartBugs 2.2.0 needs Docker (on Windows: WSL2 + Docker Desktop).

## Architecture

A linear 10-step pipeline where each step's output files are the next step's input; steps communicate only through CSV/JSON files, not imports. Steps 1–8 and 10 are off-chain Python/Docker; only Step 9 is on-chain.

| Step | Code | Notes |
|---|---|---|
| 1 | `pipeline/prepare_data.py` | → `data/contracts.csv`, `data/functions.csv`, `data/ground_truth.csv` (MD5, pragma → solc by SmartBugs' rule, line labels → (file, contract, function) via Slither 0.9.3 API) |
| 2 | `tools/<tool>-<version>/config.yaml`, `tools/tool_versions.csv` | one SmartBugs config + pinned Docker image per tool-version |
| 3 | `pipeline/run_smartbugs.sh` | every tool-version × contract, 1 h timeout, 3 runs → `results/raw/<tool-version>/<run>/<file>/` |
| 4 | `pipeline/parse_results.py` | → `results/findings.csv`, `results/status.csv` |
| 5 | `pipeline/map_taxonomy.py` | detector → 45-type taxonomy; reads `tools/detector_map.csv`; → `results/final/coverage*.csv` |
| 6 | `pipeline/metrics.py` | RQ2/RQ3 metrics + CIs → `results/final/{reentrancy_metrics,reentrancy_delta,efficiency,stability}.csv` |
| 7 | `pipeline/compare.py` | 2026 − 2024 deltas vs each other and vs paper numbers, charts |
| 8 | `pipeline/hash_results.py` | SHA-256 of `results/final/*` + `manifest.json` |
| 9–10 | `contracts/ResultRegistry.vy`, `scripts/{deploy,register_results,verify_result}.py` | Ape scripts; `register(hash,label,uri)` is owner-only and reverts on duplicates; `verify`/`get_record` are free views |

Data flow that isn't obvious from the sequence: Step 6 reads ground truth directly from Step 1 and `status.csv` from Step 4 (skipping Step 5); Step 5 and Step 7 consume reference data from the paper (detector mapping, published numbers in `data/reference_li2024/`).

### Matching semantics (Step 6, `pipeline/metrics.py` docstring is authoritative)
- Unit of comparison = `(file, contract, function)` as a set; TP=|R∩G|, FP=|R\G|, FN=|G\R|. RQ2 is **Reentrancy only**.
- Normalisation: function `""` → `fallback`; function == contract name → `constructor`; finding outside any function → `<none>` (always FP).
- A non-success scan (timeout / compile fail) for `(tool, version, run, file)` drops its findings, so that file's ground-truth units become FN.
- RQ2 metrics use run 1 only; runs 2–3 feed `stability.csv`.
- CIs: Wilson for proportions; paired cluster bootstrap over files for F1 and 2026−2024 deltas (`B=10_000`, `SEED=355`).
- Step 5 self-check: the 2024 versions must reproduce the paper's coverage exactly (Slither 0.9.3 = 43/45, Mythril 0.23.15 = 17/45, SmartCheck 2.0 = 14/45).

## State of the repo (check before assuming a file works)

Still **empty stubs**: `scripts/*`, `contracts/ResultRegistry.vy`, `tests/test_registry_*.py`, `tools/slither-2026/` and `tools/mythril-0.23.15/` config.yaml, and `tools/tool_versions.csv`. Implemented: `prepare_data.py` (Step 1, tests in `tests/test_prepare_data.py`; `data/{contracts,functions,ground_truth}.csv` generated from commit 230e649: 143 files, 1,062 functions, 32 labels = 31 units); `map_taxonomy.py`, `metrics.py` (Steps 5–6, tests in `tests/test_pipeline_unit.py`); `run_smartbugs.sh`, `parse_results.py`, `compare.py`, `hash_results.py` (Steps 3, 4, 7, 8, tests in `tests/test_parse_results.py`, `tests/test_compare.py`, `tests/test_hash_results.py`; written 16/11; run on real SmartBugs output in the pilots of 17–18/11: 4 tool versions × 143 files in 8 min 56 s, Mythril only on 1 file); `tools/slither-0.9.3/` (SmartBugs tool folder + Dockerfile, since SmartBugs 2.2.0 does not ship 0.9.3). `tools/detector_map.csv` and the SmartBugs-Curated submodule (`data/smartbugs-curated`) are not committed. `make run` now starts with `make data` (Step 1).

### Step 3–4 conventions (pipeline/parse_results.py docstring is authoritative)
- SmartBugs **2.2.0** (commit `a2460036`), checked out next to the repo (`SMARTBUGS_DIR`, default `../smartbugs`). It ships `slither-0.11.6`, `mythril-0.23.15`, `mythril-0.24.8`, `smartcheck`, `aderyn-0.6.8`; not `slither-0.9.3`.
- `tools/tool_versions.csv` columns: `tool,version,smartbugs_id,image,digest` (`run_smartbugs.sh` reads `smartbugs_id`).
- Raw results: `results/raw/<smartbugs_id>/<run>/<category>/<file>/` with `smartbugs.json`, `result.json`, `result.log`, `result.tar`; run ids are `1`, `2`, `3`.
- `file` column = path relative to `dataset/` (e.g. `reentrancy/simple_dao.sol`), because `0x627fa62ccbb1c1b04ffaecd72a53e37fc0e17839.sol` exists in both `reentrancy/` and `unchecked_low_level_calls/` with different content. `metrics.py` (`norm_file`) and `ground_truth.csv` use this same form.
- Status: timeout (exit code null) > out_of_memory (DOCKER_KILL_OOM) > compile_fail > other_error > success. SmartBugs gives Mythril `--execution-timeout` = 80% of the task timeout for `mythril-0.23.15` (2,880 s) but 90% for `mythril-0.24.8` (3,240 s) (confound for I1, report it); Mythril usually exits normally; `tool_timeout=yes` flags successful Mythril tasks that ran ≥ 2,880 s (both versions).
- SmartBugs picks the **newest solc matching the pragma** (e.g. `simple_dao.sol` `^0.4.2` → 0.4.26), not `versions.csv` (0.4.2). Step 1 must use the same rule.
- Step 7 (`compare.py`): 2024 = versions in `map_taxonomy.EXPECTED_2024`, all others = 2026; paper numbers in `data/reference_li2024/li2024_numbers.csv`; E0 tolerances = coverage equal, success rate ±10 pp (test-plan H0), time 0.5×–2×; output `results/final/comparison.csv` + `coverage.png`, `rpf1_reentrancy.png`, `time_success.png` (saved without PNG metadata so re-runs are byte-stable).
- SmartBugs' Aderyn 0.6.8 parser notes that solc's AST for Solidity 0.4.x does not fit Aderyn's AST types. Pilot 18/11/2026 (WSL2, 1 run, not the registered run): Aderyn analysed 125/143 files and failed on 18 (`unsupported AST` ×17, `solc too old` ×1), so it can run on SmartBugs-Curated itself. SmartBugs reports these in `result.json` `errors`, not `fails`; `parse_results.classify` maps them to `other_error` (`TOOL_UNSUPPORTED`).

## T1 registered run (M2, 3 machines × 1 run each)

Guide: `docs/run-t1-guide.md` (Vietnamese). Config frozen at tag `m2-config-freeze`, hash `0x0a2bad0e…4051` (`python3 pipeline/config_hash.py --check` must print `OK`). Cut-off **01/12/2026 20:00**; Week 5 report due 04/12 20:00. Run split: Nhi `RUNS=1`, Trâm Anh `RUNS=2`, Nguyên `RUNS=3`; every machine WSL2 10 GB, Mythril P=2, other tools P=4, timeout 3,600 s, 4 GB/container. Expected 6 versions × 143 = **858** `smartbugs.json` per run.

Run order (3 separate commands, never combined): `mythril-0.23.15 mythril-0.24.8` (P=2) → `slither-0.11.6 smartcheck aderyn-0.6.8` (P=4) → `slither-0.9.3` (P=4).

Gotchas found while setting up run 2 (28–30/11/2026):
- The run happens in a WSL clone (`~/blockchain`, `~/smartbugs`), not in this Windows checkout. The repo is private; WSL git borrows the Windows login via `credential.helper` = Git Credential Manager (`/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe`).
- `data/smartbugs-curated/` already exists with a tracked `.gitkeep`, so `git clone` into it fails/skips: use `git init` + `remote add` + `fetch` + `checkout 230e649` inside it.
- `slither-0.9.3` image: only **Vy's** build is valid (Id `sha256:1ff89408…4d7a`). Check it by layer chain, not Id (Docker Desktop's containerd store shows the index digest as Id): `docker image inspect smartbugs/slither:0.9.3 --format '{{json .RootFS.Layers}}' | sha256sum` = `496586f068a1…dfd4`. Nhi's 16/11 build (index `009d4e49…`, config `dfc9afe3…`, layers `787f39f1…`) is wrong. Vy's file is a plain `docker save` tar → `docker load -i`, not `gunzip`. If the image is missing, `run_smartbugs.sh` silently rebuilds it from the Dockerfile (wrong image), and it never checks digests.
- SmartBugs prints the full task count (e.g. `286 tasks to execute`) even on a resume; tasks whose result dir already has `smartbugs.json` return immediately (`sb/analysis.py`), empty leftover dirs are re-run.
- Windows Update can reboot the machine mid-run (happened 29/11 04:17): pause updates; after a reboot start Docker Desktop before re-running. Other projects' containers (Odoo/Postgres) share the 10 GB WSL2 VM — stop them during Mythril.
- From PowerShell, pass multi-line/quoted shell to WSL as a script file (`wsl -d Ubuntu -- bash /mnt/c/.../x.sh`); inline `bash -c '…'` breaks on quotes and `$(…)`.

## Project rules that affect code and writing

- **Never invent numbers.** Experimental values (2026 metrics, gas, latency) stay placeholders until measured; numbers attributed to "the paper" must come from Li et al. as recorded in `IS355_project_handoff.md`. Don't present estimates or pilots as real runs.
- Only ONE dataset (SmartBugs-Curated). The paper's taxonomy/labels are reference data, not a dataset; an optional small recent-Solidity set exists only for Aderyn.
- `docs/test-plan.md` is a **pre-registered** plan (hypotheses H0–H7, scenarios T1–T7, run counts). After milestone M2 run exactly those scenarios and counts; any change must be recorded in the final report.
- Ground truth: 207 line annotations in SmartBugs-Curated vs 257 in the paper's relabelled version — explain, don't silently reconcile. 142/143 files are solc 0.4.x, so old/new tool compatibility with 0.4.x is an open risk.
- `results/raw/*` is gitignored (published via GitHub release); only `results/final/` is committed and hashed.
- Verify CLI flags for SmartBugs/Slither/Mythril/Ape against the current upstream READMEs before running.
