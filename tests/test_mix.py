from pathlib import Path

from score_to_wav.abc_io import abc_to_ir
from score_to_wav.audio_contract import assert_wav_contract
from score_to_wav.doctor import SF2_NAME, repo_root
from score_to_wav.mix import apply_voice, load_mix_yaml, mix_stems
from score_to_wav.midi_render import render_midi

ROOT = Path(__file__).resolve().parents[1]
TWO = ROOT / "examples" / "two-stem.abc"
MIX_YAML = ROOT / "examples" / "mix.default.yaml"
FJ = ROOT / "examples" / "frere-jacques.abc"


def test_midi_choir_sets_program_52():
    score = abc_to_ir(FJ)
    apply_voice(score, "midi-choir")
    assert score.tracks[0].program == 52


def test_load_default_mix_yaml():
    mix = load_mix_yaml(MIX_YAML)
    assert mix["sample_rate"] == 48000
    assert mix["stems"]["pad"]["gain_db"] == -8
    assert mix["peak_db"] == -1


def test_mix_two_stems_meets_contract(tmp_path: Path):
    sf2 = repo_root() / "assets" / SF2_NAME
    score = abc_to_ir(TWO)
    apply_voice(score, "midi-choir")
    assert score.tracks[0].program == 52
    stems = {}
    for track in score.tracks:
        one = score.__class__(
            tempo_bpm=score.tempo_bpm,
            tracks=[track],
        )
        wav = tmp_path / f"{track.name}.wav"
        render_midi(one, sf2, wav)
        stems[track.name] = wav
    out = tmp_path / "mix.wav"
    mix_stems(stems, MIX_YAML, out)
    info = assert_wav_contract(out, min_duration=8)
    assert info["peak_dbfs"] <= -1.0
