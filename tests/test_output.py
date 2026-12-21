from __future__ import annotations

import csv
import io
import json

from ucl_draw.data import TEAMS
from ucl_draw.draw import draw
from ucl_draw.output import format_output, season_rows, team_rows

DRAW = draw(TEAMS, seed=1)


def test_season_rows_cover_every_fixture() -> None:
    assert len(season_rows(DRAW, None)) == 144


def test_team_rows_are_eight() -> None:
    team = next(team for team in TEAMS if team.name == "Sporting CP")
    assert len(team_rows(DRAW, None, team)) == 8


def test_json_output_is_parseable() -> None:
    text = format_output("json", draw_result=DRAW, scheduled=None, team=None, seed=1)
    payload = json.loads(text)
    assert len(payload["fixtures"]) == 144


def test_csv_output_has_a_row_per_fixture() -> None:
    text = format_output("csv", draw_result=DRAW, scheduled=None, team=None, seed=1)
    lines = list(csv.reader(io.StringIO(text)))
    assert lines[0] == ["Matchday", "Home", "Away"]
    assert len(lines) == 145


def test_markdown_output_starts_with_a_table_header() -> None:
    text = format_output("markdown", draw_result=DRAW, scheduled=None, team=None, seed=1)
    assert text.splitlines()[0] == "| Matchday | Home | Away |"


def test_table_output_contains_headers() -> None:
    text = format_output("table", draw_result=DRAW, scheduled=None, team=None, seed=1)
    assert text.splitlines()[0].startswith("Matchday")
