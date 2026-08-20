"""Optional Grok STT. Do not call without an explicit operator OK — it bills xAI."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from score_to_wav.tts_client import load_api_key

STT_URL = "https://api.x.ai/v1/stt"


class SttError(RuntimeError):
    """STT request failed."""


def transcribe(wav_path: Path, api_key: str | None = None) -> str:
    key = api_key if api_key is not None else load_api_key()
    payload = {"model": "grok-stt", "file": str(wav_path)}
    req = urllib.request.Request(
        STT_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return str(data.get("text") or data.get("transcript") or "")
