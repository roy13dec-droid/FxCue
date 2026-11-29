"""Command line: ``fxcue VIDEO [-o plan.json] [--style energetic]``."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .core import plan as make_plan
from .media import MediaError
from .styles import STYLES


def _clock(t: float) -> str:
    minutes, seconds = divmod(t, 60)
    return f"{int(minutes)}:{seconds:04.1f}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fxcue", description="Suggest where effects should go in a video."
    )
    parser.add_argument("video", help="video file to analyse")
    parser.add_argument("-o", "--output", help="write the plan as JSON to this file")
    parser.add_argument("--style", default="energetic", choices=list(STYLES))
    parser.add_argument("--version", action="version", version=f"fxcue {__version__}")
    args = parser.parse_args(argv)

    try:
        result = make_plan(args.video, style=args.style)
    except (FileNotFoundError, MediaError) as exc:
        print(f"fxcue: {exc}", file=sys.stderr)
        return 1

    if args.output:
        result.save(args.output)
        print(f"Wrote {len(result.cues)} cues to {args.output}")
    else:
        if not result.cues:
            print("No effects suggested for this video.")
        for c in result.cues:
            print(f"{_clock(c.time):>8}  {c.effect:<11} {c.strength:.1f}  {c.reason}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
