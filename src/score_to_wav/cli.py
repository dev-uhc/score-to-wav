"""score-to-wav CLI."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from score_to_wav.abc_io import AbcError, abc_to_ir
from score_to_wav.audio_contract import ContractError, assert_wav_contract
from score_to_wav.compose import ComposeError, compose
from score_to_wav.doctor import DoctorError, SF2_NAME, doctor, format_report, repo_root
from score_to_wav.eval_report import eval_wav, write_report
from score_to_wav.ir import Score
from score_to_wav.iterate import iterate
from score_to_wav.midi_render import MidiRenderError, render_midi
from score_to_wav.mix import MixError, apply_voice, mix_stems


def _cmd_doctor() -> int:
    try:
        print(format_report(doctor()))
    except DoctorError as exc:
        print(f"doctor: {exc}", file=sys.stderr)
        return 1
    return 0


def _render_score(score: Score, out: Path, mix_yaml: Path | None) -> None:
    sf2 = repo_root() / "assets" / SF2_NAME
    if len(score.tracks) <= 1 or mix_yaml is None:
        render_midi(score, sf2, out)
        assert_wav_contract(out)
        return
    work = out.parent / f".{out.stem}.stems"
    work.mkdir(parents=True, exist_ok=True)
    stems: dict[str, Path] = {}
    try:
        for track in score.tracks:
            one = Score(tempo_bpm=score.tempo_bpm, tracks=[track])
            stem = work / f"{track.name}.wav"
            render_midi(one, sf2, stem)
            stems[track.name] = stem
        mix_stems(stems, mix_yaml, out)
    finally:
        for path in stems.values():
            path.unlink(missing_ok=True)
        if work.is_dir():
            work.rmdir()


def _cmd_render(args: argparse.Namespace) -> int:
    abc = Path(args.score)
    out = Path(args.output) if args.output else Path(abc.with_suffix(".wav").name)
    try:
        score = abc_to_ir(abc)
        if args.voice == "midi-choir":
            apply_voice(score, "midi-choir")
        elif args.voice:
            print(
                "render: TTS voices are not used unless you approve an xAI TTS call",
                file=sys.stderr,
            )
            return 2
        mix_yaml = None
        if len(score.tracks) > 1:
            mix_yaml = Path(args.mix) if args.mix else repo_root() / "examples" / "mix.default.yaml"
        _render_score(score, out, mix_yaml)
    except (AbcError, DoctorError, MidiRenderError, ContractError, MixError) as exc:
        print(f"render: {exc}", file=sys.stderr)
        return 1
    ir_path = out.with_name(out.stem + ".ir.json")
    score.write_json(ir_path)
    print(out)
    print(ir_path)
    return 0


def _cmd_compose(args: argparse.Namespace) -> int:
    if not args.approve_xai:
        print(
            "compose: refused. This calls api.x.ai and bills the SuperGrok/xAI account. "
            "Re-run with --approve-xai if you want that. Or write ABC in this chat and render it.",
            file=sys.stderr,
        )
        return 2
    dest = Path(args.output) if args.output else Path("song.abc")
    try:
        compose(args.prompt, dest, want_lyrics=args.lyrics)
    except (ComposeError, OSError) as exc:
        print(f"compose: {exc}", file=sys.stderr)
        return 1
    print(dest)
    return 0


def _cmd_eval(args: argparse.Namespace) -> int:
    if args.fixtures:
        return _cmd_eval_fixtures(args.engine)
    wav = Path(args.wav)
    ir = Path(args.ir) if args.ir else wav.with_name(wav.stem + ".ir.json")
    report = eval_wav(wav, ir, engine=args.engine)
    dest = Path(args.output) if args.output else wav.with_name(wav.stem + ".eval.json")
    write_report(report, dest)
    print(dest)
    print(f"ok={report.ok}")
    if not report.ok:
        print(report.fix_hint)
    return 0 if report.ok else 1


def _cmd_eval_fixtures(engine: str) -> int:
    root = repo_root()
    abc = root / "examples" / "frere-jacques.abc"
    work = root / "work" / "fixtures"
    work.mkdir(parents=True, exist_ok=True)
    wav = work / "frere-jacques.wav"
    score = abc_to_ir(abc)
    _render_score(score, wav, None)
    ir = wav.with_name(wav.stem + ".ir.json")
    score.write_json(ir)
    report = eval_wav(wav, ir, engine=engine)
    write_report(report, wav.with_name(wav.stem + ".eval.json"))
    print(f"frere-jacques ok={report.ok}")
    if not report.ok:
        print(report.fix_hint)
        for check in report.checks:
            print(f"  {check['code']} ok={check['ok']} {check['detail']}")
    return 0 if report.ok else 1


def _cmd_iterate(args: argparse.Namespace) -> int:
    if not args.approve_xai:
        print(
            "iterate: refused. compose() bills api.x.ai. Re-run with --approve-xai.",
            file=sys.stderr,
        )
        return 2
    summary = iterate(
        args.prompt,
        Path(args.output or "work/iterate"),
        max_rounds=args.max_rounds,
        voice=args.voice or "midi-choir",
    )
    print(summary)
    return 0 if summary["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="score-to-wav")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check python 3.12, bins, soundfont")
    render = sub.add_parser("render", help="ABC → 48 kHz WAV")
    render.add_argument("score", help="ABC file")
    render.add_argument("-o", "--output", help="WAV path")
    render.add_argument(
        "--voice",
        choices=("midi-choir", "eve", "ara", "leo", "rex", "sal"),
        help="midi-choir is offline GM 52; Grok voices need an approved TTS call",
    )
    render.add_argument("--mix", help="mix YAML (default examples/mix.default.yaml)")
    render.add_argument("--engine", default="midi")

    compose_p = sub.add_parser("compose", help="Grok → ABC (bills xAI; needs --approve-xai)")
    compose_p.add_argument("prompt")
    compose_p.add_argument("-o", "--output")
    compose_p.add_argument("--lyrics", action="store_true")
    compose_p.add_argument("--approve-xai", action="store_true")

    ev = sub.add_parser("eval", help="write EvalReport JSON")
    ev.add_argument("wav", nargs="?", help="WAV to evaluate")
    ev.add_argument("--ir", help="IR JSON")
    ev.add_argument("-o", "--output")
    ev.add_argument("--fixtures", action="store_true")
    ev.add_argument("--engine", default="midi")

    it = sub.add_parser("iterate", help="compose/render/eval loop (bills xAI; needs --approve-xai)")
    it.add_argument("prompt")
    it.add_argument("-o", "--output", default="work/iterate")
    it.add_argument("--voice", default="midi-choir")
    it.add_argument("--max-rounds", type=int, default=3)
    it.add_argument("--approve-xai", action="store_true")

    args = parser.parse_args(argv)

    if args.cmd == "doctor":
        return _cmd_doctor()
    if args.cmd == "render":
        return _cmd_render(args)
    if args.cmd == "compose":
        return _cmd_compose(args)
    if args.cmd == "eval":
        return _cmd_eval(args)
    if args.cmd == "iterate":
        return _cmd_iterate(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
