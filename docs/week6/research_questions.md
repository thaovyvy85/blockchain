# Research questions (PA2-lite)

Status: proposed 09/12/2026, to be confirmed by the team on 10/12/2026.
Scope: SmartBugs-Curated (143 files, 142 on Solidity 0.4.x, 31 Reentrancy units) plus a twin set
of the 31 labelled Reentrancy units rewritten from Solidity 0.4 to 0.8. Full original benchmark (X2) is future work.

## Motivation

The Week 5 report measured Slither, Mythril, SmartCheck and Aderyn at their 2024 and 2026 versions.
The lecturer's feedback: the numbers are consistent, but the question in the title is wider than the data
(almost all code is 0.4.x, and Slither's recall drop comes from the newer version crashing on old syntax),
and no research problem is posed.

## Questions

| ID | Question | Experiment | Output |
|---|---|---|---|
| RQ-A | When a tool is upgraded, which labelled functions flip from detected to missed (and back), and what explains each flip? | X3: per-unit flip matrix, exact McNemar with Holm correction, cause classified from changelog, issue and commit | `e0/x3_flip.csv` |
| RQ-B | Is Slither's lower recall due to dropped support for old syntax, or to a change in detection capability? | X4: same vulnerable function in 0.4 and 0.8 syntax, run two tool versions, report two layers (task succeeded or not; detected or not among succeeded) | `e0/x4_slither.csv`, `e0/x4_mythril.csv` |
| RQ-C | Do our 2024-version findings reproduce Li et al.'s published per-finding results on the same files? | X1: per-finding comparison with the published CSV | `e0/x1_*.csv` |

## Rules

- No "worse" conclusion when the confidence interval contains 0.
- Tools that cannot parse 0.8 are excluded from the capability comparison and reported separately as a compatibility result (S4).
- Mythril internal limit must be identical across versions in any single table (N3).
- Pre-specified criteria and `results/DEVIATIONS.md` are kept (N4); rejected hypotheses are reported.
- On-chain registry is not a research question: it is described as a replication package (S2). The chain shows a hash existed at a time, not that the configuration was frozen before the run, nor that results are correct.
- Out of scope for this submission: X2 (full original benchmark), Sepolia gas numbers (factor 4.4 unexplained).
