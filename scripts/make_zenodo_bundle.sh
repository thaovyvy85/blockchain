#!/usr/bin/env bash
# S2 (Week 6): build the files for the Zenodo/OSF deposit of the replication package.
#
# Usage
#   bash scripts/make_zenodo_bundle.sh [REF] [RUNS_DIR] [OUT_DIR]
#     REF       git tag or commit of the code snapshot       (default: v1.0-report)
#     RUNS_DIR  folder with run-1-nhi.tar.gz, run-2-tramanh.tar.gz, run-3-nguyen.tar.gz   (default: ..)
#     OUT_DIR   output folder, outside the repository         (default: ../zenodo-bundle)
#
# Output (upload every file to the deposit)
#   blockchain-<REF>.zip       code, configuration, results/final, results/logs, DEVIATIONS at REF
#   run-*.tar.gz               the 2,574 task logs (858 per run), copied unchanged
#   SHA256SUMS.txt             SHA-256 of every uploaded file
#   merkle_check.txt           Merkle commitment recomputed from the three tarballs; must equal the
#                              commitment registered on Sepolia (results/logs/T5-05_merkle_sepolia.json)
set -euo pipefail

REF="${1:-v1.0-report}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
RUNS_DIR="$(cd "${2:-$REPO/..}" && pwd)"
OUT_DIR="${3:-$REPO/../zenodo-bundle}"
RUNS=(run-1-nhi.tar.gz run-2-tramanh.tar.gz run-3-nguyen.tar.gz)

mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd)"
case "$OUT_DIR" in "$REPO"|"$REPO"/*) echo "OUT_DIR must be outside the repository" >&2; exit 1;; esac

# 1. code snapshot from git (tracked files only, so .env and results/raw are never included)
git -C "$REPO" archive --format=zip --prefix="blockchain-$REF/" -o "$OUT_DIR/blockchain-$REF.zip" "$REF"

# 2. raw task logs, unchanged
for f in "${RUNS[@]}"; do
  [ -f "$RUNS_DIR/$f" ] || { echo "missing $RUNS_DIR/$f" >&2; exit 1; }
  cp "$RUNS_DIR/$f" "$OUT_DIR/$f"
done

# 3. recompute the Merkle commitment from the tarballs and compare with the on-chain value
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
for f in "${RUNS[@]}"; do tar xzf "$OUT_DIR/$f" -C "$TMP"; done
N="$(find "$TMP/results/raw" -name smartbugs.json | wc -l | tr -d ' ')"
GOT="$(python3 "$REPO/pipeline/merkle.py" root --raw "$TMP/results/raw" | grep -oE '0x[0-9a-f]{64}' | head -1)"
WANT="$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['commitment'])" "$REPO/results/logs/T5-05_merkle_sepolia.json")"
{
  echo "task logs (smartbugs.json): $N"
  echo "recomputed commitment:      $GOT"
  echo "registered on Sepolia:      $WANT"
  if [ "$GOT" = "$WANT" ]; then echo "result: MATCH"; else echo "result: MISMATCH"; fi
} | tee "$OUT_DIR/merkle_check.txt"

# 4. checksums of the uploaded files
( cd "$OUT_DIR" && shasum -a 256 "blockchain-$REF.zip" "${RUNS[@]}" > SHA256SUMS.txt && cat SHA256SUMS.txt )
[ "$GOT" = "$WANT" ]
