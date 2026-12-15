"""
Build a folder that a static host (Netlify, GitHub Pages, any web server) can serve.

It copies exactly what app/serve.py would expose, with the same folder layout, so the
dashboard needs no code change: app/ (without the Python files), results/final/ and
e0/*.csv. The numbers on the deployed page are a snapshot of the files at build time;
run this script again and redeploy to update them. The on-chain checks still read
Sepolia live.

Usage (from the repository root, Python 3.8+, no packages needed):
    python app/build_site.py            # writes ./site/
    python app/build_site.py --out some/folder
"""
import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {
    "app": {".html", ".css", ".js", ".svg", ".ico"},
    "results/final": {".csv", ".json", ".png"},
    "e0": {".csv"},
}

REDIRECTS = "/    /app/index.html    302\n"
HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Cache-Control: no-cache
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "site"))
    out = Path(ap.parse_args().out).resolve()
    if ROOT not in out.parents:
        raise SystemExit(f"Refusing to write outside the repository: {out}")
    if out.exists():
        shutil.rmtree(out)
    n = 0
    for folder, suffixes in ALLOWED.items():
        for f in sorted((ROOT / folder).iterdir()):
            if f.is_file() and f.suffix.lower() in suffixes:
                dest = out / folder / f.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, dest)
                n += 1
    (out / "_redirects").write_text(REDIRECTS, encoding="utf-8")
    (out / "_headers").write_text(HEADERS, encoding="utf-8")
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"{n} files, {size / 1024:.0f} KiB -> {out.relative_to(ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
