from __future__ import annotations

from ucl_draw.constraints import (
    MAX_OPPONENTS_PER_ASSOCIATION,
    can_face,
    count_from_association,
    is_forbidden_fixture,
    same_association,
)
from ucl_draw.models import Team

PORTO = Team("Porto", "Porto", "POR", 2, 80.750)
SPORTING = Team("Sporting CP", "Sporting", "POR", 2, 84.000)
ARSENAL = Team("Arsenal", "Arsenal", "ENG", 1, 119.000)
LIVERPOOL = Team("Liverpool", "Liverpool", "ENG", 1, 130.000)
CITY = Team("Manchester City", "Man City", "ENG", 1, 125.500)
BAYERN = Team("Bayern Munich", "Bayern", "GER", 1, 147.500)


def test_same_association() -> None:
    assert same_association(PORTO, SPORTING) is True
    assert same_association(PORTO, ARSENAL) is False


def test_count_from_association() -> None:
    assert count_from_association([], "ENG") == 0
    assert count_from_association([ARSENAL, LIVERPOOL, BAYERN], "ENG") == 2
    assert count_from_association([ARSENAL, LIVERPOOL, BAYERN], "GER") == 1


def test_cannot_face_itself() -> None:
    assert can_face(PORTO, PORTO, []) is False


def test_cannot_face_same_association() -> None:
    assert can_face(PORTO, SPORTING, []) is False


def test_can_face_different_association() -> None:
    assert can_face(PORTO, ARSENAL, []) is True


def test_third_opponent_from_same_association_is_blocked() -> None:
    already_two_english = [ARSENAL, LIVERPOOL]
    assert count_from_association(already_two_english, "ENG") == MAX_OPPONENTS_PER_ASSOCIATION
    assert can_face(PORTO, CITY, already_two_english) is False


def test_second_opponent_from_same_association_is_allowed() -> None:
    already_one_english = [ARSENAL]
    assert can_face(PORTO, CITY, already_one_english) is True


def test_forbidden_fixture_is_off_by_default() -> None:
    assert is_forbidden_fixture(ARSENAL, BAYERN) is False


def test_forbidden_fixture_matches_home_and_away() -> None:
    forbidden = frozenset({("Arsenal", "Bayern Munich")})
    assert is_forbidden_fixture(ARSENAL, BAYERN, forbidden) is True
    # The reverse fixture (at Bayern) is still allowed.
    assert is_forbidden_fixture(BAYERN, ARSENAL, forbidden) is False
