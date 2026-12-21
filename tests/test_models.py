from __future__ import annotations

import dataclasses

import pytest

from ucl_draw.models import DrawResult, Fixture, Team

HOME = Team("Home FC", "HOM", "POR", 1, 100.0)
AWAY = Team("Away FC", "AWY", "ESP", 2, 50.0)


def test_team_holds_its_fields() -> None:
    assert HOME.name == "Home FC"
    assert HOME.short_name == "HOM"
    assert HOME.association == "POR"
    assert HOME.pot == 1
    assert HOME.coefficient == 100.0


def test_entities_are_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        HOME.pot = 2  # type: ignore[misc]


def test_teams_are_hashable_and_comparable() -> None:
    same = Team("Home FC", "HOM", "POR", 1, 100.0)
    assert same == HOME
    assert len({HOME, same}) == 1


def test_fixture_keeps_home_and_away() -> None:
    fixture = Fixture(home=HOME, away=AWAY)
    assert fixture.home == HOME
    assert fixture.away == AWAY


def test_fixtures_for_returns_only_that_team_games() -> None:
    other = Team("Other FC", "OTH", "ITA", 3, 10.0)
    result = DrawResult(fixtures=(Fixture(HOME, AWAY), Fixture(other, HOME)))

    assert result.fixtures_for(HOME) == (Fixture(HOME, AWAY), Fixture(other, HOME))
    assert result.fixtures_for(other) == (Fixture(other, HOME),)
    assert result.fixtures_for(AWAY) == (Fixture(HOME, AWAY),)
