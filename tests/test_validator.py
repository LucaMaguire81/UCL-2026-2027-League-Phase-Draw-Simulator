from __future__ import annotations

from ucl_draw.models import DrawResult, Fixture, Team
from ucl_draw.validator import validate

ENGLAND_A = Team("England A", "ENA", "ENG", 1, 10.0)
ENGLAND_B = Team("England B", "ENB", "ENG", 1, 9.0)
SPAIN = Team("Spain", "ESP", "ESP", 1, 8.0)


def test_same_association_is_reported() -> None:
    result = DrawResult(fixtures=(Fixture(ENGLAND_A, ENGLAND_B),))
    problems = validate(result)
    assert any("same association" in problem for problem in problems)


def test_repeated_fixture_is_reported() -> None:
    result = DrawResult(fixtures=(Fixture(ENGLAND_A, SPAIN), Fixture(ENGLAND_A, SPAIN)))
    problems = validate(result)
    assert any("repeated fixture" in problem for problem in problems)


def test_forbidden_fixture_is_reported() -> None:
    forbidden = frozenset({("England A", "Spain")})
    result = DrawResult(fixtures=(Fixture(ENGLAND_A, SPAIN),))
    problems = validate(result, forbidden=forbidden)
    assert any("forbidden fixture" in problem for problem in problems)


def test_a_valid_draw_has_no_problems() -> None:
    from ucl_draw.data import TEAMS
    from ucl_draw.draw import draw

    assert validate(draw(TEAMS, seed=11)) == []
