---
title: Build and publish the package
---

This guide shows how to build your Python package, test that it installs, and publish it to a
package index such as [PyPI](https://pypi.org/).

The `builder` module packages the project with [Hatch](https://hatch.pypa.io/). It has three
functions:

| Function  | What it does                                                        | Changes files |
|-----------|---------------------------------------------------------------------|---------------|
| `build`   | Builds the wheel and the source archive.                            | Yes, `dist/`  |
| `test`    | Installs the built package in a clean environment, then removes it. | No (check)    |
| `publish` | Builds the package and uploads it to a package index.               | No            |

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.

## Build the package

`build` returns a Changeset with the built files. Preview which files it creates:

```bash
dagger -s api call shiryu python builder build added-paths
```

```plaintext
dist/
dist/linux/
dist/linux/amd64/
dist/linux/amd64/hello_shiryu-0.0.0-py3-none-any.whl
dist/linux/amd64/hello_shiryu-0.0.0.tar.gz
```

Then apply it to write them to your project (answer `y`, or add `-y` after `api call`):

```bash
dagger api call shiryu python builder build
```

You get two files in `dist/<platform>/`:

- a **wheel** (`.whl`), the format `pip` installs;
- a **source archive** (`.tar.gz`), with the source code.

The version in the file names comes from `version` in `pyproject.toml`. To change it, release a
new version as described in [Release a new version](release.md); do not edit it by hand.

The files are placed in `dist/<platform>/`, so builds for different platforms do not mix. The
`--platform` argument selects the target platform; if omitted, Shiryu uses `linux/amd64`.

## Test that the package installs

```bash
dagger check "dag://?check=shiryu/python/builder/test"
```

This check builds the package, creates an empty virtual environment, installs the wheel with
its dependencies and uninstalls it. It catches problems that unit tests do not see, such as
files missing from the package or broken dependency specifications. It does not write anything
to your project.

## Publish the package

`publish` builds the package again from scratch and uploads it with `hatch publish`. It needs:

| Argument                | Example                           | Meaning                          |
|-------------------------|-----------------------------------|----------------------------------|
| `--repository-url`      | `https://upload.pypi.org/legacy/` | Upload URL of the package index. |
| `--repository-user`     | `my-user`                         | User name for the index.         |
| `--repository-password` | `env://PYPI_TOKEN`                | Password or token, as a secret.  |

### Pass the token as a secret

`--repository-password` is a Dagger **secret**: you do not pass the value itself, but where to
read it from. Dagger keeps it out of logs and caches. The most common source is an environment
variable, written as `env://<NAME>`:

```bash
export PYPI_TOKEN="pypi-AgEIcHlwaS5vcmc..."
```

Do not write tokens in files that you commit. If you type the `export` in a terminal, the token
stays in your shell history; prefer reading it from a password manager.

### Upload

```bash
dagger api call shiryu python builder publish \
  --repository-url=https://upload.pypi.org/legacy/ \
  --repository-user=my-user \
  --repository-password=env://PYPI_TOKEN
```

A package index never accepts the same version twice. Publish once per release, from the
release tag.

## Publish from CI

The generated pipelines publish automatically when a version tag (such as `v0.2.0`) is pushed,
which is what [`releaser release`](release.md) does. They read three secrets, which you create
in your repository settings:

| Secret                | Value                                                     |
|-----------------------|-----------------------------------------------------------|
| `REPOSITORY_URL`      | Upload URL, for example `https://upload.pypi.org/legacy/` |
| `REPOSITORY_USER`     | User name, for example `my-user`                          |
| `REPOSITORY_PASSWORD` | The token                                                 |

See [Configure CI](configure-ci.md) for where to create them in GitHub and GitLab.

## Related

- [Release a new version](release.md)
