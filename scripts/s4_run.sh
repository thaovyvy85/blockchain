#!/usr/bin/env bash
# S4 feasibility (Week 6, RQ-B / X4): which tools can analyse the Solidity 0.8 twins?
#
# Runs SmartBugs 2.2.0 on the 5 pilot pairs: the 0.4 original (SmartBugs-Curated 230e649) and its
# 0.8 twin (twins/pilot, docs/week6/twin_rules.md). One run, same settings as T1 (timeout 3,600 s,
# 4 GB per container, Mythril P=2, other tools P=4). Not part of the registered T1 run.
#
# Input built under $S4_INPUT:  sol04/reentrancy/<file>  and  sol08/reentrancy/<file>
# Output:  results/raw/s4-pilot/<tool>/1/<sol04|sol08>/reentrancy/<file>/  (gitignored)
# Then:    python3 scripts/s4_feasibility.py
#
# Run inside WSL from the repo clone (Docker bind mounts on /mnt/<drive> paths with spaces are unreliable):
#   bash scripts/s4_run.sh
# Env: SMARTBUGS_DIR (default ../smartbugs), S4_INPUT (default ~/s4-input),
#      S4_TOOLS_MYTHRIL / S4_TOOLS_OTHER to override the tool groups.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SMARTBUGS_DIR="${SMARTBUGS_DIR:-$ROOT/../smartbugs}"
DATASET="$ROOT/data/smartbugs-curated/dataset"
S4_INPUT="${S4_INPUT:-$HOME/s4-input}"
RAW="$ROOT/results/raw/s4-pilot"
TIMEOUT=3600
MEM_LIMIT=4g
TOOLS_MYTHRIL="${S4_TOOLS_MYTHRIL:-mythril-0.23.15 mythril-0.24.8}"
TOOLS_OTHER="${S4_TOOLS_OTHER:-smartcheck slither-0.11.6 slither-0.9.3}"
SLITHER093_LAYERS=496586f068a1   # prefix of sha256 of RootFS.Layers of Vy's image (CLAUDE.md)

die() { echo "ERROR: $*" >&2; exit 1; }
[ -x "$SMARTBUGS_DIR/smartbugs" ] || die "SmartBugs not found at $SMARTBUGS_DIR"
[ -d "$DATASET/reentrancy" ] || die "dataset not found at $DATASET (commit 230e649)"
[ -d "$ROOT/twins/pilot" ] || die "twins/pilot missing (git checkout origin/y-twins -- twins)"
command -v docker >/dev/null || die "docker not found"
docker info >/dev/null 2>&1 || die "docker daemon not reachable (start Docker Desktop)"

# slither-0.9.3 must be Vy's image; run_smartbugs.sh would silently rebuild a wrong one
if [[ " $TOOLS_OTHER " == *" slither-0.9.3 "* ]]; then
  docker image inspect smartbugs/slither:0.9.3 >/dev/null 2>&1 || die "smartbugs/slither:0.9.3 missing: docker load -i Vy's tar"
  got=$(docker image inspect smartbugs/slither:0.9.3 --format '{{json .RootFS.Layers}}' | sha256sum | cut -c1-12)
  [ "$got" = "$SLITHER093_LAYERS" ] || die "smartbugs/slither:0.9.3 layers $got != $SLITHER093_LAYERS (not Vy's build)"
  rm -rf "$SMARTBUGS_DIR/tools/slither-0.9.3"
  cp -r "$ROOT/tools/slither-0.9.3" "$SMARTBUGS_DIR/tools/slither-0.9.3"
  chmod -R a+rx "$SMARTBUGS_DIR/tools/slither-0.9.3/scripts" 2>/dev/null || true
fi

# Build the paired input: same file names on both sides
rm -rf "$S4_INPUT"
mkdir -p "$S4_INPUT/sol04/reentrancy" "$S4_INPUT/sol08/reentrancy"
n=0
for twin in "$ROOT"/twins/pilot/*.sol; do
  f=$(basename "$twin")
  [ -f "$DATASET/reentrancy/$f" ] || die "original reentrancy/$f not in dataset"
  cp "$DATASET/reentrancy/$f" "$S4_INPUT/sol04/reentrancy/$f"
  cp "$twin" "$S4_INPUT/sol08/reentrancy/$f"
  n=$((n + 1))
done
[ "$n" -eq 5 ] || echo "WARNING: $n pilot twins, expected 5" >&2
(cd "$S4_INPUT" && sha256sum sol04/reentrancy/*.sol sol08/reentrancy/*.sol) > "$S4_INPUT/inputs.sha256"
mkdir -p "$RAW"
cp "$S4_INPUT/inputs.sha256" "$RAW/inputs.sha256"
cp -r "$S4_INPUT/sol04" "$S4_INPUT/sol08" "$RAW/" 2>/dev/null || true   # sources next to results, for line lookup
echo "twins commit: $(git -C "$ROOT" log -1 --format=%h -- twins/pilot 2>/dev/null || echo n/a)" > "$RAW/run_info.txt"
echo "smartbugs: $(git -C "$SMARTBUGS_DIR" rev-parse --short HEAD)" >> "$RAW/run_info.txt"
echo "docker: $(docker --version)" >> "$RAW/run_info.txt"
[ -f "$RAW/run_log.csv" ] || echo "start,end,tools,processes" > "$RAW/run_log.csv"

run_group() {   # $1 = processes, rest = tool ids
  local p=$1; shift
  local start end
  start=$(date -Iseconds)
  echo "== $* (P=$p): $(( $# * 2 * n )) tasks"
  "$SMARTBUGS_DIR/smartbugs" -t "$@" -f "$S4_INPUT:**/*.sol" --runid 1 \
    --timeout "$TIMEOUT" --processes "$p" --mem-limit "$MEM_LIMIT" --json \
    --results "$RAW/\${TOOL}/\${RUNID}/\${RELDIR}/\${FILENAME}"
  end=$(date -Iseconds)
  echo "$start,$end,$(tr ' ' ';' <<<"$*"),$p" >> "$RAW/run_log.csv"
}

# Same order as T1: Mythril with P=2 first, then the fast tools with P=4 (never in one command)
# shellcheck disable=SC2086
run_group 2 $TOOLS_MYTHRIL
# shellcheck disable=SC2086
run_group 4 $TOOLS_OTHER

got=$(find "$RAW" -name smartbugs.json | wc -l)
want=$(( ($(wc -w <<<"$TOOLS_MYTHRIL") + $(wc -w <<<"$TOOLS_OTHER")) * 2 * n ))
echo "task logs: $got / $want"
[ "$got" -eq "$want" ] || echo "WARNING: re-run the same command to fill the gaps (finished tasks are skipped)" >&2
echo "Done. Next: python3 scripts/s4_feasibility.py"
