from pathlib import Path

import pytest

from score_to_wav.abc_io import AbcError, abc_to_ir

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "frere-jacques.abc"


def test_frere_jacques_ir():
    score = abc_to_ir(FIXTURE)
    assert score.tempo_bpm == 90
    notes = score.tracks[0].notes
    assert len(notes) == 14
    assert notes[0].midi == 60
    assert notes[0].lyric == "Frer"
    assert notes[0].dur_beats == 1.0
    assert notes[8].lyric == "dor"


def test_lyric_count_mismatch_raises(tmp_path: Path):
    abc = tmp_path / "bad.abc"
    abc.write_text(
        "X:1\nT:x\nM:4/4\nL:1/4\nQ:1/4=90\nK:C\nV:1\nC D E C |\nw:one two\n",
        encoding="utf-8",
    )
    with pytest.raises(AbcError, match="lyric"):
        abc_to_ir(abc)
