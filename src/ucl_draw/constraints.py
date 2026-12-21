"""Pure rules from Article 16 of the UEFA Champions League regulations.

Every function here is a plain predicate: no randomness, no I/O. The draw
engine and the validator both reuse these rules, so the regulations live in
exactly one place and are easy to test.
"""

from __future__ import annotations

from collections.abc import Iterable

from .models import Team

# Article 16.02: a team may face at most two opponents from any one association.
MAX_OPPONENTS_PER_ASSOCIATION = 2


def same_association(first: Team, second: Team) -> bool:
    """True if both teams belong to the same national association."""
    return first.association == second.association


def count_from_association(opponents: Iterable[Team], association: str) -> int:
    """How many of these opponents come from the given association."""
    return sum(1 for opponent in opponents if opponent.association == association)


def can_face(team: Team, opponent: Team, opponents: Iterable[Team]) -> bool:
    """True if team may be drawn against opponent, given its current opponents.

    Applies Article 16.02: it can never face itself, it cannot face a club from
    the same association, and it cannot face more than two opponents from any
    single association.
    """
    if opponent == team:
        return False
    if same_association(team, opponent):
        return False
    current = list(opponents)
    if count_from_association(current, opponent.association) >= MAX_OPPONENTS_PER_ASSOCIATION:
        return False
    return True


# Article 16.03 lets UEFA add extra conditions. One of them is that the same
# fixture cannot be played at the same home ground in three seasons in a row.
# It is off by default: pass a frozenset of forbidden (home, away) name pairs
# to enable it.
ForbiddenFixtures = frozenset[tuple[str, str]]


def is_forbidden_fixture(
    home: Team,
    away: Team,
    forbidden: ForbiddenFixtures = frozenset(),
) -> bool:
    """True if this exact home fixture is banned by an extra condition."""
    return (home.name, away.name) in forbidden
