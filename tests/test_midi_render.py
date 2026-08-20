from pathlib import Path

import pytest

from score_to_wav.abc_io import abc_to_ir
from score_to_wav.audio_contract import assert_wav_contract
from score_to_wav.doctor import SF2_NAME, repo_root
from score_to_wav.midi_render import render_midi

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "frere-jacques.abc"


@pytest.fixture
def sf2() -> Path:
    path = repo_root() / "assets" / SF2_NAME
    if not path.is_file():
        pytest.skip("soundfont not bootstrapped")
    return path


def test_render_midi_frere_jacques(tmp_path: Path, sf2: Path):
    score = abc_to_ir(FIXTURE)
    out = tmp_path / "fj.wav"
    render_midi(score, sf2, out, abc_path=FIXTURE)
    info = assert_wav_contract(out, min_duration=8)
    assert info["sample_rate"] == 48000
    assert info["channels"] == 2
