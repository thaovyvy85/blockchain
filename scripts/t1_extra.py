"""M3 extras: machine speed factor from the Slither 0.9.3 calibration, and the T1-05 (Aderyn) kit file.

  python3 scripts/t1_extra.py
Inputs : results/logs/run_meta/run-*/results/raw/run_log.csv (calib rows), results/raw/T1-04_runs.csv
Outputs: results/tables/Tab_T1_speed_factor.csv
         results/raw/T1-05_runs.csv  Aderyn 0.6.8 vs Slither 0.11.6 / 0.9.3, one row per task; time_s rows of
                                     run 3 dropped (DEVIATIONS rows 12-13), success rows of all 3 runs kept
"""
import csv
import statistics as st
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = {"1": ("nhi", "run-1-nhi"), "2": ("tram-anh", "run-2-tramanh"), "3": ("nguyen", "run-3-nguyen")}
REF = "2"  # fastest calibration = factor 1


def calib_seconds(folder):
    with open(ROOT / "results/logs/run_meta" / folder / "results/raw/run_log.csv", newline="") as f:
        r = next(x for x in csv.DictReader(f) if x["run"] == "calib")
    return (datetime.fromisoformat(r["end"]) - datetime.fromisoformat(r["start"])).total_seconds()


def main():
    with open(ROOT / "results/raw/T1-04_runs.csv", newline="") as f:
        t104 = list(csv.DictReader(f))
    fields = list(t104[0].keys())

    # speed factor
    cal = {run: calib_seconds(folder) for run, (_, folder) in RUNS.items()}
    sl = {run: st.mean(float(r["value"]) for r in t104 if r["method"] == "slither-0.9.3"
                       and r["metric"] == "time_s" and r["machine"] == m) for run, (m, _) in RUNS.items()}
    out = ROOT / "results/tables/Tab_T1_speed_factor.csv"
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run", "machine", "calib_31_files_s", "calib_factor_vs_run2",
                    "slither093_mean_task_s", "slither093_factor_vs_run2"])
        for run, (m, _) in RUNS.items():
            w.writerow([run, m, f"{cal[run]:.0f}", f"{cal[run] / cal[REF]:.2f}",
                        f"{sl[run]:.4f}", f"{sl[run] / sl[REF]:.2f}"])
    print("wrote", out.relative_to(ROOT))

    # T1-05
    keep = {"aderyn-0.6.8", "slither-0.11.6", "slither-0.9.3"}
    rows = []
    for r in t104:
        if r["method"] not in keep or (r["metric"] == "time_s" and r["machine"] == RUNS["3"][0]):
            continue
        rows.append(dict(r, scenario_id="T1-05", hypothesis="H4"))
    out = ROOT / "results/raw/T1-05_runs.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("wrote", out.relative_to(ROOT), len(rows), "rows")


if __name__ == "__main__":
    main()
