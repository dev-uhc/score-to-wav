"""Grok compose → ABC, with hard caps. Live HTTP is opt-in (bills xAI)."""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

from score_to_wav.abc_io import AbcError, abc_to_ir
from score_to_wav.doctor import repo_root
from score_to_wav.tts_client import load_api_key

COMPOSE_URL = "https://api.x.ai/v1/chat/completions"
MODELS_URL = "https://docs.x.ai/developers/models"
MAX_BARS = 32
MAX_VOICES = 4
TEMPO_MIN = 60
TEMPO_MAX = 180
ALLOWED_METERS = {"4/4", "3/4"}
DEFAULT_MODEL = "grok-4"


class ComposeError(RuntimeError):
    """ABC failed compose caps or abc2midi."""


def check_caps(abc: str, want_lyrics: bool) -> None:
    meter = re.search(r"^M:\s*(\S+)", abc, re.M)
    if not meter or meter.group(1) not in ALLOWED_METERS:
        raise ComposeError("M: must be 4/4 or 3/4")
    tempo = re.search(r"^Q:.*?(\d+)\s*$", abc, re.M)
    if not tempo:
        raise ComposeError("Q: tempo missing")
    bpm = int(tempo.group(1))
    if bpm < TEMPO_MIN or bpm > TEMPO_MAX:
        raise ComposeError(f"Q: must be {TEMPO_MIN}–{TEMPO_MAX}, got {bpm}")
    voices = re.findall(r"^V:\s*(\S+)", abc, re.M)
    if len(voices) > MAX_VOICES:
        raise ComposeError(f"more than {MAX_VOICES} V: tracks")
    bars = 0
    for line in abc.splitlines():
        if line.startswith(("X:", "T:", "M:", "L:", "Q:", "K:", "V:", "w:", "W:")):
            continue
        bars += line.count("|")
    if bars > MAX_BARS:
        raise ComposeError(f"more than {MAX_BARS} bars")
    has_w = bool(re.search(r"^w:", abc, re.M | re.I))
    if want_lyrics and not has_w:
        raise ComposeError("w: lyrics required for a voiced render")
    if not want_lyrics and has_w:
        pass  # lyrics on an offline render are fine


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def compose(
    prompt: str,
    dest: Path,
    *,
    want_lyrics: bool = False,
    model: str = DEFAULT_MODEL,
    api_key: str | None = None,
    max_attempts: int = 3,
) -> Path:
    """Call Grok chat completions. Caller must approve the billed call."""
    key = api_key if api_key is not None else load_api_key()
    system = (repo_root() / "prompts" / "compose.txt").read_text(encoding="utf-8")
    last_err = "compose failed"
    for attempt in range(max_attempts):
        extra = "" if attempt == 0 else f"\nPrevious abc2midi error:\n{last_err}\nFix the ABC."
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt + extra},
            ],
            "temperature": 0.4,
        }
        req = urllib.request.Request(
            COMPOSE_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        abc = _strip_fences(data["choices"][0]["message"]["content"])
        try:
            check_caps(abc, want_lyrics=want_lyrics)
            dest = Path(dest)
            dest.write_text(abc + ("\n" if not abc.endswith("\n") else ""), encoding="utf-8")
            abc_to_ir(dest)
            return dest
        except (ComposeError, AbcError) as exc:
            last_err = str(exc)
    raise ComposeError(f"compose failed after {max_attempts} attempts: {last_err}")
