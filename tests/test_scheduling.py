from __future__ import annotations

import os
import subprocess
import sys

from ucl_draw.data import TEAMS
from ucl_draw.draw import draw
from ucl_draw.models import Schedule
from ucl_draw.scheduling import schedule
from ucl_draw.validator import validate_schedule

DRAW = draw(TEAMS, seed=1)


def test_calendar_has_eight_matchdays_of_eighteen() -> None:
    result = schedule(DRAW, seed=1)
    assert len(result.schedule.matchdays) == 8
    assert all(len(day) == 18 for day in result.schedule.matchdays)


def test_calendar_is_valid() -> None:
    result = schedule(DRAW, seed=1)
    assert validate_schedule(result.schedule) == []


def test_every_team_plays_once_per_matchday() -> None:
    result = schedule(DRAW, seed=2)
    for day in result.schedule.matchdays:
        teams = [team for fixture in day for team in (fixture.home, fixture.away)]
        assert len(teams) == len(set(teams)) == 36


def test_every_fixture_is_scheduled_exactly_once() -> None:
    result = schedule(DRAW, seed=3)
    scheduled = [fixture for day in result.schedule.matchdays for fixture in day]
    assert len(scheduled) == 144
    assert set(scheduled) == set(DRAW.fixtures)


def test_calendar_is_reproducible() -> None:
    assert schedule(DRAW, seed=7) == schedule(DRAW, seed=7)


def test_calendar_is_reproducible_across_processes() -> None:
    # Set iteration uses hash order, and Python salts string hashing per
    # process, so the same seed is only reproducible if the calendar never
    # depends on that order. Two hash seeds in separate processes expose it.
    def run(hash_seed: str) -> str:
        env = {**os.environ, "PYTHONHASHSEED": hash_seed}
        completed = subprocess.run(
            [sys.executable, "-m", "ucl_draw", "--seed", "1", "--format", "csv"],
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        return completed.stdout

    assert run("0") == run("1")


def test_derogations_are_reported_as_text() -> None:
    result = schedule(DRAW, seed=1)
    assert isinstance(result.derogations, tuple)
    assert all(isinstance(message, str) for message in result.derogations)


def test_validate_schedule_detects_a_repeated_team() -> None:
    fixture = DRAW.fixtures[0]
    bad = Schedule(matchdays=((fixture, fixture),))
    problems = validate_schedule(bad)
    assert any("repeats a team" in problem for problem in problems)
    assert any("expected 8 matchdays" in problem for problem in problems)
