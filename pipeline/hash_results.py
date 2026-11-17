"""Step 8 - Hashing: SHA-256 of every final result file -> results/final/manifest.json.

Input   results/final/* (CSV from Steps 5-7, PNG charts from Step 7), frozen after milestone M3
Output  results/final/manifest.json, one object per file, keys sorted:
          {"bytes": 1234, "file": "reentrancy_metrics.csv", "label": "IS355-reentrancy_metrics-v1.0",
           "sha256": "0x<64 hex>", "uri": "<release URL>/reentrancy_metrics.csv"}
        Step 9 (scripts/register_results.py) sends sha256 / label / uri to ResultRegistry.register;
        Step 10 re-hashes the file downloaded from uri and calls verify(sha256).

Rules
  hash   = SHA-256 of the exact bytes of the file, "0x" + 64 hex = Vyper bytes32
  label  <= 64 characters, uri <= 128 characters (String[64], String[128] in ResultRegistry.vy)
  files  sorted by name; manifest.json itself and dot-files are not hashed
  two files with identical bytes share one hash -> warning, and register would revert as duplicate
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FINAL_DIR = ROOT / "results" / "final"
DEFAULT_RELEASE = "v1.0"
DEFAULT_BASE_URL = "https://github.com/thaovyvy85/blockchain/releases/download"
LABEL_MAX, URI_MAX = 64, 128
CHUNK = 1 << 20


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return "0x" + h.hexdigest()


def build_manifest(final_dir=FINAL_DIR, release=DEFAULT_RELEASE, base_url=DEFAULT_BASE_URL):
    final_dir = Path(final_dir)
    files = sorted(p for p in final_dir.iterdir()
                   if p.is_file() and p.name != "manifest.json" and not p.name.startswith("."))
    entries, seen = [], {}
    for p in files:
        digest = sha256_file(p)
        label = f"IS355-{p.stem}-{release}"
        uri = f"{base_url.rstrip('/')}/{release}/{p.name}"
        if len(label) > LABEL_MAX:
            raise ValueError(f"label longer than {LABEL_MAX} chars: {label}")
        if len(uri) > URI_MAX:
            raise ValueError(f"uri longer than {URI_MAX} chars ({len(uri)}): {uri}")
        if digest in seen:
            print(f"WARNING: {p.name} has the same bytes as {seen[digest]}; register this hash once")
        seen.setdefault(digest, p.name)
        entries.append({"bytes": p.stat().st_size, "file": p.name, "label": label,
                        "sha256": digest, "uri": uri})
    return entries


def main(final_dir=FINAL_DIR, release=DEFAULT_RELEASE, base_url=DEFAULT_BASE_URL):
    entries = build_manifest(final_dir, release, base_url)
    out = Path(final_dir) / "manifest.json"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(entries, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"{len(entries)} files hashed -> {out}")
    return entries


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--release", default=DEFAULT_RELEASE, help="GitHub release tag holding the files")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--final-dir", default=FINAL_DIR)
    a = ap.parse_args()
    main(a.final_dir, a.release, a.base_url)
