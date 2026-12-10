---
title: Reference
---

This section contains technical information about Shiryu's interfaces. The Python SDK API
reference is generated from the source code, including its type annotations and docstrings.

## API reference

- [Python SDK API reference](api-reference/index.md): generated documentation for Shiryu's Dagger
  module, including its objects, functions, parameters, and return types.

## Python SDK modules and functions

The Python SDK groups its functions by task. These functions run their tools in Dagger-managed
containers; the API reference documents their signatures and parameters.

- `init` generates project files.
- `linter` provides:
  - `lint-code` and `fix-code` with Ruff;
  - `lint-documentation` and `fix-documentation` with PyMarkdown;
  - `lint-vcs` with commit-check.
- `checker check` runs ty, the type checker.
- `tester unit` runs pytest.
- `auditor audit` runs `uv audit` to check dependencies for known vulnerabilities.
- `builder` provides `build`, `test`, and `publish` using Hatch, uv, and Trivy.
- `documenter` provides `document` and `audit` using Zensical and an LLM through Dagger.
- `releaser` provides `release` and `dry-run` using Commitizen and the GitHub or GitLab API.
- `jupyter` provides `service` and `changeset` for working with Jupyter notebooks.

### Checks

These functions are marked as checks and run without changing the project. `dagger check` runs
them together:

- `linter lint-code`, `linter lint-documentation`, `linter lint-vcs`
- `checker check`
- `auditor audit`
- `builder test`

Unit tests (`tester unit`) and documentation builds (`documenter document`) are not included in
`dagger check`.

### Changeset functions

Functions such as `init`, `linter fix-code`, and `linter fix-documentation` return a Dagger
Changeset describing the proposed changes. Dagger can show the changes before applying them to the
working tree.

For task-oriented instructions, see the [how-to guides](../how-to-guides/index.md). For background
on Shiryu's design and scope, see [What is Shiryu?](../explanation/what-is-shiryu.md).
