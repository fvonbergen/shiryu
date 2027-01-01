---
title: Why Conventional Commits
---

[Conventional Commits](https://www.conventionalcommits.org/) gives each message a type that both
people and tools can read.

```text
feat(parser): accept empty input
fix: close the file after reading
feat!: rename the public client class
```

## Reasons

- History is readable during review.
- The next version follows from the commits, not from a discussion.
- The changelog is produced from the same messages.

## Trade-off

Authors must write messages with care. `linter lint-vcs` catches bad ones early, and
`linter fix-vcs` suggests corrections. Neither can tell whether `fix:` is really a breaking change,
so review still matters.

The accepted format and what each type does to the version are in the [commit rules](../reference/sdlc-policies.md#commit-messages).
