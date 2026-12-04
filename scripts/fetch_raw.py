"""
@module scripts/fetch_raw.py
@owns Idempotent download and SHA-256 verification of raw public-domain / CC-BY source corpora.
@invariants Never overwrites verified files; fails loudly on SHA-256 mismatch; stores outside Git.
@sideEffects Network HTTPS GET from LINDAT and Project Gutenberg; writes to raw media directory.
@verify uv run python -m scripts.fetch_raw --verify-only
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_RAW_DIR = Path(os.environ.get("ANG_RAW_DIR", r"D:\Old-English-Dictionary_Media\raw"))

SOURCES: list[dict[str, str | int]] = [
    {
        "filename": "lindat_bt_readme.txt",
        "url": "https://lindat.mff.cuni.cz/repository/server/api/core/bitstreams/7b9df2f8-9eb3-47a5-98a4-9f37a5624c1e/content",
        "sha256": "a2726c3ea6517567632f3a6de6086efeba34be731714f38c87e49dee074e83d2",
        "license": "CC BY 4.0 (Charles University, Prague — LINDAT 11234/1-3532)",
    },
    {
        "filename": "bosworth_entries_export.csv",
        "url": "https://lindat.mff.cuni.cz/repository/server/api/core/bitstreams/3010b742-b2c4-4152-870a-716ce1652e7c/content",
        "sha256": "1e01962280c33490e869cf65b94012de4cc32b9074e9a1183f37f8b45acae5b1",
        "license": "CC BY 4.0 (Charles University, Prague — LINDAT 11234/1-3532)",
    },
    {
        "filename": "pg31543_clark_hall.html",
        "url": "https://www.gutenberg.org/cache/epub/31543/pg31543-images.html",
        "sha256": "ef2ebfd138b854adb1df94fbdb84557b60f0fa186c09a2874e76d41f19ab4894",
        "license": "Public Domain (Project Gutenberg EBook #31543, J.R. Clark Hall 2nd ed. 1916)",
    },
    {
        "filename": "pg31543_clark_hall.txt",
        "url": "https://www.gutenberg.org/cache/epub/31543/pg31543.txt",
        "sha256": "b5163aa33f4eab678cf38600a395b538e851d75b0f15decac77ba1dacdbdd153",
        "license": "Public Domain (Project Gutenberg EBook #31543, J.R. Clark Hall 2nd ed. 1916)",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch or verify raw Old English source corpora.")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR, help="Target raw directory")
    parser.add_argument("--verify-only", action="store_true", help="Verify existing files without downloading")
    args = parser.parse_args()

    raw_dir: Path = args.raw_dir
    if not args.verify_only:
        raw_dir.mkdir(parents=True, exist_ok=True)

    for src in SOURCES:
        fname = str(src["filename"])
        expected = str(src["sha256"])
        dest = raw_dir / fname

        if dest.exists():
            actual = sha256_file(dest)
            if actual != expected:
                print(f"[FAIL] {fname}: SHA-256 mismatch (got {actual}, expected {expected})", file=sys.stderr)
                return 1
            print(f"[OK]   {fname} ({dest.stat().st_size:,} bytes, SHA-256 verified)")
            continue

        if args.verify_only:
            print(f"[MISS] {fname}: not found in {raw_dir}", file=sys.stderr)
            return 1

        print(f"[GET]  Downloading {fname} from {src['url']} ...")
        req = urllib.request.Request(str(src["url"]), headers={"User-Agent": "Old-English-Dictionary/0.1"})
        tmp = dest.with_suffix(dest.suffix + ".part")
        with urllib.request.urlopen(req) as resp, tmp.open("wb") as out:
            while True:
                buf = resp.read(1024 * 1024)
                if not buf:
                    break
                out.write(buf)
        actual = sha256_file(tmp)
        if actual != expected:
            tmp.unlink(missing_ok=True)
            print(f"[FAIL] {fname}: downloaded SHA-256 {actual} != expected {expected}", file=sys.stderr)
            return 1
        tmp.replace(dest)
        print(f"[OK]   {fname} ({dest.stat().st_size:,} bytes, SHA-256 verified)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
