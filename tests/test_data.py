from __future__ import annotations

from collections import Counter

from ucl_draw.data import ASSOCIATIONS, TEAMS


def test_there_are_36_teams() -> None:
    assert len(TEAMS) == 36


def test_nine_teams_per_pot() -> None:
    per_pot = Counter(team.pot for team in TEAMS)
    assert per_pot == {1: 9, 2: 9, 3: 9, 4: 9}


def test_team_names_are_unique() -> None:
    names = [team.name for team in TEAMS]
    assert len(names) == len(set(names))


def test_every_association_code_is_known() -> None:
    unknown = {team.association for team in TEAMS} - set(ASSOCIATIONS)
    assert unknown == set()


def test_coefficients_are_positive() -> None:
    assert all(team.coefficient > 0 for team in TEAMS)


def test_top_and_bottom_coefficients() -> None:
    strongest = max(TEAMS, key=lambda team: team.coefficient)
    weakest = min(TEAMS, key=lambda team: team.coefficient)
    assert strongest.name == "Bayern Munich"
    assert weakest.name == "Sabah"
