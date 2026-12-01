---
title: Lint commits and branches
---

This guide shows how to check that your commit messages, commit authors and branch names follow
the rules that Shiryu enforces, and how to fix them when they do not.

The `lint-vcs` check uses [commit-check](https://commit-check.com/). It verifies:

- **Commit messages** follow [Conventional Commits](https://www.conventionalcommits.org/):
  `<type>: <description>`, for example `feat: add greeting helper`.
- **Commit authors** have a valid name and email.
- **The branch name** follows [Conventional Branch](https://conventionalbranch.org/):
  `<type>/<description>`, for example `feature/add-farewell`. `main` is always allowed.

These rules matter beyond style: Shiryu builds the changelog and decides the next version number
from your commit messages when you [release](release.md).

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.
- The project has a remote called `origin` with a `main` branch (see below why).

## Check your commits

```bash
dagger check "dag://?check=shiryu/python/linter/lint-vcs"
```

By default, `lint-vcs` checks **only the commits of your branch that are not in `origin/main`
yet**: the ones you are about to push or propose in a merge request. Older commits are never
checked again.

## Write a valid commit message

The format is:

```plaintext
<type>: <description>
```

| Type       | Use it when you…                         | Next version, from 0.1.0 |
|------------|------------------------------------------|--------------------------|
| `feat`     | add a feature                            | 0.2.0 (minor)            |
| `fix`      | fix a bug                                | 0.1.1 (patch)            |
| `perf`     | make something faster                    | 0.1.1 (patch)            |
| `refactor` | change code without changing behaviour   | 0.1.1 (patch)            |
| `docs`     | change only documentation                | no new version           |
| `test`     | add or change tests                      | no new version           |
| `style`    | change formatting only                   | no new version           |
| `ci`       | change CI configuration                  | no new version           |
| `chore`    | do maintenance that fits nothing else    | no new version           |

By convention, the description starts in lower case and does not end with a period.

Add `!` after the type to mark a **breaking change**, for example `feat!: remove the old API`.
While the version starts with `0.`, a breaking change bumps the minor number (0.1.0 to 0.2.0),
because `.cz.toml` sets `major_version_zero = true`. Once the project reaches 1.0.0, it bumps
the major number.

## Fix an invalid commit message

When a message is invalid, the check fails with an error like this:

```plaintext
✘ dag://?check=shiryu/python/linter/lint-vcs 3.0s ERROR
  ┃ [FAIL] CC001 message: added greeting
```

**If it is your last commit and you have not pushed it**, rewrite the message:

```bash
git commit --amend -m "feat: add greeting helper"
```

**If it is an older commit that you have not pushed**, use an interactive rebase. Replace `3`
with the number of commits to go back:

```bash
git rebase -i HEAD~3
```

In the editor that opens, change `pick` to `reword` in front of each commit to fix, save and
close. Git then asks you for the new message of each one.

**If you already pushed the commit**, rewriting it changes the history that others may have.
Coordinate with your team, rewrite it as above, and push with
`git push --force-with-lease`.

## Fix an invalid branch name

When the branch name is invalid, the check fails with:

```plaintext
  ┃ ✖ CC201 branch failed: my-change
  ┃   The branch should follow Conventional Branch. See https://conventionalbranch.org
  ┃   Suggest: Use <type>/<description> with an allowed type, or add the branch
  ┃   to allow_branch_names in config
```

Rename the branch with `git branch -m`:

```bash
git branch -m feature/add-farewell
```

Common branch types are `feature/`, `bugfix/`, `hotfix/`, `release/` and `chore/`.

## Fix an invalid author

Shiryu reads the author of each commit. If your name or email is wrong or missing, set them for
the repository:

```bash
git config user.name "Ada Lovelace"
git config user.email "ada@example.com"
```

Then fix the existing commits with `git commit --amend --reset-author` (last commit) or with an
interactive rebase.

## Check commits before the project has a remote

The branch history check compares against `origin/main`. Without a remote, it fails with:

```plaintext
  ┃ fatal: ambiguous argument 'origin/main..HEAD': unknown revision or
  ┃ path not in the working tree.
```

The best fix is to connect the project to its remote repository and push `main`:

```bash
git remote add origin <repository-url>
git push -u origin main
```

Until then, you can check only the **last** commit and the branch name, which do not need a
remote, by calling the function with `--branch-history=false`:

```bash
dagger api call shiryu python linter lint-vcs --branch-history=false
```

## Customize the rules

The rules come from `cchk.toml`, which Shiryu generates empty: commit-check uses its defaults.
The options it accepts are described in the [commit-check configuration
documentation](https://commit-check.com/). For example, `allow_branch_names` accepts extra branch
names.

## How CI runs this check

In GitLab CI, the generated job fetches `origin/main` and checks out the branch before running
`lint-vcs`, because GitLab clones in *detached HEAD* state. See [Configure CI](configure-ci.md).

## Related

- [Release a new version](release.md)
- [Run the project checks](run-checks.md)
