from pathlib import Path

import pytest

import wave

import numpy as np

from score_to_wav.audio_contract import CONTRACT_RATE
from score_to_wav.eval_report import EvalReport, eval_wav, serialize_report
from score_to_wav.ir import Note, Score, Track
from score_to_wav.pitch import shift_to_hz


def _sine_wav(path: Path, hz: float, seconds: float = 1.0) -> None:
    n = int(CONTRACT_RATE * seconds)
    t = np.arange(n) / CONTRACT_RATE
    mono = (0.2 * np.sin(2 * np.pi * hz * t) * 32767).astype(np.int16)
    stereo = np.column_stack([mono, mono]).ravel()
    with wave.open(str(path), "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(CONTRACT_RATE)
        w.writeframes(stereo.tobytes())


def test_ok_is_and_of_checks():
    report = EvalReport(
        ok=True,
        engine="midi",
        wav="/tmp/x.wav",
        ir="/tmp/x.ir.json",
        checks=[{"code": "CONTRACT", "ok": True, "detail": "ok"}, {"code": "F0_ERROR", "ok": False, "detail": "no"}],
        metrics={},
        fix_hint="",
    )
    with pytest.raises(ValueError, match="ok"):
        serialize_report(report)


def test_f0_error_pass_and_fail(tmp_path: Path):
    src = tmp_path / "a3.wav"
    shifted = tmp_path / "a4.wav"
    untouched = tmp_path / "still-a3.wav"
    _sine_wav(src, 220.0, seconds=1.0)
    _sine_wav(untouched, 220.0, seconds=0.5)
    shift_to_hz(src, shifted, target_hz=440.0, duration_sec=0.5)
    ir = tmp_path / "a4.ir.json"
    Score(
        tempo_bpm=120,
        tracks=[
            Track(
                name="melody",
                program=0,
                notes=[Note(midi=69, start_beat=0, dur_beats=1, lyric="la")],
            )
        ],
    ).write_json(ir)

    good = eval_wav(shifted, ir, engine="pitch")
    assert good.ok is True
    assert all(c["ok"] for c in good.checks if c["code"] == "F0_ERROR")

    bad = eval_wav(untouched, ir, engine="pitch")
    assert bad.ok is False
    assert any(c["code"] == "F0_ERROR" and not c["ok"] for c in bad.checks)
    assert "pitch.py" in bad.fix_hint
