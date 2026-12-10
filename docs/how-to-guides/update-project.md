---
title: Update a project to a new Shiryu version
---

This guide shows how to bring the files that Shiryu generated (configuration, CI pipelines,
documentation skeleton) up to date with a newer version of Shiryu, and how to add or remove CI
providers.

Read the whole guide before you start: updating **overwrites** files, and it can remove changes
you made to them.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.
- **All your work committed.** `git status` must show nothing to commit, so you can review and
  undo the update with Git.

## Know when an update is needed

The `init.stale` check fails when a file that Shiryu generates is **missing** from the project,
for example after a new Shiryu version starts generating a new file:

```bash
dagger check "dag://?check=shiryu/python/init/stale"
```

```plaintext
✘ dag://?check=shiryu/python/init/stale 1.4s ERROR
  ┃ diff --git a/.cz.toml b/.cz.toml
  ┃ new file mode 100644
  ┃ ...
```

`init.stale` does **not** detect generated files that exist but are outdated or edited. To see
those, preview the update as shown in step 2. To only add the missing files, without touching
anything else, run `dagger generate`.

## Step 1: upgrade Shiryu

`dagger.lock` pins the exact Shiryu commit your project uses. To move to the latest commit of the
branch or tag in `dagger.toml`:

```bash
dagger lock update
```

To switch to another branch or tag, change the `@...` part of `source` in `dagger.toml`, then run
`dagger lock update`.

## Step 2: preview the update

The update is the same `init` function that created the project, with `--is-update`. List the
files it would change:

```bash
dagger -s api call shiryu python init --is-update modified-paths
dagger -s api call shiryu python init --is-update added-paths
```

Then read the full patch carefully:

```bash
dagger -s api call shiryu python init --is-update as-patch contents
```

## What the update overwrites

Every file that Shiryu generates is **replaced** by a freshly generated version. That includes:

- `pyproject.toml`, `uv.toml`, `uv.lock`;
- `ruff.toml`, `ty.toml`, `pytest.unit.ini`, `.coveragerc`, `cchk.toml`, `.cz.toml`,
  `.pymarkdown.toml`, `zensical.toml`;
- `.gitignore`, `README.md`, `LICENSE`, `CHANGELOG.md`;
- `docs/index.md`, `docs/SUMMARY.md` and the `index.md` of each documentation section;
- every file in `.github/` and `.gitlab/`, and `.gitlab-ci.yml`.

Your own files (code in `src/`, tests, your documentation pages) are never touched.

Two consequences need special care:

**Your dependencies are removed from `pyproject.toml`.** The regenerated file has an empty
`dependencies = []`. For example, in a project that depends on `jinja2`, the patch contains:

```diff
-dependencies = [
-    "jinja2>=3.1.6",
-]
+dependencies = []
```

**Your settings are lost.** For example, if you changed `line-length` in `ruff.toml`:

```diff
-line-length = 120
+line-length = 100
```

The same happens to vulnerabilities ignored in `uv.toml`, entries added to `docs/SUMMARY.md`,
and changes to the CI files.

## Step 3: apply the update

```bash
dagger api call shiryu python init --is-update
```

Answer `y` to apply (or add `-y` after `api call`).

## Step 4: restore what you want to keep

Look at everything that changed:

```bash
git diff
```

For each change you want to undo, restore your version of those lines. To restore a whole file:

```bash
git checkout -- ruff.toml
```

For `pyproject.toml`, restore your dependencies, keeping the rest of the update. Then
regenerate the lock file so that it matches, with [uv](https://docs.astral.sh/uv/) installed on
your computer:

```bash
uv lock --config-file=uv.toml
```

## Step 5: check and commit

Run all the checks and the tests:

```bash
dagger check
dagger -s api call shiryu python tester unit
```

Commit the update on its own, so it is easy to review and to revert:

```bash
git add -A
git commit -m "chore: update shiryu generated files"
```

## Add or remove CI providers

The `--scm` option chooses which CI files are generated. The default is GitLab only. To generate
both GitHub Actions and GitLab CI:

```bash
dagger api call shiryu python init --is-update --scm=GITHUB,GITLAB
```

To generate only GitHub Actions, use `--scm=GITHUB`. The update does not delete the files of a
provider you leave out; delete them yourself (`.gitlab/` and `.gitlab-ci.yml`, or `.github/`).

Remember the `--scm` you use: every later update must use the same value, or it will not update
the files of the missing provider.

## Related

- [Configure CI](configure-ci.md)
- [Run the project checks](run-checks.md)
