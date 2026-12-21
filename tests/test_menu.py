from __future__ import annotations

from pathlib import Path

from ucl_draw.menu import run_menu


def _run(inputs: list[str], output: list[str]) -> int:
    stream = iter(inputs)
    return run_menu(read=lambda prompt="": next(stream), write=output.append)


def test_quit_returns_zero() -> None:
    output: list[str] = []
    assert _run(["0"], output) == 0
    assert any("Bye" in line for line in output)


def test_help_is_shown() -> None:
    output: list[str] = []
    _run(["h", "0"], output)
    assert any("How to use" in line for line in output)


def test_generate_and_show_club() -> None:
    output: list[str] = []
    _run(["1", "1", "3", "1", "0"], output)
    assert any("Generated a draw" in line for line in output)
    assert any("Opponent" in line for line in output)


def test_unknown_option_is_reported() -> None:
    output: list[str] = []
    _run(["zzz", "0"], output)
    assert any("Unknown option" in line for line in output)


def test_export_writes_a_file(tmp_path: Path) -> None:
    output: list[str] = []
    target = tmp_path / "draw.json"
    _run(["1", "1", "4", "json", str(target), "0"], output)
    assert target.exists()
    assert target.read_text(encoding="utf-8").lstrip().startswith("{")
