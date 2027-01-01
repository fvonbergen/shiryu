---
title: Why uv
---

Shiryu projects use [uv](https://docs.astral.sh/uv/) as their only package manager.

## Reasons

- **One tool** to resolve, install, run, build, publish and audit.
- **One lock file**: `uv run --locked`
[fails if `uv.lock` is out of date](https://docs.astral.sh/uv/concepts/projects/sync/).
- **[Dependency groups](https://docs.astral.sh/uv/concepts/projects/dependencies/#dependency-groups)**:
each module installs what it needs.
- **Security**: [`uv audit`](https://docs.astral.sh/uv/reference/cli/#uv-audit) and the
[malware check](https://docs.astral.sh/uv/reference/environment/#uv_malware_check) need no extra scanner.
- **Dagger**: Shiryu and the Dagger Python SDK both rely on `uv.lock`.

## Trade-off

Projects that use another package manager must move to uv first.
