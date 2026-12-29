---
title: Create your first Shiryu project
---

In this tutorial you will create a Python project called `hello-shiryu`, run its quality checks and
make your first Conventional Commit.

## Before you start

You need three tools on your machine:

| Tool              | Why you need it                                                    |
|-------------------|--------------------------------------------------------------------|
| `git`             | Shiryu works on Git repositories to check commits and release.     |
| Container runtime | Dagger runs every command inside containers (e.g. Docker, Podman). |
| Dagger CLI        | It loads Shiryu and runs its commands. Use `v1.0.0`.               |

Follow the [Dagger installation instructions](https://docs.dagger.io/install/). You do not need to
install Python, uv or the development tools, because they run inside the containers.

Make sure that Docker or Podman is running, then check your setup:

```bash
git --version
docker info # or: podman info
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger version
```

You also need an internet connection, because Dagger downloads images and packages.

## 1. Create a repository

```bash
mkdir hello-shiryu
cd hello-shiryu
git init --initial-branch=main
git config user.name "Your Name"
git config user.email "you@example.com"
```

The directory name becomes the project name.

## 2. Install Shiryu

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger module install https://github.com/fvonbergen/shiryu.git
```

A `dagger.toml` file appears. It records that this workspace uses Shiryu.

## 3. Generate the project

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger generate
```

This creates a GitHub Actions workflows. If you use GitLab, run this command instead:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger generate --scm=gitlab
```

Review the proposed files and apply them. You now have:

```text
hello-shiryu/
├── .github/            CI workflows and actions
├── src/hello_shiryu/   your code
├── tests/unit/         your tests
├── docs/               your documentation
├── pyproject.toml      project metadata and dependencies
└── README.md
```

With GitLab you get a `.gitlab-ci.yml` and a `.gitlab/` directory with stages and jobs instead of `.github/`.

You also get the lock file, the license, the changelog and one configuration file for each tool.
See [generated files](../reference/configuration.md#files) for the full list.

Notice that you did not write any pipeline or tool configuration.

## 4. Make the first commit

```bash
git add --all
git commit                                                                            \
  --message "chore: initialize project"                                               \
  --message "Add the project structure, tool configuration and CI files with Shiryu."
```

The first `--message` follows Conventional Commits: a type,a colon and a short summary. The second
one adds a longer description, called the body, which is optional.

## 5. Run the checks

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger check
```

The first run downloads container images and tools, so it takes longer than later runs. Every check
runs in a container. You did not install Python, nor tool on your machine.

In CI, the Quality stage runs these same checks on every push.

## Next steps

Keep working on your project:

- [Check and fix your code](../how-to-guides/check-and-fix.md)
- [Set up CI](../how-to-guides/set-up-ci.md)

Understand what you have just used:

[Toolchain](../reference/toolchain.md): the tool picked for each job.

- [Dagger commands](../reference/commands.md): how Shiryu runs those tools.
- [From tools to Dagger commands](../explanation/from-tools-to-commands.md): why the two are separate.
