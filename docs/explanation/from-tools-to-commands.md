---
title: From tools to Dagger commands
---

The [toolchain](../reference/toolchain.md) says which tools do each job. Dagger commands say how
they run. Keeping the two apart means a tool can change while the command stays the same.

## Stages, commands and tools

| Stage   | Command                     | Tools behind it        |
|---------|-----------------------------|------------------------|
| Quality | `linter lint-code`          | Ruff                   |
| Quality | `linter lint-documentation` | PyMarkdown             |
| Quality | `linter lint-vcs`           | commit-check           |
| Quality | `checker check`             | ty                     |
| Quality | `tester unit-report`        | pytest                 |
| Quality | `auditor audit`             | uv audit               |
| Quality | `builder test`              | uv                     |
| Quality | `documenter test`           | Zensical, mkdocstrings |
| Release | `releaser release`          | Commitizen, Git        |
| Publish | `builder publish`           | uv                     |
| Deploy  | `documenter build`          | Zensical, mkdocstrings |

`generate` belongs to no stage. It creates the project layout, the tool configuration and the CI
files that run the stages.

## What a command does

```mermaid
flowchart TD
  A[Dagger call] --> B[Pinned Debian image]
  B --> C[Trivy scan]
  C --> D[Pinned uv]
  D --> E[Project files]
  E --> F["Locked uv run"]
  F --> G[Result: pass, report, files or release]
```

1. Dagger starts from a Debian image pinned by digest.
2. Trivy scans its OS packages and stops on a critical vulnerability.
3. Shiryu installs a pinned version of uv.
4. It copies your project in. Code and documentation linting, type check, tests and audit leave out
   `.git/`.
5. uv runs the tool from the module's dependency group, using only `uv.lock`.

## From commit to release

```mermaid
flowchart LR
  A[Conventional commit] --> B[lint-vcs] --> C[releaser release]
  C --> D[SemVer tag and changelog]
  D --> E[Builder publish]
  D --> F[Documenter build]
```

The commit type decides the next version, the version becomes a tag, and the tag starts the Publish
and Deploy stages. This is why commit messages are checked like code.

## One command, two places

The generated GitHub and GitLab jobs call the same Dagger functions you call locally. The CI files
hold triggers and secrets, not build logic.

## Trade-offs

- You need Docker or Podman, and the first run is slow while caches fill.
- Projects accept the Shiryu layout and tools. That removes choice and also removes drift.
