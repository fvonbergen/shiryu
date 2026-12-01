---
title: Run unit tests
---

This guide shows how to run your unit tests with Shiryu, how to run only some of them, and how
to deal with the coverage requirement.

Shiryu runs [pytest](https://docs.pytest.org/) inside a container, with
[pytest-cov](https://pytest-cov.readthedocs.io/) for coverage and
[pytest-xdist](https://pytest-xdist.readthedocs.io/) to run tests in parallel.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.
- At least one test file in `tests/unit/`. With no test files, `tester unit` fails.

## Write a test

Tests live in `tests/unit/`. pytest finds:

- files whose name starts with `test_` and ends with `.py`;
- functions inside them whose name starts with `test_`.

Your package is importable directly, because `src/` is on the Python path. For example,
`tests/unit/test_greeting.py`:

```python
"""Tests for the greeting module."""

from hello_shiryu.greeting import greet


def test_greet() -> None:
    """greet() includes the name in the message."""
    assert greet("Ada") == "Hello, Ada!"
```

Test files are linted and type checked like the rest of the code, so they also need docstrings
and type hints.

## Run all the tests

```bash
dagger -s api call shiryu python tester unit
```

With `-s`, Dagger prints only the pytest report. Its last part shows the result and the coverage:

```plaintext
tests/unit/test_greeting.py::test_greet
[gw0] [100%] PASSED tests/unit/test_greeting.py::test_greet

Name                           Stmts   Miss Branch BrPart  Cover   Missing
--------------------------------------------------------------------------
src/hello_shiryu/__init__.py       0      0      0      0   100%
src/hello_shiryu/greeting.py       2      0      0      0   100%
--------------------------------------------------------------------------
TOTAL                              2      0      0      0   100%
Required test coverage of 100.0% reached. Total coverage: 100.00%
============================== 1 passed in 0.76s ===============================
```

## Run only some tests

Use `--keyword` with a pytest `-k` expression. It matches test names, file names and class
names:

```bash
dagger -s api call shiryu python tester unit --keyword=greet
```

More examples of expressions:

| Expression           | Runs the tests…                                   |
|----------------------|---------------------------------------------------|
| `greet`              | whose name contains `greet`                       |
| `"greet and not ada"`| containing `greet` but not `ada`                  |
| `test_greeting`      | in `test_greeting.py`                             |

When you use `--keyword`, the coverage requirement is turned off, because a subset of the tests
cannot cover all the code.

## Reach 100% coverage

Shiryu requires **every line and branch** of `src/` to be executed by the tests
(`fail_under = 100` in `.coveragerc`). When something is not covered, `tester unit` fails even if
all tests pass:

```plaintext
[gw0] [100%] PASSED tests/unit/test_greeting.py::test_greet
ERROR: Coverage failure: total of 67 is less than fail-under=100
src/hello_shiryu/greeting.py       6      2      0      0    67%   25, 37
TOTAL                              6      2      0      0    67%
FAIL Required test coverage of 100.0% not reached. Total coverage: 66.67%
```

The `Missing` column (here `25, 37`) lists the lines no test executed. Add tests that run them.

If a line really cannot be tested, for example a defensive branch that should never run, exclude
it explicitly and explain why:

```python
if sys.platform == "win32":  # pragma: no cover - CI only runs on Linux
    ...
```

## How the tests run

Shiryu runs pytest with the configuration in `pytest.unit.ini`. The most relevant options:

- `-vv -ra`: verbose output and a summary of skipped and failed tests.
- `--strict-markers --strict-config`: unknown markers or options are errors.
- `--numprocesses=auto`: tests run in parallel, one worker per CPU. Tests must not depend on each
  other.
- `asyncio_mode = strict`: async tests need the `@pytest.mark.asyncio` marker.

## Related

- [Run the project checks](run-checks.md)
- [Check types](check-types.md)
