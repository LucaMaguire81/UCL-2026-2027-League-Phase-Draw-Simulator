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
