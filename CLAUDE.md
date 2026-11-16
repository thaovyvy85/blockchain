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
pytest tests/test_pipeline_unit.py                      # Steps 5–6 unit tests (the only non-empty test file so far)
pytest tests/test_pipeline_unit.py::test_wilson_known_value   # single test
ape test tests/test_registry_functional.py              # registry tests need Ape + Foundry/Anvil
```

Config: `ape-config.yaml` (vyper + foundry plugins; `local` = Anvil, `sepolia`), `.env` with `RPC_URL`, `PRIVATE_KEY`, `ETHERSCAN_API_KEY` (copy `.env.example`; never commit). SmartBugs 2.0 needs Docker.

## Architecture

A linear 10-step pipeline where each step's output files are the next step's input; steps communicate only through CSV/JSON files, not imports. Steps 1–8 and 10 are off-chain Python/Docker; only Step 9 is on-chain.

| Step | Code | Notes |
|---|---|---|
| 1 | `pipeline/prepare_data.py` | → `data/contracts.csv`, `data/ground_truth.csv` (line labels → (file, contract, function) via Slither API) |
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

Most files are still **empty stubs**: all of `prepare_data.py`, `parse_results.py`, `compare.py`, `hash_results.py`, `run_smartbugs.sh`, `scripts/*`, `contracts/ResultRegistry.vy`, `tests/test_registry_*.py`, the `tools/*/config.yaml` files, and `data/*.csv`. Only `map_taxonomy.py`, `metrics.py` and `tests/test_pipeline_unit.py` are implemented. `tools/detector_map.csv` (input to Steps 5–6) and the SmartBugs-Curated submodule (`data/smartbugs-curated`) are not committed. README.md says Makefile targets print `TODO`; they are actually wired to the scripts above, which mostly do nothing yet. `make run` does not invoke `prepare_data.py` (Step 1).

## Project rules that affect code and writing

- **Never invent numbers.** Experimental values (2026 metrics, gas, latency) stay placeholders until measured; numbers attributed to "the paper" must come from Li et al. as recorded in `IS355_project_handoff.md`. Don't present estimates or pilots as real runs.
- Only ONE dataset (SmartBugs-Curated). The paper's taxonomy/labels are reference data, not a dataset; an optional small recent-Solidity set exists only for Aderyn.
- `docs/test-plan.md` is a **pre-registered** plan (hypotheses H0–H7, scenarios T1–T7, run counts). After milestone M2 run exactly those scenarios and counts; any change must be recorded in the final report.
- Ground truth: 207 line annotations in SmartBugs-Curated vs 257 in the paper's relabelled version — explain, don't silently reconcile. 142/143 files are solc 0.4.x, so old/new tool compatibility with 0.4.x is an open risk.
- `results/raw/*` is gitignored (published via GitHub release); only `results/final/` is committed and hashed.
- Verify CLI flags for SmartBugs/Slither/Mythril/Ape against the current upstream READMEs before running.
