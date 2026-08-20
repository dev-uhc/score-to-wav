"""ABC → IR via abc2midi + mido. Lyrics come from hyphenated w: lines."""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

import mido

from score_to_wav.ir import Note, Score, Track


class AbcError(RuntimeError):
    """ABC failed to convert or lyrics do not align to notes."""


_Q_RE = re.compile(r"^Q:.*?(?:=)?(\d+)\s*$", re.MULTILINE)


def _lyrics_from_abc(text: str) -> list[str]:
    tokens: list[str] = []
    for line in text.splitlines():
        if line.startswith(("w:", "W:")):
            body = line[2:].strip().replace("-", " ")
            tokens.extend(part for part in body.split() if part)
    return tokens


def _tempo_from_abc(text: str) -> int | None:
    match = _Q_RE.search(text)
    return int(match.group(1)) if match else None


def _run_abc2midi(abc_path: Path, dest: Path) -> None:
    result = subprocess.run(
        ["abc2midi", str(abc_path), "-o", str(dest), "-silent"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not dest.is_file():
        err = (result.stderr or result.stdout or "abc2midi failed").strip()
        raise AbcError(err)
    # Some builds still emit stem1.mid next to the ABC.
    if dest.stat().st_size == 0:
        raise AbcError("abc2midi wrote an empty MIDI file")


def _snap_beats(ticks: int, ticks_per_beat: int) -> float:
    return round(ticks / ticks_per_beat * 16) / 16


def _notes_from_midi(mid_path: Path) -> tuple[int, list[Note]]:
    mid = mido.MidiFile(mid_path)
    tpb = mid.ticks_per_beat or 480
    tempo_bpm = 120
    events: list[tuple[int, mido.Message]] = []
    for track in mid.tracks:
        abs_tick = 0
        for msg in track:
            abs_tick += msg.time
            if msg.type == "set_tempo":
                tempo_bpm = int(round(60_000_000 / msg.tempo))
            if msg.type in ("note_on", "note_off"):
                events.append((abs_tick, msg))
    events.sort(key=lambda item: item[0])

    open_notes: dict[int, tuple[int, int]] = {}
    raw: list[tuple[int, int, int]] = []
    for tick, msg in events:
        note = msg.note
        if msg.type == "note_on" and msg.velocity > 0:
            open_notes[note] = (tick, msg.velocity)
        else:
            start = open_notes.pop(note, None)
            if start is not None:
                raw.append((start[0], tick, note))
    if not raw:
        raise AbcError("abc2midi produced no notes")

    origin = min(item[0] for item in raw)
    notes = [
        Note(
            midi=pitch,
            start_beat=_snap_beats(start - origin, tpb),
            dur_beats=max(_snap_beats(end - start, tpb), 1 / 16),
        )
        for start, end, pitch in raw
    ]
    notes.sort(key=lambda n: (n.start_beat, n.midi))
    return tempo_bpm, notes


def abc_to_ir(abc_path: Path) -> Score:
    path = Path(abc_path)
    text = path.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        mid = Path(tmp) / "score.mid"
        _run_abc2midi(path, mid)
        tempo_bpm, notes = _notes_from_midi(mid)

    declared = _tempo_from_abc(text)
    if declared is not None:
        tempo_bpm = declared

    lyrics = _lyrics_from_abc(text)
    if lyrics:
        if len(lyrics) != len(notes):
            raise AbcError(
                f"lyric token count {len(lyrics)} != note count {len(notes)}"
            )
        for note, word in zip(notes, lyrics):
            note.lyric = word

    return Score(
        tempo_bpm=tempo_bpm,
        tracks=[Track(name="melody", program=0, notes=notes)],
    )
