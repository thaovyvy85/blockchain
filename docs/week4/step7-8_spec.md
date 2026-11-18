# Week 4 Report · Section 1.2 · Steps 7–8

## Step 7 · Comparison: 2026 vs 2024, and our 2024 results vs [1]

| Item | Specification |
| --- | --- |
| Purpose | Answer the main question of the project (has each tool changed from its 2024 version to its 2026 version?) and check that our 2024 results reproduce [1] (E0). Without the E0 check, a 2024 → 2026 difference could come from our setup rather than from the tool; without Step 7 the metrics of Step 6 are only separate numbers, with no delta, no uncertainty and no figure. |
| Input | From Steps 5–6, in `results/final/`: `coverage.csv` (tool, version, supported, coverage, types), e.g. `slither, 0.9.3, 43, 0.956, …`; `reentrancy_metrics.csv` (tool, version, TP, FP, FN, recall, recall_lo, recall_hi, precision, …, f1, f1_lo, f1_hi); `reentrancy_delta.csv` (tool, v_old, v_new, metric, delta, ci_lo, ci_hi, significant); `efficiency.csv` (tool, version, success_rate, success_lo, success_hi, timeout_rate, compile_fail_rate, other_fail_rate, avg_time_s). Reference numbers of [1]: `data/reference_li2024/li2024_numbers.csv` (tool, version, metric, value, unit, note; 9 rows), e.g. `slither, 0.9.3, success_rate, 97.34, percent, RQ4 success rate`. |
| Processing | See pseudo-code below. A version is "2024" if it is the version used in [1] (Slither 0.9.3, Mythril 0.23.15, SmartCheck 2.0); every other version is "2026". For each tool, each (2024, 2026) pair and each metric m ∈ {coverage, recall, precision, F1, success rate, average time}: Δ = value_2026 − value_2024. Clear change: R/P/F1 → the paired bootstrap 95% CI of Δ from Step 6 excludes 0; coverage → Δ ≠ 0 (deterministic, no sampling); success rate → the two Wilson 95% intervals do not overlap; time → not tested (3 runs only, reported descriptively). E0: for every 2024 version, deviation = our value − value in [1], checked against the pre-registered tolerance. Then three figures are drawn. |
| Parameters | E0 tolerances (fixed before the full run, test-plan H0): coverage must be equal to [1] (43 / 17 / 14 of 45); success rate within ±10 percentage points of [1] (97.34 / 74.87 / 100 %), because we use 143 files instead of 788 and a newer Docker setup; average time within 0.5×–2× of [1] (16.6 / 579.0 / 112.7 s per contract), because the machine differs. Bootstrap CI and Wilson intervals are taken from Step 6, not recomputed. Colours: 2024 = blue, 2026 = orange in every figure. |
| Libraries / tools | Python [3.10+] standard library (csv); matplotlib [3.8+] for the figures (Agg backend, no screen needed); `pipeline/compare.py` (second-to-last command of `make metrics`). |
| Output | `results/final/comparison.csv`, one row per (tool, metric, version pair): tool, metric, v_2024, value_2024, v_2026, value_2026, delta, ci_lo, ci_hi, clear_change, li2024, dev_from_li2024, within_tolerance, e.g. `slither, success_rate, 0.9.3, 1.0000, 0.11.6, 0.9355, -0.0645, , , no, 97.34, 2.66, yes` (values from the pilot: Slither on the 31 Reentrancy files, 1 run, 16/11/2026; 31/31 vs 29/31 succeeded; final values after M3). Figures: `coverage.png` (types supported of 45), `rpf1_reentrancy.png` (Reentrancy R, P, F1 with 95% CI bars), `time_success.png` (average time on a log scale, success rate with Wilson intervals). All go to Step 8. |
| Runs | Off-chain: `pipeline/compare.py`. |
| Correctness check | Unit tests in `tests/test_compare.py` (4 tests, pass): (1) Δ and clear_change are computed correctly from small hand-made inputs; (2) E0: a value inside each tolerance gives `yes`, a value outside gives `no` (e.g. coverage 42 vs 43 → `no`); (3) a tool with only one version (SmartCheck) gets a row with an empty 2026 value, and missing values stay empty, never 0; (4) the three PNG files are written. On the real data: number of rows = Σ over tools of (pairs × 6 metrics); every 2024 row has a `li2024` value. |
| Errors & edge cases | Input file missing or empty: treated as no rows; the metric is left blank, not 0. Precision undefined (TP + FP = 0): left blank and drawn as "n/a". SmartCheck has a single version: it has no Δ and serves as the control for E0 (it should reproduce [1] exactly). A tool with two 2026 versions (Mythril 0.24.8 next to 0.23.15): one row per pair. matplotlib cannot be loaded (e.g. blocked DLL on Windows): the CSV is still written and a warning is printed. E0 fails (`within_tolerance = no`): the run is kept, the cause is investigated (solc rule, timeout, file set) and reported, not hidden. |
| Est. run time | Estimated: under 10 s (a few hundred CSV rows and three figures). |
| Improvement | I1 (the 2024 and 2026 versions are compared on identical inputs, with the E0 check against [1] first). |

**Pseudo-code (Step 7)**

```
1.  load coverage, reentrancy_metrics, reentrancy_delta, efficiency (Step 6); ref ← li2024_numbers.csv
2.  for each tool:
3.      old ← versions used in [1];  new ← other versions
4.      for each pair (vo, vn) and each metric m:
5.          a ← value(tool, vo, m);  b ← value(tool, vn, m)
6.          Δ ← b − a   (blank if a or b is missing)
7.          clear ← CI of Δ excludes 0 (R/P/F1) | Δ ≠ 0 (coverage) | Wilson intervals disjoint (success)
8.          dev ← a − ref(tool, vo, m);  within ← dev inside the E0 tolerance of m
9.          append row → comparison.csv
10. draw coverage.png, rpf1_reentrancy.png, time_success.png (2024 blue, 2026 orange, CI bars)
```

## Step 8 · Hashing of the final results

| Item | Specification |
| --- | --- |
| Purpose | Give each final result file a fingerprint that can be anchored on-chain (Step 9) and checked later (Step 10). Anyone can then download a file and prove it is exactly the file we reported: if one byte changes, the hash changes. Without it, the on-chain record would have nothing to compare against. |
| Input | All files in `results/final/` after milestone M3 (frozen): the CSV files of Steps 5–7 and the PNG figures of Step 7, e.g. `reentrancy_metrics.csv`, `comparison.csv`, `coverage.png`. Release tag (default `v1.0`) and base URL of the GitHub release (`https://github.com/thaovyvy85/blockchain/releases/download`). |
| Processing | See pseudo-code below. For each file, in name order: h = SHA-256 of its exact bytes, written as "0x" + 64 hex characters (= Vyper `bytes32`). label = `IS355-<file name without extension>-<release>`. uri = `<base URL>/<release>/<file name>`. `manifest.json` itself and hidden files are not hashed. |
| Parameters | Hash = SHA-256 (standard, 32 bytes, fits `bytes32`). Read in 1 MiB blocks. label ≤ 64 characters and uri ≤ 128 characters, matching `String[64]` and `String[128]` in `ResultRegistry.vy`. Release = `v1.0` for the final run. |
| Libraries / tools | Python [3.10+] standard library only (hashlib, json); `pipeline/hash_results.py` (last command of `make metrics`). |
| Output | `results/final/manifest.json`, one object per file, keys sorted, e.g. `{"bytes": 1234, "file": "reentrancy_metrics.csv", "label": "IS355-reentrancy_metrics-v1.0", "sha256": "0x9f86…0a08", "uri": "https://github.com/thaovyvy85/blockchain/releases/download/v1.0/reentrancy_metrics.csv"}`. Goes to Step 9 (`register(sha256, label, uri)`). |
| Runs | Off-chain: `pipeline/hash_results.py`. |
| Correctness check | Unit tests in `tests/test_hash_results.py` (5 tests, pass): (1) the empty file gives the known SHA-256 vector `0xe3b0c442…b855`; (2) the result equals Python `hashlib` and has 66 characters (bytes32); (3) changing one byte changes the hash; (4) the manifest is sorted, respects the length limits, and running the script twice gives a byte-identical `manifest.json` (same file → same hash); (5) a URI longer than 128 characters is rejected. Before Step 9, the hash of each file can also be checked by hand with `sha256sum` (Linux) or `Get-FileHash` (Windows). |
| Errors & edge cases | Label or URI too long: the script stops with an error before anything is registered. Two files with identical bytes get the same hash: warning, because `register` would revert on the duplicate. Line endings: CSV and JSON are marked `-text` in `.gitattributes`, so Git on Windows does not change LF to CRLF and the hash of a checked-out file equals the hash of the released file. PNG metadata: figures are saved without a software/date tag so that re-drawing the same data gives the same bytes. File changed after hashing: the release must be re-hashed and given a new tag (e.g. `v1.1`); old hashes stay on-chain as history. |
| Est. run time | Estimated: under 1 s (about 10 files of a few hundred KB). |
| Improvement | I2 (on-chain anchoring of the results). |

**Pseudo-code (Step 8)**

```
1. files ← sorted files in results/final/, except manifest.json and hidden files
2. for each file f:
3.     h ← "0x" + SHA-256(bytes of f)          # 66 characters = bytes32
4.     label ← "IS355-" + stem(f) + "-" + release;   assert len(label) ≤ 64
5.     uri ← base_url + "/" + release + "/" + name(f);  assert len(uri) ≤ 128
6.     if h already seen: warn (duplicate content)
7.     append {bytes, file, label, sha256: h, uri}
8. write manifest.json (keys sorted, LF line endings)
```
