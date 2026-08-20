"""Stem gains from a tiny YAML file; ffmpeg amix + limiter. Offline midi-choir."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from score_to_wav.audio_contract import CONTRACT_RATE, assert_wav_contract
from score_to_wav.ir import Score

MIDI_CHOIR_PROGRAM = 52


class MixError(RuntimeError):
    """Mix YAML or ffmpeg mix failed."""


def apply_voice(score: Score, voice_id: str) -> Score:
    if voice_id == "midi-choir":
        if score.tracks:
            score.tracks[0].program = MIDI_CHOIR_PROGRAM
        return score
    raise MixError(f"unknown offline voice {voice_id!r}")


def load_mix_yaml(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    rate_m = re.search(r"^sample_rate:\s*(\d+)\s*$", text, re.M)
    peak_m = re.search(r"^peak_db:\s*([-\d.]+)\s*$", text, re.M)
    if not rate_m or not peak_m:
        raise MixError(f"mix yaml missing sample_rate or peak_db: {path}")
    stems: dict[str, dict[str, float]] = {}
    for name, gain in re.findall(
        r"(\w+):\s*\{\s*gain_db:\s*([-\d.]+)\s*\}", text
    ):
        stems[name] = {"gain_db": float(gain)}
    if not stems:
        raise MixError(f"mix yaml has no stems: {path}")
    return {
        "sample_rate": int(rate_m.group(1)),
        "peak_db": float(peak_m.group(1)),
        "stems": stems,
    }


def mix_stems(stems: dict[str, Path], mix_yaml: Path, out_wav: Path) -> Path:
    spec = load_mix_yaml(mix_yaml)
    names = list(stems)
    if not names:
        raise MixError("no stems to mix")
    inputs: list[str] = []
    filters: list[str] = []
    for index, name in enumerate(names):
        inputs.extend(["-i", str(stems[name])])
        gain = spec["stems"].get(name, {}).get("gain_db", 0.0)
        filters.append(
            f"[{index}:a]aresample={CONTRACT_RATE},aformat=channel_layouts=stereo,volume={gain}dB[s{index}]"
        )
    mixed = "".join(f"[s{i}]" for i in range(len(names)))
    limit = 10 ** (spec["peak_db"] / 20.0)
    filters.append(
        f"{mixed}amix=inputs={len(names)}:normalize=0,alimiter=limit={limit:.6f}[out]"
    )
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        *inputs,
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[out]",
        "-ar",
        str(CONTRACT_RATE),
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0 or not out_wav.is_file():
        raise MixError((result.stderr or result.stdout or "ffmpeg mix failed").strip())
    assert_wav_contract(out_wav)
    return out_wav
