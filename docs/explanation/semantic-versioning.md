---
title: Why Semantic Versioning
---

[Semantic Versioning](https://semver.org/) encodes compatibility in the version number: `MAJOR` for
breaking changes, `MINOR` for compatible features and `PATCH` for compatible fixes.

## Reasons

- Users can judge the risk of an upgrade from the number.
- Dependency ranges become meaningful.
- Together with Conventional Commits, the number can be calculated automatically.

## Before 1.0.0

[Major version zero](https://semver.org/#spec-item-4) means the public interface is not stable yet.
Features and fixes keep the project at `0.y.z`. The first breaking change releases `1.0.0`
automatically.

The [version changes table](../reference/sdlc-policies.md#version-changes) shows what each commit
type does.
