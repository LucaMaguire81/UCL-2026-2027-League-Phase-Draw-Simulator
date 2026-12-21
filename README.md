# UCL 2026/27 League Phase Draw Simulator

[![CI](https://github.com/LucaMaguire81/UCL-2026-2027-League-Phase-Draw-Simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/LucaMaguire81/UCL-2026-2027-League-Phase-Draw-Simulator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

A pure-Python simulator of the UEFA Champions League 2026/27 league phase draw
and its eight-matchday calendar, following the official competition rules.

## Sample output

```
$ ucl-draw --team Sporting --seed 1
Matchday  Venue  Opponent
--------  -----  -------------
1         A      Aston Villa
2         H      Lens
3         A      VfB Stuttgart
4         H      PSV
5         A      Barcelona
6         H      Galatasaray
7         H      Liverpool
8         A      Fenerbahçe
```

## Features

- Reproduces the official draw: four pots of nine, two opponents per pot (one
  home and one away), never a club from the same country and at most two
  opponents from any other country.
- Independently validates every result.
- Builds the eight-matchday calendar, where each club plays exactly once per
  matchday.
- Reproducible results with `--seed`.
- Outputs as a table, Markdown, JSON or CSV.
- An interactive text menu, plus a scriptable command-line interface.
- Statistics over many simulations.

## Tech stack

- Python 3.10+, standard library only (no runtime dependencies).
- pytest and hypothesis for tests, ruff for lint and formatting, GitHub Actions
  for continuous integration.

## How to run

```bash
git clone https://github.com/LucaMaguire81/UCL-2026-2027-League-Phase-Draw-Simulator.git
cd UCL-2026-2027-League-Phase-Draw-Simulator
python -m pip install -e . && python -m ucl_draw
```

The last command opens the interactive menu. For scripted use:

```bash
ucl-draw --seed 1                 # full calendar, eight matchdays
ucl-draw --seed 1 --no-schedule   # only the draw
ucl-draw --team Sporting --seed 1 # one club's fixtures
ucl-draw --seed 1 --validate      # check the draw and the calendar
ucl-draw --seed 1 --format csv    # export to CSV
ucl-draw --runs 100               # statistics over 100 simulations
```

## How to run the tests

```bash
python -m pip install -e ".[dev]"
pytest
```

## Project structure

```
src/ucl_draw/
├── models.py        # Team, Fixture, DrawResult, Schedule
├── data.py          # the 36 clubs of 2026/27 (hardcoded)
├── constraints.py   # Article 16 rules
├── draw.py          # the draw engine
├── scheduling.py    # the matchday calendar
├── validator.py     # rule re-checks
├── output.py        # table, Markdown, JSON, CSV
├── stats.py         # statistics over many simulations
├── menu.py          # interactive text menu
└── cli.py           # command-line interface
tests/               # unit and property-based tests
docs/                # official UEFA reference documents
```

## Design decisions and trade-offs

- **Standard library only.** The whole simulator runs with a plain Python
  install. This keeps it easy to read and to run anywhere, at the cost of
  writing a few things (tables) by hand.
- **The draw engine** fills eight seats per club (two per pot, one home and one
  away) using randomised backtracking with a most-constrained-first heuristic,
  so it never deadlocks. A fixed seed makes a result reproducible.
- **Uniformity trade-off.** The draw is unpredictable and fair in practice, but
  it does not guarantee a perfectly uniform distribution over all valid draws.
  Counting how many ways each choice can be completed is a hard combinatorial
  problem, and the official competition does not guarantee theoretical
  uniformity either: it guarantees randomness within the rules and no deadlock.
- **The calendar** guarantees the physical requirement, that each club plays
  once per matchday, by factorising the fixture graph into eight perfect
  matchings. The extra Article 17.02 balance rules (no more than two home or
  away games in a row, and one home plus one away in the first two and last two
  matchdays) are best-effort: an exhaustive search showed that, from a random
  draw, the theoretical minimum is already around thirty violations, so they
  cannot all be met. They are reported rather than hidden. Satisfying them fully
  needs a joint draw and calendar optimiser, which is out of scope here.
- **Article 16.03** (an optional rule barring the same fixture at the same home
  ground for three seasons) is implemented and off by default.
- **Two checks.** The engine produces a result, and a separate validator
  re-derives every count and re-checks each rule, so a slip in the engine's
  bookkeeping is unlikely to pass unnoticed. It shares the rule definitions in
  `constraints.py` with the engine, so a bug in a rule itself would affect both.

## What I learned

- Writing a constraint solver with backtracking and a good variable-ordering
  heuristic, and why search order matters.
- Why a locally fair, uniform choice is not the same as a globally uniform
  distribution.
- That the matchday calendar is a graph factorisation problem, and that some
  rules of the sport are genuinely unsatisfiable from a random draw.
- How to keep the core pure and testable, with presentation and I/O separate.
- Automated testing, from unit tests to property-based tests, and CI.

## Future work

- Simulate match results and build the league table with the qualification
  outcomes (the current scope stops at the draw and the calendar).
- A joint draw and calendar optimiser to satisfy Article 17.02 fully.
- A committed statistics file generated from many thousands of simulations.

## Reference material

The official UEFA documents used to build this simulator are in
[`docs/`](docs).

## License

Released under the [MIT License](LICENSE).
