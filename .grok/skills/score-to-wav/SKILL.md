---
name: score-to-wav
description: Render ABC sheet music to 48 kHz WAV, compose music, eval music, iterate shrine loop, score-to-wav doctor.
---

# score-to-wav

1. Run `doctor` first (`.venv/bin/python -m score_to_wav doctor`).
2. Music: `iterate` or `render` + `eval`. Paste `eval.json` `ok` / failing `code` in the reply.
3. Code: `pytest` + `eval --fixtures`. Same.
4. On fail: follow `fix_hint`. Max 3 attempts per `code`.
5. Never describe timbre as the success criterion.

Rules (verbatim):

1. You are the primary contributor. Kevin listens last, not first.
2. Never say “it sounds good” or “should work.” Quote `eval.json` / pytest.
3. Music job: run `iterate` or `render` + `eval`. Success = `"ok": true`.
4. Code change: pytest + `eval --fixtures`. Success = both exit 0.
5. On failure, read `fix_hint` and `checks[].code`. Change that layer only. Re-run the same command.
6. Three failures of the same `code` → stop and report. Do not start a fourth rewrite.
7. Do not install PyTorch, lilypond, dotnet, or voicebanks to “make eval pass.”
8. Do not vendor GPL sources. Do not claim TTS Output is a human singer.
9. A fork is not integrated until it produces a WAV that **this same** `eval` schema accepts (`engine` field set to the fork name).

Do not call xAI compose/TTS/STT unless the operator approves the billed call.
