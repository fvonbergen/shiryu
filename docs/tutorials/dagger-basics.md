---
title: Dagger basics
---

In this tutorial you run your first commands with Dagger and then use Dagger to explore Shiryu.
You do not need a project yet: everything happens in an empty folder, and nothing on your
computer is modified.

By the end you will know how to:

- run a program inside a container with a single `dagger` command;
- read Dagger's progress output and notice when a step comes from the cache;
- load Shiryu and find every command it offers, using only `--help`;
- preview the changes a Shiryu command would make, without applying them.

## Before you start

You need Dagger installed and working. If `dagger version` does not print a version yet, follow
the [Install Dagger how-to guide](../how-to-guides/install-dagger.md) first.

It also helps to set the two environment variables from the installation guide, so the output is
shorter:

```bash
export DO_NOT_TRACK=1 DAGGER_NO_NAG=1
```

## Step 1: create a playground folder

Dagger always works on a **workspace**: the folder you are in when you run a command. Create an
empty folder to play in, and move into it:

```bash
mkdir -p ~/dagger-playground
cd ~/dagger-playground
```

`cd` (*change directory*) moves your terminal into that folder. Every command in this tutorial
runs from here.

## Step 2: run a command inside a container

Run this:

```bash
dagger -m core api call container \
    from --address=alpine:3.20 \
    with-exec --args=echo,hello \
    stdout
```

When it finishes, the last line printed is:

```plaintext
hello
```

That single line came from a Linux container that Dagger created, used and threw away. Read the
command as a chain of steps, from left to right:

| Piece                         | What it does                                                   |
|-------------------------------|----------------------------------------------------------------|
| `dagger`                      | The Dagger CLI you installed.                                  |
| `-m core`                     | Use Dagger's built-in functions, not a module.                 |
| `api call`                    | Call one or more functions, one after another.                 |
| `container`                   | Create an empty container.                                     |
| `from --address=alpine:3.20`  | Start it from the `alpine:3.20` image, a tiny Linux system.    |
| `with-exec --args=echo,hello` | Run `echo hello` inside it. Arguments are separated by commas. |
| `stdout`                      | Return what the command printed.                               |

Each function receives the result of the previous one. This is the core idea of Dagger: you
build a pipeline by chaining small, typed steps.

## Step 3: run a program you do not have installed

Containers let you use any tool without installing it. Ask a Python image for its version:

```bash
dagger -m core api call container \
    from --address=python:3.13-alpine \
    with-exec --args=python,--version \
    stdout
```

Above the result, Dagger shows what it did. The first time, the end of the output looks like
this (times will differ):

```plaintext
✔ .from(address: "python:3.13-alpine"): Container! 6.5s
  ✔ transfers: 1 pull, 1 unpack 3.6s
✔ withExec python --version 0.0s ⋯ waited 3.6s on Container.from
✔ .stdout: String! 0.0s ⋯ waited 3.6s on Container.from

Python 3.13.18
```

- Each line starting with `✔` is one step of the chain, with the time it took.
- `transfers: 1 pull, 1 unpack` means Dagger downloaded the Python image.

Your computer still does not have that Python. It only existed inside the container.

### See the cache in action

Run **exactly the same command** again. This time, the line for `withExec` ends differently:
`withExec python --version 0.0s CACHED`.

`CACHED` means Dagger did not run the step again: its inputs (the image and the command) had
not changed, so it reused the previous result. Dagger caches every step this way. That is why
the first run of anything is slow and the next runs are fast.

## Step 4: control how much Dagger prints

By default Dagger shows an interactive progress view while it works. Two options change that:

- `-s` (*silent*) prints only the result. Useful when you just want the answer:

    ```bash
    dagger -s -m core api call container \
        from --address=alpine:3.20 \
        with-exec --args=echo,hello \
        stdout
    ```

    ```plaintext
    hello
    ```

- `--progress=plain` prints every step as plain text lines. It is very verbose, but it is what
  you want when something fails and you need to read all the logs, or when you save the output
  to a file. Shiryu's README uses it in its examples.

Options like `-s` and `--progress` go right after `dagger`, before `api call`.

## Optional: define a Dagger function

The previous command used Dagger's built-in `container` function. You can also define functions
in your own module. Create a separate folder so the playground stays available for the next steps:

```bash
mkdir -p ~/dagger-playground/hello-module
cd ~/dagger-playground/hello-module
dagger init --sdk=python
```

In the generated `main.py`, replace the example object with this `Hello` object:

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

Call the function from the module folder:

```bash
dagger call hello greet
```

```plaintext
hello
```

The `@dagger.function` method is exposed as a Dagger function. Its return value comes from the
container command. Return to the playground folder before continuing:

```bash
cd ~/dagger-playground
```

## Step 5: load Shiryu

So far you used Dagger's built-in functions (`-m core`). Now load **Shiryu**, a Dagger module, and
use its functions instead.

Modules are loaded with `--load-module` (or `-m`), followed by where the module lives. To avoid typing
the full address every time, save it in a variable:

```bash
export SHIRYU=https://github.com/fvonbergen/shiryu.git@feat/add-python-sdk
```

The part after `@` selects a branch or tag of the repository. Use the same one that the CI files
generated by Shiryu use (`shiryu_version` in GitHub, `SHIRYU_VERSION` in GitLab). At the time of
writing that is `feat/add-python-sdk`.

Ask Shiryu's Python SDK what it offers:

```bash
dagger api call --load-module=$SHIRYU python --help
```

The first time takes a minute, because Dagger downloads and builds the module. The output is:

```plaintext
USAGE
  dagger api call python <function>

AVAILABLE COMMANDS
  auditor      Python SDK Security Auditor.
  builder      Python SDK builder.
  checker      Python SDK checker.
  documenter   Python SDK documenter.
  init         Returns a changeset to initialize a project with the SDK module
               directory.
  jupyter      Python SDK jupyter.
  linter       Python SDK linter.
  releaser     Python SDK Releaser.
  tester       Python SDK tester.
```

Each entry is a Shiryu **module**: a group of related functions. `$SHIRYU` is replaced by the
address you saved, so the command really is `--load-module=https://github.com/...`.

## Step 6: explore with `--help`

You never need to memorize Shiryu's commands. Add `--help` at any level of the chain to see what
comes next. Look inside the `linter` module:

```bash
dagger api call --load-module=$SHIRYU python linter --help
```

```plaintext
Python SDK linter.

USAGE
  dagger api call python linter <function>

AVAILABLE COMMANDS
  fix-code             Run linter fixes in the project code of the provided
                       source Directory.
  fix-documentation    Run linter fixes in the project documentation of the
                       provided source Directory.
  init                 Returns a changeset to initialize a project with the SDK
                       module directory.
  lint-code            Run linter analysis in the project code of the provided
                       source Directory.
  lint-documentation   Run linter analysis in the project documentation of the
                       provided source Directory.
  lint-vcs             Run linter analysis in the project VCS of the provided
                       source Directory.
```

Now look at one function, `lint-code`:

```bash
dagger api call --load-module=$SHIRYU python linter lint-code --help
```

```plaintext
Run linter analysis in the project code of the provided source Directory.

USAGE
  dagger api call python linter lint-code [arguments] <function>

AVAILABLE COMMANDS
  assertion   The assertion that is false when this check fails.
  error       Run the check and return its failure, if any.
  pass        Run the check and return whether it passes.
  report      An optional report produced by the check.
  sync        Run the check and retain its result.

ARGUMENTS
      --platform Platform   Platform config OS and architecture in a
                            Container (default linux/amd64)
```

Two sections matter here:

- **ARGUMENTS** lists the flags the function accepts, with their type and default value. Here
  there is only `--platform`, which you can almost always leave alone.
- **AVAILABLE COMMANDS** lists what you can chain *after* the function. `lint-code` is a
  **check**: it verifies your project without changing it. Dagger adds `pass`, `error` and the
  others to every check. You will normally not call them yourself; in the next tutorial you will
  run all the checks at once with `dagger check`.

## Step 7: preview changes with a Changeset

Some Shiryu functions do not just verify your project: they *change* it. `init`, for example,
creates all the files of a new project. Look at its help:

```bash
dagger api call --load-module=$SHIRYU python init --help
```

```plaintext
Returns a changeset to initialize a project with the SDK module directory.

USAGE
  dagger api call python init [arguments] <function>

AVAILABLE COMMANDS
  added-paths      Files and directories that were added in the newer
                   directory.
  ...
  as-patch         Return a Git-compatible patch of the changes
  ...
  diff-stats       Structured per-path diff statistics (kind and line counts)
                   for this changeset.
  ...

ARGUMENTS
      --override             Whether to override project directory files or not
      --platform Platform     Platform config OS and architecture in a
                              Container (default linux/amd64)
      --project-name string   Project name
      --scm []GITHUB,GITLAB   Project Source Code Management (SCM) list
                              to be targeted or configured (default [GITLAB])
```

*(Some commands were left out with `...`.)*

`init` returns a **Changeset**: a description of the changes, not the changes themselves.
Nothing is written to your folder until you say so. The commands listed under AVAILABLE
COMMANDS let you inspect it first. Ask which files `init` would add to your playground:

```bash
dagger -s api call --load-module=$SHIRYU python init added-paths
```

The output is a long list of paths. A part of it:

```plaintext
.coveragerc
.cz.toml
.gitignore
.gitlab-ci.yml
.gitlab/
.gitlab/jobs/
.gitlab/jobs/.auditor_audit.yml
...
pyproject.toml
...
src/dagger_playground/
src/dagger_playground/__init__.py
...
```

Notice `src/dagger_playground/`: Shiryu used the name of your folder as the project name.

Now check that nothing was written:

```bash
ls -A
```

It prints nothing. The folder is still empty, because you only *looked* at the Changeset. In
the next tutorial you will apply one for real.

## What you learned

- `dagger api call` chains functions, and each one works on the result of the previous one.
- Every step runs in a container, so you can use tools you never installed.
- Dagger caches each step and marks reused steps as `CACHED`.
- `--load-module=<address>` loads a module such as Shiryu, and `--help` at any level shows what
  you can do next.
- Checks verify your project; functions that return a Changeset propose changes that you can
  inspect before applying.

You can delete the playground folder now:

```bash
cd ~
rm -r ~/dagger-playground
```

## Troubleshooting

**`Error: unknown command "python" for "dagger api call"`.** The module address has no branch or
the wrong one, so Dagger loaded a version of Shiryu without the Python SDK. Check that `$SHIRYU`
ends in `@feat/add-python-sdk` (or the branch your CI files use) with `echo $SHIRYU`.

**The command seems stuck.** The first run of a module or image downloads a lot of data. Run it
with `--progress=plain` to see what Dagger is doing.

**`docker` errors.** Dagger needs Docker running. See the troubleshooting section of the
[Install Dagger how-to guide](../how-to-guides/install-dagger.md#troubleshooting).

## Next steps

Continue with [Your first Python project](first-python-project.md) to create a real project
with Shiryu, run its checks and fix your first errors.
