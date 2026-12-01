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

Dagger helps reduce the duplication. Automation is written **once, as code**, and runs
**inside containers** managed by the Dagger engine. Local development and CI can invoke the same
workflow, reducing differences in how checks are defined. Results can still differ when inputs,
credentials, platforms, external services, or runtime versions differ.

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

The **Dagger engine** does the actual work. The first time you run a command that needs the
engine, the CLI starts it as a container on your container runtime (usually Docker) and talks to
it through an API. Workflow steps such as installing dependencies, running a linter, and building
a package run in containers created by the engine.

For installation instructions and the Dagger version used by Shiryu, see
[Install Dagger](../tutorials/install-dagger.md).

You can see which engine your CLI uses with `dagger version`:

```console
$ dagger version
Version:     v1.x.y
commit:      ...
dirty:       no
platform:    linux/amd64
runner-host: image://registry.dagger.io/engine:v1.x.y
```

The `runner-host` line shows the engine image that was started for you. The CLI and engine
versions can affect behavior, so use the version pinned by Shiryu's CI when working on a Shiryu
project. The installation tutorial shows where to find it.

### Modules and functions

A **module** is a package of automation code. A module exposes **functions**, and each function is
a typed operation such as "lint the code", "run the unit tests" or "run something useful for the
project". Modules can be written in Python, Go, TypeScript and other languages through Dagger SDKs.

Shiryu is a Dagger module written in Python. Inside Shiryu, a function looks like a regular Python
method with a decorator. This abbreviated extract of the type checker function is from
`src/shiryu/sdk/python/modules/checker.py`; imports and surrounding class context are omitted:

```python
@dagger.function(doc="Run type checks in the project of the provided source Directory.")
@dagger.check
async def check(
    self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
) -> None:
    ...
```

Dagger exposes module functions through its CLI, converting function names and arguments to kebab
case. The command depends on how the module is being used:

```bash
# Load a module for this call:
dagger api call --load-module=<module-source> <object> <function>

# Call a module already installed in the current workspace:
dagger api call <module-name> <object> <function>
```

For example, load Shiryu for one call or call its installed workspace module:

```bash
dagger api call \
    --load-module=https://github.com/fvonbergen/shiryu.git \
    python linter lint-code --help
dagger api call shiryu python linter lint-code --help
```

The `--help` output describes the function and its typed arguments. Functions can also return
objects whose functions can be called in the same chain.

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

From an empty directory, initialize a Python module:

```bash
dagger init --sdk=python
```

In the generated `main.py` entrypoint, replace the example object with the `Hello` class above.
From that module directory, Dagger exposes `greet` as a typed CLI function:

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
A module (such as Shiryu) reads your project from the workspace.

## Why Shiryu builds on Dagger

**One definition, multiple environments.** Shiryu defines each step (lint, test, build, release)
once as a Dagger function. The GitHub Actions and GitLab CI files that Shiryu generates call
those same functions that developers can run locally. Reusing the workflow reduces drift in its
definition, though inputs and execution environments may still differ.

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
