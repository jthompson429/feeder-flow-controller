"""Command-line entry point."""

from __future__ import annotations

import argparse

from . import __version__
from .app import run_controller


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="feeder-flow-controller", description="Feeder Flow Controller"
    )
    parser.add_argument("--cycle-now", action="store_true", help="run one actuator cycle now")
    parser.add_argument(
        "--once", action="store_true", help="wait for startup delay, run one cycle, then exit"
    )
    parser.add_argument("--config", metavar="PATH", help="override the YAML configuration path")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.cycle_now and args.once:
        build_parser().error("--cycle-now and --once cannot be used together")
    return run_controller(args.config, cycle_now=args.cycle_now, once=args.once)


if __name__ == "__main__":
    raise SystemExit(main())
