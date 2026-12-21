"""Command-line interface for the UCL draw simulator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .data import TEAMS
from .draw import draw
from .menu import run_menu
from .models import Team
from .output import format_output, format_validation
from .scheduling import schedule
from .stats import (
    BATCH_MAX_RUNS,
    MAX_RUNS,
    WARN_RUNS,
    collect,
    format_report,
    format_stats,
    to_json,
)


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
    parser.add_argument(
        "--runs",
        type=int,
        default=1,
        help=(
            "number of simulations; a statistics report is shown when greater "
            f"than 1 (maximum {MAX_RUNS})"
        ),
    )
    parser.add_argument(
        "--format",
        choices=("table", "markdown", "json", "csv"),
        default="table",
        help="output format (default: table)",
    )
    parser.add_argument("--out", default=None, help="write the result to this file")
    parser.add_argument(
        "--stats-out",
        default=None,
        help="run many simulations and write statistics.md and statistics.json to this directory",
    )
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

    if args.stats_out is not None:
        return _write_stats(args)
    if max(1, args.runs) > 1:
        return _run_many(args)

    team = None
    if args.team is not None:
        team = _find_team(args.team)
        if team is None:
            print(f"error: unknown team '{args.team}'", file=sys.stderr)
            return 2

    try:
        result = draw(TEAMS, seed=args.seed)
        scheduled = None if args.no_schedule else schedule(result, seed=args.seed)
    except RuntimeError as exc:
        print(f"error: {exc}; try a different seed", file=sys.stderr)
        return 2
    text = format_output(
        args.format,
        draw_result=result,
        scheduled=scheduled,
        team=team,
        seed=args.seed,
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
    if runs > MAX_RUNS:
        print(
            f"error: too many runs ({runs}); the maximum allowed is {MAX_RUNS}",
            file=sys.stderr,
        )
        return 2
    if runs > WARN_RUNS:
        print(
            f"note: {runs} runs may take a few minutes (about {runs} seconds or more)",
            file=sys.stderr,
        )
    stats = collect(runs, seed=args.seed, with_calendar=not args.no_schedule)
    print(format_stats(stats))
    return 0


def _write_stats(args: argparse.Namespace) -> int:
    runs = max(1, args.runs)
    if runs == 1:
        print("error: --stats-out needs --runs greater than 1", file=sys.stderr)
        return 2
    if runs > BATCH_MAX_RUNS:
        print(
            f"error: too many runs ({runs}); the maximum allowed is {BATCH_MAX_RUNS}",
            file=sys.stderr,
        )
        return 2
    out_dir = Path(args.stats_out)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"running {runs} simulations, this may take a while...", file=sys.stderr)

    def progress(done: int, total: int) -> None:
        print(f"  {done}/{total} runs", file=sys.stderr)

    stats = collect(
        runs,
        seed=args.seed,
        with_calendar=not args.no_schedule,
        progress=progress if runs >= 100 else None,
    )
    (out_dir / "statistics.md").write_text(format_report(stats), encoding="utf-8")
    (out_dir / "statistics.json").write_text(to_json(stats) + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'statistics.md'} and {out_dir / 'statistics.json'}")
    print(format_stats(stats))
    return 0
