"""EvalReport: ok is the AND of checks. This is the only success signal."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

from score_to_wav.audio_contract import (
    CONTRACT_CHANNELS,
    CONTRACT_RATE,
    ContractError,
    assert_wav_contract,
    peak_dbfs,
)
from score_to_wav.ir import Score
from score_to_wav.pitch import estimate_f0, midi_to_hz

FIX_HINTS = {
    "DOCTOR": "DOCTOR → bootstrap, not music",
    "ABC_INVALID": "ABC_INVALID → the ABC (compose retry)",
    "LYRIC_ALIGN": "LYRIC_ALIGN → the ABC lyrics, not the renderer",
    "CONTRACT": "CONTRACT → midi_render / mix / ffmpeg flags",
    "DURATION": "DURATION → tempo/Q: or mix pad",
    "F0_ERROR": "F0_ERROR → pitch.py / rubberband; do not rewrite abc_io",
    "F0_MONOTONIC": "F0_MONOTONIC → pitch.py",
    "SILENCE": "SILENCE → fluidsynth flags / empty MIDI",
    "STT_WER": "STT_WER → TTS text/tags, not MIDI",
    "ENGINE": "ENGINE → that fork’s headless render",
    "REGRESSION": "REGRESSION → the change just made",
}

F0_MAX_ST = 1.0
DURATION_TOL = 0.10
SILENCE_MAX = 0.40


@dataclass
class EvalReport:
    ok: bool
    engine: str
    wav: str
    ir: str
    checks: list[dict] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    fix_hint: str = ""


def serialize_report(report: EvalReport) -> dict:
    computed = all(bool(c.get("ok")) for c in report.checks) if report.checks else report.ok
    if report.ok != computed:
        raise ValueError("ok must be the AND of checks")
    return asdict(report)


def write_report(report: EvalReport, path: Path) -> Path:
    path = Path(path)
    path.write_text(json.dumps(serialize_report(report), indent=2) + "\n", encoding="utf-8")
    return path


def _check(code: str, ok: bool, detail: str, **extra) -> dict:
    item = {"code": code, "ok": ok, "detail": detail}
    item.update(extra)
    return item


def _score_duration_sec(score: Score) -> float:
    end = 0.0
    for track in score.tracks:
        for note in track.notes:
            end = max(end, note.start_beat + note.dur_beats)
    return end * 60.0 / max(score.tempo_bpm, 1)


def _silence_ratio(path: Path) -> float:
    import wave

    import numpy as np

    with wave.open(str(path), "rb") as wav:
        frames = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    if frames.size == 0:
        return 1.0
    return float((np.abs(frames) < 32).mean())


def eval_wav(
    wav: Path,
    ir: Path,
    engine: str = "midi",
    *,
    live_stt: bool = False,
) -> EvalReport:
    wav = Path(wav)
    ir = Path(ir)
    score = Score.read_json(ir)
    checks: list[dict] = []
    metrics: dict = {
        "sample_rate": None,
        "channels": None,
        "duration_sec": None,
        "peak_dbfs": None,
        "silence_ratio": None,
        "note_count": sum(len(t.notes) for t in score.tracks),
        "median_f0_error_st": None,
        "f0_rising": None,
        "lyric_token_count": sum(1 for t in score.tracks for n in t.notes if n.lyric),
        "stt_wer": None,
    }

    try:
        info = assert_wav_contract(wav)
        metrics["sample_rate"] = info["sample_rate"]
        metrics["channels"] = info["channels"]
        metrics["duration_sec"] = info["duration"]
        metrics["peak_dbfs"] = info["peak_dbfs"]
        checks.append(
            _check(
                "CONTRACT",
                True,
                f"{info['sample_rate']} Hz stereo 16-bit peak={info['peak_dbfs']:.1f} dBFS",
            )
        )
    except ContractError as exc:
        checks.append(_check("CONTRACT", False, str(exc)))

    want_dur = _score_duration_sec(score)
    got_dur = metrics["duration_sec"]
    if got_dur is None:
        checks.append(_check("DURATION", False, "no duration"))
    else:
        rel = abs(got_dur - want_dur) / max(want_dur, 1e-6)
        checks.append(
            _check(
                "DURATION",
                rel <= DURATION_TOL,
                f"got {got_dur:.2f}s want {want_dur:.2f}s ±{int(DURATION_TOL * 100)}%",
            )
        )

    try:
        silence = _silence_ratio(wav)
        metrics["silence_ratio"] = silence
        checks.append(
            _check("SILENCE", silence <= SILENCE_MAX, f"silence_ratio={silence:.2f}")
        )
    except OSError as exc:
        checks.append(_check("SILENCE", False, str(exc)))

    if engine != "midi":
        melody = score.tracks[0].notes if score.tracks else []
        try:
            f0 = estimate_f0(wav)
            if melody:
                target = midi_to_hz(melody[0].midi)
                err_st = abs(12.0 * math.log2(f0 / target)) if f0 > 0 else 99.0
            else:
                err_st = 99.0
            metrics["median_f0_error_st"] = err_st
            checks.append(
                _check(
                    "F0_ERROR",
                    err_st <= F0_MAX_ST,
                    f"median {err_st:.2f} st (max {F0_MAX_ST})",
                    got=err_st,
                    want=F0_MAX_ST,
                )
            )
            midis = [n.midi for n in melody]
            rising = all(b > a for a, b in zip(midis, midis[1:])) if len(midis) > 1 else True
            metrics["f0_rising"] = rising
            if len(midis) >= 3:
                checks.append(_check("F0_MONOTONIC", rising, f"midi rising={rising}"))
        except Exception as exc:  # F0 can fail on noise; still a check
            checks.append(_check("F0_ERROR", False, str(exc)))

    if live_stt:
        checks.append(_check("STT_WER", False, "STT not run in this session"))

    ok = all(c["ok"] for c in checks)
    hint = ""
    if not ok:
        first = next(c["code"] for c in checks if not c["ok"])
        hint = FIX_HINTS.get(first, first)
    return EvalReport(
        ok=ok,
        engine=engine,
        wav=str(wav.resolve()),
        ir=str(ir.resolve()),
        checks=checks,
        metrics=metrics,
        fix_hint=hint,
    )
