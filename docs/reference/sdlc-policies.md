---
title: SDLC policies
---

The rules of the SDLC and what Shiryu does for each one.

- **Shiryu**: a command or generated file covers it.
- **Partial**: Shiryu covers part of it.
- **Team**: the team applies it. Shiryu does not.

## Quality stage

| Policy                         | Phase          | Coverage | What is missing             |
|--------------------------------|----------------|----------|-----------------------------|
| Quality and vulnerability gate | Implementation | Partial  | Require the checks to merge |
| Automated tests in CI          | Testing        | Shiryu   |                             |
| Approved technology stack      | Design         | Partial  | Review new dependencies     |
| Smoke tests                    | Deployment     | Partial  | Test your deployment        |

## Release, Publish and Deploy stages

| Policy                             | Stage            | Coverage | What is missing           |
|------------------------------------|------------------|----------|---------------------------|
| Version and changelog from commits | Release          | Shiryu   |                           |
| Releases run through CI/CD         | Release, Publish | Partial  | Keep the token only in CI |
| Publish from version tag           | Publish          | Shiryu   |                           |
| Deploy documentation with the code | Deploy           | Shiryu   |                           |

The Deploy stage deploys the documentation site. It does not deploy your application.

## Team policies

| Policy                                  | Phase          |
|-----------------------------------------|----------------|
| Testable acceptance criteria            | Requirements   |
| Product and engineering sign-off        | Requirements   |
| Peer-reviewed design specifications     | Design         |
| Threat model and rollback plan          | Design         |
| Code in approved repositories           | Implementation |
| Validation in a staging environment     | Testing        |
| No open high or critical bugs           | Testing        |
| Authors do not deploy their own changes | Deployment     |
| Central logs, metrics and audits        | Operations     |

## Commit messages

| Rule             | Value                  |
|------------------|------------------------|
| Format           | `type(scope): subject` |
| Subject length   | 10 to 72 characters    |
| Body line length | 72 characters          |
| Breaking change  | `type!: subject`       |

`linter lint-vcs` also checks author name and email.

Use standard types: `build`, `chore`, `ci`, `docs`, `feat`, `fix`, `perf`, `refactor`, `revert`,
`style` and `test`. Express other intents with a scope:

| Intent       | Message                                   |
|--------------|-------------------------------------------|
| Security fix | `fix(security): patch a token leak`       |
| Deprecation  | `feat(deprecation): deprecate old client` |
| Removal      | `refactor!: remove old client`            |

## Version changes

Versions are `MAJOR.MINOR.PATCH`, and tags are `vMAJOR.MINOR.PATCH`.

| Commit                    | Version change |
|---------------------------|----------------|
| `fix`, `perf`, `refactor` | Patch          |
| `feat`                    | Minor          |
| Breaking change           | Major          |
| Other types               | No release     |

## Code and documentation limits

| Rule                  | Value  |
|-----------------------|--------|
| Python line length    | 88     |
| Markdown line length  | 100    |
| Minimum test coverage | 90 %   |
| Docstring convention  | Google |
