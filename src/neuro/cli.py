"""Command line entry point."""

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from neuro import __version__
from neuro.core.config import Config, ConfigError, load_config, parse_duration


def _duration(text: str) -> float:
    try:
        return parse_duration(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _seed(text: str) -> int:
    if not text.isdecimal():
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number of 0 or more")
    return int(text)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="neuro",
        description="Full-screen simulation of an AI model at work. Nothing real is computed.",
    )
    parser.add_argument("--version", action="version", version=f"neuro {__version__}")
    parser.add_argument("--config", type=Path, metavar="PATH", help="settings file to use")
    parser.add_argument(
        "--duration", type=_duration, metavar="TIME", help='auto-stop, e.g. "90s"; 0 = never'
    )
    parser.add_argument(
        "--seed", type=_seed, metavar="N", help="same number = same show; 0 = random"
    )
    return parser


def resolve_config(args: argparse.Namespace) -> Config:
    """Load the settings file and apply the command line options on top."""
    config = load_config(args.config)
    overrides = {
        key: value for key in ("duration", "seed") if (value := getattr(args, key)) is not None
    }
    return config.model_copy(update={"app": config.app.model_copy(update=overrides)})


def _drop_unwritable_output() -> None:
    """When the terminal window is gone, keep Python from failing on its last flush."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except OSError:
            os.dup2(os.open(os.devnull, os.O_WRONLY), stream.fileno())


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = resolve_config(args)
    except ConfigError as error:
        print(f"neuro: {error}", file=sys.stderr)
        return 2
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("neuro: needs a terminal; input and output cannot be redirected", file=sys.stderr)
        return 2

    from neuro.ui.app import NeuroApp  # slow to import, not needed for --help or errors

    app = NeuroApp(config)
    app.run()
    _drop_unwritable_output()
    return app.return_code or 0


if __name__ == "__main__":
    raise SystemExit(main())
