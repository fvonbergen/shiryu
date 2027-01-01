---
title: Home
---

Shiryu is a [Dagger](https://dagger.io/) module that standardizes Python project setup and software
development life cycle (SDLC) workflows. It generates project files and provides containerized
commands that run identically locally and in GitHub Actions or GitLab CI.

## Development life cycle

Shiryu is organized around a common six-phase SDLC model: requirements, design, implementation,
testing, deployment and operations. It automates some phases and leaves others to the team.

The automated part runs as four stages:

| Stage   | What happens                                                   | When it runs          |
|---------|----------------------------------------------------------------|-----------------------|
| Quality | Checks the code, documentation, commits, dependencies, package | PR/MR, push to `main` |
| Release | Sets the version, updates the changelog and creates the tag    | Manually              |
| Publish | Publishes the package                                          | Version tag           |
| Deploy  | Deploys the documentation site                                 | `main` or a tag       |

- [The SDLC behind Shiryu](explanation/sdlc.md): the phases and the problems they address.
- [SDLC policies](reference/sdlc-policies.md): the rules and what Shiryu covers.

## Project standards

Every Shiryu project follows these standards:

- [uv](explanation/uv.md): for package management.
- [Conventional Commits](explanation/conventional-commits.md): for commit messages.
- [Semantic Versioning](explanation/semantic-versioning.md): for version numbers.
- [Diátaxis](explanation/diataxis.md): for documentation.

## Get started

- [Tutorials](tutorials/index.md): create your first Shiryu project.
- [How-to guides](how-to-guides/index.md): complete a specific task.
- [Reference](reference/index.md): look up a command or a rule.
- [Explanation](explanation/index.md): understand why Shiryu works this way.
