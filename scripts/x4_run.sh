#!/usr/bin/env bash
# X4 (Week 6, RQ-B), Slither part: Slither 0.9.3 and 0.11.6 on the 31 twin pairs.
#
# Each pair = the 0.4 original (SmartBugs-Curated 230e649) and its 0.8 twin (twins/sol08, twin_rules v1,
# listed in twins/units.csv). One run, T1 settings: SmartBugs 2.2.0, timeout 3,600 s, 4 GB per container,
# P=4 for Slither. Not part of the registered T1 run.
#
# Input built under $X4_INPUT:  sol04/reentrancy/<file>  and  sol08/reentrancy/<file>
# Output: results/raw/x4/<tool-id>/1/<sol04|sol08>/reentrancy/<file>/   (gitignored)
#         results/raw/x4/{inputs.sha256, run_info.txt, run_log.csv, sol04/, sol08/}
# Then:   python3 e0/x4_slither.py
#
# Run inside WSL from the repo clone (as for T1 and S4):
#   bash scripts/x4_run.sh
# Env: SMARTBUGS_DIR (default ../smartbugs), X4_INPUT (default ~/x4-input), X4_TOOLS (default both Slither versions)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SMARTBUGS_DIR="${SMARTBUGS_DIR:-$ROOT/../smartbugs}"
DATASET="$ROOT/data/smartbugs-curated/dataset"
X4_INPUT="${X4_INPUT:-$HOME/x4-input}"
RAW="$ROOT/results/raw/x4"
TIMEOUT=3600
MEM_LIMIT=4g
PROCESSES=4
TOOLS="${X4_TOOLS:-slither-0.9.3 slither-0.11.6}"
SLITHER093_LAYERS=496586f068a1   # prefix of sha256 of RootFS.Layers of Vy's image (CLAUDE.md)
N_EXPECTED=31

die() { echo "ERROR: $*" >&2; exit 1; }
[ -x "$SMARTBUGS_DIR/smartbugs" ] || die "SmartBugs not found at $SMARTBUGS_DIR"
[ "$(git -C "$SMARTBUGS_DIR" rev-parse --short=8 HEAD)" = "a2460036" ] || echo "WARNING: SmartBugs is not at a2460036" >&2
[ -d "$DATASET/reentrancy" ] || die "dataset not found at $DATASET (commit 230e649)"
[ "$(git -C "$ROOT/data/smartbugs-curated" rev-parse --short=7 HEAD 2>/dev/null)" = "230e649" ] \
  || echo "WARNING: data/smartbugs-curated is not at 230e649" >&2
[ -f "$ROOT/twins/units.csv" ] || die "twins/units.csv missing (git pull origin main)"
command -v docker >/dev/null || die "docker not found"
docker info >/dev/null 2>&1 || die "docker daemon not reachable (start Docker Desktop)"

# slither-0.9.3 must be Vy's image; SmartBugs would otherwise use or rebuild a different one
if [[ " $TOOLS " == *" slither-0.9.3 "* ]]; then
  docker image inspect smartbugs/slither:0.9.3 >/dev/null 2>&1 || die "smartbugs/slither:0.9.3 missing: docker load -i Vy's tar"
  got=$(docker image inspect smartbugs/slither:0.9.3 --format '{{json .RootFS.Layers}}' | sha256sum | cut -c1-12)
  [ "$got" = "$SLITHER093_LAYERS" ] || die "smartbugs/slither:0.9.3 layers $got != $SLITHER093_LAYERS (not Vy's build)"
  rm -rf "$SMARTBUGS_DIR/tools/slither-0.9.3"
  cp -r "$ROOT/tools/slither-0.9.3" "$SMARTBUGS_DIR/tools/slither-0.9.3"
  chmod -R a+rx "$SMARTBUGS_DIR/tools/slither-0.9.3/scripts" 2>/dev/null || true
fi

# Build the paired input from twins/units.csv: same file names on both sides
rm -rf "$X4_INPUT"
mkdir -p "$X4_INPUT/sol04/reentrancy" "$X4_INPUT/sol08/reentrancy"
n=0
while IFS=$'\t' read -r file twin; do
  [ -f "$DATASET/$file" ] || die "original $file not in dataset"
  [ -f "$ROOT/$twin" ] || die "twin $twin missing"
  cp "$DATASET/$file" "$X4_INPUT/sol04/$file"
  cp "$ROOT/$twin" "$X4_INPUT/sol08/$file"
  n=$((n + 1))
done < <(python3 - "$ROOT/twins/units.csv" <<'EOF'
import csv, sys
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
    print(f"{r['file']}\t{r['twin_path']}")
EOF
)
[ "$n" -eq "$N_EXPECTED" ] || die "$n pairs in twins/units.csv, expected $N_EXPECTED"
(cd "$X4_INPUT" && sha256sum sol04/reentrancy/*.sol sol08/reentrancy/*.sol) > "$X4_INPUT/inputs.sha256"

mkdir -p "$RAW"
if [ -f "$RAW/inputs.sha256" ] && ! cmp -s "$RAW/inputs.sha256" "$X4_INPUT/inputs.sha256"; then
  die "inputs changed since the last run in $RAW: move that folder away before running again"
fi
cp "$X4_INPUT/inputs.sha256" "$RAW/inputs.sha256"
rm -rf "$RAW/sol04" "$RAW/sol08"
cp -r "$X4_INPUT/sol04" "$X4_INPUT/sol08" "$RAW/"   # sources next to results, for line lookup
{
  echo "repo commit: $(git -C "$ROOT" rev-parse --short HEAD)"
  echo "twins commit: $(git -C "$ROOT" log -1 --format=%h -- twins/sol08 twins/units.csv)"
  echo "smartbugs: $(git -C "$SMARTBUGS_DIR" rev-parse --short HEAD)"
  echo "dataset: $(git -C "$ROOT/data/smartbugs-curated" rev-parse --short HEAD 2>/dev/null || echo n/a)"
  echo "docker: $(docker --version)"
  for t in $TOOLS; do
    img=$(awk '/^image:/{print $2}' "$SMARTBUGS_DIR/tools/$t/config.yaml")
    echo "$t image $img id $(docker image inspect "$img" --format '{{.Id}}' 2>/dev/null || echo missing)"
  done
  echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)"
  echo "memory_gb: $(free -g | awk '/Mem:/{print $2}')"
  echo "settings: timeout=$TIMEOUT mem_limit=$MEM_LIMIT processes=$PROCESSES runs=1"
} > "$RAW/run_info.txt"
[ -f "$RAW/run_log.csv" ] || echo "start,end,tools,processes" > "$RAW/run_log.csv"

start=$(date -Iseconds)
echo "== $TOOLS (P=$PROCESSES): $(( $(wc -w <<<"$TOOLS") * 2 * n )) tasks"
# shellcheck disable=SC2086
"$SMARTBUGS_DIR/smartbugs" -t $TOOLS -f "$X4_INPUT:**/*.sol" --runid 1 \
  --timeout "$TIMEOUT" --processes "$PROCESSES" --mem-limit "$MEM_LIMIT" --json \
  --results "$RAW/\${TOOL}/\${RUNID}/\${RELDIR}/\${FILENAME}"
end=$(date -Iseconds)
echo "$start,$end,$(tr ' ' ';' <<<"$TOOLS"),$PROCESSES" >> "$RAW/run_log.csv"

got=0
for t in $TOOLS; do got=$((got + $(find "$RAW/$t" -name smartbugs.json 2>/dev/null | wc -l))); done
want=$(( $(wc -w <<<"$TOOLS") * 2 * n ))
echo "task logs: $got / $want"
[ "$got" -eq "$want" ] || echo "WARNING: re-run the same command to fill the gaps (finished tasks are skipped)" >&2
echo "Done. Next: python3 e0/x4_slither.py"
