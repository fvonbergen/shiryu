---
title: Check and fix your code
---

Use this guide before you push, to run the checks of the Quality stage on your machine.

## Prerequisites

- A project that uses Shiryu.
- To turn off Dagger's messages and telemetry: `export DAGGER_NO_NAG=1 DO_NOT_TRACK=1`

## Run all checks

```bash
dagger check
```

## Run one check

Run a single check while you work on a problem. Each command starts with `dagger call shiryu`.

| To check        | Check command               | Fix command                |
|-----------------|-----------------------------|----------------------------|
| Code style      | `linter lint-code`          | `linter fix-code`          |
| Documentation   | `linter lint-documentation` | `linter fix-documentation` |
| Commit messages | `linter lint-vcs`           | `linter fix-vcs`           |
| Types           | `checker check`             | By hand                    |
| Unit tests      | `tester unit`               | By hand                    |
| Dependencies    | `auditor audit`             | By hand                    |
| Package         | `builder test`              | By hand                    |
| Docs build      | `documenter test`           | By hand                    |

For example:

```bash
dagger call shiryu linter lint-code
```

## Apply fixes

`fix-code` and `fix-documentation` return the changes to your files. Review them before you apply them:

```bash
dagger call shiryu linter fix-code
```

`fix-vcs` does not rewrite your history. It prints suggested messages, so you can reword the
commits, for example with `git rebase --interactive`.

## Run selected tests

```bash
dagger call shiryu tester unit-report --keyword=<keyword>
```

`--keyword` runs the tests that match and turns off the coverage threshold for that run.

## Verify

Run `dagger check` again. It must finish without failures.
