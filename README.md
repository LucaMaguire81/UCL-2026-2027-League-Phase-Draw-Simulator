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
1         H      Lens
2         A      Barcelona
3         A      VfB Stuttgart
4         H      PSV
5         A      Fenerbahçe
6         H      Liverpool
7         A      Aston Villa
8         H      Galatasaray
```

## Features

- Reproduces the official draw: four pots of nine, two opponents per pot (one
  home and one away), never a club from the same country and at most two
  opponents from any other country.
- Validates every result, re-deriving each count from the fixtures.
- Builds the eight-matchday calendar, where each club plays exactly once per
  matchday.
- Reproducible results with `--seed`.
- Outputs as a table, Markdown, JSON or CSV.
- An interactive text menu, plus a scriptable command-line interface.
- Statistics over many simulations: pairing significance, coverage, draw
  diversity and association pairings, with a committed 1000-run sample.

## Tech stack

- Python 3.10+, standard library only (no runtime dependencies).
- pytest and hypothesis for tests, ruff for lint and formatting, GitHub Actions
  for continuous integration.

## How to run

Requires Python 3.10 or newer and nothing else. Install it into a virtual
environment once:

```bash
python -m pip install -e .
```

Then, with no arguments, the program opens an interactive text menu:

```bash
ucl-draw
```

The menu is the easiest way to use it: `1` generates a draw and its calendar
(you can type a seed for a reproducible result), `2` shows all eight matchdays,
`3` shows one club's fixtures, `4` exports the result and `5` validates it.
`python -m ucl_draw` does exactly the same as `ucl-draw`.

Anything you can do in the menu is also available as flags, for scripting:

```bash
ucl-draw --seed 1                 # full calendar, eight matchdays
ucl-draw --seed 1 --no-schedule   # only the draw
ucl-draw --team Sporting --seed 1 # one club's fixtures
ucl-draw --seed 1 --validate      # check the draw and the calendar
ucl-draw --seed 1 --format csv    # export to CSV
ucl-draw --seed 1 --out draw.csv  # write the result to a file
ucl-draw --runs 100               # statistics over 100 simulations
```

## How to run the tests

```bash
python -m pip install -e ".[dev]"
pytest
```

## Statistics

`ucl-draw --runs 1000 --seed 0 --stats-out stats` runs a batch and writes a
Markdown report and a JSON summary. The committed report in [`stats/`](stats)
comes from 1000 simulations with seed 0, so it can be reproduced exactly.
Highlights:

- **1000/1000** valid draws and calendars, with the shape invariants (four home,
  four away, two clubs from each pot) holding in every run.
- **591 of the 630** pairings appeared at least once. The 39 that never did are
  exactly the same-association pairs, which the rules forbid: 10 English, 10
  Spanish, 6 German, 6 Italian, 3 French and 4 from countries with two clubs.
- Each club met **32.8** of its 35 possible opponents on average (min 31).
- The schedule is almost equally hard for everyone: the mean opponent
  coefficient runs from **72.0** (RB Leipzig) to **74.8** (Villarreal), a
  standard deviation of **0.71** across the 36 clubs.
- Article 17.02 stays out of reach: **35.8** derogations per run on average
  (min 21, max 46), which matches the best-effort design.
- **1000 distinct draws** in 1000 runs.
- Chi-square against a uniform draw: **22.2 per degree of freedom**, p < 0.001.
  The engine is therefore not uniform over all pairings, which is the trade-off
  explained below: the country rule and the search heuristic make some pairings
  much more likely than others.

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
stats/               # statistics from 1000 simulations
docs/                # official UEFA reference documents
```

## Design decisions and trade-offs

- **Standard library only.** The whole simulator runs with a plain Python
  install. This keeps it easy to read and to run anywhere, at the cost of
  writing a few things (tables) by hand.
- **The draw engine** fills eight seats per club (two per pot, one home and one
  away) using randomised backtracking with a most-constrained-first heuristic,
  so it does not get stuck. A fixed seed makes a result reproducible, and the
  CLI reports a clear error if the attempt budget ever runs out.
- **Uniformity trade-off.** The draw is unpredictable and fair in practice, but
  it does not guarantee a perfectly uniform distribution over all valid draws.
  Counting how many ways each choice can be completed is a hard combinatorial
  problem, and the official competition does not guarantee theoretical
  uniformity either: it guarantees randomness within the rules and no deadlock.
  The 1000-run statistics make the gap measurable: 22.2 chi-square per degree of
  freedom, so some pairings come up several times more often than others.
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
- That aggregate statistics can prove a property of the rules: the 39 pairings
  that never occur in 1000 draws are exactly the ones the country rule forbids.
- Automated testing, from unit tests to property-based tests, and CI.

## Future work

- Simulate match results and build the league table with the qualification
  outcomes (the current scope stops at the draw and the calendar).
- A joint draw and calendar optimiser to satisfy Article 17.02 fully.
- Reject an incomplete or malformed team list at the entry point, instead of
  silently dropping clubs whose pot is not 1 to 4.
- A draw engine whose pairings are closer to uniform, and statistics over many
  more simulations to measure it.

## Reference material

The official UEFA documents used to build this simulator are in
[`docs/`](docs).

## License

Released under the [MIT License](LICENSE).
