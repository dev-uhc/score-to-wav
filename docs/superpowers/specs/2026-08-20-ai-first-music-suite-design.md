# AI-first music suite constitution

**Date:** 2026-08-20  
**Status:** draft for Kevin review — do not implement until this file is approved  
**Products:** `udev-uhc/music-eval` (new, public MIT) and deepen of `udev-uhc/score-to-wav`

This is original work. It is not a fork of OpenUtau or DiffSinger.

## Goal

Build a **suite** of tools an agent can use to make professional-level music. Every tool — and every change to a tool — has instructions and a machine-readable feedback loop. An agent knows it succeeded when a JSON report says `"ok": true`. Ears, timbre talk, and “looks good” are not gates.

Two implementation plans follow this spec (do not merge them into one PR):

1. Create `music-eval`.
2. Deepen `score-to-wav` to pin and obey that constitution.

## Locked decisions

| Topic | Decision |
|---|---|
| First move | Constitution repo, then deepen `score-to-wav` |
| Kit home | Sibling public MIT repo `udev-uhc/music-eval` |
| Schema depth | Envelope + **core** check codes. Tools add their own codes. |
| How tools consume the kit | Vendor a **pinned copy** of each schema (`path` + `sha256`). Pytest fails on drift. No pip package. No git submodule. |
| Cursor vs Heavy | Cursor Agent = Ultra coding pool (ABC, code, eval). Not Grok Imagine, not TUI Voice. Never set `XAI_API_KEY`. |
| Review on first deepen | Schemas + `AGENTS.md` only. **No** local `review` CLI and **no** GitHub Action in pass 2. |

## What `music-eval` contains

```
music-eval/
  LICENSE                 # MIT, Copyright (c) 2026 Kevin Byrne
  NOTICE.md
  README.md               # how a tool vendors + pins
  AGENTS.md               # template every tool copies verbatim (loops + billing)
  eval/schema.json        # EvalReport
  review/schema.json      # ReviewReport
  review/rubrics/
    architecture.md
    testing.md
    usage.md
    succinctness.md
    functionality.md
    quality.md
  review/lessons.md       # append-only accepted Important+ findings
  doctor-protocol.md      # what every tool's `doctor` must check
```

`music-eval` has **no** FluidSynth, no ABC parser, no TTS, no Imagine. It is the contract.

### EvalReport (envelope)

Required fields: `ok`, `engine`, `wav`, `ir`, `checks`, `metrics`, `fix_hint`.

- `ok` **must** equal `all(c.ok for c in checks)`. Serializing `ok: true` with any failed check is a spec violation.
- `fix_hint` is deterministic from the **first** failing `checks[].code`.
- Do not gate on WAV byte hashes. Gate on metrics vs baselines.

### Core check codes (every audio tool)

| code | Meaning |
|---|---|
| `DOCTOR` | Environment not ready (wrong Python, missing bins, missing assets) |
| `CONTRACT` | Not 48000 Hz stereo 16-bit PCM, or peak > −1 dBFS |
| `DURATION` | Artifact length vs score/IR length off by more than 10% |
| `SILENCE` | More than 40% digital zero |
| `REGRESSION` | Fixture metric worse than `eval/baselines/*` by more than the allowed delta (0.5 st F0 / 5% duration) |

Tools **may** add codes (`ABC_INVALID`, `LYRIC_ALIGN`, `F0_ERROR`, `F0_MONOTONIC`, `STT_WER`, later `LUFS`). They must not redefine `ok` or `fix_hint` rules.

### ReviewReport (envelope)

Required fields: `ok`, `repo`, `base`, `head`, `critics`, `findings`, `fix_hint`.

- Each critic is one of: `architecture`, `testing`, `usage`, `succinctness`, `functionality`, `quality`.
- Each finding: `{code, critic, severity, ok, detail}` with `severity` in `critical`, `important`, `minor`.
- `ok` is true iff there is **no** finding with `severity` in `{critical, important}` and `ok: false`.
- `fix_hint` is the first open critical/important `code` (same stop-after-3 rule as eval).
- Minors are recorded; they do not fail `ok`.

Review codes (locked): `ARCH`, `TEST`, `USAGE`, `SUCCINCT`, `FUNC`, `QUALITY`. Rubric files define what each critic must look for. Chat prose is not the gate.

### Self-improving reviews

When a human or implementer **accepts** an Important or Critical finding as real:

1. Append one bullet to `music-eval/review/lessons.md` (finding code, one-line rule, repo+SHA).
2. The next review of any suite repo **must** load `lessons.md`. Missing a prior lesson is itself a `QUALITY` finding.

That is the improvement loop. Do not grow a fourth model or a UHC-style quad-assess. Named rubrics + lessons are enough.

## Three loops (every tool’s `AGENTS.md`)

Copy these rules verbatim (plus the existing nine score-to-wav rules where they still apply):

1. You are the primary contributor. Kevin listens last, not first.
2. Never say “it sounds good,” “looks good,” or “should work.” Quote `eval.json` / `review.json` / pytest.
3. **Music job:** `iterate` or `render` + `eval`. Success = eval `"ok": true`.
4. **Code job:** pytest + `eval --fixtures`. Success = both exit 0.
5. **Review job:** after a PR or a completed implementation, produce `review.json` against `review/schema.json`. Success = review `"ok": true`. (Pass 2 only **pins** this schema and states the rule; it does not add a review CLI.)
6. On failure, read `fix_hint` and the failing `code`. Change that layer only. Re-run the same command.
7. Three failures of the same `code` → stop and report. Do not start a fourth rewrite.
8. Do not install PyTorch, lilypond, dotnet, or voicebanks to “make eval pass.”
9. Do not vendor GPL sources. Do not claim TTS Output is a human singer.
10. A fork is not integrated until it produces a WAV this same eval schema accepts (`engine` set to the fork name).
11. Do not set `XAI_API_KEY`. Cursor Agent does not run Grok Imagine or TUI Voice.

## Billing (agent-facing, not optional)

| Work | Pipe | Draw-down |
|---|---|---|
| Cursor Agent writes ABC, code, reads reports | Grok 4.6 in Cursor | Ultra-from-Heavy **coding** pool |
| Grok Build `image_gen` / `/imagine` / in-TUI video | Build tools + `~/.grok/auth.json` | Heavy **weekly** Chat/Imagine/Voice/Build pool |
| `POST https://api.x.ai/v1/tts`, `/chat/completions`, `/stt`, `/videos/generations` | Developer API URL | Session key from `auth.json` if env unset. **May be API-metered.** Announce the URL. Require `--approve-xai` (or equivalent). |

`score-to-wav compose` and `--voice eve` are API URLs. Default music path: write ABC in Cursor, `render` / `--voice midi-choir` offline.

To see which bill actually moved: grok.com usage (Heavy pool) vs console.x.ai (prepaid API). SuperGrok does not include console API credits.

## Doctor protocol

Every tool’s `doctor` exits 0 only when:

- `sys.version_info[:2] == (3, 12)`
- its required binaries are on `PATH`
- its required local assets exist (and sha256-pin if any)
- `NOTICE.md` exists; doctor prints that path
- disk free is reported; warn if under 5 GB

## Pin protocol (tools)

Each consuming repo keeps:

```
third_party/music-eval/
  eval/schema.json
  review/schema.json
  SHA256SUMS
  VERSION.txt          # music-eval git tag or commit
```

Pytest reads `SHA256SUMS` and hashes the vendored files. Mismatch → fail. Bumping the pin is an intentional commit, not a silent edit.

## Pass 2: deepen `score-to-wav` (only this)

After `music-eval` exists and is tagged:

1. Vendor the pinned eval + review schemas as above. Add `tests/test_schema_pin.py`.
2. `render` always writes `<stem>.eval.json` next to the WAV (and still writes `<stem>.ir.json`).
3. `eval --fixtures` runs core checks **and** `REGRESSION` against `eval/baselines/`.
4. Add `iterate --from-abc FILE` (no network). Compose CLI stays behind `--approve-xai`.
5. Rewrite `AGENTS.md` and `.cursor/rules/score-to-wav.mdc` to include all three loops and the billing table.

**Out of pass 2:** live TTS, LUFS, a `review` CLI, a GitHub Action, a second music tool, OpenUtau/DiffSinger.

## Out of scope (this spec)

- DAW GUI, LilyPond, PyTorch, music21
- Shipping WAVs into Nox
- Imagine / sprite / video pipelines (Grok Build, not Cursor Agent)
- Claiming professional *listening* quality in v0 (the bar is the JSON contracts; voice quality comes later behind the same eval)

## Success for this spec’s two plans

**Plan 1 (`music-eval`):** public repo exists; `eval/schema.json` and `review/schema.json` validate a golden `ok: true` fixture and reject `ok: true` with a failed check; six rubric files exist; `AGENTS.md` + `doctor-protocol.md` + pin README exist.

**Plan 2 (`score-to-wav` deepen):** `pytest` exit 0; `doctor` exit 0; `eval --fixtures` exit 0 including `REGRESSION`; `render` of `examples/frere-jacques.abc` produces `.wav`, `.ir.json`, and `.eval.json` with `"ok": true`; pin tests fail if a vendored schema byte changes.

## Spec self-review

- No TBD/TODO left in the critical path.
- Two plans, not one mega-PR.
- Review CLI explicitly deferred; review **schema** is not.
- Billing matches the Heavy vs API split already used for Nox Imagine (TUI pool vs `api.x.ai` URL + `auth.json`).
