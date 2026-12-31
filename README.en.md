# perfkit: performance-log verdicts and scenario-based UI automation

A personal sample that re-implements problems I met while automating performance measurement at work, using a **made-up log format and a fake device** (no company code or data). The goal is to show test design, regression tests, and CI.

## What it does

| Module | Purpose |
|---|---|
| `logparse` | Pairs BEGIN/END markers in time order to get durations, per-screen FPS min/avg, reads distances from labels |
| `verdict` | PASS / FAIL / N/A against a criterion. A missing value is N/A, not FAIL (measurement failure ≠ threshold miss) |
| `runner` | Runs text scenarios (`tap` / `wait` / `expect`) on a device. On failure it saves the screen and what text it actually read |
| `device` | Device interface and a fake device (screen state machine, simulated loading delay) |
| `report` · `cli` | CSV and Markdown summary; exit code drives the CI verdict |

## Test design choices

- **Real bug patterns pinned as regression tests** (`tests/test_logparse.py`, `test_regression_*`)
  - Sorting timestamps as strings, which puts `10:00` before `9:59`
  - FPS calculation that only ran when the file name contained "FPS"
  - Reading `150km` as `50km` through a partial match
- **Boundary values**: `<=`, `<`, `>`, `>=` at the exact limit, via parametrized tests
- **Time-independent tests**: the runner takes an injected clock and sleep, so `timeout=3` tests do not actually wait
- **Failure evidence**: tests check that `FAIL_step<N>.png` and "what was searched / what was read" are recorded
- **Scenario validation** before running (unknown action, missing target, non-numeric option)

## Run

```
python -m pip install -e ".[dev]"
python -m pytest --cov
python -m ruff check .
perfkit examples/sample.log --out out
```

Latest local result: ruff clean, 42 tests passed, 99% coverage.

## CI (`.github/workflows/ci.yml`)

- Matrix: Ubuntu · Windows × Python 3.10 · 3.12
- Lint (ruff) → tests + coverage (fails under 90%) → JUnit report artifact
- After tests pass, analyzes the sample log and uploads the summary

## Scope

- Real device I/O (screen capture, OCR, touch injection) is not included. Anything that implements the `Device` interface can be plugged in.
- Log format, thresholds, and screens are fictional, made for this sample.
