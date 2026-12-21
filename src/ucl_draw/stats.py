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
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from math import erfc, sqrt

from .data import TEAMS
from .draw import draw
from .models import DrawResult, Fixture
from .scheduling import schedule, violations
from .validator import validate, validate_schedule

MAX_RUNS = 500
WARN_RUNS = 50
BATCH_MAX_RUNS = 100_000
TOTAL_CLUBS = len(TEAMS)
TOTAL_POSSIBLE_PAIRS = TOTAL_CLUBS * (TOTAL_CLUBS - 1) // 2
POSSIBLE_OPPONENTS = TOTAL_CLUBS - 1
# Base seeds are spaced by more than the engine's maximum attempt count, so a
# retry inside one run can never land on the seed of another run.
RUN_SEED_STRIDE = 7_919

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
    opponents_met: int


@dataclass(frozen=True)
class Stats:
    """The result of running many simulations."""

    runs: int
    seed: int | None
    elapsed: float
    draws_valid: int
    invariants_ok: int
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
    chi_square_dof: int
    chi_square_pvalue: float
    chi_square_per_dof: float
    most_frequent: tuple[str, int]
    least_frequent: tuple[str, int]
    top_pairs: tuple[tuple[str, int], ...]
    rarest_pairs: tuple[tuple[str, int], ...]
    toughest: tuple[str, float]
    easiest: tuple[str, float]
    per_team: dict[str, TeamStats]
    association_faced: dict[str, int]
    association_pairs: dict[str, int]
    association_matrix: dict[str, dict[str, int]]
    unique_draws: int
    duplicate_draws: int
    sos_spread: float
    coefficient_correlation: float
    opponent_coverage: tuple[int, float, int]


def collect(
    runs: int,
    *,
    seed: int | None = None,
    with_calendar: bool = True,
    progress: Callable[[int, int], None] | None = None,
) -> Stats:
    """Run ``runs`` simulations and gather aggregate statistics.

    ``progress`` is called as ``progress(done, total)`` every hundred runs, so a
    long batch can report how far it has got.
    """
    pair_counts: Counter[str] = Counter()
    opponent_total = {team.name: 0.0 for team in TEAMS}
    home_counts = dict.fromkeys((team.name for team in TEAMS), 0)
    away_counts = dict.fromkeys((team.name for team in TEAMS), 0)
    opponents_seen: dict[str, set[str]] = {team.name: set() for team in TEAMS}
    coefficients = {team.name: team.coefficient for team in TEAMS}
    association_faced: Counter[str] = Counter()
    association_pairs: Counter[str] = Counter()
    association_matrix: dict[str, Counter[str]] = {team.association: Counter() for team in TEAMS}
    violation_categories: Counter[str] = Counter()
    violation_teams: Counter[str] = Counter()
    derogations_by_run: list[int] = []
    signatures: set[frozenset[Fixture]] = set()
    draws_valid = 0
    invariants_ok = 0
    calendars_valid = 0
    started = time.perf_counter()

    for index in range(runs):
        run_seed = None if seed is None else seed + index * RUN_SEED_STRIDE
        result = draw(TEAMS, seed=run_seed)
        if not validate(result):
            draws_valid += 1
        if _has_fair_shape(result):
            invariants_ok += 1
        signatures.add(frozenset(result.fixtures))
        for fixture in result.fixtures:
            first, second = sorted((fixture.home.name, fixture.away.name))
            pair_counts[f"{first} vs {second}"] += 1
            opponent_total[fixture.home.name] += fixture.away.coefficient
            opponent_total[fixture.away.name] += fixture.home.coefficient
            home_counts[fixture.home.name] += 1
            away_counts[fixture.away.name] += 1
            opponents_seen[fixture.home.name].add(fixture.away.name)
            opponents_seen[fixture.away.name].add(fixture.home.name)
            association_faced[fixture.home.association] += 1
            association_faced[fixture.away.association] += 1
            _count_association_pair(fixture, association_pairs, association_matrix)
        if with_calendar:
            scheduled = schedule(result, seed=run_seed)
            if not validate_schedule(scheduled.schedule):
                calendars_valid += 1
            found = violations(scheduled.schedule)
            derogations_by_run.append(len(found))
            for category, team, _ in found:
                violation_categories[category] += 1
                violation_teams[team] += 1
        if progress is not None and (index + 1) % 100 == 0:
            progress(index + 1, runs)

    elapsed = time.perf_counter() - started

    per_team = {
        name: TeamStats(
            avg_opponent_coefficient=opponent_total[name] / (runs * 8),
            home=home_counts[name],
            away=away_counts[name],
            opponents_met=len(opponents_seen[name]),
        )
        for name in opponent_total
    }
    toughest = max(per_team, key=lambda name: per_team[name].avg_opponent_coefficient)
    easiest = min(per_team, key=lambda name: per_team[name].avg_opponent_coefficient)
    order = sorted(per_team)
    sos_values = [per_team[name].avg_opponent_coefficient for name in order]
    sos_spread = statistics.pstdev(sos_values) if len(sos_values) > 1 else 0.0
    correlation = _pearson([coefficients[name] for name in order], sos_values)
    met = [per_team[name].opponents_met for name in order]
    opponent_coverage = (min(met), statistics.fmean(met), max(met))

    expected = runs * 144 / TOTAL_POSSIBLE_PAIRS
    observed = [pair_counts.get(pair, 0) for pair in ALL_PAIRS]
    chi_square = sum((value - expected) ** 2 / expected for value in observed) if expected else 0.0
    degrees = TOTAL_POSSIBLE_PAIRS - 1
    ranked = sorted(
        ((pair, pair_counts.get(pair, 0)) for pair in ALL_PAIRS),
        key=lambda item: (-item[1], item[0]),
    )

    return Stats(
        runs=runs,
        seed=seed,
        elapsed=elapsed,
        draws_valid=draws_valid,
        invariants_ok=invariants_ok,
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
        chi_square_dof=degrees,
        chi_square_pvalue=_chi_square_pvalue(chi_square, degrees),
        chi_square_per_dof=chi_square / degrees if degrees else 0.0,
        most_frequent=ranked[0] if ranked else ("none", 0),
        least_frequent=ranked[-1] if ranked else ("none", 0),
        top_pairs=tuple(ranked[:10]),
        rarest_pairs=tuple(reversed(ranked[-10:])),
        toughest=(toughest, per_team[toughest].avg_opponent_coefficient),
        easiest=(easiest, per_team[easiest].avg_opponent_coefficient),
        per_team=per_team,
        association_faced=dict(association_faced),
        association_pairs=dict(association_pairs),
        association_matrix={
            first: dict(sorted(row.items())) for first, row in sorted(association_matrix.items())
        },
        unique_draws=len(signatures),
        duplicate_draws=runs - len(signatures),
        sos_spread=sos_spread,
        coefficient_correlation=correlation,
        opponent_coverage=opponent_coverage,
    )


def _has_fair_shape(result: DrawResult) -> bool:
    """Four home, four away and two clubs from each pot, for every club."""
    home: Counter[str] = Counter()
    away: Counter[str] = Counter()
    per_pot: dict[str, Counter[int]] = defaultdict(Counter)
    for fixture in result.fixtures:
        home[fixture.home.name] += 1
        away[fixture.away.name] += 1
        per_pot[fixture.home.name][fixture.away.pot] += 1
        per_pot[fixture.away.name][fixture.home.pot] += 1
    return all(
        home[team.name] == 4
        and away[team.name] == 4
        and all(per_pot[team.name][pot] == 2 for pot in (1, 2, 3, 4))
        for team in TEAMS
    )


def _count_association_pair(
    fixture: Fixture,
    pairs: Counter[str],
    matrix: dict[str, Counter[str]],
) -> None:
    first, second = sorted((fixture.home.association, fixture.away.association))
    pairs[f"{first} vs {second}"] += 1
    matrix[first][second] += 1
    if first != second:
        matrix[second][first] += 1


def _pearson(xs: list[float], ys: list[float]) -> float:
    """Pearson correlation, or 0.0 when either series has no spread."""
    if len(xs) < 2 or len(xs) != len(ys):
        return 0.0
    mean_x = statistics.fmean(xs)
    mean_y = statistics.fmean(ys)
    covariance = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
    spread_x = sum((x - mean_x) ** 2 for x in xs)
    spread_y = sum((y - mean_y) ** 2 for y in ys)
    if spread_x == 0 or spread_y == 0:
        return 0.0
    return covariance / sqrt(spread_x * spread_y)


def _chi_square_pvalue(chi_square: float, degrees: int) -> float:
    """Upper-tail p-value of a chi-square statistic (Wilson-Hilferty)."""
    if degrees <= 0:
        return 1.0
    z = ((chi_square / degrees) ** (1 / 3) - (1 - 2 / (9 * degrees))) / sqrt(2 / (9 * degrees))
    return 0.5 * erfc(z / sqrt(2))


def _seed_label(stats: Stats) -> str:
    if stats.seed is None:
        return "random seeds"
    if stats.runs == 1:
        return f"seed {stats.seed}"
    last = stats.seed + (stats.runs - 1) * RUN_SEED_STRIDE
    return f"seeds {stats.seed} to {last} in steps of {RUN_SEED_STRIDE}"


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
        f"  chi-square: {stats.chi_square:.1f} (dof {stats.chi_square_dof}), "
        f"p = {stats.chi_square_pvalue:.3f}",
        f"  distinct full draws: {stats.unique_draws} ({stats.duplicate_draws} repeats)",
        "",
        "Strength of schedule (mean opponent coefficient)",
        f"  toughest: {stats.toughest[0]} ({stats.toughest[1]:.1f})",
        f"  easiest:  {stats.easiest[0]} ({stats.easiest[1]:.1f})",
        f"  spread across clubs: stdev {stats.sos_spread:.2f}, "
        f"correlation with own coefficient r = {stats.coefficient_correlation:+.2f}",
    ]
    return "\n".join(lines)


def format_report(stats: Stats) -> str:
    """Full Markdown report written by ``--stats-out``."""
    per_run = stats.elapsed / stats.runs if stats.runs else 0.0
    lines = [
        "# Simulation statistics",
        "",
        f"Ran **{stats.runs}** simulations in **{stats.elapsed:.1f}s** ({_seed_label(stats)}), "
        f"about **{per_run:.2f}s** per run.",
        "",
        "## Draw",
        "",
        f"- valid draws: **{stats.draws_valid}/{stats.runs}**",
        f"- shape invariants (4 home, 4 away, 2 per pot for every club): "
        f"**{stats.invariants_ok}/{stats.runs}**",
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

    verdict = (
        "compatible with a uniform draw"
        if stats.chi_square_pvalue >= 0.05
        else "unlikely under a uniform draw"
    )
    lines += [
        "",
        "## Pairings",
        "",
        f"- distinct pairings seen: **{stats.distinct_pairs}/{stats.total_pairs}**",
        f"- mean per pairing: **{stats.pair_mean:.1f}**, stdev **{stats.pair_stdev:.1f}**, "
        f"max **{stats.pair_max}**",
        f"- chi-square vs uniform: **{stats.chi_square:.1f}** on **{stats.chi_square_dof}** "
        f"degrees of freedom ({stats.chi_square_per_dof:.2f} per degree)",
        f"- p-value (Wilson-Hilferty approximation): **{stats.chi_square_pvalue:.3f}**, "
        f"so the observed spread is {verdict}",
        "",
        "### Coverage (how often each of the 630 possible pairs appeared)",
        "",
        "| times drawn | pairs |",
        "|---|---|",
    ]
    for label, count in _coverage_buckets(stats.pair_counts).items():
        lines.append(f"| {label} | {count} |")

    lines += ["", "### Ten most frequent pairings", "", "| pairing | times |", "|---|---|"]
    for pair, count in stats.top_pairs:
        lines.append(f"| {pair} | {count} |")
    lines += [
        "",
        "### Ten rarest pairings",
        "",
        "| pairing | times |",
        "|---|---|",
    ]
    for pair, count in stats.rarest_pairs:
        lines.append(f"| {pair} | {count} |")

    never = _coverage_buckets(stats.pair_counts)["0 (never)"]
    low_cov, mean_cov, high_cov = stats.opponent_coverage
    lines += [
        "",
        "## Draw diversity",
        "",
        f"- distinct full draws: **{stats.unique_draws}/{stats.runs}** "
        f"(**{stats.duplicate_draws}** repeats)",
        f"- pairings never drawn: **{never}/{stats.total_pairs}**",
        f"- opponents each club actually met (out of the {POSSIBLE_OPPONENTS} other clubs): "
        f"min **{low_cov}**, mean **{mean_cov:.1f}**, max **{high_cov}**",
        "",
        "## Strength of schedule (mean opponent coefficient)",
        "",
        f"- spread across clubs: stdev **{stats.sos_spread:.2f}** "
        f"(the rules keep every schedule almost equally hard)",
        f"- correlation between a club's own coefficient and the mean of its opponents: "
        f"**r = {stats.coefficient_correlation:+.2f}**",
        "",
        "| club | avg opponent | home | away | opponents met |",
        "|---|---|---|---|---|",
    ]
    ranked = sorted(
        stats.per_team.items(), key=lambda item: item[1].avg_opponent_coefficient, reverse=True
    )
    for name, team in ranked:
        lines.append(
            f"| {name} | {team.avg_opponent_coefficient:.1f} | {team.home} | {team.away} | "
            f"{team.opponents_met} |"
        )

    lines += [
        "",
        "## Associations",
        "",
        "| association pairing | times |",
        "|---|---|",
    ]
    for pair, count in sorted(stats.association_pairs.items(), key=lambda item: -item[1])[:12]:
        lines.append(f"| {pair} | {count} |")

    lines += [
        "",
        "## Associations faced (total times)",
        "",
        "| association | times |",
        "|---|---|",
    ]
    for association, count in sorted(stats.association_faced.items(), key=lambda item: -item[1]):
        lines.append(f"| {association} | {count} |")
    lines += ["", "The full association-by-association matrix is in `statistics.json`."]
    return "\n".join(lines) + "\n"


def to_json(stats: Stats) -> str:
    """Machine-readable version of the report."""
    low, high, mean, stdev, histogram = _derogation_summary(stats.derogations_by_run)
    per_run = stats.elapsed / stats.runs if stats.runs else 0.0
    payload = {
        "runs": stats.runs,
        "seed": stats.seed,
        "elapsed_seconds": round(stats.elapsed, 2),
        "seconds_per_run": round(per_run, 3),
        "draw": {
            "valid": stats.draws_valid,
            "shape_invariants": stats.invariants_ok,
            "unique_full_draws": stats.unique_draws,
            "duplicate_draws": stats.duplicate_draws,
        },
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
            "violation_teams": stats.violation_teams,
        },
        "pairings": {
            "distinct": stats.distinct_pairs,
            "total_possible": stats.total_pairs,
            "never_drawn": stats.total_pairs - stats.distinct_pairs,
            "mean": round(stats.pair_mean, 2),
            "stdev": round(stats.pair_stdev, 2),
            "max": stats.pair_max,
            "chi_square": {
                "value": round(stats.chi_square, 2),
                "dof": stats.chi_square_dof,
                "per_dof": round(stats.chi_square_per_dof, 3),
                "p_value": round(stats.chi_square_pvalue, 4),
            },
            "coverage": _coverage_buckets(stats.pair_counts),
            "most_frequent": {"pair": stats.most_frequent[0], "count": stats.most_frequent[1]},
            "least_frequent": {"pair": stats.least_frequent[0], "count": stats.least_frequent[1]},
            "top": [{"pair": pair, "count": count} for pair, count in stats.top_pairs],
            "rarest": [{"pair": pair, "count": count} for pair, count in stats.rarest_pairs],
        },
        "strength_of_schedule": {
            "spread_stdev": round(stats.sos_spread, 3),
            "coefficient_correlation": round(stats.coefficient_correlation, 3),
            "opponent_coverage": {
                "min": stats.opponent_coverage[0],
                "mean": round(stats.opponent_coverage[1], 2),
                "max": stats.opponent_coverage[2],
            },
            "clubs": {
                name: {
                    "avg_opponent_coefficient": round(team.avg_opponent_coefficient, 3),
                    "home": team.home,
                    "away": team.away,
                    "opponents_met": team.opponents_met,
                }
                for name, team in stats.per_team.items()
            },
        },
        "associations": {
            "faced": stats.association_faced,
            "pairs": stats.association_pairs,
            "matrix": stats.association_matrix,
        },
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)
