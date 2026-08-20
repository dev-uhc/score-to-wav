"""Canonical score IR. ABC is interchange; this is what renderers consume."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
import json


@dataclass
class Note:
    midi: int
    start_beat: float
    dur_beats: float
    lyric: str | None = None


@dataclass
class Track:
    name: str
    program: int
    notes: list[Note] = field(default_factory=list)


@dataclass
class Score:
    tempo_bpm: int
    tracks: list[Track] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def write_json(self, path: Path) -> None:
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n", encoding="utf-8")

    @classmethod
    def from_dict(cls, data: dict) -> Score:
        tracks = [
            Track(
                name=t["name"],
                program=int(t["program"]),
                notes=[
                    Note(
                        midi=int(n["midi"]),
                        start_beat=float(n["start_beat"]),
                        dur_beats=float(n["dur_beats"]),
                        lyric=n.get("lyric"),
                    )
                    for n in t.get("notes", [])
                ],
            )
            for t in data.get("tracks", [])
        ]
        return cls(tempo_bpm=int(data["tempo_bpm"]), tracks=tracks)

    @classmethod
    def read_json(cls, path: Path) -> Score:
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))
