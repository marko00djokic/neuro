"""Command line entry point."""

import argparse
from collections.abc import Sequence

from neuro import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="neuro",
        description="Full-screen simulation of an AI model at work. Nothing real is computed.",
    )
    parser.add_argument("--version", action="version", version=f"neuro {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    build_parser().parse_args(argv)
    return 0
