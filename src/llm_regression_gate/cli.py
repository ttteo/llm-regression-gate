"""Command-line entry point (`lrg`)."""

import argparse

from llm_regression_gate import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lrg",
        description="Block pull requests when an LLM agent gets significantly worse.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    return 0
