"""Refuse to run unless this Mac has Python 3.12, render bins, and the soundfont."""

from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

REQUIRED_BINS = ("abc2midi", "fluidsynth", "rubberband", "ffmpeg")
SF2_NAME = "GeneralUser-GS.sf2"
MIN_FREE_BYTES = 5 * 1024**3


class DoctorError(RuntimeError):
    """Environment is not ready to render."""


def repo_root(start: Path | None = None) -> Path:
    here = start or Path.cwd()
    for p in (here, *here.parents):
        if (p / "NOTICE.md").is_file() and (p / "pyproject.toml").is_file():
            return p
    raise DoctorError("cannot find repo root (NOTICE.md + pyproject.toml)")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def doctor(root: Path | None = None) -> dict[str, str]:
    if sys.version_info[:2] != (3, 12):
        raise DoctorError(
            f"python must be 3.12, got {sys.version_info[0]}.{sys.version_info[1]}"
        )

    missing = [name for name in REQUIRED_BINS if shutil.which(name) is None]
    if missing:
        raise DoctorError("missing binaries: " + ", ".join(missing))

    root = repo_root(root) if root is None else root
    notice = root / "NOTICE.md"
    if not notice.is_file():
        raise DoctorError("NOTICE.md is missing")

    sf2 = root / "assets" / SF2_NAME
    if not sf2.is_file():
        raise DoctorError(
            f"missing soundfont {sf2}; run: .venv/bin/python scripts/bootstrap_sf2.py"
        )

    digest = _sha256(sf2)
    pin = root / "assets" / "sf2.sha256"
    if pin.is_file():
        expected = pin.read_text(encoding="utf-8").strip().split()[0]
        if digest != expected:
            raise DoctorError(f"sf2 sha256 mismatch: got {digest} want {expected}")

    free = shutil.disk_usage(root).free
    disk = f"{free // (1024**3)}G free"
    if free < MIN_FREE_BYTES:
        disk += "  (warn: < 5G)"

    return {
        "python": f"{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}",
        "abc2midi": "ok",
        "fluidsynth": "ok",
        "rubberband": "ok",
        "ffmpeg": "ok",
        "sf2": f"ok  {sf2}  (sha256={digest})",
        "disk": disk,
        "notice": str(notice.resolve()),
    }


def format_report(report: dict[str, str]) -> str:
    lines = [
        f"python     {report['python']}  {sys.executable}",
        f"abc2midi   {report['abc2midi']}",
        f"fluidsynth {report['fluidsynth']}",
        f"rubberband {report['rubberband']}",
        f"ffmpeg     {report['ffmpeg']}",
        f"sf2        {report['sf2']}",
        f"disk       {report['disk']}",
        f"notice     {report['notice']}",
    ]
    return "\n".join(lines)
