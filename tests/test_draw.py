from __future__ import annotations

from ucl_draw.data import TEAMS
from ucl_draw.draw import draw
from ucl_draw.validator import validate


def test_draw_has_144_fixtures() -> None:
    result = draw(TEAMS, seed=1)
    assert len(result.fixtures) == 144


def test_draw_is_valid_for_several_seeds() -> None:
    for seed in range(10):
        result = draw(TEAMS, seed=seed)
        assert validate(result) == []


def test_draw_is_reproducible() -> None:
    assert draw(TEAMS, seed=42) == draw(TEAMS, seed=42)


def test_each_team_plays_eight_games() -> None:
    result = draw(TEAMS, seed=7)
    for team in TEAMS:
        assert len(result.fixtures_for(team)) == 8


def test_teams_never_face_their_own_association() -> None:
    result = draw(TEAMS, seed=3)
    for fixture in result.fixtures:
        assert fixture.home.association != fixture.away.association


def test_forbidden_fixture_is_respected() -> None:
    forbidden = frozenset({("Arsenal", "Bayern Munich")})
    result = draw(TEAMS, seed=5, forbidden=forbidden)
    assert all(
        not (fixture.home.name == "Arsenal" and fixture.away.name == "Bayern Munich")
        for fixture in result.fixtures
    )
    assert validate(result, forbidden=forbidden) == []
