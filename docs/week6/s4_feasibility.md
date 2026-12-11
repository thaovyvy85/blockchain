# S4 feasibility: which tools can analyse the 0.8 twins? (pilot, 5 pairs)

Run 10–11/12/2026 (Trâm Anh). Pilot only, one run, not part of the registered T1 run.
Input: the 5 pilot pairs of `twins/pilot` (twin_rules v1, Ý, commit `f4b194d` on `y-twins`): units 1, 6, 23, 26, 30.
0.4 side = SmartBugs-Curated `230e649`; 0.8 side = twin (`pragma solidity 0.8.19`).
Settings as T1: SmartBugs 2.2.0 `a2460036`, timeout 3,600 s, 4 GB per container, Mythril P=2, others P=4;
images by the digests in `tools/tool_versions.csv`, `slither-0.9.3` = Vy's image (layer chain `496586f068a1`).
Machine: i7-13700H; Docker Desktop engine 29.9.2 (CLI 29.1.3 in WSL).
First run 10–11/12: WSL2 without `.wslconfig` (7 GB visible), a `postgres` container running.
Re-run 11/12 of the two uncertain tasks (Mythril 0.24.8 on twins of units 1 and 6) under T1 conditions:
`.wslconfig` `memory=10GB` (`free -g` = 9), other containers stopped, P=2. Their first-run results are kept in
`results/raw/s4-pilot-firstrun/` for comparison; the table below uses the re-run.

### Interrupted first run

- Session 1 (10/12 23:31 to about 11/12 00:27): 12 Mythril tasks finished, then the machine was shut down by hand.
  Docker stopped with it. The two tasks running at that moment were **Mythril 0.24.8 on the twins of units 1
  and 6** (tasks 12 and 14 of 20 in the SmartBugs log; their task folders had no `smartbugs.json`).
- Session 2 (11/12 from 10:32, after restarting Docker): SmartBugs skipped the 12 finished tasks and re-ran the two
  interrupted ones **from scratch** in new containers (a task folder without `smartbugs.json` is re-run), then ran
  the remaining 6 Mythril tasks and all 30 Slither/SmartCheck tasks.
- Effect on the result: none on the two layers. Every task is an independent container and no task was assembled
  from two sessions. The timeout and segmentation fault of those two tasks happened in session 2, in complete runs;
  they come from the first-run conditions (7 GB, postgres, one run each), not from the shutdown, and they did not
  repeat under T1 conditions (note 3).
- Effect on timing: first-run durations come from two boots of the machine and from 7 GB, so they are not
  comparable with T1 times. S4 reports no time result; do not quote first-run times in the report.
- For X4: before a long run disable sleep, pause Windows Update and keep the charger in (as in the T1 guide);
  start the run detached from the terminal so a closed window or ended session does not stop it; after an
  interruption start Docker first, then repeat the same command (finished tasks are skipped).

Reproduce: `bash scripts/s4_run.sh` (in the WSL clone), then `python3 scripts/s4_feasibility.py`.
Raw: `results/raw/s4-pilot/` (gitignored). Tables: `results/tables/Tab_S4_feasibility.csv`, `results/processed/S4_tasks.csv`.

## Result (two layers)

Layer 1 = the task produced an analysis. Layer 2 = among those, the labelled unit (file, contract, function)
is reported by a Reentrancy detector of that version (detector sets as in `scripts/rq2_analysis.py`).

| Tool | 0.4 ran | 0.4 detected | 0.8 ran | 0.8 detected | Non-success on 0.8 |
|---|---|---|---|---|---|
| Slither 0.9.3 | 5/5 | 5/5 | 5/5 | 5/5 | – |
| Slither 0.11.6 | 4/5 | 4/4 | 5/5 | 5/5 | – (0.4 fail: `reentrancy_cross_function.sol`, same as T1 run 2) |
| Mythril 0.23.15 | 5/5 | 5/5 | 4/5 | 4/4 | unit 1: SmartBugs could not package the output (see below) |
| Mythril 0.24.8 | 5/5 | 5/5 | 5/5 | 5/5 | – (after the re-run of units 1 and 6, see note 3) |
| SmartCheck 2.0 | 5/5 | n/a | 0/5 | n/a | all 5: ANTLR parse errors (`no viable alternative at input '.call{'`) |

## Notes for the X4 decision

1. **SmartCheck cannot parse 0.8.** It exits normally and SmartBugs marks the task as success, but every
   twin log has 1–7 syntax errors from SmartCheck's grammar, and the findings come from a partial tree
   (e.g. `simple_dao.sol` 6 findings on 0.4, 1 on 0.8). `s4_feasibility.py` reports these as `parse_error`.
   SmartCheck also has no Reentrancy detector in `tools/detector_map.csv`. Proposal: exclude SmartCheck from
   X4 and report it as a compatibility result (rule S4 in `research_questions.md`).
2. **Both Slither versions analyse all 5 twins and detect all 5 labelled units.** Slither 0.11.6 fails on the
   0.4 original of `reentrancy_cross_function.sol` but succeeds on its twin: a first example for RQ-B of a miss
   caused by syntax support, not detection. Keep both Slither versions in X4.
3. **Both Mythril versions analyse 0.8, but the twins are slower.** All 5 twins are analysed and all labelled
   units detected, except one task that SmartBugs could not package (below).
   - Mythril 0.24.8, re-run under T1 conditions: unit 1 twin succeeded in 3,935 s (0.4 original: 1,420 s) and
     reports SWC-107 in `PERSONAL_BANK.Collect` line 54; unit 6 twin succeeded in 2,104 s (0.4: 645 s) and
     reports `TokenBank.WithdrawToHolder` line 94. In the first run (7 GB, postgres running) the same two tasks
     ended with a Docker timeout (3,612 s) and a segmentation fault (66 s). With the memory of T1 neither failure
     repeated, so they are not counted as compatibility failures. One re-run each: this shows the failures are
     not deterministic, not that they can never occur.
   - Unit 1 at 3,935 s is above the 3,240 s internal limit SmartBugs gives Mythril 0.24.8 (`tool_timeout`
     territory): the result may be cut short by the limit, so in X4 report the limit next to every Mythril number (N3).
   - Mythril 0.23.15 on the unit 1 twin did finish (3,231 s, first run): its JSON in `result.log` has
     `success: true` and SWC-107 issues in `Collect` (line 54, the labelled line), but SmartBugs stored
     `output: None` and no `result.json`, so the task is counted as `other_error`. This is a SmartBugs-side
     failure, not a parsing failure of the tool. Not re-run.
   Proposal: keep both Mythril versions in X4, run X4 under T1 conditions (10 GB, no other containers), and
   record task status as layer 1.
4. Five pairs are a pilot. The rates above are counts on 5 files, not estimates for the 31 units.
