---
title: Develop Shiryu
---

Shiryu is a Python project that uses Shiryu, so you develop it like any other project. Its commands
run from your local source, which means your changes apply to the next command.

## Get the source

```bash
git clone https://github.com/fvonbergen/shiryu.git
cd shiryu
```

## Work on it

Follow the same guides as for any project:

- [Check and fix your code](check-and-fix.md)
- [Release and publish](release-and-publish.md)
- [Build and preview documentation](build-documentation.md)

## Regenerate its files

This is the only extra step. If you change a template or a CI job, apply the change to Shiryu's own
files and review the result.

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
  call                                \
    shiryu                            \
      generate                        \
        --scm=github,gitlab           \
        --overwrite                   \
        changeset
git diff
```

The second command is needed because Shiryu keeps pipelines for both GitHub and GitLab.
