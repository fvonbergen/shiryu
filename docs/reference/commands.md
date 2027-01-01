---
title: Dagger commands
---

Commands take the form `dagger call shiryu <module> <function>`. To list the functions and options
available in your version, add `--help`. To turn off Dagger's messages and telemetry, run
`export DAGGER_NO_NAG=1 DO_NOT_TRACK=1` once.

```bash
dagger call shiryu --help
dagger call shiryu linter --help
```

In the tables, **Check** means that `dagger check` runs the function.

## Project

`dagger call shiryu generate changeset` returns the changes that create or update the project files.
`dagger generate` runs it with the default options.

In a repository without commits, only `dagger call` writes the empty root commit. `dagger generate`
does not write to `.git`.

## Linter

| Command                     | Check | Runs                                    |
|-----------------------------|-------|-----------------------------------------|
| `linter lint-code`          | Yes   | `ruff check`, `ruff format --diff`      |
| `linter fix-code`           | No    | `ruff check --fix`, `ruff format`       |
| `linter lint-documentation` | Yes   | `pymarkdown scan`                       |
| `linter fix-documentation`  | No    | `pymarkdown fix`                        |
| `linter lint-vcs`           | Yes   | `commit-check`                          |
| `linter fix-vcs`            | No    | `commit-check`, with suggested messages |

`lint-vcs` and `fix-vcs` accept `--commit-scope`:

| Value              | Commits checked              |
|--------------------|------------------------------|
| `branch` (default) | Since the latest version tag |
| `base`             | `main..HEAD`                 |
| `last`             | The most recent commit       |

## Checker, tester and auditor

| Command              | Check | Runs                                                           |
|----------------------|-------|----------------------------------------------------------------|
| `checker check`      | Yes   | `ty check`                                                     |
| `tester unit`        | Yes   | `pytest` with coverage in parallel                             |
| `tester unit-report` | No    | `pytest` with coverage in parallel and returns the report text |
| `auditor audit`      | Yes   | `uv audit`                                                     |

## Builder

| Command           | Check | Runs                                       |
|-------------------|-------|--------------------------------------------|
| `builder build`   | No    | `uv build`; returns `dist/`                |
| `builder test`    | Yes   | `uv build`, `pip install`, `pip uninstall` |
| `builder publish` | No    | `uv build`, `uv publish`; returns `dist/`  |

## Documenter

| Command            | Check | Runs                               |
|--------------------|-------|------------------------------------|
| `documenter test`  | Yes   | `zensical build`                   |
| `documenter build` | No    | `zensical build`; returns the site |
| `documenter serve` | No    | `zensical serve`                   |

## Releaser

| Command            | Check | Runs                                       |
|--------------------|-------|--------------------------------------------|
| `releaser dry-run` | No    | `cz bump --dry-run`                        |
| `releaser release` | No    | `cz bump`, `git push`, release API request |
