"""Assign fixtures to matchdays following Article 17.02.

Each team must play exactly once per matchday, so every matchday is a perfect
matching of the 36 teams (18 fixtures). We look for a 1-factorisation of the
fixture graph with a randomised backtracking search, then order the matchdays
to respect the home/away rules as far as possible. Rules that cannot be met are
reported as derogations instead of being hidden.
"""

from __future__ import annotations

import random
from collections import defaultdict

from .models import DrawResult, Fixture, Schedule, Scheduled, Team

MATCHDAYS = 8
DEFAULT_MAX_ATTEMPTS = 500
NODE_BUDGET = 50_000
ORDER_TRIES = 2_000


class _BudgetExceeded(Exception):
    """Raised internally when the matching search runs out of budget."""


def schedule(
    result: DrawResult,
    *,
    seed: int | None = None,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
) -> Scheduled:
    """Return a calendar for the given draw, plus any Article 17.02 derogations."""
    edges = list(result.fixtures)
    for attempt in range(max_attempts):
        rng = random.Random(None if seed is None else seed + attempt)
        matchdays = _factorise(edges, rng)
        if matchdays is not None:
            ordered = _order_matchdays(matchdays, rng)
            calendar = Schedule(matchdays=tuple(tuple(day) for day in ordered))
            return Scheduled(schedule=calendar, derogations=_derogations(calendar))
    raise RuntimeError(f"could not build a calendar after {max_attempts} attempts")


def _factorise(edges: list[Fixture], rng: random.Random) -> list[list[Fixture]] | None:
    remaining = list(edges)
    matchdays: list[list[Fixture]] = []
    for _ in range(MATCHDAYS):
        matching = _perfect_matching(remaining, rng)
        if matching is None:
            return None
        matchdays.append(matching)
        chosen = set(matching)
        remaining = [edge for edge in remaining if edge not in chosen]
    return matchdays


def _perfect_matching(edges: list[Fixture], rng: random.Random) -> list[Fixture] | None:
    adjacency: dict[Team, set[Team]] = defaultdict(set)
    by_pair: dict[frozenset[Team], Fixture] = {}
    for edge in edges:
        adjacency[edge.home].add(edge.away)
        adjacency[edge.away].add(edge.home)
        by_pair[frozenset((edge.home, edge.away))] = edge

    # A fixed rank per club: sets iterate in hash order, and string hashing is
    # salted per process, so every choice below is tie-broken by this rank to
    # keep a fixed seed reproducible across runs.
    rank = {team: index for index, team in enumerate(sorted(adjacency, key=lambda t: t.name))}

    unmatched = set(adjacency)
    partner: dict[Team, Team] = {}
    nodes = 0

    def solve() -> bool:
        nonlocal nodes
        nodes += 1
        if nodes > NODE_BUDGET:
            raise _BudgetExceeded
        if not unmatched:
            return True
        vertex = min(unmatched, key=lambda item: (len(adjacency[item] & unmatched), rank[item]))
        neighbours = sorted(adjacency[vertex] & unmatched, key=lambda item: rank[item])
        rng.shuffle(neighbours)
        for neighbour in neighbours:
            unmatched.discard(vertex)
            unmatched.discard(neighbour)
            partner[vertex] = neighbour
            partner[neighbour] = vertex
            if solve():
                return True
            del partner[vertex]
            del partner[neighbour]
            unmatched.add(vertex)
            unmatched.add(neighbour)
        return False

    try:
        if not solve():
            return None
    except _BudgetExceeded:
        return None

    matching: list[Fixture] = []
    seen: set[Team] = set()
    for team, other in partner.items():
        if team in seen:
            continue
        seen.update((team, other))
        matching.append(by_pair[frozenset((team, other))])
    return matching


def _order_matchdays(
    matchdays: list[list[Fixture]],
    rng: random.Random,
) -> list[list[Fixture]]:
    teams: set[Team] = set()
    home: dict[Team, list[int]] = defaultdict(list)
    for index, day in enumerate(matchdays):
        for fixture in day:
            teams.update((fixture.home, fixture.away))
            home[fixture.home].append(index)

    def is_home(team: Team, index: int) -> int:
        return 1 if index in home[team] else 0

    def cost(order: list[int]) -> int:
        total = 0
        for team in sorted(teams, key=lambda t: t.name):
            pattern = [is_home(team, index) for index in order]
            total += _sequence_penalty(pattern)
        return total

    size = len(matchdays)
    best_order = list(range(size))
    best_cost = cost(best_order)
    for _ in range(ORDER_TRIES):
        if best_cost == 0:
            break
        candidate = list(range(size))
        rng.shuffle(candidate)
        candidate_cost = cost(candidate)
        if candidate_cost < best_cost:
            best_cost = candidate_cost
            best_order = candidate
    return [matchdays[index] for index in best_order]


def _sequence_penalty(pattern: list[int]) -> int:
    penalty = 0
    for i in range(2, len(pattern)):
        if pattern[i] == pattern[i - 1] == pattern[i - 2]:
            penalty += 1
    if len(pattern) >= 2 and pattern[0] == pattern[1]:
        penalty += 1
    if len(pattern) >= 2 and pattern[-2] == pattern[-1]:
        penalty += 1
    return penalty


def violations(calendar: Schedule) -> list[tuple[str, str, str]]:
    """Article 17.02 violations as (category, team name, message).

    Categories are "three-in-a-row", "first-two" and "last-two".
    """
    home: dict[Team, list[int]] = defaultdict(list)
    for matchday, day in enumerate(calendar.matchdays, start=1):
        for fixture in day:
            home[fixture.home].append(matchday)

    found: list[tuple[str, str, str]] = []
    for team, home_days in home.items():
        pattern = [1 if day in home_days else 0 for day in range(1, MATCHDAYS + 1)]
        index = 2
        while index < len(pattern):
            if pattern[index] == pattern[index - 1] == pattern[index - 2]:
                start = index - 2
                while index + 1 < len(pattern) and pattern[index + 1] == pattern[start]:
                    index += 1
                kind = "home" if pattern[start] else "away"
                length = index - start + 1
                found.append(
                    (
                        "three-in-a-row",
                        team.name,
                        f"{team.name}: {length} {kind} matches in a row "
                        f"(matchdays {start + 1}-{index + 1})",
                    )
                )
            index += 1
        if len(pattern) >= 2 and pattern[0] == pattern[1]:
            kind = "home" if pattern[0] else "away"
            found.append(
                ("first-two", team.name, f"{team.name}: both of the first two matchdays are {kind}")
            )
        if len(pattern) >= 2 and pattern[-2] == pattern[-1]:
            kind = "home" if pattern[-1] else "away"
            found.append(
                ("last-two", team.name, f"{team.name}: both of the last two matchdays are {kind}")
            )
    return found


def _derogations(calendar: Schedule) -> tuple[str, ...]:
    return tuple(message for _, _, message in violations(calendar))
