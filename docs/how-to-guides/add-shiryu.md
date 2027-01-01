---
title: Add Shiryu to a project
---

Use this guide to adopt Shiryu in an existing repository, or to refresh its generated files.

## Prerequisites

- A Git repository
- To turn off Dagger's messages and telemetry: `export DAGGER_NO_NAG=1 DO_NOT_TRACK=1`
- The Dagger CLI `v1.0.0` and Docker or Podman.
- Your code in `src/<package_name>` and your unit tests in `tests/unit/`.

## Install and generate

```bash
dagger module install https://github.com/fvonbergen/shiryu.git
dagger generate
```

`dagger generate` creates the missing files and records what it generated in `.shiryu.lock`. Commit
this file with the others.

!!! warning
    The first time, every existing file that Shiryu also generates is replaced, including
    `pyproject.toml`, `README.md`, `CHANGELOG.md`, `LICENSE` and `src/<package_name>/__init__.py`.
    Commit your work first, and restore your content when you review the changes.

Shiryu generates GitHub Actions workflows by default. For GitLab CI, create a `.env` file with this
line before you generate, and commit it:

```bash
SHIRYU_GENERATE_SCM=GITLAB
```

To use both, set it to `GITHUB,GITLAB`.

Commit `.env` only if it has no secrets. If Git ignores it, CI does not see your choice.

Review the proposed changes before you apply them.

## Verify

```bash
dagger check
```

If your history has no version tag, the commit check reads every commit. Older messages that do not
follow [Conventional Commits](../explanation/conventional-commits.md) make it fail.

## Update generated files

To get the changes of a newer Shiryu version, update the module and generate again:

```bash
dagger module update shiryu
dagger generate
```

Shiryu merges its changes into your files. If you and Shiryu changed the same line, yours are kept
and Shiryu logs a warning with the file name. To see it, run `dagger --progress=plain generate`. A
new Shiryu line next to a line that you changed is not added either.
If a merged TOML, YAML or INI file would be invalid, the file is left as it is.

A newer Shiryu version may generate a file that you already have. Shiryu replaces it, so review the
changes before you apply them.

## Replace your files

To discard your changes and replace all generated files with the ones that Shiryu provides, use
`--overwrite`.

!!! warning
    You lose your content in every generated file, including your dependencies in `pyproject.toml`.

1. Commit your work, so you can restore what you need.
2. Replace the files:

   ```bash
   dagger call shiryu generate --overwrite changeset
   ```

3. Review every change before you accept it.
