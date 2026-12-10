---
title: Audit dependencies
---

This guide shows how to find dependencies with known security vulnerabilities, and what to do
when the audit finds one.

Shiryu runs `uv audit`, which compares every package in `uv.lock` (your direct dependencies and
the packages they depend on) against public vulnerability databases.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.
- To fix vulnerabilities you change dependencies, and that needs [uv](https://docs.astral.sh/uv/)
  installed on your computer. Shiryu has no function to add or update dependencies.

## Run the audit

```bash
dagger check "dag://?check=shiryu/python/auditor/audit"
```

The audit checks `uv.lock`, so it only sees dependencies that are locked. Keep `uv.lock`
committed and up to date.

## Read the report

When a package has known vulnerabilities, the check fails and lists them. For example, with
`jinja2==3.1.2` (long lines shortened with `...`):

```plaintext
  ┃ Found 5 known vulnerabilities and no adverse project statuses in 211 ...
  ┃
  ┃ Vulnerabilities:
  ┃
  ┃ jinja2 3.1.2 has 5 known vulnerabilities:
  ┃
  ┃ - PYSEC-2026-1474: Jinja vulnerable to HTML attribute injection when ...
  ┃
  ┃   Fixed in: 3.1.4
  ┃
  ┃   Advisory information: https://nvd.nist.gov/vuln/detail/CVE-2024-34064
  ┃
  ┃ - PYSEC-2026-1472: Jinja has a sandbox breakout through malicious filenames
  ┃
  ┃   Fixed in: 3.1.5
  ┃ ...
```

For each vulnerability you get:

- an **identifier** (`PYSEC-...`, `GHSA-...` or `CVE-...`);
- a one line **description**;
- **Fixed in**: the first version without the problem;
- a link with the full advisory.

## Fix a vulnerability by upgrading

The usual fix is to require a version that includes every fix. Take the **highest** `Fixed in`
version of the package; in the example it is `3.1.6`. Then:

```bash
uv add --config-file=uv.toml "jinja2>=3.1.6"
```

This updates the requirement in `pyproject.toml` and the locked version in `uv.lock`:

```plaintext
 - jinja2==3.1.2
 + jinja2==3.1.6
```

Run the audit again; it passes:

```plaintext
== CHECKS ==  ✔ 1 passed
✔ dag://?check=shiryu/python/auditor/audit 6.2s OK
```

Commit both files with a `fix` message, for example `fix: upgrade jinja2 to 3.1.6 (CVE-2024-34064)`.

### When the vulnerable package is not yours

Often the vulnerable package is a dependency of a dependency. Find out who brings it in:

```bash
uv tree --invert --package <package>
```

Then, in order of preference:

1. Upgrade the package that depends on it (`uv add` with a newer version), if a newer version
   allows the fixed one.
2. Upgrade only the vulnerable package inside the lock file:

    ```bash
    uv lock --config-file=uv.toml --upgrade-package <package>
    ```

3. If no fixed version can be used yet, ignore the vulnerability temporarily (next section).

## Ignore a vulnerability on purpose

Sometimes a vulnerability does not affect you (for example, it is in a feature you do not use),
or there is no fixed version yet. You can ignore it by its identifier in `uv.toml`, under
`[audit]`. Shiryu already ignores some this way; the generated `uv.toml` looks like this:

```toml
[audit]
ignore = [
  # hatch -> python-discovery -> filelock==4.1.0 (for Python <3.11) pulls 24 GHSAs
  # (GHSA-rfpc-qcw5-3pc4 through GHSA-pw9p-v7r6-gx4p).
  "GHSA-rfpc-qcw5-3pc4",
  ...
]
```

Add the identifier to the list, with a comment that explains **why** it is safe to ignore and
when to review it again.

Be aware that Shiryu manages `uv.toml`: updating the project with `init --is-update` overwrites
it and removes your entries. See [Update a project](update-project.md).

## Related

- [Run the project checks](run-checks.md)
- [Configure CI](configure-ci.md): the audit also runs in CI on every push.
