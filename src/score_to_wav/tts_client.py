"""Grok TTS client. Do not call without an explicit operator OK — it bills xAI."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

TTS_URL = "https://api.x.ai/v1/tts"
AUTH_PATH = Path.home() / ".grok" / "auth.json"
CACHE_DIR = Path.home() / ".cache" / "score-to-wav" / "tts"


class TtsError(RuntimeError):
    """TTS key missing or request failed."""


def load_api_key() -> str:
    env = os.environ.get("XAI_API_KEY", "").strip()
    if env:
        return env
    if not AUTH_PATH.is_file():
        raise TtsError("voice backend needs XAI_API_KEY or ~/.grok/auth.json")
    try:
        auth = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise TtsError(f"invalid auth.json: {exc}") from exc
    if isinstance(auth, dict):
        for entry in auth.values():
            if isinstance(entry, dict) and entry.get("key"):
                return str(entry["key"])
    raise TtsError("voice backend needs XAI_API_KEY (no key field in auth.json)")


def cache_key(voice_id: str, text: str, tags: str = "") -> str:
    raw = f"{voice_id}\n{tags}\n{text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def synthesize(
    text: str,
    voice_id: str,
    dest: Path,
    *,
    singing: bool = True,
    api_key: str | None = None,
) -> Path:
    """POST /v1/tts. Caller must have approved the billed call."""
    key = api_key if api_key is not None else load_api_key()
    wrapped = f"<singing>{text}</singing>" if singing else text
    digest = cache_key(voice_id, wrapped)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / f"{digest}.wav"
    if cached.is_file():
        dest = Path(dest)
        dest.write_bytes(cached.read_bytes())
        return dest
    payload = {
        "text": wrapped,
        "voice_id": voice_id,
        "language": "en",
        "with_timestamps": True,
        "output_format": {"codec": "wav", "sample_rate": 48000},
    }
    req = urllib.request.Request(
        TTS_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read()
            ctype = (resp.headers.get("Content-Type") or "").lower()
    except urllib.error.HTTPError as exc:
        raise TtsError(f"TTS HTTP {exc.code}: {exc.read()[:200]!r}") from exc
    if "json" in ctype or body[:1] == b"{":
        data = json.loads(body.decode("utf-8"))
        audio_b64 = data.get("audio") or data.get("audio_base64")
        if not audio_b64:
            raise TtsError("TTS JSON missing audio")
        wav_bytes = base64.b64decode(audio_b64)
    else:
        wav_bytes = body
    dest = Path(dest)
    dest.write_bytes(wav_bytes)
    cached.write_bytes(wav_bytes)
    return dest
