#!/usr/bin/env bash
# Step 3 - Batch execution with SmartBugs 2.2.0
#
# Runs every tool version in tools/tool_versions.csv on the 143 SmartBugs-Curated
# files, 3 runs, 1-hour timeout. One task = (tool version x contract).
# Output: results/raw/<smartbugs_id>/<run>/<category>/<file>/
#           smartbugs.json  task log (filename, runid, result.duration, result.exit_code, solc, tool)
#           result.log      tool console output
#           result.tar      raw tool output
#           result.json     parsed findings, errors, fails (--json)
#         results/raw/run_log.csv, results/raw/env.json
#
# Usage:  bash pipeline/run_smartbugs.sh
# Env:    SMARTBUGS_DIR  path to a SmartBugs 2.2.0 checkout   (default: ../smartbugs)
#         RUNS           runs to execute                       (default: "1 2 3")
#         TIMEOUT        seconds per task                      (default: 3600, as in Li et al. 2024)
#         PROCESSES      tasks in parallel                     (default: 4, same for every tool version)
#         MEM_LIMIT      memory per container                  (default: 4g)
#         TOOLS          override tool ids, e.g. "slither-0.9.3 slither-0.11.6"
#         FILES          override file pattern relative to the dataset (default: "**/*.sol")
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SMARTBUGS_DIR="${SMARTBUGS_DIR:-$ROOT/../smartbugs}"
DATASET="$ROOT/data/smartbugs-curated/dataset"
RAW="$ROOT/results/raw"
RUNS="${RUNS:-1 2 3}"
TIMEOUT="${TIMEOUT:-3600}"
PROCESSES="${PROCESSES:-4}"
MEM_LIMIT="${MEM_LIMIT:-4g}"
FILES="${FILES:-**/*.sol}"

die() { echo "ERROR: $*" >&2; exit 1; }

[ -x "$SMARTBUGS_DIR/smartbugs" ] || die "SmartBugs not found at $SMARTBUGS_DIR (set SMARTBUGS_DIR)"
[ -d "$DATASET" ] || die "dataset not found at $DATASET (git submodule update --init, commit 230e649)"
command -v docker >/dev/null || die "docker not found"

# Tool ids: column smartbugs_id of tools/tool_versions.csv, unless TOOLS is set
if [ -z "${TOOLS:-}" ]; then
  TOOLS=$(python3 - "$ROOT/tools/tool_versions.csv" <<'EOF'
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
print(" ".join(r["smartbugs_id"].strip() for r in rows if r.get("smartbugs_id", "").strip()))
EOF
)
fi
[ -n "$TOOLS" ] || die "no tools: fill tools/tool_versions.csv (tool,version,smartbugs_id,image,digest) or set TOOLS"

# Tool folders kept in this repo (e.g. slither-0.9.3, not shipped with SmartBugs) are copied into SmartBugs
for t in $TOOLS; do
  if [ -s "$ROOT/tools/$t/config.yaml" ]; then
    rm -rf "$SMARTBUGS_DIR/tools/$t"
    cp -r "$ROOT/tools/$t" "$SMARTBUGS_DIR/tools/$t"
    # scripts must be executable inside the container (Windows checkouts and git may drop the bit)
    chmod -R a+rx "$SMARTBUGS_DIR/tools/$t/scripts" 2>/dev/null || true
    if [ -f "$ROOT/tools/$t/docker/Dockerfile" ]; then
      image=$(awk '/^image:/{print $2}' "$ROOT/tools/$t/config.yaml")
      docker image inspect "$image" >/dev/null 2>&1 || docker build -t "$image" "$ROOT/tools/$t/docker"
    fi
  fi
  [ -d "$SMARTBUGS_DIR/tools/$t" ] || die "tool $t not found in SmartBugs or in tools/"
done

N_FILES=$(cd "$DATASET" && python3 -c "import glob,sys; print(len(glob.glob(sys.argv[1], recursive=True)))" "$FILES")
N_TOOLS=$(wc -w <<<"$TOOLS")
mkdir -p "$RAW"

python3 - "$RAW/env.json" "$SMARTBUGS_DIR" <<'EOF'
import json, os, platform, subprocess, sys
def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""
env = {
    "cpu": sh("grep -m1 'model name' /proc/cpuinfo | cut -d: -f2").strip(),
    "cores": os.cpu_count(),
    "ram_gb": sh("free -g | awk '/Mem:/{print $2}'"),
    "os": platform.platform(),
    "docker": sh("docker --version"),
    "smartbugs_commit": sh(f"git -C {sys.argv[2]} rev-parse --short HEAD"),
}
json.dump(env, open(sys.argv[1], "w"), indent=2)
print(env)
EOF

[ -f "$RAW/run_log.csv" ] || echo "run,start,end,tools,files,timeout,processes" > "$RAW/run_log.csv"

for run in $RUNS; do
  echo "== run $run: $N_TOOLS tool versions x $N_FILES files = $((N_TOOLS * N_FILES)) tasks"
  start=$(date -Iseconds)
  # shellcheck disable=SC2086
  "$SMARTBUGS_DIR/smartbugs" -t $TOOLS -f "$DATASET:$FILES" --runid "$run" \
    --timeout "$TIMEOUT" --processes "$PROCESSES" --mem-limit "$MEM_LIMIT" --json \
    --results "$RAW/\${TOOL}/\${RUNID}/\${RELDIR}/\${FILENAME}"
  end=$(date -Iseconds)
  echo "$run,$start,$end,$(tr ' ' ';' <<<"$TOOLS"),$N_FILES,$TIMEOUT,$PROCESSES" >> "$RAW/run_log.csv"

  # Correctness check: one task folder (with smartbugs.json) per tool version x file
  got=0
  for t in $TOOLS; do
    [ -d "$RAW/$t/$run" ] && got=$((got + $(find "$RAW/$t/$run" -name smartbugs.json | wc -l)))
  done
  if [ "$got" -ne $((N_TOOLS * N_FILES)) ]; then
    echo "WARNING: run $run has $got task logs, expected $((N_TOOLS * N_FILES)); re-run the same command to fill the gaps (finished tasks are skipped)" >&2
  fi
done
echo "Done. Next: python pipeline/parse_results.py"
