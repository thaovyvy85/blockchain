# T5-02 notes (Sepolia latency)

## Window 09-11h, run on 2026-11-30 (15 transactions, `scripts/measure_latency.py`)
- Contract: `ResultRegistry.vy` at `0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD` (deployment in block 12241525, `results/logs/T5-02_deployment.json`).
- Latency (send to receipt, polling 0.5 s): n = 15, median 11.65 s, p95 23.29 s, min 10.39 s, max 23.65 s.
  8 of 15 transactions took at most 15 s (one block of about 12 s), 7 took 22 to 24 s (two blocks). Block gaps between consecutive
  transactions were 1 or 2. With n = 15 the p95 rests on one or two values: indicative only.
- Effective gas price rounds to 0.0000 gwei (below 0.00005 gwei): the fee did not influence the latency.

## Window 20-22h, run on 2026-12-01 (15 transactions, same contract)
- n = 15, median 9.23 s, p95 28.00 s, max 31.11 s. Gas per call 1,026,889 to 1,026,901 (same as window 1).
- Both windows together (n = 30): median 11.18 s, p95 28.00 s, max 31.11 s. No duplicate tx hashes.
- Week 4 expectation: median 12-24 s and p95 24-36 s; H7 latency criterion: median <= 24 s (met in both windows).
  Medians are slightly below the expected range, p95 inside it. With n = 15 per window the p95 is indicative only.

## Observation to explain before the report (not yet understood)
- `gasUsed` of `register` on Sepolia: 1,026,889 to 1,026,901 for every call after the first, 1,124,809 for the first call.
  Anvil pilot of 18/11 (same contract, same label/uri sizes of 30 and 100 characters): 234,320 per call, first call +17,104.
  Ratio 4.4x per call; first-call extra 97,908 vs 17,104 (5.7x).
- If the first call differs from the later ones only by the `count` slot (zero to non-zero instead of non-zero to non-zero),
  the cost of one new storage slot on Sepolia is about 103,000 gas, against 22,100 in the Week 4 estimate (this is an
  inference, not a measurement of the schedule).
- Cause not verified. Candidates: the Sepolia fork prices state creation higher than the fork Anvil used in the pilot, or another
  cost changed. To check: open one transaction on Sepolia Etherscan and compare "Gas Used"; record `anvil --version` and the
  hardfork in the T5-01 / T5-04 runs; measure `ResultRegistryLite` on Sepolia as well and compare the ratio.
- H7 as registered compares the Anvil measurement with the estimate (within 2x). The Sepolia value is reported next to it, with
  this explanation, not instead of it.
