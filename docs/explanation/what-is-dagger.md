---
title: What is Dagger?
---

Shiryu is built on top of [Dagger](https://dagger.io/). You do not need to be a Dagger expert to
use Shiryu, but knowing a handful of Dagger concepts makes everything else in this documentation
easier to follow. This page explains those concepts and why they matter.

## The problem Dagger solves

Most projects describe their automation twice:

- once for developers, as shell scripts, `Makefile` targets or README instructions;
- once for CI, as YAML files that only run on GitHub Actions or GitLab CI.

The two versions drift apart. A check that passes on your laptop fails in CI because of a different
tool version, a missing system package or an environment variable nobody documented. Debugging it
means pushing commits and waiting for the pipeline.

Dagger removes the duplication. Automation is written **once, as code**, and it always runs
**inside containers** managed by the Dagger engine. Your laptop and the CI runner execute exactly
the same steps, with the same images and the same tool versions, so a green run locally means a
green run in CI.

## How Dagger works

```plaintext
 ┌──────────────┐   API calls    ┌──────────────────────────────────────────┐
 │  dagger CLI  │ ─────────────▶ │              Dagger engine               │
 │ (your shell  │                │  (runs as a container on Docker/Podman)  │
 │  or CI job)  │ ◀───────────── │                                          │
 └──────────────┘   results      │  ┌────────────┐  ┌────────────┐          │
                                 │  │ container  │  │ container  │  ...     │
        loads                    │  │ ruff check │  │ pytest     │          │
          │                      │  └────────────┘  └────────────┘          │
          ▼                      │          shared build cache              │
 ┌──────────────┐                └──────────────────────────────────────────┘
 │ Dagger module│
 │  (e.g.       │
 │   Shiryu)    │
 └──────────────┘
```

### The engine

The **Dagger engine** does the actual work. The first time you run a `dagger` command, the CLI
starts the engine as a container on your container runtime (usually Docker) and talks to it
through an API. Every step of a workflow (installing dependencies, running a linter, building a
package) runs in a container created by the engine.

To install dagger CLI you should run:

```console
 curl -fsSL https://dl.dagger.io/dagger/install.sh | DAGGER_VERSION=1.x.y-beta.z BIN_DIR=$HOME/.local/bin sh
```

You can see which engine your CLI uses with `dagger version`:

```console
$ dagger version
Version:     v1.x.y
commit:      ...
dirty:       no
platform:    linux/amd64
runner-host: image://registry.dagger.io/engine:v1.x.y
```

The `runner-host` line shows the engine image that was started for you. Use the same Dagger
version that Shiryu uses in its CI pipelines; you can find it in the `version` input of the
generated GitHub actions, as shown in [What is Shiryu?](what-is-shiryu.md#local-runs-mirror-ci).

### Modules and functions

A **module** is a package of automation code. A module exposes **functions**, and each function is
a typed operation such as "lint the code", "run the unit tests" or "run something useful for the
project". Modules can be written in Python, Go, TypeScript and other languages through Dagger SDKs.

Shiryu is a Dagger module written in Python. Inside Shiryu, a function looks like a regular Python
method with a decorator. This is the real definition of the type checker function, from
`src/shiryu/sdk/python/modules/checker.py`:

```python
@dagger.function(doc="Run type checks in the project of the provided source Directory.")
@dagger.check
async def check(
    self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
) -> None:
    ...
```

Dagger turns that method into a command you can call from the CLI. Function names and arguments
are converted to kebab case. The general shape is:

```console
$ dagger api call <module> <object> <function>
```

A module's documentation and typed arguments become the command's help text:

```console
$ dagger api call <module> <object> <function> --help
```

Functions can return other objects, so calls are chained by writing one function after another.
For example, `object` can return a module object and `function` can run one operation on it.

#### Minimal CLI example

Dagger exposes core containers directly. The following command starts an Alpine container, runs
`echo hello` inside it, and prints the standard output:

```console
$ dagger -m core api call container \
    from --address=alpine:3.20 \
    with-exec --args=echo,hello \
    stdout
hello
```

Each function builds on the result of the previous one:

- `container` creates a container.
- `from` selects the Alpine image.
- `with-exec` adds the command to run.
- `stdout` returns the command's output.

#### Minimal module example

A small Dagger module can define the same operation in Python:

```python
import dagger


@dagger.object_type
class Hello:
    @dagger.function
    async def greet(self) -> str:
        return await (
            dagger.container()
            .from_("alpine:3.20")
            .with_exec(["echo", "hello"])
            .stdout()
        )
```

Initialize a Python module with:

```console
$ dagger init --sdk=python
```

Dagger then exposes `greet` as a typed CLI function that can be inspected and called:

```console
$ dagger call hello greet
hello
```

### Caching

The engine caches every step. When you run the same function twice and its inputs did not change,
the engine reuses the previous result instead of executing it again. Shiryu also uses **cache
volumes** to keep package manager and scanner caches (for example, the `uv` cache and the Trivy
vulnerability database) between runs. The first run of a function is slow; the following runs are
much faster.

### The workspace

When you run a `dagger` command inside a project, that project directory is the **workspace**.
Modules (e.g. Shiryu) reads your project from the workspace.


## Why Shiryu builds on Dagger

**One definition, every environment.** Shiryu defines each step (lint, test, build, release) once
as a Dagger function. The GitHub Actions and GitLab CI files that Shiryu generates are thin
wrappers that call those same functions, so local runs and CI runs cannot drift apart.

**Isolation over convenience.** Every step runs in a container instead of your local Python
environment. The cost is a slower first run, while images and caches are downloaded. The benefit
is that results do not depend on what happens to be installed on your machine or on the CI runner.

**Typed interfaces over shell scripts.** Because functions have typed arguments and documented
flags, `--help` always tells you what a step accepts, and wrong arguments fail before anything
runs.

## Further reading

- [What is Shiryu?](what-is-shiryu.md)
- [Dagger documentation](https://docs.dagger.io/)
- [Dagger Python SDK reference](https://dagger-io.readthedocs.io/)
