---
title: Release a new version
---

This guide shows how to preview and create a new release of your project: a new version number,
an updated changelog, a Git tag, and a release page on GitHub or GitLab.

Shiryu uses [Commitizen](https://commitizen-tools.github.io/commitizen/). You never choose the
version number by hand: Commitizen reads the commit messages since the last release and decides
it, following [semantic versioning](https://semver.org/).

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.
- Commit messages that follow Conventional Commits. See [Lint commits](lint-commits.md).

## How the next version is decided

Starting from the current version in `pyproject.toml`, the most important commit since the last
release decides the increment:

| Commits since the last release include…     | From 0.1.0 to                                     |
|---------------------------------------------|---------------------------------------------------|
| a breaking change (`feat!:`, `fix!:`)       | 0.2.0 while the version is 0.x; then a major bump |
| a `feat`                                    | 0.2.0                                             |
| a `fix`, `perf` or `refactor`               | 0.1.1                                             |
| only `docs`, `test`, `style`, `ci`, `chore` | no release                                        |

## Preview the release

`dry-run` shows what a release would do, without changing anything:

```bash
dagger -s api call shiryu python releaser dry-run
```

```plaintext
bump: version 0.0.0 → 0.1.0
tag to create: v0.1.0
increment detected: MINOR
## v0.1.0 (2026-12-01)
### Added
- add greeting helper
```

It tells you the new version, the tag, and the changelog entry that will be added. Commit types
are grouped under [Keep a Changelog](https://keepachangelog.com/) headings: `feat` under
*Added*, `fix` under *Fixed*, and so on. During the real release, the version heading is
rewritten in the Keep a Changelog style, so in `CHANGELOG.md` it reads `## [0.1.0] - 2026-12-01`.

## What a release does

`releaser release` runs these steps, in this order, and stops at the first failure:

1. Checks that your commit is the latest one of the release branch on the remote: `HEAD` must be
   equal to `origin/main`. This prevents releasing unpushed or outdated code.
2. Bumps the version in `pyproject.toml` and `uv.lock`, adds the new entry to `CHANGELOG.md`,
   and creates a commit (`bump: version 0.1.0 → 0.2.0`) and a tag (`v0.2.0`).
3. Pushes the commit and the tag **together** to `origin`. If either is rejected, neither is
   pushed.
4. Creates a release page on GitHub or GitLab, with the changelog entry as its notes.
5. Returns the tag. If there is nothing to release, it changes nothing and returns an empty
   string.

The tag then triggers the CI pipelines that publish the package and the documentation. See
[Configure CI](configure-ci.md).

## Create a token

The release pushes to your repository and creates a release page, so it needs a token with
write access. It is sent over HTTPS to the URL of your `origin` remote; SSH remotes such as
`git@github.com:org/repo.git` are converted to their HTTPS form automatically.

**GitHub.** Create a [fine-grained personal access
token](https://github.com/settings/personal-access-tokens/new) for the repository, with the
**Contents: Read and write** permission. A token without access to the repository fails with
`403 Permission denied`.

**GitLab.** Create a project access token or a personal access token with the **api** scope and
permission to push to the release branch.

The same token is used for every push URL of `origin`. If your `origin` pushes to both GitHub and
GitLab, one token cannot be valid on both; release from a remote that points to a single host.

## Release from CI

Releasing from CI uses a clean checkout, so the result does not depend on your computer. The
generated pipelines read the token from a secret called `AUTH_TOKEN`; create it as described in
[Configure CI](configure-ci.md).

**GitHub.** The `release` workflow only runs when you start it:

1. Open the **Actions** tab of the repository.
2. Select the **release** workflow on the left.
3. Click **Run workflow**, choose the `main` branch and confirm.

**GitLab.** Every pipeline on `main` has a manual job, **release Releaser release**, in the
`release` stage. It never runs on its own:

1. Open **Build > Pipelines** and select the latest pipeline of `main`.
2. Click the play button of the **release Releaser release** job.

## Troubleshooting

**`Releases can only be made from the top of main`.** Your `HEAD` is not the latest commit of
`origin/main`. The message shows both commits:

```plaintext
Releases can only be made from the top of main (HEAD=312fd695a0e8...,
refs/remotes/origin/main=a52796c72115...)
```

Push your commits (or pull the latest ones) and try again. If `origin/main` is `missing`, run
`git fetch origin`.

**The release returns an empty string.** There is nothing to release: since the last version,
there are only commits that do not change the version, such as `docs` or `ci`.

**`403 Permission denied` while pushing.** The token has no write access to the repository.
Check its permissions (see [Create a token](#create-a-token)).

**The push is rejected because the branch is protected.** Allow the token owner to push to the
release branch in the branch protection settings.

## Related

- [Lint commits and branches](lint-commits.md)
- [Build and publish the package](build-and-publish.md)
- [Configure CI](configure-ci.md)
