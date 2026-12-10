---
title: Your first Python project
---

In this tutorial you create a Python project from scratch with Shiryu, run all its checks, break
something on purpose, and fix it. At the end you will have a project where every check passes,
with a function, a test, and a CI pipeline ready to use.

You will learn how to:

- prepare a Git repository so Shiryu knows who you are;
- install Shiryu in a project and generate all the project files with one command;
- run every check with `dagger check` and read its output;
- fix code automatically with `linter fix-code`, and by hand when that is not enough;
- run the unit tests with `tester unit`;
- write commit messages that Shiryu accepts.

## Before you start

You need:

- Dagger installed and working: see the
  [Install Dagger how-to guide](../how-to-guides/install-dagger.md).
- The basics of `dagger api call`, `--help` and Changesets: see
  [Dagger basics](dagger-basics.md).
- **Git**. Check it with `git --version`. If the command is not found, install it from
  [git-scm.com](https://git-scm.com/downloads).
- A text editor to create and edit files. Any editor works.

You do **not** need Python, `uv`, Ruff, pytest or any other Python tool on your computer. Shiryu
runs all of them inside containers.

Set the quiet-mode variables in your terminal, if you did not add them to your shell
configuration:

```bash
export DO_NOT_TRACK=1 DAGGER_NO_NAG=1
```

## Step 1: create the project folder

```bash
mkdir -p ~/projects/hello-shiryu
cd ~/projects/hello-shiryu
```

The folder name matters: Shiryu uses it as the **project name**. With `hello-shiryu`, the Python
package will be called `hello_shiryu` (Python package names use `_` instead of `-`).

## Step 2: make it a Git repository

Shiryu projects must be Git repositories. Create one:

```bash
git init -b main
```

```plaintext
Initialized empty Git repository in /home/ada/projects/hello-shiryu/.git/
```

`-b main` names the first branch `main`, which is what Shiryu and its CI pipelines expect.

Now tell Git who you are, **for this repository**:

```bash
git config user.name "Ada Lovelace"
git config user.email "ada@example.com"
```

Use your own name and email. Shiryu copies them into the `authors` field of `pyproject.toml`.

Why here and not in your global Git configuration? Shiryu reads the Git configuration from
*inside a container*, where only the files of your project exist. Your global configuration
(`~/.gitconfig`) lives outside the project, so Shiryu cannot see it. If you skip this step, the
project is created with the placeholder author `no-user-name`.

## Step 3: install Shiryu in the project

In [Dagger basics](dagger-basics.md) you loaded Shiryu for a single command with
`--load-module`. For a real project it is better to **install** it, so that every `dagger`
command in this folder knows about it:

```bash
dagger module install https://github.com/fvonbergen/shiryu.git@feat/add-python-sdk
```

As before, the part after `@` must match the Shiryu version used by your CI files. The end of
the output is:

```plaintext
Created workspace config in /home/ada/projects/hello-shiryu
Installed module "shiryu" in /home/ada/projects/hello-shiryu/dagger.toml
```

Two files appeared:

- `dagger.toml` is the **workspace configuration**. It lists the modules installed here:

    ```toml
    [modules.shiryu]
    source = "https://github.com/fvonbergen/shiryu.git@feat/add-python-sdk"
    ```

- `dagger.lock` records the exact commit of Shiryu that was installed, so everyone working on the
  project, and CI, uses the same code even if the branch moves. Commit both files.

## Step 4: preview the project files

Shiryu registers its `init` function as a **generator**: a function that creates or updates
files in your project. Generators run with `dagger generate`.

First, look at what it would do without changing anything:

```bash
dagger generate --no-apply
```

The output lists every file with the number of lines it would add. A part of it:

```plaintext
.coveragerc                                 +11
.cz.toml                                    +26
.gitignore                                  +5
.gitlab-ci.yml                              +11
...
pyproject.toml                              +53
pytest.unit.ini                             +23
ruff.toml                                   +44
src/
src/hello_shiryu/
src/hello_shiryu/__init__.py                +1
src/hello_shiryu/py.typed
tests/
… and 5 more files
55 files changed, +6218 lines
Generated changes were not applied (--no-apply).
```

The last line confirms that nothing was written yet.

## Step 5: generate the project

Now apply the changes:

```bash
dagger generate
```

Dagger shows the list of changes again and waits for your answer at the bottom of the screen:

```plaintext
←/→ toggle • enter submit • y Apply • n Discard
```

Press `y` to apply them, or `n` to throw them away. To skip the question, for example in a
script, add `-y` (`--auto-apply`):

```bash
dagger generate -y
```

When it finishes, list the folder:

```bash
ls -A
```

You should see `pyproject.toml`, `src`, `tests`, `docs`, `.gitlab-ci.yml` and many other files.
The next step explains what they are.

## Step 6: a tour of the generated files

You do not need to understand every file to continue, but it helps to know where things are.

| File or folder      | What it is for                                                 |
|---------------------|----------------------------------------------------------------|
| `src/hello_shiryu/` | Your Python package. Your code goes here.                      |
| `tests/unit/`       | Your unit tests. Empty for now.                                |
| `pyproject.toml`    | Project metadata: name, version, authors, dependencies.        |
| `uv.lock`           | Exact versions of every dependency, created by `uv`.           |
| `uv.toml`           | `uv` settings, such as vulnerabilities to ignore in the audit. |
| `ruff.toml`         | Rules for Ruff, the linter and formatter.                      |
| `ty.toml`           | Settings for ty, the type checker.                             |
| `pytest.unit.ini`   | Settings for pytest, the test runner.                          |
| `.coveragerc`       | Test coverage settings. Coverage must be 100%.                 |
| `cchk.toml`         | Rules for commit messages and authors.                         |
| `.cz.toml`          | Commitizen settings, used to create releases.                  |
| `.pymarkdown.toml`  | Rules for the Markdown linter.                                 |
| `zensical.toml`     | Documentation site configuration.                              |
| `docs/`             | Documentation pages.                                           |
| `notebooks/`        | A Jupyter notebook to experiment with your code.               |
| `.gitlab-ci.yml`    | Entry point of the GitLab CI pipeline.                         |
| `.gitlab/`          | GitLab CI stages and jobs.                                     |
| `README.md`         | Project front page.                                            |
| `LICENSE`           | License text (Apache 2.0).                                     |
| `CHANGELOG.md`      | Changelog, updated on every release.                           |

Open `pyproject.toml` and look at the `authors` field. It contains the name and email you set
in step 2:

```toml
authors = [
  { name = "Ada Lovelace", email = "ada@example.com" },
]
```

Further down, `[dependency-groups]` lists the tools each Shiryu module uses (`linter`, `tester`,
and so on). Shiryu installs them inside containers, never on your computer.

## Step 7: make your first commit

Save the generated project in Git:

```bash
git add -A
git commit -m "chore: initialize project with shiryu"
```

Alternatively, run `uv run cz commit` to create the commit with Commitizen's interactive prompts.

The message follows the **Conventional Commits** format, `<type>: <description>`. Shiryu checks
every commit message, and it also uses them to build the changelog when you release. The most
common types are:

| Type       | Use it when you…                              |
|------------|-----------------------------------------------|
| `feat`     | add a feature                                 |
| `fix`      | fix a bug                                     |
| `docs`     | change only documentation                     |
| `test`     | add or change tests                           |
| `refactor` | change code without changing its behaviour    |
| `chore`    | do maintenance that fits none of the above    |

## Step 8: run all the checks

List the checks that Shiryu provides for this project:

```bash
dagger check -l
```

The `NAME` column of the output shows seven checks:

```plaintext
NAME
python.auditor.audit
python.builder.test
python.checker.check
python.init.stale
python.linter.lintCode
python.linter.lintDocumentation
python.linter.lintVcs
```

| Check                     | What it verifies                                                 |
|---------------------------|------------------------------------------------------------------|
| `auditor.audit`           | No dependency has a known security vulnerability.                |
| `builder.test`            | The package can be built and installed.                          |
| `checker.check`           | The type hints in your code are correct.                         |
| `init.stale`              | The generated files are up to date with this version of Shiryu.  |
| `linter.lintCode`         | The code follows the style and quality rules in `ruff.toml`.     |
| `linter.lintDocumentation`| The Markdown files follow the rules in `.pymarkdown.toml`.       |
| `linter.lintVcs`          | Commit messages and authors follow the rules in `cchk.toml`.     |

Run all of them:

```bash
dagger check
```

The first run downloads the images and tools for every check, so it takes a few minutes. The
summary at the end looks like this:

```plaintext
== CHECKS ==  ✘ 1 failed  ✔ 6 passed
✘ dag://?check=shiryu/python/linter/lint-vcs 7.3s ERROR
  ┃ fatal: ambiguous argument 'origin/main..HEAD': unknown revision or
  ┃ path not in the working tree.
✔ dag://?check=shiryu/python/auditor/audit 2.8s OK
✔ dag://?check=shiryu/python/builder/test 15.2s OK
✔ dag://?check=shiryu/python/checker/check 4.0s OK
✔ dag://?check=shiryu/python/init/stale 1.5s OK
✔ dag://?check=shiryu/python/linter/lint-code 14.9s OK
✔ dag://?check=shiryu/python/linter/lint-documentation 5.7s OK
```

Six checks pass. One fails, and that is expected at this point.

### Why `lint-vcs` fails

`lint-vcs` checks only **your** commits: the ones on your branch that are not yet in
`origin/main`, the `main` branch of your remote repository. Your project has no remote yet, so
`origin/main` does not exist and Git cannot compare against it.

You have two ways forward.

**Option A (recommended): connect the project to GitHub or GitLab.**

1. Create a new, **empty** repository on [GitHub](https://github.com/new) or
   [GitLab](https://gitlab.com/projects/new). Do not let the website add a README or a license:
   your project already has them.
2. Copy the repository URL the website shows you, and connect it:

    ```bash
    git remote add origin <repository-url>
    git push -u origin main
    ```

    `origin` is the conventional name for your main remote. `-u` makes your local `main` track
    the remote one, so later you can just run `git push`.

3. Run the check again. You can run a single check by passing the link that Dagger printed:

    ```bash
    dagger check "dag://?check=shiryu/python/linter/lint-vcs"
    # or
    dagger check --check=lint-vcs
    ```

    ```plaintext
    == CHECKS ==  ✔ 1 passed
    ✔ dag://?check=shiryu/python/linter/lint-vcs 1.6s OK
    ```

**Option B: skip it for now.** If you only want to try Shiryu locally, run every check except
that one with `--skip`:

```bash
dagger check --skip "dag://?check=shiryu/python/linter/lint-vcs"
```

The rest of this tutorial assumes option A, but every step also works with option B.

## Step 9: write some code with mistakes

Create the file `src/hello_shiryu/greeting.py` with your editor, with this content. It contains
some mistakes on purpose:

```python
import os
def greet(name):
    return "Hello, "+name+"!"
```

Run only the code linter:

```bash
dagger check "dag://?check=shiryu/python/linter/lint-code"
```

It fails, and the output tells you exactly why. This is the important part (some lines removed):

```plaintext
✘ dag://?check=shiryu/python/linter/lint-code 1.7s ERROR
  ┃ D100 Missing docstring in public module
  ┃ --> src/hello_shiryu/greeting.py:1:1
  ┃
  ┃ I001 [*] Import block is un-sorted or un-formatted
  ┃  --> src/hello_shiryu/greeting.py:1:1
  ┃ ...
  ┃ F401 [*] `os` imported but unused
  ┃  --> src/hello_shiryu/greeting.py:1:8
  ┃   |
  ┃ 1 | import os
  ┃   |        ^^
  ┃ ...
  ┃ D103 Missing docstring in public function
  ┃  --> src/hello_shiryu/greeting.py:2:5
  ┃ ...
  ┃ Found 4 errors.
  ┃ [*] 2 fixable with `--fix`.
```

How to read each error:

- The code at the start (`D100`, `F401`, ...) identifies the rule. Search it in the
  [Ruff rules list](https://docs.astral.sh/ruff/rules/) to learn more about it.
- The `-->` line gives the file, line and column.
- `[*]` marks errors that Ruff can fix automatically. Here, two of the four.

Notice that you did not commit `greeting.py`. Shiryu checks the files in your folder as they
are now, including new and modified files. Only files listed in `.gitignore` are left out.

## Step 10: fix what can be fixed automatically

The `linter` module has a `fix-code` function that applies the automatic fixes. Like `init`, it
returns a Changeset, so you can look before you apply.

Because Shiryu is installed in the project, you call it by its name, `shiryu`, instead of using
`--load-module`:

```bash
dagger -s api call shiryu python linter fix-code as-patch contents
```

Reading the chain: `fix-code` returns a Changeset, `as-patch` turns it into a patch file, and
`contents` prints that file. The output is a standard diff, where `-` lines are removed and `+`
lines are added:

```diff
diff --git a/src/hello_shiryu/greeting.py b/src/hello_shiryu/greeting.py
index e500bc1..4504fd7 100644
--- a/src/hello_shiryu/greeting.py
+++ b/src/hello_shiryu/greeting.py
@@ -1,3 +1,2 @@
-import os
 def greet(name):
-    return "Hello, "+name+"!"
+    return "Hello, " + name + "!"
```

The unused import is removed and the code is formatted. Apply it:

```bash
dagger api call -y shiryu python linter fix-code
```

Without `-y`, Dagger asks for confirmation, as `dagger generate` did in step 5.

Your file now contains:

```python
def greet(name):
    return "Hello, " + name + "!"
```

Run the linter again:

```bash
dagger check "dag://?check=shiryu/python/linter/lint-code"
```

Two errors remain:

```plaintext
  ┃ D100 Missing docstring in public module
  ┃ D103 Missing docstring in public function
  ┃ Found 2 errors.
```

Ruff cannot write documentation for you. That part is your job.

### Two ways to call Shiryu

You have now seen both forms of the same call:

| Situation                         | Command starts with                                  |
|-----------------------------------|------------------------------------------------------|
| Shiryu installed in the project   | `dagger api call shiryu python ...`                  |
| One-off use, without installing   | `dagger api call --load-module=<address> python ...` |

Everything after `python` is identical in both cases.

## Step 11: fix the rest by hand

Replace the content of `src/hello_shiryu/greeting.py` with:

```python
"""Greeting helpers."""


def greet(name: str) -> str:
    """Build a friendly greeting.

    Args:
        name: Name of the person to greet.

    Returns:
        The greeting message.
    """
    return "Hello, " + name + "!"
```

What changed:

- The first line is the **module docstring** (fixes `D100`).
- The text between `"""` under `def` is the **function docstring** (fixes `D103`). Shiryu uses
  the [Google style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings),
  with `Args:` and `Returns:` sections.
- `name: str` and `-> str` are **type hints**. They are not required by the linter, but the type
  checker (`checker.check`) uses them to catch mistakes.

## Step 12: add a unit test

Create the file `tests/unit/test_greeting.py`:

```python
"""Tests for the greeting module."""

from hello_shiryu.greeting import greet


def test_greet() -> None:
    """greet() includes the name in the message."""
    assert greet("Ada") == "Hello, Ada!"
```

pytest finds tests by name: files called `test_*.py` inside `tests/unit/`, and functions whose
name starts with `test_`. `assert` fails the test if the condition is false.

Run the unit tests:

```bash
dagger api call shiryu python tester unit
```

To see the full pytest report, add `--progress=plain` right after `dagger`. Its most important
part is:

```plaintext
tests/unit/test_greeting.py::test_greet
[gw0] [100%] PASSED tests/unit/test_greeting.py::test_greet

Name                           Stmts   Miss Branch BrPart  Cover   Missing
--------------------------------------------------------------------------
src/hello_shiryu/__init__.py       0      0      0      0   100%
src/hello_shiryu/greeting.py       2      0      0      0   100%
--------------------------------------------------------------------------
TOTAL                              2      0      0      0   100%
Required test coverage of 100.0% reached. Total coverage: 100.00%
============================== 1 passed in 0.76s ===============================
```

The table shows **coverage**: how much of your code the tests executed. Shiryu requires 100%
(see `fail_under` in `.coveragerc`), so every line you write needs a test that runs it.

`tester unit` is not marked as a check, so `dagger check` does not run it. Run it yourself, as
you just did. The generated CI pipelines run it too, in their own job.

## Step 13: commit, and meet the commit linter

Commit your work, this time with a message that does **not** follow the convention:

```bash
git add -A
git commit -m "added greeting"
```

Run the commit linter:

```bash
dagger check "dag://?check=shiryu/python/linter/lint-vcs"
```

```plaintext
✘ dag://?check=shiryu/python/linter/lint-vcs 3.0s ERROR
  ┃ [FAIL] CC001 message: added greeting
```

The message has no type. Fix the message of the last commit with `--amend`:

```bash
git commit --amend -m "feat: add greeting helper"
```

`--amend` replaces the last commit instead of creating a new one. Only use it on commits you
have not pushed yet.

## Step 14: everything green

Run all the checks one last time:

```bash
dagger check
```

```plaintext
== CHECKS ==  ✔ 7 passed
✔ dag://?check=shiryu/python/auditor/audit 2.9s OK
✔ dag://?check=shiryu/python/builder/test 13.5s OK
✔ dag://?check=shiryu/python/checker/check 4.1s OK
✔ dag://?check=shiryu/python/init/stale 1.5s OK
✔ dag://?check=shiryu/python/linter/lint-code 13.4s OK
✔ dag://?check=shiryu/python/linter/lint-documentation 9.5s OK
✔ dag://?check=shiryu/python/linter/lint-vcs 7.8s OK
```

Push your work:

```bash
git push
```

If you connected a GitLab repository in step 8, GitLab reads `.gitlab-ci.yml` and runs the same
functions in its pipeline. Shiryu's pipelines expect a Dagger Cloud token in a CI/CD variable
called `DAGGER_CLOUD_TOKEN`; configuring it is covered in its own guide.

## Optional: add GitHub Actions

By default Shiryu generates only the GitLab CI files. To also generate GitHub Actions, run `init`
with `--scm`. The `--is-update` flag tells Shiryu to update the files of an existing project:

```bash
dagger api call shiryu python init --is-update --scm=GITHUB,GITLAB
```

Answer `y` to apply. This adds `.github/workflows/` (the workflows) and `.github/actions/` (one
action per Shiryu function), and keeps the GitLab files because `GITLAB` is also listed.

Be careful: `--is-update` **overwrites** every file that Shiryu manages, such as `ruff.toml` or
`docs/index.md`. Commit your work before running it, and review the changes with `git diff`
afterwards.

On GitHub, the workflows expect the Dagger Cloud token in a repository secret called
`DAGGER_CLOUD_TOKEN`.

## What you learned

- Shiryu reads the Git configuration of the project itself, so set `user.name` and `user.email`
  inside the repository.
- `dagger module install` adds Shiryu to a project, and `dagger generate` creates its files.
- `dagger check` runs every check; pass a `dag://` link to run only one, or `--skip` to leave one
  out.
- Functions that return a Changeset, such as `fix-code`, can be previewed with
  `as-patch contents` and applied with `-y`.
- `tester unit` runs the tests and requires 100% coverage.
- Commit messages must follow `<type>: <description>`.

## Troubleshooting

**`pyproject.toml` says `no-user-name`.** You generated the project before step 2. Set
`user.name` and `user.email` in the repository (step 2), then edit the `authors` and
`maintainers` fields of `pyproject.toml` by hand. Running `dagger generate` again does not fix
it, because Shiryu never overwrites an existing file unless you pass `--is-update`.

**`unknown command "python" for "dagger api call"`.** Shiryu is not installed in this folder. Run
the commands from the project folder (`cd ~/projects/hello-shiryu`), check that `dagger.toml`
exists, and remember the word `shiryu` before `python`.

**`no checks selected`.** The name passed to `dagger check` is wrong. Copy the `dag://` link from
the output of a previous `dagger check`, or list them with `dagger check -l`.

**`init.stale` fails.** The generated files are older than the Shiryu version you installed. Run
`dagger generate` and review the changes.

## Next steps

You have a working project. The how-to guides explain each task in depth: releasing, publishing
the documentation, auditing dependencies, configuring CI, and more.
