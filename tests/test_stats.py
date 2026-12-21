from __future__ import annotations

import json

from ucl_draw.stats import (
    BATCH_MAX_RUNS,
    MAX_RUNS,
    WARN_RUNS,
    collect,
    format_report,
    format_stats,
    to_json,
)


def test_collect_counts_runs() -> None:
    stats = collect(3, seed=0, with_calendar=False)
    assert stats.runs == 3
    assert stats.draws_valid == 3
    assert stats.calendar_runs == 0
    assert stats.distinct_pairs > 0


def test_collect_with_calendar() -> None:
    stats = collect(2, seed=0, with_calendar=True)
    assert stats.calendar_runs == 2
    assert stats.calendars_valid == 2
    assert min(stats.derogations_by_run) >= 0


def test_format_stats_has_the_sections() -> None:
    text = format_stats(collect(2, seed=0, with_calendar=False))
    assert "Ran 2 simulations" in text
    assert "Pairings" in text
    assert "toughest" in text


def test_format_report_is_markdown() -> None:
    text = format_report(collect(2, seed=0, with_calendar=False))
    assert text.startswith("# Simulation statistics")
    assert "## Pairings" in text


def test_to_json_is_parseable() -> None:
    payload = json.loads(to_json(collect(2, seed=0, with_calendar=False)))
    assert payload["runs"] == 2
    assert "pairings" in payload


def test_limits_are_ordered() -> None:
    assert 0 < WARN_RUNS < MAX_RUNS < BATCH_MAX_RUNS


def test_new_aggregates_are_consistent() -> None:
    stats = collect(2, seed=0, with_calendar=False)
    assert stats.invariants_ok == 2
    assert 0.0 <= stats.chi_square_pvalue <= 1.0
    assert stats.chi_square_dof == stats.total_pairs - 1
    assert stats.unique_draws <= stats.runs
    assert len(stats.top_pairs) <= 10
    assert len(stats.rarest_pairs) <= 10


def test_rarest_pairs_include_clubs_never_drawn() -> None:
    stats = collect(1, seed=0, with_calendar=False)
    assert stats.least_frequent[1] == 0
    assert stats.distinct_pairs < stats.total_pairs


def test_report_mentions_the_new_sections() -> None:
    text = format_report(collect(2, seed=0, with_calendar=False))
    assert "chi-square" in text
    assert "Draw diversity" in text
    assert "## Associations" in text


def test_json_has_the_nested_shape() -> None:
    payload = json.loads(to_json(collect(2, seed=0, with_calendar=False)))
    assert set(payload["pairings"]["chi_square"]) == {"value", "dof", "per_dof", "p_value"}
    assert "matrix" in payload["associations"]
    assert payload["draw"]["shape_invariants"] == 2
