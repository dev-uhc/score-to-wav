"""score-to-wav CLI."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from score_to_wav.abc_io import AbcError, abc_to_ir
from score_to_wav.audio_contract import ContractError, assert_wav_contract
from score_to_wav.doctor import DoctorError, SF2_NAME, doctor, format_report, repo_root
from score_to_wav.midi_render import MidiRenderError, render_midi


def _cmd_doctor() -> int:
    try:
        print(format_report(doctor()))
    except DoctorError as exc:
        print(f"doctor: {exc}", file=sys.stderr)
        return 1
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    abc = Path(args.score)
    out = Path(args.output) if args.output else Path(abc.with_suffix(".wav").name)
    try:
        score = abc_to_ir(abc)
        sf2 = repo_root() / "assets" / SF2_NAME
        render_midi(score, sf2, out, abc_path=abc)
        assert_wav_contract(out)
    except (AbcError, DoctorError, MidiRenderError, ContractError) as exc:
        print(f"render: {exc}", file=sys.stderr)
        return 1
    ir_path = out.with_name(out.stem + ".ir.json")
    score.write_json(ir_path)
    print(out)
    print(ir_path)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="score-to-wav")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check python 3.12, bins, soundfont")
    render = sub.add_parser("render", help="ABC → 48 kHz WAV")
    render.add_argument("score", help="ABC file")
    render.add_argument("-o", "--output", help="WAV path")
    args = parser.parse_args(argv)

    if args.cmd == "doctor":
        return _cmd_doctor()
    if args.cmd == "render":
        return _cmd_render(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
