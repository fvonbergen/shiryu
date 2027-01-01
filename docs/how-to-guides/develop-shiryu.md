---
title: Develop Shiryu
---

Shiryu is a Python project that uses Shiryu, so you develop it like any other project. Its commands
run from your local source, which means your changes apply to the next command.

## Get the source

```bash
git clone https://github.com/fvonbergen/shiryu.git
cd shiryu
export DAGGER_NO_NAG=1 DO_NOT_TRACK=1
```

## Work on it

Follow the same guides as for any project:

- [Check and fix your code](check-and-fix.md)
- [Release and publish](release-and-publish.md)
- [Build and preview documentation](build-documentation.md)

## Set up your editor

Commands run in containers. A local environment is only for your editor:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install uv
uv sync --locked --no-install-project --all-groups
```

After you change dependencies, update the lock file with `uv lock`.

## Regenerate its files

If you change a template or a CI job, apply the change to Shiryu's own files and review the result.

```bash
dagger call shiryu generate --scm=github,gitlab changeset
git diff
```

`--scm=github,gitlab` is needed because Shiryu keeps pipelines for both GitHub and GitLab. Your
changes to those files are kept, as in [any other project](add-shiryu.md#update-generated-files).
