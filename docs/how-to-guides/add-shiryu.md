---
title: Add Shiryu to a project
---

Use this guide to adopt Shiryu in an existing repository, or to refresh its generated files.

## Prerequisites

- A Git repository
- The Dagger CLI `v1.0.0` and Docker or Podman.
- Your code in `src/<package_name>` and your unit tests in `tests/unit/`.

## Install and generate

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger module install https://github.com/fvonbergen/shiryu.git
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger generate
```

`dagger generate` creates the missing files and updates the existing ones, so that each file has
what Shiryu needs. The rest of your content is kept.

It generates GitHub Actions workflows by default. For GitLab CI, run this command instead:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
  call                                \
    shiryu                            \
      generate                        \
        --scm=gitlab                  \
        changeset
```

Commit your work first, then review the proposed changes before you apply them.

## Verify

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger check
```

If your history has no version tag, the commit check reads every commit. Older messages that o not
follow [Conventional Commits](../explanation/conventional-commits.md) make it fail.

## Update generated files

To get the changes of a newer Shiryu version, update the module and generate again:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger module update shiryu
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger generate
```

With GitLab, replace `dagger generate` with the command for GitLab shown above.

## Replace your files

To discard your changes and replace all files with the ones that Shiryu provides, use `--overwrite`.

!!! warning
  You lose your content in every generated file, including your dependencies in `pyproject.toml`.

1. Commit your work, so you can restore what you need.
2. Replace the files. With GitLab, add `--scm=gitlab`:

   ```bash
   DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
     call                                \
       shiryu                            \
         generate                        \
           --overwrite                   \
             changeset
   ```

3. Review every change before you accept it.
