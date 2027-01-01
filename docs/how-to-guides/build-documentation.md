---
title: Build and preview documentation
---

Use this guide to preview, extend and export the documentation site.

## Prerequisites

- A project with `zensical.toml` and a `docs/` directory.
- To turn off Dagger's messages and telemetry: `export DAGGER_NO_NAG=1 DO_NOT_TRACK=1`

## Preview

```bash
dagger call shiryu documenter serve up
```

Open `http://localhost:8000`. To see new changes, stop the command and run it again.

## Add a page

1. Decide which [kind of page](../explanation/diataxis.md) you are writing.
2. Create the Markdown file in the directory for that kind.

You don't need to edit `nav` in `zensical.toml`: each Diátaxis section includes every Markdown file
in its directory, and the API reference is generated from your docstrings.

## Verify

```bash
dagger call shiryu linter lint-documentation
dagger call shiryu documenter test
```

## Export the site

```bash
dagger call shiryu documenter build export --path=./site
```

The Deploy stage builds and deploys the site for you, so you only need this to host it yourself.
