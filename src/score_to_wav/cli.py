"""score-to-wav CLI."""

from __future__ import annotations

import argparse
import sys

from score_to_wav.doctor import DoctorError, doctor, format_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="score-to-wav")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check python 3.12, bins, soundfont")
    args = parser.parse_args(argv)

    if args.cmd == "doctor":
        try:
            print(format_report(doctor()))
        except DoctorError as exc:
            print(f"doctor: {exc}", file=sys.stderr)
            return 1
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
