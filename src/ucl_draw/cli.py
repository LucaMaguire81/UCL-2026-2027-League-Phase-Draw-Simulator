"""Command-line interface for the UCL draw simulator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .data import TEAMS
from .draw import draw
from .menu import run_menu
from .models import Team
from .output import format_output, format_validation, rich_available
from .scheduling import schedule
from .validator import validate, validate_schedule


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ucl-draw",
        description="Simulate the UEFA Champions League 2026/27 league phase draw and calendar.",
    )
    parser.add_argument("--menu", action="store_true", help="open the interactive menu")
    parser.add_argument("--seed", type=int, default=None, help="seed for a reproducible simulation")
    parser.add_argument(
        "--team",
        default=None,
        help="show only this team's fixtures (full name or short name)",
    )
    parser.add_argument("--runs", type=int, default=1, help="number of simulations to run")
    parser.add_argument(
        "--format",
        choices=("table", "markdown", "json", "csv"),
        default="table",
        help="output format (default: table)",
    )
    parser.add_argument("--out", default=None, help="write the result to this file")
    parser.add_argument(
        "--validate",
        action="store_true",
        help="check the draw and the calendar and report any problems",
    )
    parser.add_argument(
        "--no-schedule",
        action="store_true",
        help="do not build the calendar, only the draw",
    )
    return parser


def _find_team(name: str) -> Team | None:
    wanted = name.casefold()
    for team in TEAMS:
        if wanted in (team.name.casefold(), team.short_name.casefold()):
            return team
    return None


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv:
        return run_menu()

    args = build_parser().parse_args(argv)
    if args.menu:
        return run_menu()

    team = None
    if args.team is not None:
        team = _find_team(args.team)
        if team is None:
            print(f"error: unknown team '{args.team}'", file=sys.stderr)
            return 2

    if max(1, args.runs) > 1:
        return _run_many(args)

    result = draw(TEAMS, seed=args.seed)
    scheduled = None if args.no_schedule else schedule(result, seed=args.seed)
    text = format_output(
        args.format,
        draw_result=result,
        scheduled=scheduled,
        team=team,
        seed=args.seed,
        rich=args.format == "table" and args.out is None and rich_available(),
    )

    if args.out is not None:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(text)

    if args.validate:
        print(format_validation(result, scheduled))
    return 0


def _run_many(args: argparse.Namespace) -> int:
    runs = max(1, args.runs)
    with_problems = 0
    for index in range(runs):
        seed = None if args.seed is None else args.seed + index
        result = draw(TEAMS, seed=seed)
        scheduled = None if args.no_schedule else schedule(result, seed=seed)
        if validate(result) or (scheduled is not None and validate_schedule(scheduled.schedule)):
            with_problems += 1
    print(f"ran {runs} simulations; {with_problems} with problems")
    return 0
