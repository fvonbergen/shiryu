---
title: Set up CI
---

Use this guide to run the Quality, Release, Publish and Deploy stages in GitHub Actions or GitLab CI.

## Prerequisites

- A project that already uses Shiryu.
- A package repository and a token for it, to publish your package.
- A Dagger Cloud token, only if you want Dagger Cloud traces.

## GitHub Actions

1. Generate the workflows, if your project does not have them yet:

   ```bash
   DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger generate
   ```

2. Add these repository secrets:

   | Secret               | Value                                         | Used by |
   |----------------------|-----------------------------------------------|---------|
   | `AUTH_TOKEN`         | Token with write access to repository context | Release |
   | `REPOSITORY_URL`     | Upload URL of your package repository         | Publish |
   | `REPOSITORY_TOKEN`   | Token for your package repository             | Publish |
   | `DAGGER_CLOUD_TOKEN` | Optional Dagger Cloud Token                   | All     |

3. In the Pages settings, set the source to **GitHub Actions**.
4. In the `github-pages` environment, allow deployments from tags that match `v*`.
5. Commit and push.

!!! warning
   For `AUTH_TOKEN`, use a personal access token or a GitHub app token. A release made with the
built-in `GITHUB_TOKEN` does not start the publish and Deploy stages.

## GitLab CI

1. Generate the pipeline, if your project does not have it yet:

   ```bash
   DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
     call                                \
       shiryu                            \
         generate                        \
           --scm=gitlab                  \
           changeset
   ```

2. Add these CI/CD variables, and mask the tokens:

   | Secret               | Value                                 | Used by |
   |----------------------|---------------------------------------|---------|
   | `AUTH_TOKEN`         | Access token with the `api` scope     | Release |
   | `REPOSITORY_URL`     | Upload URL of your package repository | Publish |
   | `REPOSITORY_TOKEN`   | Token for your package repository     | Publish |
   | `DAGGER_CLOUD_TOKEN` | Optional Dagger Cloud Token           | All     |

3. If you protect the variables, also protect the `v*` tags. Otherwise the Publish stage cannot
read them.
4. Use a runner that allows privileged containers, because the jobs use Docker-in-Docker.
5. Commit and push
