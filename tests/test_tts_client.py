import pytest

from score_to_wav.tts_client import TtsError, load_api_key


def test_load_api_key_missing(monkeypatch, tmp_path):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.setattr("score_to_wav.tts_client.AUTH_PATH", tmp_path / "nope.json")
    with pytest.raises(TtsError, match="XAI_API_KEY"):
        load_api_key()
