"""The draw engine for the league phase (Article 16.02).

For every team the engine fills eight seats: two opponents from each of the
four pots, one played at home and one away. At each step it picks the seat
with the fewest possible opponents (a standard "most constrained" heuristic)
and tries them in random order, backtracking when a choice leads to a dead
end. This keeps the search small and the draw always completes.
"""

from __future__ import annotations

import random
from collections.abc import Iterable

from .constraints import can_face, is_forbidden_fixture
from .models import DrawResult, Fixture, Team

POTS: tuple[int, ...] = (1, 2, 3, 4)
DEFAULT_MAX_ATTEMPTS = 1000


def draw(
    teams: Iterable[Team],
    *,
    seed: int | None = None,
    forbidden: frozenset[tuple[str, str]] = frozenset(),
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
) -> DrawResult:
    """Return a valid league phase draw for the given teams.

    With a fixed ``seed`` the result is reproducible. ``forbidden`` enables the
    optional Article 16.03 condition: (home name, away name) pairs that may not
    meet at that ground.
    """
    teams = tuple(teams)
    for attempt in range(max_attempts):
        rng = random.Random(None if seed is None else seed + attempt)
        result = _attempt(teams, rng, forbidden)
        if result is not None:
            return result
    raise RuntimeError(f"could not complete a valid draw after {max_attempts} attempts")


def _attempt(
    teams: tuple[Team, ...],
    rng: random.Random,
    forbidden: frozenset[tuple[str, str]],
) -> DrawResult | None:
    by_pot = {pot: [team for team in teams if team.pot == pot] for pot in POTS}
    opponents: dict[Team, dict[Team, bool]] = {team: {} for team in teams}
    home_seats = {team: dict.fromkeys(POTS, 0) for team in teams}
    away_seats = {team: dict.fromkeys(POTS, 0) for team in teams}

    def is_candidate(team: Team, candidate: Team, pot: int, team_is_home: bool) -> bool:
        if candidate == team or candidate in opponents[team]:
            return False
        if not can_face(team, candidate, opponents[team]):
            return False
        if not can_face(candidate, team, opponents[candidate]):
            return False
        if team_is_home:
            if away_seats[candidate][team.pot] >= 1:
                return False
            return not is_forbidden_fixture(team, candidate, forbidden)
        if home_seats[candidate][team.pot] >= 1:
            return False
        return not is_forbidden_fixture(candidate, team, forbidden)

    def place(team: Team, candidate: Team, pot: int, team_is_home: bool) -> None:
        opponents[team][candidate] = team_is_home
        opponents[candidate][team] = not team_is_home
        if team_is_home:
            home_seats[team][pot] += 1
            away_seats[candidate][team.pot] += 1
        else:
            away_seats[team][pot] += 1
            home_seats[candidate][team.pot] += 1

    def unplace(team: Team, candidate: Team, pot: int, team_is_home: bool) -> None:
        del opponents[team][candidate]
        del opponents[candidate][team]
        if team_is_home:
            home_seats[team][pot] -= 1
            away_seats[candidate][team.pot] -= 1
        else:
            away_seats[team][pot] -= 1
            home_seats[candidate][team.pot] -= 1

    def remaining_seats() -> list[tuple[Team, int, bool]]:
        seats: list[tuple[Team, int, bool]] = []
        for team in teams:
            for pot in POTS:
                if home_seats[team][pot] < 1:
                    seats.append((team, pot, True))
                if away_seats[team][pot] < 1:
                    seats.append((team, pot, False))
        return seats

    def solve() -> bool:
        seats = remaining_seats()
        if not seats:
            return True
        chosen: tuple[Team, int, bool] | None = None
        chosen_candidates: list[Team] | None = None
        for team, pot, team_is_home in seats:
            candidates = [
                candidate
                for candidate in by_pot[pot]
                if is_candidate(team, candidate, pot, team_is_home)
            ]
            if not candidates:
                return False
            if chosen_candidates is None or len(candidates) < len(chosen_candidates):
                chosen = (team, pot, team_is_home)
                chosen_candidates = candidates
        assert chosen is not None and chosen_candidates is not None
        team, pot, team_is_home = chosen
        rng.shuffle(chosen_candidates)
        for candidate in chosen_candidates:
            place(team, candidate, pot, team_is_home)
            if solve():
                return True
            unplace(team, candidate, pot, team_is_home)
        return False

    if not solve():
        return None

    fixtures = tuple(
        sorted(
            (
                Fixture(home=team, away=opponent)
                for team, team_opponents in opponents.items()
                for opponent, team_is_home in team_opponents.items()
                if team_is_home
            ),
            key=lambda fixture: (fixture.home.name, fixture.away.name),
        )
    )
    return DrawResult(fixtures=fixtures)
