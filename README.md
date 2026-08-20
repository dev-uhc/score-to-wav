# score-to-wav

Original CLI: ABC in, 48 kHz stereo 16-bit WAV out. Accompaniment is
FluidSynth + GeneralUser GS. Optional Grok TTS is pitch-corrected to the
score. **This is not a fork of OpenUtau or DiffSinger.**

Success is machine-readable: `eval.json` `"ok": true`, or pytest.
Ears are not the gate.

## Setup (this Mac)

```bash
brew bundle
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
.venv/bin/python scripts/bootstrap_sf2.py
.venv/bin/python -m score_to_wav doctor
```

## Commands

```bash
score-to-wav doctor
score-to-wav render examples/frere-jacques.abc -o /tmp/fj.wav
score-to-wav render examples/two-stem.abc --voice midi-choir -o /tmp/choir.wav
score-to-wav eval /tmp/fj.wav --ir /tmp/fj.ir.json
score-to-wav eval --fixtures
```

`compose` and Grok `--voice eve` call `api.x.ai` and bill that account.
They require `--approve-xai`. Offline voice id: `midi-choir`.

See `NOTICE.md`, `CREDITS.md`, and `AGENTS.md`.
