"""compose → render → eval, max 3 rounds. Success is summary.json ok."""

from __future__ import annotations

import json
from pathlib import Path

from score_to_wav.abc_io import AbcError, abc_to_ir
from score_to_wav.compose import ComposeError, compose
from score_to_wav.doctor import SF2_NAME, repo_root
from score_to_wav.eval_report import EvalReport, eval_wav, write_report
from score_to_wav.midi_render import render_midi
from score_to_wav.mix import apply_voice


def iterate(
    prompt: str,
    out_dir: Path,
    max_rounds: int = 3,
    voice: str = "midi-choir",
) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    last_eval = None
    ok = False
    rounds = 0
    extra = ""
    for round_i in range(1, max_rounds + 1):
        rounds = round_i
        abc_path = out_dir / f"round-{round_i}.abc"
        wav_path = out_dir / f"round-{round_i}.wav"
        ir_path = out_dir / f"round-{round_i}.ir.json"
        eval_path = out_dir / f"round-{round_i}.eval.json"
        try:
            compose(prompt + extra, abc_path, want_lyrics=False)
            score = abc_to_ir(abc_path)
            if voice == "midi-choir":
                apply_voice(score, "midi-choir")
            sf2 = repo_root() / "assets" / SF2_NAME
            render_midi(score, sf2, wav_path)
            score.write_json(ir_path)
            report = eval_wav(wav_path, ir_path, engine="midi")
        except (ComposeError, AbcError, OSError) as exc:
            report = EvalReport(
                ok=False,
                engine="midi",
                wav=str(wav_path),
                ir=str(ir_path),
                checks=[{"code": "ABC_INVALID", "ok": False, "detail": str(exc)}],
                metrics={},
                fix_hint="ABC_INVALID → the ABC (compose retry)",
            )
        write_report(report, eval_path)
        last_eval = eval_path
        if report.ok:
            ok = True
            break
        extra = f"\nLast eval fix_hint: {report.fix_hint}\n{report.checks}\n"
    summary = {
        "ok": ok,
        "rounds": rounds,
        "last_eval": str(last_eval) if last_eval else None,
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    return summary
