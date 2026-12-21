"""Interactive text menu for the simulator.

Running ``ucl-draw`` (or ``python -m ucl_draw``) with no arguments opens this
menu. It is pure standard library: the same engine, output and validation are
reused, so there is no duplicated logic.
"""

from __future__ import annotations

import random
from pathlib import Path

from .data import TEAMS
from .draw import draw
from .models import DrawResult, Scheduled
from .output import format_output, format_validation
from .scheduling import schedule

MENU = """
=== UCL 2026/27 League Phase Draw Simulator ===

Simulates the 2026/27 Champions League league phase draw and its 8-matchday
calendar, following the official rules: 4 pots of 9, two opponents from each
pot (one home, one away), never a club from the same country and at most two
opponents from any other country.

  1  Generate a new draw and calendar
  2  Show the full calendar (8 matchdays)
  3  Show one club's calendar
  4  Export (csv / markdown / json)
  5  Validate the draw and calendar
  h  Help
  0  Quit
"""

HELP = """
How to use
----------
1  Creates a new simulation. Type a seed for a reproducible result, or leave
   it blank for a random one. Every other option uses the most recent draw.
2  Prints all 144 fixtures grouped by the 8 matchdays.
3  Lists the 36 clubs and prints the chosen club's 8 fixtures.
4  Writes the current result to a file, in csv, markdown or json.
5  Checks the draw and the calendar and reports any problems, plus the
   calendar derogations (the Article 17.02 rules the calendar could not meet).
0  Leaves the program.
"""


class _State:
    def __init__(self) -> None:
        self.result: DrawResult | None = None
        self.scheduled: Scheduled | None = None
        self.seed: int | None = None


def run_menu(read=input, write=print) -> int:
    """Run the interactive menu until the user chooses to quit."""
    state = _State()
    write(MENU)
    while True:
        choice = read("> ").strip().lower()
        if choice in ("0", "q", "quit"):
            write("Bye.")
            return 0
        if choice in ("h", "help", "?"):
            write(HELP)
        elif choice == "1":
            _generate(state, read, write)
        elif choice == "2":
            if _ensure(state, read, write):
                _print(state, write, team=None)
        elif choice == "3":
            _show_club(state, read, write)
        elif choice == "4":
            _export(state, read, write)
        elif choice == "5":
            if _ensure(state, read, write):
                write(format_validation(state.result, state.scheduled))  # type: ignore[arg-type]
        else:
            write("Unknown option. Type 'h' for help.")


def _generate(state: _State, read, write) -> None:
    raw = read("seed (blank for random): ").strip()
    try:
        seed = int(raw) if raw else random.randrange(1_000_000)
    except ValueError:
        write("That is not a number; using a random seed.")
        seed = random.randrange(1_000_000)
    try:
        result = draw(TEAMS, seed=seed)
        scheduled = schedule(result, seed=seed)
    except RuntimeError as exc:
        write(f"Could not generate: {exc}. Try a different seed.")
        return
    state.result = result
    state.scheduled = scheduled
    state.seed = seed
    write(f"Generated a draw and calendar (seed={seed}).")


def _ensure(state: _State, read, write) -> bool:
    if state.result is None:
        write("No draw yet, generating one.")
        _generate(state, read, write)
    return state.result is not None


def _print(state: _State, write, team) -> None:
    write(
        format_output(
            "table",
            draw_result=state.result,
            scheduled=state.scheduled,
            team=team,
            seed=state.seed,
        )
    )


def _show_club(state: _State, read, write) -> None:
    if not _ensure(state, read, write):
        return
    clubs = sorted(TEAMS, key=lambda team: team.name)
    for index, team in enumerate(clubs, start=1):
        write(f"{index:2d}) {team.name}")
    raw = read("club number: ").strip()
    if not raw.isdigit() or not 1 <= int(raw) <= len(clubs):
        write("Unknown club.")
        return
    _print(state, write, clubs[int(raw) - 1])


def _export(state: _State, read, write) -> None:
    if not _ensure(state, read, write):
        return
    fmt = read("format (csv/markdown/json): ").strip().lower()
    if fmt not in ("csv", "markdown", "json"):
        write("Unknown format.")
        return
    extension = "md" if fmt == "markdown" else fmt
    default = f"out/draw.{extension}"
    raw = read(f"file [{default}]: ").strip()
    path = Path(raw or default)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = format_output(
        fmt,
        draw_result=state.result,
        scheduled=state.scheduled,
        team=None,
        seed=state.seed,
    )
    path.write_text(text + "\n", encoding="utf-8")
    write(f"wrote {path}")
