import shutil
import sys
from pathlib import Path

import pytest

from score_to_wav.doctor import DoctorError, doctor


def test_doctor_refuses_non_312(monkeypatch):
    monkeypatch.setattr(sys, "version_info", (3, 14, 6, "final", 0))
    with pytest.raises(DoctorError, match="3.12"):
        doctor()


def test_doctor_refuses_missing_fluidsynth(monkeypatch):
    monkeypatch.setattr(sys, "version_info", (3, 12, 9, "final", 0))

    def fake_which(name: str):
        if name == "fluidsynth":
            return None
        return f"/opt/homebrew/bin/{name}"

    monkeypatch.setattr("score_to_wav.doctor.shutil.which", fake_which)
    with pytest.raises(DoctorError, match="fluidsynth"):
        doctor()


def test_doctor_passes_on_this_machine():
    report = doctor()
    assert report["python"].startswith("3.12.")
    for key in ("abc2midi", "fluidsynth", "rubberband", "ffmpeg"):
        assert report[key] == "ok", key
    assert report["sf2"].startswith("ok")
    assert "NOTICE.md" in report["notice"]
    assert Path(report["notice"]).is_file()
