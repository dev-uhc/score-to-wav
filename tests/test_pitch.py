import math
import wave
from pathlib import Path

import numpy as np

from score_to_wav.audio_contract import CONTRACT_RATE
from score_to_wav.pitch import estimate_f0, midi_to_hz, shift_to_hz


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


def test_midi_to_hz_a4():
    assert math.isclose(midi_to_hz(69), 440.0, rel_tol=1e-9)
    assert math.isclose(midi_to_hz(57), 220.0, rel_tol=1e-9)


def test_estimate_f0_sine_220(tmp_path: Path):
    wav = tmp_path / "a3.wav"
    _sine_wav(wav, 220.0)
    assert abs(estimate_f0(wav) - 220.0) < 2.0


def test_shift_220_to_440(tmp_path: Path):
    src = tmp_path / "a3.wav"
    dst = tmp_path / "a4.wav"
    _sine_wav(src, 220.0, seconds=1.0)
    shift_to_hz(src, dst, target_hz=440.0, duration_sec=0.5)
    assert abs(estimate_f0(dst) - 440.0) < 8.0
