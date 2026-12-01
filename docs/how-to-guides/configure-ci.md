---
title: Configure CI
---

This guide shows how to get the CI pipelines that Shiryu generates running on GitHub Actions and
GitLab CI: which secrets to create, what to check in the generated files, and how to tell that
everything works.

The pipelines call the same Shiryu functions that you can run locally. Reusing the same
functions reduces workflow drift, but results can still differ if inputs, credentials, platforms,
or external services differ.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- The project pushed to a repository on GitHub, on GitLab, or on both.
- Permission to change the settings of that repository (to create secrets).

## What Shiryu generates

`init` writes the CI files for the hosts listed in `--scm`. The default is `GITLAB` only. To get
both, run:

```bash
dagger api call shiryu python init --is-update --scm=GITHUB,GITLAB
```

`--is-update` overwrites every file that Shiryu manages. Commit your work first and review the
result with `git diff`. See [Update a project to a new Shiryu version](update-project.md).

The files are:

On GitHub:

- `.github/workflows/*.yml`: one workflow per stage.
- `.github/actions/<module>_<function>/action.yml`: one action per Shiryu function.

On GitLab:

- `.gitlab-ci.yml`: lists the stages and includes the other files.
- `.gitlab/stages/*.yml`: the jobs of each stage.
- `.gitlab/jobs/.<module>_<function>.yml`: one job template per Shiryu function.
- `.gitlab/jobs/.dagger.yml`: installs Dagger; every job uses it.

Both hosts get the same four stages:

| Stage     | When it runs                        | What it runs                    |
|-----------|-------------------------------------|---------------------------------|
| `quality` | Every push                          | Every check, one job each       |
| `release` | Only when you start it, from `main` | `releaser release`              |
| `publish` | A version tag (`v1.2.3`) is pushed  | `builder publish`               |
| `deploy`  | A push to `main` or a version tag   | `documenter document` and Pages |

The `quality` stage runs one job for each of these functions: `linter lint-code`,
`linter lint-documentation`, `linter lint-vcs`, `checker check`, `tester unit`, `auditor audit`,
`builder test` and `documenter document`. Only functions marked as checks are included in
`dagger check`; the unit-test and documentation jobs are run separately by CI.

Each job installs Dagger, loads Shiryu from its repository and calls one function, for example:

```plaintext
dagger --load-module=gitlab.com/fvonbergen1/shiryu@${SHIRYU_VERSION} \
  api call ${SDK_LANGUAGE} tester unit --platform="${PLATFORM}"
```

## Step 1: check the versions in the generated files

The CI files pin two versions. Check both before your first push:

| Value          | GitHub                          | GitLab                              |
|----------------|---------------------------------|-------------------------------------|
| Shiryu version | `shiryu_version` in workflows   | `SHIRYU_VERSION` in `.gitlab/jobs/` |
| Dagger version | `version` in `.github/actions/` | `DAGGER_VERSION` in `.dagger.yml`   |

The Shiryu version is a branch or tag of the Shiryu repository.

List them with:

```bash
grep -rhoE '(shiryu_version|SHIRYU_VERSION): "[^"]*"' .github .gitlab \
  | sort | uniq -c
grep -rhoE '(version: |DAGGER_VERSION=)"?v?[0-9][^" ]*' .github .gitlab \
  | sort | uniq -c
```

## Step 2: create the secrets

The pipelines read these secrets. None of them is written in the files you commit.

| Secret                | Used by   | Value                                                  |
|-----------------------|-----------|--------------------------------------------------------|
| `DAGGER_CLOUD_TOKEN`  | Every job | Token of your Dagger Cloud organization.               |
| `AUTH_TOKEN`          | `release` | Token that can push to the repository.                 |
| `REPOSITORY_URL`      | `publish` | Upload URL, such as `https://upload.pypi.org/legacy/`. |
| `REPOSITORY_USER`     | `publish` | User name for the package index.                       |
| `REPOSITORY_PASSWORD` | `publish` | Token of the package index.                            |

How to create `AUTH_TOKEN` is explained in [Release a new version](release.md#create-a-token),
and the package index token in [Build and publish the package](build-and-publish.md).

You only need the secrets of the stages you use. If you never release from CI, skip
`AUTH_TOKEN`; if you do not publish the package, skip the three `REPOSITORY_*` secrets.

`DAGGER_CLOUD_TOKEN` sends a trace of every run to [Dagger Cloud](https://dagger.cloud/), where
you can see each step, its logs and its timing. Get it in Dagger Cloud, under your organization's
settings.

### On GitHub

1. Open **Settings > Secrets and variables > Actions** in your repository.
2. Click **New repository secret**.
3. Enter the name (for example `DAGGER_CLOUD_TOKEN`) and the value, and click **Add secret**.
4. Repeat for each secret.

With the [GitHub CLI](https://cli.github.com/) you can do the same from the terminal. It asks for
the value, so it does not end up in your shell history:

```bash
gh secret set DAGGER_CLOUD_TOKEN
```

### On GitLab

1. Open **Settings > CI/CD > Variables** in your project.
2. Click **Add variable**.
3. Enter the key (for example `DAGGER_CLOUD_TOKEN`) and the value.
4. Set **Visibility** to **Masked** for tokens, so they never appear in job logs.
5. Click **Add variable**, and repeat for each secret.

If you also select **Protect variable**, the variable is only available on protected branches and
tags. `main` is protected by default, but tags are not: the `publish` stage runs on a tag, so
protect your version tags too, in **Settings > Repository > Protected tags**, with the pattern
`v*`.

## Step 3: enable Pages

The `deploy` stage publishes the documentation. On GitHub, enable it once in **Settings > Pages**
by choosing **GitHub Actions** as the source. On GitLab nothing is needed. See
[Build and publish the documentation](build-documentation.md#publish-the-site).

## Step 4: push and check the result

Push any commit:

```bash
git push
```

**GitHub.** Open the **Actions** tab. A `quality` run starts with one job per check. Click a job to
see its log.

**GitLab.** Open **Build > Pipelines**. The pipeline has a `quality` stage with one job per check,
and a `release` stage with a manual job that does not run on its own.

When all the jobs of `quality` are green, CI is configured. The `release`, `publish` and `deploy`
stages run later, as described in [Release a new version](release.md).

## Requirements of the runners

The jobs need a runner that can start containers:

- **GitHub.** The `ubuntu-latest` runners already have Docker. The workflows use them.
- **GitLab.** The jobs use Docker-in-Docker (the `docker:dind` service), which needs a runner in
  privileged mode. The shared runners of GitLab.com support it. If you use your own runners,
  enable `privileged = true` in their configuration.

## Troubleshooting

**Every job fails while installing Dagger.** The Dagger version is not valid. See Step 1.

**Every job fails while loading the module.** The Shiryu version is `undefined`, or that branch or
tag does not exist. See Step 1.

**`lint-vcs` fails in CI but not locally.** Your commits do not follow Conventional Commits. See
[Lint commits and branches](lint-commits.md).

**`publish` fails with an authentication error.** Check the three `REPOSITORY_*` secrets. On
GitLab, if they are protected, check that your version tags are protected too.

**`release` fails with `403`.** `AUTH_TOKEN` cannot push to the repository. See
[Release a new version](release.md#create-a-token).

**A job behaves differently from your computer.** CI uses `linux/amd64`. To compare behavior on
the same container platform, run the function locally with `--platform=linux/amd64`. Other
differences, such as inputs, credentials, or external services, can still affect the result.

## Related

- [Run the project checks](run-checks.md)
- [Release a new version](release.md)
- [Build and publish the package](build-and-publish.md)
- [Update a project to a new Shiryu version](update-project.md)
