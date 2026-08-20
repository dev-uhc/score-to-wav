from pathlib import Path

from score_to_wav.iterate import iterate


def test_iterate_stops_at_three_on_broken_abc(tmp_path: Path, monkeypatch):
    def fake_compose(prompt, dest, **kwargs):
        dest.write_text("not abc\n", encoding="utf-8")
        return dest

    monkeypatch.setattr("score_to_wav.iterate.compose", fake_compose)
    summary = iterate("broken", tmp_path, max_rounds=3, voice="midi-choir")
    assert summary["ok"] is False
    assert summary["rounds"] == 3
    assert (tmp_path / "summary.json").is_file()
