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
those, preview the update as shown in step 2. Run `dagger generate` to add missing files and merge
TOML configuration; it also regenerates `uv.lock`.

## Step 1: upgrade Shiryu

`dagger.lock` pins the exact Shiryu commit your project uses. To move to the latest commit of the
branch or tag in `dagger.toml`:

```bash
dagger lock update
```

To switch to another branch or tag, change the `@...` part of `source` in `dagger.toml`, then run
`dagger lock update`.

## Step 2: preview the update

The update is the same `init` function that created the project, with `--override`. List the
files it would change:

```bash
dagger -s api call shiryu python init --override modified-paths
dagger -s api call shiryu python init --override added-paths
```

Then read the full patch carefully:

```bash
dagger -s api call shiryu python init --override as-patch contents
```

## What the update overwrites

During an update, every existing file that Shiryu generates is **replaced** by its freshly
generated default. This includes `pyproject.toml`, `uv.toml`, `uv.lock`, tool configuration,
documentation, CI files and generated source files. Files that Shiryu does not generate are
left untouched.

The existing `pyproject.toml` is not read: its name, version, authors, dependencies and settings
are replaced. The generated project name comes from `--project-name`, or from the workspace name
when that option is omitted. The version and authors use Shiryu's defaults. `uv.lock` is
generated from the new manifest and configuration, without using the previous lock file.

By contrast, normal `dagger generate` merges existing TOML configuration, preserving existing
values and lists while adding missing generated settings and tool dependencies. Conflicting
table types cause an error.

The default `uv.toml` is rendered from a bundled Copier template, then merged using the same
TOML-aware logic. The Dagger generation flow does not use Copier's update mechanism.

For a Python process with access to a local, versioned clone of the Shiryu repository, the
experimental `UvToml` API can adopt an existing configuration and update it with Copier:

```python
from pathlib import Path

from shiryu.client.utils.toml.uv import UvToml

project = Path("/path/to/project")
template = Path("/path/to/shiryu-git-repository")

# First adoption preserves existing settings and writes .copier-answers-uv.yml.
UvToml.adopt(project, template, vcs_ref="v1.0.0")
# Commit uv.toml and .copier-answers-uv.yml before the next step.
config = UvToml.from_string((project / "uv.toml").read_text(encoding="utf-8"))
config.merge(project, vcs_ref="v2.0.0")
```

Replace the example refs with tags that include Shiryu's Copier template. Copier requires a
clean Git project and access to the original local template repository. Updates modify files in
the project directly, not through a Dagger changeset. Resolve any conflict markers before using
the configuration; template tasks are disabled.

Review the patch carefully: custom settings in generated files can be lost, including entries
in `docs/SUMMARY.md` and changes to CI files or generated source files.

## Step 3: apply the update

```bash
dagger api call shiryu python init --override
```

Answer `y` to apply (or add `-y` after `api call`).

## Step 4: restore what you want to keep

Look at everything that changed:

```bash
git diff
```

For each change you want to undo, restore your version of those lines. To restore a whole file:

```bash
git checkout -- docs/SUMMARY.md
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
dagger api call shiryu python init --override --scm=GITHUB,GITLAB
```

To generate only GitHub Actions, use `--scm=GITHUB`. The update does not delete the files of a
provider you leave out; delete them yourself (`.gitlab/` and `.gitlab-ci.yml`, or `.github/`).

Remember the `--scm` you use: every later update must use the same value, or it will not update
the files of the missing provider.

## Related

- [Configure CI](configure-ci.md)
- [Run the project checks](run-checks.md)
