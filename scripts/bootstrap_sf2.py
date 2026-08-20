#!/usr/bin/env python3.12
"""Download GeneralUser GS from the official GitHub mirror and pin sha256."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/mrbumpy409/GeneralUser-GS.git"
SF2_NAME = "GeneralUser-GS.sf2"


def main() -> int:
    if sys.version_info[:2] != (3, 12):
        print("error: use /opt/homebrew/bin/python3.12", file=sys.stderr)
        return 1

    root = Path(__file__).resolve().parents[1]
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    dest = assets / SF2_NAME
    clone = Path("/tmp/GeneralUser-GS")

    if clone.exists():
        shutil.rmtree(clone)
    subprocess.run(
        ["git", "clone", "--depth", "1", REPO, str(clone)],
        check=True,
    )

    src = clone / SF2_NAME
    if not src.is_file():
        print(f"error: {src} missing after clone", file=sys.stderr)
        return 1
    shutil.copy2(src, dest)

    license_src = clone / "documentation" / "LICENSE.txt"
    license_dest = root / "third_party" / "licenses" / "GeneralUser-GS.LICENSE.txt"
    if license_src.is_file():
        shutil.copy2(license_src, license_dest)

    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    (assets / "sf2.sha256").write_text(digest + "\n", encoding="utf-8")
    print(f"wrote {dest} sha256={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
