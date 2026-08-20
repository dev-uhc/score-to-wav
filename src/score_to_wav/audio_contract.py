"""48 kHz stereo 16-bit PCM, peak ≤ −1 dBFS."""

from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

CONTRACT_RATE = 48000
CONTRACT_CHANNELS = 2
PEAK_DBFS_MAX = -1.0


class ContractError(RuntimeError):
    """WAV does not meet the audio contract."""


def _ffprobe(path: Path) -> dict:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=sample_rate,channels,duration,bits_per_sample,codec_name",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ContractError(result.stderr.strip() or "ffprobe failed")
    streams = json.loads(result.stdout).get("streams") or []
    if not streams:
        raise ContractError("ffprobe found no audio stream")
    return streams[0]


def peak_dbfs(path: Path) -> float:
    with wave.open(str(path), "rb") as wav:
        frames = wav.readframes(wav.getnframes())
        width = wav.getsampwidth()
    if width != 2:
        raise ContractError(f"sample width {width} is not 16-bit")
    samples = np.frombuffer(frames, dtype="<i2")
    if samples.size == 0:
        return -math.inf
    peak = float(np.max(np.abs(samples.astype(np.int32)))) / 32768.0
    if peak <= 0:
        return -math.inf
    return 20.0 * math.log10(peak)


def assert_wav_contract(path: Path, min_duration: float = 0.0) -> dict:
    path = Path(path)
    if not path.is_file():
        raise ContractError(f"missing wav: {path}")
    probe = _ffprobe(path)
    rate = int(probe.get("sample_rate") or 0)
    channels = int(probe.get("channels") or 0)
    duration = float(probe.get("duration") or 0)
    if rate != CONTRACT_RATE:
        raise ContractError(f"sample_rate {rate} want {CONTRACT_RATE}")
    if channels != CONTRACT_CHANNELS:
        raise ContractError(f"channels {channels} want {CONTRACT_CHANNELS}")
    if duration < min_duration:
        raise ContractError(f"duration {duration:.3f}s < {min_duration}s")
    peak = peak_dbfs(path)
    if peak > PEAK_DBFS_MAX:
        raise ContractError(f"peak {peak:.2f} dBFS > {PEAK_DBFS_MAX} dBFS")
    return {
        "sample_rate": rate,
        "channels": channels,
        "duration": duration,
        "peak_dbfs": peak,
    }
