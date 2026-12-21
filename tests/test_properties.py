"""Property-based tests: the invariants must hold for any seed."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from ucl_draw.data import TEAMS
from ucl_draw.draw import draw
from ucl_draw.scheduling import schedule
from ucl_draw.validator import validate, validate_schedule


@settings(max_examples=25, deadline=None)
@given(seed=st.integers(min_value=0, max_value=100_000))
def test_draw_is_always_valid(seed: int) -> None:
    result = draw(TEAMS, seed=seed)
    assert len(result.fixtures) == 144
    assert validate(result) == []


@settings(max_examples=10, deadline=None)
@given(seed=st.integers(min_value=0, max_value=100_000))
def test_calendar_is_always_valid(seed: int) -> None:
    result = draw(TEAMS, seed=seed)
    scheduled = schedule(result, seed=seed)
    assert len(scheduled.schedule.matchdays) == 8
    assert validate_schedule(scheduled.schedule) == []
