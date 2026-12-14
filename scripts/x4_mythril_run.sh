#!/usr/bin/env bash
# X4 (Week 6, RQ-B), Mythril part: Mythril 0.23.15 and 0.24.8 on the 31 twin pairs, SAME internal limit (N3).
#
# SmartBugs gives Mythril 0.23.15 --execution-timeout = 80% of the task timeout, but 0.24.8 = 90%.
# Here both get 80% (2,880 s of 3,600 s). 0.24.8 runs through a copy of its SmartBugs tool folder named
# "mythril-0.24.8+l80", in which only 90% -> 80% is changed; the T1 tool folders are not touched.
# pipeline/parse_results.py reads that id as tool mythril, version 0.24.8+l80, so these results cannot be
# mistaken for the registered T1 configuration.
#
# One run; other settings as T1: SmartBugs 2.2.0, timeout 3,600 s, 4 GB per container, 2 Mythril at a time.
# Two workers each take one unit (4 tasks: 2 versions x 0.4/0.8) and run it one task at a time. Units go from
# fastest to slowest (T1 run 2 times), so if the run is stopped early the finished pairs are complete.
#
# Output: results/raw/x4-mythril/<tool-id>/1/<sol04|sol08>/reentrancy/<file>/   (gitignored)
#         results/raw/x4-mythril/{inputs.sha256, run_info.txt, run_log.csv, logs/, sol04/, sol08/}
#
# Run inside WSL from the repo clone, detached from the terminal:
#   X4_DRY_RUN=1 bash scripts/x4_mythril_run.sh                          # checks and plan only
#   nohup bash scripts/x4_mythril_run.sh > ~/x4-mythril.out 2>&1 &
# After an interruption start Docker and repeat the command: finished tasks are skipped.
# Env: SMARTBUGS_DIR (default ../smartbugs), X4_INPUT (default ~/x4-mythril-input), X4_DRY_RUN
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SMARTBUGS_DIR="${SMARTBUGS_DIR:-$ROOT/../smartbugs}"
DATASET="$ROOT/data/smartbugs-curated/dataset"
X4_INPUT="${X4_INPUT:-$HOME/x4-mythril-input}"
RAW="$ROOT/results/raw/x4-mythril"
TIMEOUT=3600
MEM_LIMIT=4g
WORKERS=2
T_OLD=mythril-0.23.15
T_NEW=mythril-0.24.8+l80
N_EXPECTED=31

die() { echo "ERROR: $*" >&2; exit 1; }
[ -x "$SMARTBUGS_DIR/smartbugs" ] || die "SmartBugs not found at $SMARTBUGS_DIR"
SMARTBUGS_DIR="$(cd "$SMARTBUGS_DIR" && pwd)"
[ "$(git -C "$SMARTBUGS_DIR" rev-parse --short=8 HEAD)" = "a2460036" ] || die "SmartBugs is not at a2460036"
[ -d "$DATASET/reentrancy" ] || die "dataset not found at $DATASET (commit 230e649)"
[ -f "$ROOT/twins/units.csv" ] || die "twins/units.csv missing (update the clone)"
[ -f "$ROOT/results/status.csv" ] || die "results/status.csv missing (update the clone)"

mkdir -p "$RAW/logs"
exec 9> "$RAW/.lock"
flock -n 9 || die "another x4_mythril_run.sh is still running"

# --- Same internal limit for both versions ---
NEW_DIR="$SMARTBUGS_DIR/tools/$T_NEW"
rm -rf "$NEW_DIR"
cp -r "$SMARTBUGS_DIR/tools/mythril-0.24.8" "$NEW_DIR"
sed -i -e 's/TIMEOUT\*9+9/TIMEOUT*8+9/' -e 's/TIMEOUT \* 90%/TIMEOUT * 80%/' -e 's/remaining 10%/remaining 20%/' \
  "$NEW_DIR"/scripts/do_*.sh
for t in "$T_OLD" "$T_NEW"; do
  grep -qF 'TO=$(( (TIMEOUT*8+9)/10 ))' "$SMARTBUGS_DIR/tools/$t/scripts/do_solidity.sh" \
    || die "$t does not use the 80% internal limit"
done
LIMIT=$(( (TIMEOUT*8+9)/10 ))

# --- Paired input from twins/units.csv: same file names on both sides ---
rm -rf "$X4_INPUT"
mkdir -p "$X4_INPUT/sol04/reentrancy" "$X4_INPUT/sol08/reentrancy"
# stdout: file <tab> twin path, fastest unit first (T1 run 2, both Mythril versions added)
PLAN=$(python3 - "$ROOT/twins/units.csv" "$ROOT/results/status.csv" <<'EOF'
import csv, sys
t = {}
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
    if r["tool"].lower() == "mythril" and r["run"] == "2":
        t[r["file"]] = t.get(r["file"], 0) + float(r["time_s"] or 0)
units = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
for r in sorted(units, key=lambda r: t.get(r["file"], float("inf"))):
    print(f"{r['file']}\t{r['twin_path']}")
EOF
)
FILES=()
while IFS=$'\t' read -r file twin; do
  [ -f "$DATASET/$file" ] || die "original $file not in dataset"
  [ -f "$ROOT/$twin" ] || die "twin $twin missing"
  cp "$DATASET/$file" "$X4_INPUT/sol04/$file"
  cp "$ROOT/$twin" "$X4_INPUT/sol08/$file"
  FILES+=("$file")
done <<<"$PLAN"
n=${#FILES[@]}
[ "$n" -eq "$N_EXPECTED" ] || die "$n pairs in twins/units.csv, expected $N_EXPECTED"
(cd "$X4_INPUT" && sha256sum sol04/reentrancy/*.sol sol08/reentrancy/*.sol) > "$X4_INPUT/inputs.sha256"
if [ -f "$RAW/inputs.sha256" ] && ! cmp -s "$RAW/inputs.sha256" "$X4_INPUT/inputs.sha256"; then
  die "inputs changed since the last run in $RAW: move that folder away before running again"
fi

count_done() { find "$RAW/$T_OLD" "$RAW/$T_NEW" -name smartbugs.json 2>/dev/null | wc -l || true; }
want=$((4 * n))
mem_gb=$(free -g | awk '/Mem:/{print $2}')
[ "$mem_gb" -ge 9 ] || echo "WARNING: WSL sees $mem_gb GB, T1 used 9-10 GB (.wslconfig memory=10GB, then wsl --shutdown)" >&2
echo "== $T_OLD and $T_NEW, internal limit $LIMIT s, $WORKERS at a time: $want tasks, $(count_done) already done"

if [ -n "${X4_DRY_RUN:-}" ]; then
  printf '%s\n' "${FILES[@]}" | nl
  echo "Dry run: nothing analysed."
  exit 0
fi

# --- Docker checks ---
command -v docker >/dev/null || die "docker not found"
docker info >/dev/null 2>&1 || die "docker daemon not reachable (start Docker Desktop)"
for v in 0.23.15 0.24.8; do
  docker image inspect "smartbugs/mythril:$v" >/dev/null 2>&1 || die "image missing: docker pull smartbugs/mythril:$v"
done
others=$(docker ps --format '{{.Names}} ({{.Image}})')
[ -z "$others" ] || echo "WARNING: other containers are running and take memory/CPU from Mythril: $others" >&2

cp "$X4_INPUT/inputs.sha256" "$RAW/inputs.sha256"
rm -rf "$RAW/sol04" "$RAW/sol08"
cp -r "$X4_INPUT/sol04" "$X4_INPUT/sol08" "$RAW/"   # sources next to results, for line lookup
start=$(date -Iseconds)
{
  echo "--- session $start"
  echo "repo commit: $(git -C "$ROOT" rev-parse --short HEAD)"
  echo "twins commit: $(git -C "$ROOT" log -1 --format=%h -- twins/sol08 twins/units.csv)"
  echo "smartbugs: $(git -C "$SMARTBUGS_DIR" rev-parse --short HEAD)"
  echo "docker: $(docker --version)"
  for v in 0.23.15 0.24.8; do
    echo "image smartbugs/mythril:$v id $(docker image inspect "smartbugs/mythril:$v" --format '{{.Id}}')"
  done
  echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)"
  echo "memory_gb: $mem_gb"
  echo "settings: timeout=$TIMEOUT internal_limit=$LIMIT (both versions) mem_limit=$MEM_LIMIT parallel=$WORKERS runs=1"
} >> "$RAW/run_info.txt"
[ -f "$RAW/run_log.csv" ] || echo "start,end,tools,processes" > "$RAW/run_log.csv"

run_unit() {   # $1 = file, e.g. reentrancy/simple_dao.sol
  local log
  log="$RAW/logs/$(basename "$1" .sol).log"
  echo "$(date '+%d/%m %H:%M') start $1"
  if "$SMARTBUGS_DIR/smartbugs" -t "$T_OLD" "$T_NEW" -f "$X4_INPUT:sol04/$1" "$X4_INPUT:sol08/$1" --runid 1 \
       --timeout "$TIMEOUT" --processes 1 --mem-limit "$MEM_LIMIT" --json --log "$log" \
       --results "$RAW/\${TOOL}/\${RUNID}/\${RELDIR}/\${FILENAME}" > "$log.out" 2>&1; then
    echo "$(date '+%d/%m %H:%M') done  $1"
  else
    echo "$(date '+%d/%m %H:%M') ERROR $1, see $log.out"
  fi
}
export -f run_unit
export SMARTBUGS_DIR X4_INPUT RAW TIMEOUT MEM_LIMIT T_OLD T_NEW

printf '%s\0' "${FILES[@]}" | xargs -0 -n 1 -P "$WORKERS" bash -c 'run_unit "$1"' _

echo "$start,$(date -Iseconds),$T_OLD;$T_NEW,$WORKERS" >> "$RAW/run_log.csv"
got=$(count_done)
echo "task logs: $got / $want"
[ "$got" -eq "$want" ] || echo "WARNING: re-run the same command to fill the gaps (finished tasks are skipped)" >&2
