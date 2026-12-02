---
title: Run the project checks
---

This guide shows how to run the checks that Shiryu provides: all at once, one by one, or all but
some. Run them before every push to get local feedback on the checks Shiryu defines.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.

## List the available checks

The recording lists check names in the Shiryu repository, using `cut` to show only the first two
columns. Its extra `python-sdk` check is specific to that repository; your checks may differ.

<div class="terminal-recording" data-recording="../../assets/recordings/list-checks.cast">
  <p>Terminal recording unavailable. Use the command below instead.</p>
</div>

??? note "Show and copy the recorded command"

    ```bash
    dagger check -l | cut -c1-45
    ```

To see all columns, run:

```bash
dagger check -l
```

The `NAME` column shows each check, and the `LINK` column shows its full name:

```plaintext
NAME                             LINK
python.auditor.audit             dag+check://shiryu/python/auditor/audit
python.builder.test              dag+check://shiryu/python/builder/test
python.checker.check             dag+check://shiryu/python/checker/check
python.init.stale                dag+check://shiryu/python/init/stale
python.linter.lintCode           dag+check://shiryu/python/linter/lint-code
python.linter.lintDocumentation  dag+check://shiryu/python/linter/lint-documentation
python.linter.lintVcs            dag+check://shiryu/python/linter/lint-vcs
```

*(The `DESCRIPTION` column was removed here to fit the page.)*

| Check (and its guide)                               | What it verifies                         |
|-----------------------------------------------------|------------------------------------------|
| [`auditor.audit`](audit-dependencies.md)            | No dependency has a known vulnerability. |
| [`builder.test`](build-and-publish.md)              | The package builds and installs.         |
| [`checker.check`](check-types.md)                   | Type hints are correct.                  |
| [`init.stale`](update-project.md)                   | No generated file is missing.            |
| [`linter.lintCode`](lint-code.md)                   | Code style and quality.                  |
| [`linter.lintDocumentation`](lint-documentation.md) | Markdown style.                          |
| [`linter.lintVcs`](lint-commits.md)                 | Commits, authors and branch name.        |

Unit tests are not a check. Run them with `tester unit`, as explained in
[Run unit tests](run-unit-tests.md).

CI also runs unit tests and builds the documentation in separate jobs. Those tasks are not
included in `dagger check`; see [Configure CI](configure-ci.md) for the full CI pipeline.

## Run all the checks

```bash
dagger check
```

Dagger runs the checks in parallel and prints a summary at the end. When everything passes:

```plaintext
== CHECKS ==  ✔ 7 passed
✔ dag://?check=shiryu/python/auditor/audit 2.9s OK
✔ dag://?check=shiryu/python/builder/test 13.5s OK
✔ dag://?check=shiryu/python/checker/check 4.1s OK
✔ dag://?check=shiryu/python/init/stale 1.5s OK
✔ dag://?check=shiryu/python/linter/lint-code 13.4s OK
✔ dag://?check=shiryu/python/linter/lint-documentation 9.5s OK
✔ dag://?check=shiryu/python/linter/lint-vcs 7.8s OK
```

`dagger check` exits with code `0` when all checks pass and with a non-zero code when any fails,
so you can use it in scripts and Git hooks.

## Read a failure

A failed check is marked with `✘`, followed by the output of the tool that failed. At the end,
the `RUN LOCALLY` section prints the exact command to run only that check again:

```plaintext
== CHECKS ==  ✘ 1 failed
✘ dag://?check=shiryu/python/linter/lint-code 1.7s ERROR
  ┃ F401 [*] `os` imported but unused
  ┃  --> src/hello_shiryu/greeting.py:1:8
  ┃ ...
== RUN LOCALLY ==
dagger check "dag://?check=shiryu/python/linter/lint-code"
```

The guide of each check, in the table above, explains its errors and how to fix them.

## Run a single check

Pass the `dag://` link of the check, in quotes:

```bash
dagger check "dag://?check=shiryu/python/linter/lint-code"
```

The quotes are required: without them, your shell tries to interpret the `?` character.

The links follow the pattern `dag://?check=shiryu/python/<module>/<function>`, with the function
name in kebab case (`lint-code`, not `lintCode`).

## Run several checks

Pass several links:

```bash
dagger check \
  "dag://?check=shiryu/python/linter/lint-code" \
  "dag://?check=shiryu/python/checker/check"
```

## Run all checks except some

Use `--skip` with the link of each check to leave out. It can be repeated:

```bash
dagger check --skip "dag://?check=shiryu/python/linter/lint-vcs"
```

This is useful, for example, before the project has a remote repository, when `lint-vcs` cannot
work yet. See [Lint commits](lint-commits.md).

## Stop at the first failure

By default all checks run to the end, even if one fails. To stop as soon as one fails:

```bash
dagger check --fail-fast
```

## Limit how many checks run at once

Checks run in parallel. On a computer with little memory, limit them with `-j`
(`--parallel`):

```bash
dagger check -j 2
```

## Call a check as a function

Every check is also a regular function, which you can call with `dagger api call`. This is the
only way to pass arguments to it, such as `--platform`:

```bash
dagger api call shiryu python linter lint-code --platform=linux/arm64
```

The `--platform` argument selects the container platform for that function. Shiryu defaults to
`linux/amd64`; for example, use `linux/arm64` to run the function for ARM64.

## Related

- [Run unit tests](run-unit-tests.md)
- [Configure CI](configure-ci.md): the same checks in GitHub Actions and GitLab CI.
