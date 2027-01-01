# Shiryu

Shiryu is a [Dagger](https://dagger.io/) module that standardizes Python project setup and software
development life cycle (SDLC) workflows. Its commands run the same on your machine and in GitHub
Actions or GitLab CI.

- Documentation: [GitHub Pages](https://fvonbergen.github.io/shiryu) or [GitLab Pages](https://shiryu-1fe986.gitlab.io/)
- Source code: [GitHub](https://github.com/fvonbergen/shiryu) or [GitLab](https://gitlab.com/fvonbergen1/shiryu)

## Prerequisites

- A Git repository.
- The [Dagger CLI](https://docs.dagger.io/install/) `v1.0.0` and Docker or Podman.
- `uv` as the package manager of the project.
- To turn off Dagger's messages and telemetry: `export DAGGER_NO_NAG=1 DO_NOT_TRACK=1`

## Quick start

```bash
dagger module install https://github.com/fvonbergen/shiryu.git
dagger generate
dagger check
```

`generate` creates GitHub Actions workflows. For GitLab CI, and for the warnings of the first run,
see [Add Shiryu to a project](https://fvonbergen.github.io/shiryu/how-to-guides/add-shiryu/).

## Update

```bash
dagger module update shiryu
dagger generate
```

Your changes are kept. Commit `.shiryu.lock`, which makes this possible.
