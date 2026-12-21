"""Formatting for the command-line output.

Builds plain tables, Markdown, JSON and CSV from a draw and, when present, its
calendar. The table format can use ``rich`` when it is installed, and falls back
to plain text otherwise.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Iterator

from .models import DrawResult, Fixture, Scheduled, Team
from .validator import validate, validate_schedule


def rich_available() -> bool:
    """Return True when the optional ``rich`` dependency is installed."""
    try:
        import rich  # noqa: F401
    except ImportError:
        return False
    return True


def _iter_with_matchday(
    draw_result: DrawResult,
    scheduled: Scheduled | None,
) -> Iterator[tuple[int | None, Fixture]]:
    if scheduled is not None:
        for matchday, day in enumerate(scheduled.schedule.matchdays, start=1):
            for fixture in day:
                yield matchday, fixture
    else:
        for fixture in draw_result.fixtures:
            yield None, fixture


def season_rows(
    draw_result: DrawResult,
    scheduled: Scheduled | None,
) -> list[tuple[int | None, Team, Team]]:
    """Every fixture as (matchday, home, away)."""
    return [
        (matchday, f.home, f.away) for matchday, f in _iter_with_matchday(draw_result, scheduled)
    ]


def team_rows(
    draw_result: DrawResult,
    scheduled: Scheduled | None,
    team: Team,
) -> list[tuple[int | None, str, Team]]:
    """The given team's fixtures as (matchday, "H"/"A", opponent)."""
    rows: list[tuple[int | None, str, Team]] = []
    for matchday, fixture in _iter_with_matchday(draw_result, scheduled):
        if fixture.home == team:
            rows.append((matchday, "H", fixture.away))
        elif fixture.away == team:
            rows.append((matchday, "A", fixture.home))
    return rows


def format_output(
    fmt: str,
    *,
    draw_result: DrawResult,
    scheduled: Scheduled | None,
    team: Team | None,
    seed: int | None,
    rich: bool = False,
) -> str:
    """Render the draw (or one team's fixtures) in the requested format."""
    if team is not None:
        rows = team_rows(draw_result, scheduled, team)
        headers = ("Matchday", "Venue", "Opponent")
        display = [(matchday, venue, opponent.short_name) for matchday, venue, opponent in rows]
        payload = {
            "team": team.name,
            "fixtures": [
                {"matchday": matchday, "venue": venue, "opponent": opponent.name}
                for matchday, venue, opponent in rows
            ],
        }
    else:
        rows = season_rows(draw_result, scheduled)
        headers = ("Matchday", "Home", "Away")
        display = [(matchday, home.short_name, away.short_name) for matchday, home, away in rows]
        if scheduled is not None:
            payload = {
                "seed": seed,
                "matchdays": [
                    {
                        "matchday": matchday,
                        "fixtures": [
                            {"home": f.home.name, "away": f.away.name}
                            for f in scheduled.schedule.matchdays[matchday - 1]
                        ],
                    }
                    for matchday in range(1, len(scheduled.schedule.matchdays) + 1)
                ],
            }
        else:
            payload = {
                "seed": seed,
                "fixtures": [{"home": home.name, "away": away.name} for _, home, away in rows],
            }

    if fmt == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False)
    if fmt == "csv":
        return render_csv(headers, display)
    if fmt == "markdown":
        return render_markdown(headers, display)
    return render_table(headers, display, rich=rich)


def _cell(value: object) -> str:
    return "-" if value is None else str(value)


def render_table(headers: tuple[str, ...], rows: list[tuple], *, rich: bool = False) -> str:
    if rich and rich_available():
        return _render_rich_table(headers, rows)
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(_cell(cell)))

    def line(cells: tuple) -> str:
        return "  ".join(_cell(cell).ljust(widths[index]) for index, cell in enumerate(cells))

    lines = [line(headers), "  ".join("-" * width for width in widths)]
    lines.extend(line(row) for row in rows)
    return "\n".join(lines)


def _render_rich_table(headers: tuple[str, ...], rows: list[tuple]) -> str:
    from rich.console import Console
    from rich.table import Table

    console = Console(record=True, width=120)
    table = Table(*headers)
    for row in rows:
        table.add_row(*(_cell(cell) for cell in row))
    console.print(table)
    return console.export_text().rstrip("\n")


def render_markdown(headers: tuple[str, ...], rows: list[tuple]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_cell(cell) for cell in row) + " |")
    return "\n".join(lines)


def render_csv(headers: tuple[str, ...], rows: list[tuple]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([_cell(cell) for cell in row])
    return buffer.getvalue().rstrip("\n")


def format_validation(result: DrawResult, scheduled: Scheduled | None) -> str:
    """Human-readable report of the draw and calendar checks."""
    lines: list[str] = []
    problems = validate(result)
    if problems:
        lines.append("draw problems:")
        lines.extend(f"  - {problem}" for problem in problems)
    else:
        lines.append("draw: valid")

    if scheduled is None:
        return "\n".join(lines)

    calendar_problems = validate_schedule(scheduled.schedule)
    if calendar_problems:
        lines.append("calendar problems:")
        lines.extend(f"  - {problem}" for problem in calendar_problems)
    else:
        lines.append("calendar: valid")

    derogations = list(scheduled.derogations)
    lines.append(f"calendar derogations: {len(derogations)}")
    lines.extend(f"  - {message}" for message in derogations[:5])
    if len(derogations) > 5:
        lines.append(f"  ... and {len(derogations) - 5} more")
    return "\n".join(lines)
