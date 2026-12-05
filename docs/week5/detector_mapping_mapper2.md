# T1-02 · Detector mapping, mapper 2 (Nguyên)

Mapping file: `tools/detector_map_mapper2.csv` (one row per detector → type; `type_id` empty = no matching type of the 45; `confidence` high/medium/low).
Done independently: Nhi's mapping was not opened. Inputs only: detector lists in `tools/detectors/*.txt` (names + descriptions) and the type descriptions in `data/reference_li2024/taxonomy_45types.xlsx`.
Rule: a detector maps to a type only if its own description detects that weakness; style/gas/informational detectors are left unmapped.

## Result (types of 45 covered, detector level)

| Tool version | Detectors | Mapped | Types | Table 2 of [1] | Agree with Table 2 |
|---|---|---|---|---|---|
| Slither 0.9.3 | 84 | 35 | 34 | 43 | 34 (all of mine are in Table 2) |
| Slither 0.11.6 | 101 | 38 | 34 | – | – |
| Mythril 0.23.15 | 14 | 12 | 15 | 17 | 11 |
| Mythril 0.24.8 | 17 | 14 | 17 | – | – |
| SmartCheck 2.0 | 46 | 18 | 14 | 14 | 5 |
| Aderyn 0.6.8 | 88 | 27 | 26 | – | – |

**The 2024 check (43/17/14) is not reproduced at detector level.** Differences with Table 2:
- Slither 0.9.3: Table 2 also counts AC2, AC3, AC7, AC17, CR1, CR2, DS1, DS6, SM2; no Slither 0.9.3 detector describes these (e.g. no visibility detector, no signature detector). Mine has nothing Table 2 lacks.
- Mythril 0.23.15: Table 2 only: AC7, AC11, AR1, BM2, DS6, RE2 (0.23.15 has no TOD module); mine only: AC2 (ExternalCalls), BM3 (PredictableVariables), RE5, SM1 (ArbitraryJump).
- SmartCheck 2.0: Table 2 only: AC13, AC14, AC15, AC17, AC18, DS1, DS6, RE2, SM8; mine only: AC6 (SOLIDITY_TX_ORIGIN), AC7 (SOLIDITY_VISIBILITY), AR1 (DIV_MUL), BM1 (EXACT_TIME), DS2, DS3, DS4, DS5, SM4. Checked on a 300-dpi image of Table 2: the paper really leaves SmartCheck empty for tx.origin.

Interpretation: Table 2 of [1] was built by 3 auditors over 3.5 person-months from each tool's claimed rules, not only from detector names, so a name/description-level mapping cannot reproduce it exactly.

## 2024 → 2026 (the part that answers RQ1 / H1)

Measured with the **same** method in both years, so the difference is consistent:
- Slither 0.9.3 → 0.11.6: **no type gained, none lost** (34 → 34). New detectors (reentrancy-balance, return-bomb, gelato-unprotected-randomness, oracle/L2 checks) fall in types already covered or in none. Integer Overflow/Underflow (AR2) and TOD (BM2) are still not covered → **H1a rejected**; H1b holds.
- Mythril 0.23.15 → 0.24.8: **+2 types**: BM2 (TransactionOrderDependence) and DS5 (UnexpectedEther); none lost.
- SmartCheck: same version, 14 → 14 (control, H1c holds).
- Aderyn 0.6.8: 26 types (compare with Slither 0.11.6 at 34 on the same method).

On the Table 2 baseline (method of `tools/type_support.csv`: 2024 set + types of new detectors): Slither 43 → 43, Mythril 17 → 18 (DS5 new; BM2 already in Table 2), SmartCheck 14 → 14.

## Proposal for the reconciliation with mapper 1
1. Compare row by row (`tool, version, detector, type_id`); report agreement (Cohen's κ on detector → type) before discussing.
2. Report coverage two ways: E0 uses Table 2 (43/17/14 by construction); the 2024 vs 2026 Δ uses the detector-level mapping of both versions.
3. Record the detector-level vs Table 2 difference as a finding / limitation, not as an error.
