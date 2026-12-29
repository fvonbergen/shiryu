---
title: Toolchain
---

The tools picked for each job, independently of the commands that run them. See
[Dagger commands](commands.md) for how to run them.

## Project decisions

Each choice links to the reason for it.

| Concern         | Choice                                                         |
|-----------------|----------------------------------------------------------------|
| Package manager | [uv](../explanation/uv.md)                                     |
| Commit messages | [Conventional Commits](../explanation/conventional-commits.md) |
| Versioning      | [Semantic Versioning](../explanation/semantic-versioning.md)   |
| Changelog       | [Keep a Changelog](https://keepachangelog.com/)                |
| Documentation   | [Diátaxis](../explanation/diataxis.md)                         |

## Tools

| Job                    | Tool                                                             |
|------------------------|------------------------------------------------------------------|
| Pipeline engine        | [Dagger][]                                                       |
| Dependencies           | [uv][]                                                           |
| Package build          | [uv_build][]                                                     |
| Lint and format        | [Ruff][]                                                         |
| Type check             | [ty][]                                                           |
| Tests                  | [pytest][], [pytest-asyncio][], [pytest-cov][], [pytest-xdist][] |
| Dependency audit       | [uv audit][] and the uv malware check                            |
| Image scan             | [Trivy][]                                                        |
| Markdown lint          | [PyMarkdown][]                                                   |
| Commit lint            | [commit-check][]                                                 |
| Versions and changelog | [Commitizen][]                                                   |
| Documentation site     | [Zensical][] and [mkdocstrings][]                                |
| Version control        | [Git][]                                                          |
| CI                     | [GitHub Actions][] and [GitLab CI][]                             |

## Tool versions

Shiryu pins the versions of the container image, uv and CI components. The versions of the Python
tools are locked in your project's `uv.lock`.

[Dagger]: https://docs.dagger.io/
[uv]: https://docs.astral.sh/uv/
[uv_build]: https://docs.astral.sh/uv/concepts/build-backend/
[Ruff]: https://docs.astral.sh/ruff/
[ty]: https://docs.astral.sh/ty/
[pytest]: https://docs.pytest.org/
[pytest-asyncio]: https://pytest-asyncio.readthedocs.io/
[pytest-cov]: https://pytest-cov.readthedocs.io/
[pytest-xdist]: https://pytest-xdist.readthedocs.io/
[uv audit]: https://docs.astral.sh/uv/reference/cli/#uv-audit
[Trivy]: https://trivy.dev/
[PyMarkdown]: https://pymarkdown.readthedocs.io/
[commit-check]: https://commit-check.com/
[Commitizen]: https://commitizen-tools.github.io/commitizen/
[Zensical]: https://zensical.org/
[mkdocstrings]: https://mkdocstrings.github.io/
[Git]: https://git-scm.com/
[GitHub Actions]: https://docs.github.com/actions
[GitLab CI]: https://docs.gitlab.com/ci/
