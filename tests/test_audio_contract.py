import struct
import wave
from pathlib import Path

import pytest

from score_to_wav.audio_contract import ContractError, assert_wav_contract


def _write_pcm(path: Path, rate: int, channels: int, frames: int) -> None:
    with wave.open(str(path), "w") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * channels * frames)


def test_contract_accepts_48k_stereo(tmp_path: Path):
    path = tmp_path / "ok.wav"
    _write_pcm(path, 48000, 2, 48000 * 9)
    info = assert_wav_contract(path, min_duration=8)
    assert info["sample_rate"] == 48000
    assert info["channels"] == 2
    assert info["duration"] > 8


def test_contract_rejects_44100(tmp_path: Path):
    path = tmp_path / "bad.wav"
    _write_pcm(path, 44100, 2, 44100)
    with pytest.raises(ContractError, match="48000"):
        assert_wav_contract(path)
