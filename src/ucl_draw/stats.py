"""Aggregate statistics over many simulations.

Two uses:

- the quick ``--runs`` console summary (``format_stats``);
- a full report after many simulations (``format_report`` and ``to_json``),
  written by the ``--stats-out`` option.
"""

from __future__ import annotations

import json
import statistics
import time
from collections import Counter
from dataclasses import dataclass

from .data import TEAMS
from .draw import draw
from .scheduling import schedule, violations
from .validator import validate, validate_schedule

MAX_RUNS = 500
WARN_RUNS = 50
BATCH_MAX_RUNS = 100_000
TOTAL_POSSIBLE_PAIRS = len(TEAMS) * (len(TEAMS) - 1) // 2

_SORTED_NAMES = sorted(team.name for team in TEAMS)
ALL_PAIRS = [
    f"{first} vs {second}"
    for index, first in enumerate(_SORTED_NAMES)
    for second in _SORTED_NAMES[index + 1 :]
]


@dataclass(frozen=True)
class TeamStats:
    """Per-club aggregate."""

    avg_opponent_coefficient: float
    home: int
    away: int


@dataclass(frozen=True)
class Stats:
    """The result of running many simulations."""

    runs: int
    seed: int | None
    elapsed: float
    draws_valid: int
    calendar_runs: int
    calendars_valid: int
    derogations_by_run: tuple[int, ...]
    violation_categories: dict[str, int]
    violation_teams: dict[str, int]
    pair_counts: dict[str, int]
    distinct_pairs: int
    total_pairs: int
    pair_mean: float
    pair_stdev: float
    pair_max: int
    chi_square: float
    most_frequent: tuple[str, int]
    least_frequent: tuple[str, int]
    toughest: tuple[str, float]
    easiest: tuple[str, float]
    per_team: dict[str, TeamStats]
    association_faced: dict[str, int]


def collect(runs: int, *, seed: int | None = None, with_calendar: bool = True) -> Stats:
    """Run ``runs`` simulations and gather aggregate statistics."""
    pair_counts: Counter[str] = Counter()
    opponent_total = {team.name: 0.0 for team in TEAMS}
    home_counts = dict.fromkeys((team.name for team in TEAMS), 0)
    away_counts = dict.fromkeys((team.name for team in TEAMS), 0)
    association_faced: Counter[str] = Counter()
    violation_categories: Counter[str] = Counter()
    violation_teams: Counter[str] = Counter()
    derogations_by_run: list[int] = []
    draws_valid = 0
    calendars_valid = 0
    started = time.perf_counter()

    for index in range(runs):
        run_seed = None if seed is None else seed + index
        result = draw(TEAMS, seed=run_seed)
        if not validate(result):
            draws_valid += 1
        for fixture in result.fixtures:
            first, second = sorted((fixture.home.name, fixture.away.name))
            pair_counts[f"{first} vs {second}"] += 1
            opponent_total[fixture.home.name] += fixture.away.coefficient
            opponent_total[fixture.away.name] += fixture.home.coefficient
            home_counts[fixture.home.name] += 1
            away_counts[fixture.away.name] += 1
            association_faced[fixture.home.association] += 1
            association_faced[fixture.away.association] += 1
        if with_calendar:
            scheduled = schedule(result, seed=run_seed)
            if not validate_schedule(scheduled.schedule):
                calendars_valid += 1
            found = violations(scheduled.schedule)
            derogations_by_run.append(len(found))
            for category, team, _ in found:
                violation_categories[category] += 1
                violation_teams[team] += 1

    elapsed = time.perf_counter() - started

    per_team = {
        name: TeamStats(
            avg_opponent_coefficient=opponent_total[name] / (runs * 8),
            home=home_counts[name],
            away=away_counts[name],
        )
        for name in opponent_total
    }
    toughest = max(per_team, key=lambda name: per_team[name].avg_opponent_coefficient)
    easiest = min(per_team, key=lambda name: per_team[name].avg_opponent_coefficient)

    expected = runs * 144 / TOTAL_POSSIBLE_PAIRS
    observed = [pair_counts.get(pair, 0) for pair in ALL_PAIRS]
    chi_square = sum((value - expected) ** 2 / expected for value in observed) if expected else 0.0
    most_frequent = pair_counts.most_common(1)[0] if pair_counts else ("none", 0)
    least_frequent = (
        min(pair_counts.items(), key=lambda item: item[1]) if pair_counts else ("none", 0)
    )

    return Stats(
        runs=runs,
        seed=seed,
        elapsed=elapsed,
        draws_valid=draws_valid,
        calendar_runs=runs if with_calendar else 0,
        calendars_valid=calendars_valid,
        derogations_by_run=tuple(derogations_by_run),
        violation_categories=dict(violation_categories),
        violation_teams=dict(violation_teams),
        pair_counts=dict(pair_counts),
        distinct_pairs=len(pair_counts),
        total_pairs=TOTAL_POSSIBLE_PAIRS,
        pair_mean=statistics.fmean(observed) if observed else 0.0,
        pair_stdev=statistics.pstdev(observed) if len(observed) > 1 else 0.0,
        pair_max=max(observed, default=0),
        chi_square=chi_square,
        most_frequent=most_frequent,
        least_frequent=least_frequent,
        toughest=(toughest, per_team[toughest].avg_opponent_coefficient),
        easiest=(easiest, per_team[easiest].avg_opponent_coefficient),
        per_team=per_team,
        association_faced=dict(association_faced),
    )


def _seed_label(stats: Stats) -> str:
    if stats.seed is None:
        return "random seeds"
    return f"seed {stats.seed}..{stats.seed + stats.runs - 1}"


def _derogation_summary(values: tuple[int, ...]) -> tuple[int, int, float, float, dict[int, int]]:
    if not values:
        return 0, 0, 0.0, 0.0, {}
    return (
        min(values),
        max(values),
        statistics.fmean(values),
        statistics.pstdev(values) if len(values) > 1 else 0.0,
        dict(sorted(Counter(values).items())),
    )


def _coverage_buckets(pair_counts: dict[str, int]) -> dict[str, int]:
    buckets = {"0 (never)": 0, "1-4": 0, "5-9": 0, "10-14": 0, "15+": 0}
    for pair in ALL_PAIRS:
        count = pair_counts.get(pair, 0)
        if count == 0:
            buckets["0 (never)"] += 1
        elif count <= 4:
            buckets["1-4"] += 1
        elif count <= 9:
            buckets["5-9"] += 1
        elif count <= 14:
            buckets["10-14"] += 1
        else:
            buckets["15+"] += 1
    return buckets


def format_stats(stats: Stats) -> str:
    """Short console summary used by the ``--runs`` option."""
    lines = [f"Ran {stats.runs} simulations in {stats.elapsed:.1f}s ({_seed_label(stats)})", ""]
    lines += ["Draw", f"  valid: {stats.draws_valid}/{stats.runs}"]
    if stats.calendar_runs:
        low, high, mean, stdev, _ = _derogation_summary(stats.derogations_by_run)
        lines += [
            "",
            "Calendar (8 matchdays)",
            f"  valid: {stats.calendars_valid}/{stats.calendar_runs}",
            f"  derogations: min {low}, max {high}, mean {mean:.1f}, stdev {stdev:.1f}",
        ]
    lines += [
        "",
        "Pairings",
        f"  distinct seen: {stats.distinct_pairs} of {stats.total_pairs} possible",
        f"  most frequent:  {stats.most_frequent[0]} ({stats.most_frequent[1]}x)",
        f"  least frequent: {stats.least_frequent[0]} ({stats.least_frequent[1]}x)",
        "",
        "Strength of schedule (mean opponent coefficient)",
        f"  toughest: {stats.toughest[0]} ({stats.toughest[1]:.1f})",
        f"  easiest:  {stats.easiest[0]} ({stats.easiest[1]:.1f})",
    ]
    return "\n".join(lines)


def format_report(stats: Stats) -> str:
    """Full Markdown report written by ``--stats-out``."""
    lines = [
        "# Simulation statistics",
        "",
        f"Ran **{stats.runs}** simulations in **{stats.elapsed:.1f}s** ({_seed_label(stats)}).",
        "",
        "## Draw",
        "",
        f"- valid draws: **{stats.draws_valid}/{stats.runs}**",
    ]
    if stats.calendar_runs:
        low, high, mean, stdev, histogram = _derogation_summary(stats.derogations_by_run)
        lines += [
            "",
            "## Calendar (Article 17.02)",
            "",
            f"- valid calendars: **{stats.calendars_valid}/{stats.calendar_runs}**",
            f"- derogations per run: min **{low}**, max **{high}**, "
            f"mean **{mean:.1f}**, stdev **{stdev:.1f}**",
            "",
            "### Derogations by rule",
            "",
        ]
        for category, count in sorted(stats.violation_categories.items()):
            lines.append(f"- {category}: {count} ({count / stats.calendar_runs:.1f} per run)")
        lines += ["", "### Derogations histogram", "", "| derogations | runs |", "|---|---|"]
        for value, runs in histogram.items():
            lines.append(f"| {value} | {runs} |")
        top = Counter(stats.violation_teams).most_common(5)
        lines += ["", "### Clubs most often outside the rule", ""]
        for name, count in top:
            lines.append(f"- {name}: {count} ({count / stats.calendar_runs:.2f} per run)")

    lines += [
        "",
        "## Pairings",
        "",
        f"- distinct pairings seen: **{stats.distinct_pairs}/{stats.total_pairs}**",
        f"- mean per pairing: **{stats.pair_mean:.1f}**, stdev **{stats.pair_stdev:.1f}**, "
        f"max **{stats.pair_max}**",
        f"- chi-square vs uniform: **{stats.chi_square:.1f}**",
        f"- most frequent: **{stats.most_frequent[0]}** ({stats.most_frequent[1]}x)",
        f"- least frequent: **{stats.least_frequent[0]}** ({stats.least_frequent[1]}x)",
        "",
        "### Coverage (how often each of the 630 possible pairs appeared)",
        "",
        "| times drawn | pairs |",
        "|---|---|",
    ]
    for label, count in _coverage_buckets(stats.pair_counts).items():
        lines.append(f"| {label} | {count} |")

    lines += [
        "",
        "## Strength of schedule (mean opponent coefficient)",
        "",
        "| club | avg opponent | home | away |",
        "|---|---|---|---|",
    ]
    ranked = sorted(
        stats.per_team.items(), key=lambda item: item[1].avg_opponent_coefficient, reverse=True
    )
    for name, team in ranked:
        lines.append(
            f"| {name} | {team.avg_opponent_coefficient:.1f} | {team.home} | {team.away} |"
        )

    lines += ["", "## Associations faced (total times)", "", "| association | times |", "|---|---|"]
    for association, count in sorted(stats.association_faced.items(), key=lambda item: -item[1]):
        lines.append(f"| {association} | {count} |")
    return "\n".join(lines) + "\n"


def to_json(stats: Stats) -> str:
    """Machine-readable version of the report."""
    low, high, mean, stdev, histogram = _derogation_summary(stats.derogations_by_run)
    payload = {
        "runs": stats.runs,
        "seed": stats.seed,
        "elapsed_seconds": round(stats.elapsed, 2),
        "draw": {"valid": stats.draws_valid},
        "calendar": {
            "runs": stats.calendar_runs,
            "valid": stats.calendars_valid,
            "derogations": {
                "min": low,
                "max": high,
                "mean": round(mean, 2),
                "stdev": round(stdev, 2),
                "histogram": histogram,
            },
            "violation_categories": stats.violation_categories,
        },
        "pairings": {
            "distinct": stats.distinct_pairs,
            "total_possible": stats.total_pairs,
            "mean": round(stats.pair_mean, 2),
            "stdev": round(stats.pair_stdev, 2),
            "max": stats.pair_max,
            "chi_square": round(stats.chi_square, 2),
            "most_frequent": {"pair": stats.most_frequent[0], "count": stats.most_frequent[1]},
            "least_frequent": {"pair": stats.least_frequent[0], "count": stats.least_frequent[1]},
        },
        "strength_of_schedule": {
            name: {
                "avg_opponent_coefficient": round(team.avg_opponent_coefficient, 3),
                "home": team.home,
                "away": team.away,
            }
            for name, team in stats.per_team.items()
        },
        "associations_faced": stats.association_faced,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)
