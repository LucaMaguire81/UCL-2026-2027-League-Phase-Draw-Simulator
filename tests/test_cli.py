from __future__ import annotations

import json
from pathlib import Path

import pytest

from ucl_draw.cli import main
from ucl_draw.stats import MAX_RUNS


def test_default_run_succeeds(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--seed", "1", "--no-schedule"]) == 0
    assert capsys.readouterr().out.strip() != ""


def test_json_format(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--seed", "1", "--no-schedule", "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(payload["fixtures"]) == 144


def test_team_view(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--team", "Sporting", "--seed", "1", "--no-schedule"]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) == 10


def test_unknown_team_errors() -> None:
    assert main(["--team", "Nonexistent"]) == 2


def test_validate_reports_a_valid_draw(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--seed", "1", "--no-schedule", "--validate"]) == 0
    assert "draw: valid" in capsys.readouterr().out


def test_runs_prints_a_summary(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--seed", "0", "--runs", "2", "--no-schedule"]) == 0
    assert "Ran 2 simulations" in capsys.readouterr().out


def test_too_many_runs_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--runs", str(MAX_RUNS + 1), "--no-schedule"]) == 2
    assert "too many runs" in capsys.readouterr().err


def test_stats_out_writes_files(tmp_path: Path) -> None:
    assert main(["--runs", "2", "--no-schedule", "--stats-out", str(tmp_path)]) == 0
    assert (tmp_path / "statistics.md").exists()
    assert (tmp_path / "statistics.json").exists()


def test_stats_out_needs_multiple_runs(tmp_path: Path) -> None:
    assert main(["--stats-out", str(tmp_path)]) == 2


def test_out_writes_the_result(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "draw.csv"
    assert main(["--seed", "1", "--format", "csv", "--out", str(target)]) == 0
    assert len(target.read_text(encoding="utf-8").splitlines()) == 145
    assert "wrote" in capsys.readouterr().out


def test_stats_out_json_describes_the_runs(tmp_path: Path) -> None:
    argv = ["--runs", "2", "--seed", "0", "--no-schedule", "--stats-out", str(tmp_path)]
    assert main(argv) == 0
    payload = json.loads((tmp_path / "statistics.json").read_text(encoding="utf-8"))
    assert payload["runs"] == 2
    assert payload["seed"] == 0
    assert payload["draw"]["valid"] == 2
    assert payload["pairings"]["total_possible"] > 0
