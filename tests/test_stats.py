from __future__ import annotations

from ucl_draw.stats import MAX_RUNS, WARN_RUNS, collect, format_stats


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
    assert stats.derogations_min >= 0


def test_format_stats_has_the_sections() -> None:
    text = format_stats(collect(2, seed=0, with_calendar=False))
    assert "Ran 2 simulations" in text
    assert "Pairings" in text
    assert "toughest" in text


def test_max_runs_is_positive() -> None:
    assert MAX_RUNS >= 1


def test_warning_threshold_is_below_the_maximum() -> None:
    assert 0 < WARN_RUNS < MAX_RUNS
