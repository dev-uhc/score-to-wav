"""Write IR to MIDI and file-render with FluidSynth at 48 kHz stereo."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import mido

from score_to_wav.ir import Score

TICKS_PER_BEAT = 480


class MidiRenderError(RuntimeError):
    """FluidSynth or MIDI write failed."""


def write_midi(score: Score, path: Path) -> None:
    mid = mido.MidiFile(type=1, ticks_per_beat=TICKS_PER_BEAT)
    meta = mido.MidiTrack()
    mid.tracks.append(meta)
    tempo = mido.bpm2tempo(score.tempo_bpm)
    meta.append(mido.MetaMessage("set_tempo", tempo=tempo, time=0))
    meta.append(mido.MetaMessage("end_of_track", time=0))

    for index, track in enumerate(score.tracks):
        mt = mido.MidiTrack()
        mid.tracks.append(mt)
        channel = min(index, 15)
        mt.append(
            mido.Message(
                "program_change",
                channel=channel,
                program=int(track.program),
                time=0,
            )
        )
        cursor = 0
        ordered = sorted(track.notes, key=lambda n: (n.start_beat, n.midi))
        for note in ordered:
            start = int(round(note.start_beat * TICKS_PER_BEAT))
            dur = max(int(round(note.dur_beats * TICKS_PER_BEAT)), 1)
            mt.append(
                mido.Message(
                    "note_on",
                    channel=channel,
                    note=int(note.midi),
                    velocity=96,
                    time=max(start - cursor, 0),
                )
            )
            mt.append(
                mido.Message(
                    "note_off",
                    channel=channel,
                    note=int(note.midi),
                    velocity=0,
                    time=dur,
                )
            )
            cursor = start + dur
        mt.append(mido.MetaMessage("end_of_track", time=0))
    mid.save(path)


def render_midi(
    score: Score,
    sf2: Path,
    out_wav: Path,
    abc_path: Path | None = None,
) -> Path:
    del abc_path  # IR is the source of truth; ABC is already parsed.
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        mid_path = Path(tmp) / "score.mid"
        write_midi(score, mid_path)
        cmd = [
            "fluidsynth",
            "-nli",
            "-r",
            "48000",
            "-o",
            "synth.sample-rate=48000",
            "-o",
            "synth.audio-channels=2",
            "-F",
            str(out_wav),
            str(sf2),
            str(mid_path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0 or not out_wav.is_file():
            err = (result.stderr or result.stdout or "fluidsynth failed").strip()
            raise MidiRenderError(err)
    return out_wav
