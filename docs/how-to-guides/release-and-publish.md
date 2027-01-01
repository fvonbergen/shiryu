---
title: Release and publish
---

Use this guide to release a new version and publish the package.

## Prerequisites

- The commit you release is the head of `origin/main`, and it passed the Quality stage.
- [CI is set up](set-up-ci.md), or you have the tokens to run the commands yourself.
- To turn off Dagger's messages and telemetry: `export DAGGER_NO_NAG=1 DO_NOT_TRACK=1`

## Preview the release

```bash
dagger call shiryu releaser dry-run
```

Check the next version. See [how commits change the version](../reference/sdlc-policies.md#version-changes).

## Release

Start the release by hand. In GitHub Actions, run the `release` workflow on `main`. In GitLab, run
the manual `release Releaser release` job on `main`.

The release updates the version and `CHANGELOG.md`, commits, tags, pushes and creates the release
page. If no commit requires a new version, it does nothing.

To release from your workstation instead:

```bash
export AUTH_TOKEN=<auth_token>
dagger call shiryu releaser release --auth-token=env://AUTH_TOKEN
```

The command pushes the release itself. Update your local clone afterwards:

```bash
git pull --tags
```

## If the release page is missing

If the push succeeds and the release page fails, run the release again. When there is nothing new to
release, it creates the missing page of the latest version tag.

In GitLab, the pipeline of the `bump:` commit has no release job. Run the release from your
workstation, or from a later pipeline on `main`.

## Publish

The generated pipelines publish the package when a version tag is pushed.
The publish job also keeps the published files as an artifact that you can download.

To publish by hand, check out the version tag first:

```bash
git checkout <version_tag>
export REPOSITORY_URL=<repository_url>
export REPOSITORY_TOKEN=<repository_token>
dagger call shiryu builder publish                                              \
  --repository-url=${REPOSITORY_URL} --repository-token=env://REPOSITORY_TOKEN
```

If your package repository needs a user name, export `REPOSITORY_USER` and add `--repository-user=env://REPOSITORY_USER`.

## Verify

Confirm that the new tag, the release page and the package version are visible.
