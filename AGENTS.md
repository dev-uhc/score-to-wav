# score-to-wav operator manual

You are the primary user of this tool. Kevin listens last, not first.

1. You are the primary contributor. Kevin listens last, not first.
2. Never say “it sounds good” or “should work.” Quote `eval.json` / pytest.
3. Music job: run `iterate` or `render` + `eval`. Success = `"ok": true`.
4. Code change: pytest + `eval --fixtures`. Success = both exit 0.
5. On failure, read `fix_hint` and `checks[].code`. Change that layer only. Re-run the same command.
6. Three failures of the same `code` → stop and report. Do not start a fourth rewrite.
7. Do not install PyTorch, lilypond, dotnet, or voicebanks to “make eval pass.”
8. Do not vendor GPL sources. Do not claim TTS Output is a human singer.
9. A fork is not integrated until it produces a WAV that **this same** `eval` schema accepts (`engine` field set to the fork name).

Python must be 3.12 (`/opt/homebrew/bin/python3.12`). Default `python3` on this Mac is 3.14 and is a bug.

Do not call `https://api.x.ai/v1` (compose, TTS, STT) unless the operator explicitly approves that billed call. Offline path: `render` without `--voice`, or `--voice midi-choir`.
