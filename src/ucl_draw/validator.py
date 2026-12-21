"""Independent validation of a completed draw.

Given a DrawResult, ``validate`` reports every Article 16.02 rule (and the
optional 16.03 condition) that the draw breaks. An empty list means the draw
is valid. The validator re-derives every count independently, but it shares the
rule definitions in ``constraints`` with the engine: a bug in those rules would
affect both.
"""

from __future__ import annotations

from collections import defaultdict

from .constraints import (
    MAX_OPPONENTS_PER_ASSOCIATION,
    count_from_association,
    is_forbidden_fixture,
    same_association,
)
from .models import DrawResult, Fixture, Schedule, Team

POTS: tuple[int, ...] = (1, 2, 3, 4)
EXPECTED_MATCHDAYS = 8
EXPECTED_FIXTURES_PER_MATCHDAY = 18


def validate(
    result: DrawResult,
    *,
    forbidden: frozenset[tuple[str, str]] = frozenset(),
) -> list[str]:
    """Return every rule that the draw breaks (empty list means valid)."""
    problems: list[str] = []
    seen_pairs: set[frozenset[Team]] = set()
    home_opponents: dict[Team, list[Team]] = defaultdict(list)
    away_opponents: dict[Team, list[Team]] = defaultdict(list)
    teams: set[Team] = set()

    for fixture in result.fixtures:
        home, away = fixture.home, fixture.away
        teams.update((home, away))
        if home == away:
            problems.append(f"{home.name} cannot play itself")
            continue
        pair = frozenset((home, away))
        if pair in seen_pairs:
            problems.append(f"repeated fixture between {home.name} and {away.name}")
        seen_pairs.add(pair)
        home_opponents[home].append(away)
        away_opponents[away].append(home)
        if is_forbidden_fixture(home, away, forbidden):
            problems.append(f"forbidden fixture: {home.name} vs {away.name}")

    for team in sorted(teams, key=lambda item: item.name):
        homes = home_opponents[team]
        aways = away_opponents[team]
        opponents = homes + aways
        if len(opponents) != 8:
            problems.append(f"{team.name} has {len(opponents)} games, expected 8")
        if len(homes) != 4 or len(aways) != 4:
            problems.append(
                f"{team.name} has {len(homes)} home and {len(aways)} away, expected 4 and 4"
            )
        for pot in POTS:
            homes_in_pot = [o for o in homes if o.pot == pot]
            aways_in_pot = [o for o in aways if o.pot == pot]
            if len(homes_in_pot) != 1 or len(aways_in_pot) != 1:
                problems.append(f"{team.name} needs one home and one away opponent in pot {pot}")
        for opponent in opponents:
            if same_association(team, opponent):
                problems.append(f"{team.name} faces {opponent.name} from the same association")
        for association in sorted({o.association for o in opponents}):
            count = count_from_association(opponents, association)
            if count > MAX_OPPONENTS_PER_ASSOCIATION:
                problems.append(
                    f"{team.name} faces {count} opponents from association {association}"
                )

    return problems


def validate_schedule(schedule: Schedule) -> list[str]:
    """Return every hard rule that the calendar breaks (empty list means valid).

    The only hard rule is that each team plays exactly once per matchday, so
    each matchday is a perfect matching of all teams.
    """
    problems: list[str] = []
    if len(schedule.matchdays) != EXPECTED_MATCHDAYS:
        problems.append(f"expected {EXPECTED_MATCHDAYS} matchdays, got {len(schedule.matchdays)}")
    seen: set[Fixture] = set()
    for day_number, day in enumerate(schedule.matchdays, start=1):
        if len(day) != EXPECTED_FIXTURES_PER_MATCHDAY:
            problems.append(
                f"matchday {day_number} has {len(day)} fixtures, "
                f"expected {EXPECTED_FIXTURES_PER_MATCHDAY}"
            )
        teams: list[Team] = []
        for fixture in day:
            if fixture in seen:
                problems.append(
                    f"{fixture.home.name} vs {fixture.away.name} appears in more than one matchday"
                )
            seen.add(fixture)
            if fixture.home == fixture.away:
                problems.append(f"{fixture.home.name} cannot play itself")
            teams.extend((fixture.home, fixture.away))
        counts: dict[Team, int] = {}
        for team in teams:
            counts[team] = counts.get(team, 0) + 1
        repeated = sorted(team.name for team, count in counts.items() if count > 1)
        if repeated:
            problems.append(f"matchday {day_number} repeats a team: {', '.join(repeated)}")
    return problems
