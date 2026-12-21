"""Core domain models for the UCL league phase draw.

These small dataclasses describe the problem in plain terms: a team, a
match between two teams, and the full result of a draw.

Everything is frozen (immutable) so that a result, once produced, cannot be
changed by accident.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Team:
    """A club taking part in the league phase.

    Attributes:
        name: Display name, e.g. "Paris Saint-Germain".
        short_name: Short label for tables, e.g. "PSG".
        association: Three-letter country code, e.g. "POR".
        pot: Seeding pot, from 1 (strongest) to 4 (weakest).
        coefficient: UEFA club coefficient used for seeding.
    """

    name: str
    short_name: str
    association: str
    pot: int
    coefficient: float


@dataclass(frozen=True)
class Fixture:
    """A single match, played at the home team's ground."""

    home: Team
    away: Team


@dataclass(frozen=True)
class DrawResult:
    """The complete set of fixtures produced by a draw."""

    fixtures: tuple[Fixture, ...]

    def fixtures_for(self, team: Team) -> tuple[Fixture, ...]:
        """Return every fixture that involves the given team."""
        return tuple(f for f in self.fixtures if f.home == team or f.away == team)
