---
title: Generated files and configuration
---

## Files

| File                             | Configures               |
|----------------------------------|--------------------------|
| `pyproject.toml`, `uv.lock`      | Project and dependencies |
| `uv.toml`                        | uv and audit ignores     |
| `ruff.toml`                      | Lint and format          |
| `ty.toml`                        | Type check               |
| `pytest.unit.ini`, `.coveragerc` | Tests and coverage       |
| `cchk.toml`                      | Commit lint              |
| `.cz.toml`                       | Versions and changelog   |
| `.pymarkdown.toml`               | Markdown lint            |
| `zensical.toml`                  | Documentation            |
| `.github/` or `.gitlab*`         | CI pipelines             |
| `README.md`, `CHANGELOG.md`      | Project documents        |
| `LICENSE`                        | License                  |
| `.gitignore`                     | Files Git ignores        |
| `.shiryu.lock`                   | Updates. Do not edit it  |

You can change these files. `dagger generate` merges Shiryu's changes into them and keeps yours,
using `.shiryu.lock` to know what Shiryu generated last time. See
[update generated files](../how-to-guides/add-shiryu.md#update-generated-files).

`cchk.toml` and `.cz.toml` are linked: one decides which commit types are accepted, the other what
they do to the version and changelog.

An optional `trivyignore.shiryu` file in the project root lists the Trivy findings to ignore.
Shiryu does not generate it.

## Layout

```text
dist/         built packages (ignored by Git)
docs/         documentation
site/         built documentation (ignored by Git)
src/          source code
tests/unit/   unit tests, named test_*.py
```

## Dependency groups

Each Shiryu module runs with `uv run --locked --group=<module>`. The minimum versions are in `pyproject.toml`.

| Group        | Packages                                                         |
|--------------|------------------------------------------------------------------|
| `auditor`    | `uv`                                                             |
| `builder`    | `uv`                                                             |
| `checker`    | `ty`, `pytest`, `pytest-asyncio`                                 |
| `documenter` | `zensical`, `mkdocstrings-python`                                |
| `linter`     | `ruff`, `pymarkdownlnt`, `commit-check`                          |
| `releaser`   | `commitizen`                                                     |
| `tester`     | `pytest`, `pytest-asyncio`, `pytest-cov`, `pytest-xdist[psutil]` |

## CI pipelines

| Pipeline | Runs                          | Trigger                 |
|----------|-------------------------------|-------------------------|
| Quality  | Checks, tests and test builds | PR/MR or push to `main` |
| Release  | `releaser release`            | Manual, on `main`       |
| Publish  | `builder publish`             | Version tag             |
| Deploy   | Documentation to Pages        | `main` or a version tag |

Version tags have the form `v1.2.3`.
