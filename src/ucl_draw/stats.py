"""Aggregate statistics over many simulations (the ``--runs`` option).

Running many draws lets us look at the shape of the draw: how often pairs meet,
how balanced the calendars are, and which clubs get the toughest schedules.
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass

from .data import TEAMS
from .draw import draw
from .scheduling import schedule
from .validator import validate, validate_schedule

MAX_RUNS = 500
WARN_RUNS = 50
TOTAL_POSSIBLE_PAIRS = len(TEAMS) * (len(TEAMS) - 1) // 2


@dataclass(frozen=True)
class Stats:
    """The result of running many simulations."""

    runs: int
    seed: int | None
    elapsed: float
    draws_valid: int
    calendar_runs: int
    calendars_valid: int
    derogations_min: int
    derogations_max: int
    derogations_mean: float
    distinct_pairs: int
    total_pairs: int
    most_frequent: tuple[str, int]
    least_frequent: tuple[str, int]
    toughest: tuple[str, float]
    easiest: tuple[str, float]


def collect(runs: int, *, seed: int | None = None, with_calendar: bool = True) -> Stats:
    """Run ``runs`` simulations and gather aggregate statistics."""
    pair_counts: Counter[str] = Counter()
    opponent_total = {team.name: 0.0 for team in TEAMS}
    draws_valid = 0
    calendars_valid = 0
    derogations: list[int] = []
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
        if with_calendar:
            scheduled = schedule(result, seed=run_seed)
            if not validate_schedule(scheduled.schedule):
                calendars_valid += 1
            derogations.append(len(scheduled.derogations))

    elapsed = time.perf_counter() - started
    averages = {name: total / (runs * 8) for name, total in opponent_total.items()}
    toughest = max(averages, key=lambda name: averages[name])
    easiest = min(averages, key=lambda name: averages[name])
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
        derogations_min=min(derogations, default=0),
        derogations_max=max(derogations, default=0),
        derogations_mean=(sum(derogations) / len(derogations)) if derogations else 0.0,
        distinct_pairs=len(pair_counts),
        total_pairs=TOTAL_POSSIBLE_PAIRS,
        most_frequent=most_frequent,
        least_frequent=least_frequent,
        toughest=(toughest, averages[toughest]),
        easiest=(easiest, averages[easiest]),
    )


def format_stats(stats: Stats) -> str:
    """Render the statistics as a readable text report."""
    if stats.seed is None:
        seeds = "random seeds"
    else:
        seeds = f"seed {stats.seed}..{stats.seed + stats.runs - 1}"
    lines = [
        f"Ran {stats.runs} simulations in {stats.elapsed:.1f}s ({seeds})",
        "",
        "Draw",
        f"  valid: {stats.draws_valid}/{stats.runs}",
    ]
    if stats.calendar_runs:
        lines += [
            "",
            "Calendar (8 matchdays)",
            f"  valid: {stats.calendars_valid}/{stats.calendar_runs}",
            "  derogations: "
            f"min {stats.derogations_min}, max {stats.derogations_max}, "
            f"mean {stats.derogations_mean:.1f}",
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
