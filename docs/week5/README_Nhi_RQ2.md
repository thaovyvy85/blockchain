# RQ2 (Nhi): T1-03, T2-01, H5, FP/FN review

Run (from the repository root, after Step 4 has produced results/findings.csv and results/status.csv for runs 1-3):

    python3 pipeline/parse_results.py
    python3 scripts/rq2_analysis.py                          # main analysis ([1] detector map for Mythril)
    python3 scripts/rq2_analysis.py --mythril-scope state    # sensitivity: Mythril StateChangeAfterCall only

Files
- scripts/rq2_analysis.py: T1-03 (R/P/F1, Wilson, paired cluster bootstrap B=10000 seed 355), T2-01 (3 matching rules),
  H5 (Jaccard between runs), FP breakdown, FP/FN review sample (seed 355)
- results/tables/: Tab_T1-03_reentrancy_metrics, Tab_T1-03_reentrancy_delta, Tab_T2-01_delta_f1, Tab_H5_run_agreement,
  Tab_T1-03_fp_breakdown_slither (+ *_mythril-state-only variants)
- results/raw/T2-01_runs*.csv
- results/processed/: T1-03_fp_fn_slither.csv (sample), T1-03_fp_fn_review_verdicts.csv (verdicts),
  T1-03_second_reviewer_items.csv (10 items for Nguyen, no verdicts), T1-03_FP_FN_review_Nhi.xlsx (with source code)
- docs/week5/paper/rq2_results.tex: RQ2 results and error analysis for Overleaf
- results/manifest_rows_nhi.csv: rows to append to results/RESULTS_MANIFEST.csv

Notes
- Mythril names in tools/detector_map.csv are snake case; findings use titles. The script compares slugs.
- 2026 Reentrancy detectors are not yet in tools/detector_map.csv; taken from T1-02 (both mappers agree).
- T1-02 mapping and the FP/FN review were drafted with Claude and reviewed by Nhi.
