"""Per-note F0 estimate (numpy autocorrelation) and rubberband pitch-correct."""

from __future__ import annotations

import math
import subprocess
import wave
from pathlib import Path

import numpy as np

from score_to_wav.audio_contract import CONTRACT_RATE


class PitchError(RuntimeError):
    """F0 estimate or rubberband failed."""


def midi_to_hz(midi: int | float) -> float:
    return 440.0 * (2.0 ** ((float(midi) - 69.0) / 12.0))


def estimate_f0(path: Path, min_hz: float = 80.0, max_hz: float = 1000.0) -> float:
    with wave.open(str(path), "rb") as wav:
        rate = wav.getframerate()
        channels = wav.getnchannels()
        frames = wav.readframes(wav.getnframes())
        width = wav.getsampwidth()
    if width != 2:
        raise PitchError("F0 estimate needs 16-bit PCM")
    samples = np.frombuffer(frames, dtype="<i2").astype(np.float64)
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)
    if samples.size < rate // 20:
        raise PitchError("audio too short to estimate F0")
    samples = samples - np.mean(samples)
    # Ignore the attack.
    start = int(rate * 0.02)
    x = samples[start:]
    min_lag = max(int(rate / max_hz), 1)
    max_lag = min(int(rate / min_hz), x.size - 1)
    corr = np.correlate(x, x, mode="full")
    corr = corr[x.size - 1 :]
    window = corr[min_lag:max_lag]
    if window.size == 0:
        raise PitchError("no F0 lag window")
    lag = int(np.argmax(window)) + min_lag
    return float(rate) / float(lag)


def shift_to_hz(
    in_wav: Path,
    out_wav: Path,
    target_hz: float,
    duration_sec: float,
) -> Path:
    source_hz = estimate_f0(in_wav)
    if source_hz <= 0 or target_hz <= 0:
        raise PitchError("invalid source or target Hz")
    semitones = 12.0 * math.log2(target_hz / source_hz)
    out_wav = Path(out_wav)
    cmd = [
        "rubberband",
        "-p",
        f"{semitones:.4f}",
        "-D",
        f"{duration_sec:.4f}",
        "--formant",
        "-q",
        str(in_wav),
        str(out_wav),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0 or not out_wav.is_file():
        raise PitchError((result.stderr or result.stdout or "rubberband failed").strip())
    return out_wav


def place_on_timeline(
    pieces: list[tuple[float, Path]],
    out_wav: Path,
    duration_sec: float,
) -> Path:
    """pieces: (start_sec, wav path). Mix-add onto a silent 48 kHz stereo bed."""
    n = int(round(duration_sec * CONTRACT_RATE))
    bed = np.zeros((n, 2), dtype=np.int32)
    for start_sec, path in pieces:
        with wave.open(str(path), "rb") as wav:
            if wav.getframerate() != CONTRACT_RATE:
                raise PitchError(f"{path} is not {CONTRACT_RATE} Hz")
            ch = wav.getnchannels()
            frames = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
        if ch == 1:
            frames = np.repeat(frames, 2)
        frames = frames.reshape(-1, 2)
        start = int(round(start_sec * CONTRACT_RATE))
        end = min(start + frames.shape[0], n)
        if start >= n:
            continue
        bed[start:end] += frames[: end - start]
    clipped = np.clip(bed, -32767, 32767).astype(np.int16)
    out_wav = Path(out_wav)
    with wave.open(str(out_wav), "w") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(CONTRACT_RATE)
        wav.writeframes(clipped.tobytes())
    return out_wav
