---
title: Install Dagger
---

This tutorial takes you from a computer with nothing installed to a working Dagger CLI. It
assumes no previous knowledge: every command is explained, and every step ends with a way to
check that it worked before you move on.

By the end you will have:

- a container runtime (Docker) running on your computer;
- the `dagger` command installed, at the same version that Shiryu uses in CI;
- the Dagger engine started for the first time.

If you want to know *why* Shiryu needs Dagger, read [What is Dagger?](../explanation/what-is-dagger.md)
first. It is not required to follow this tutorial.

## Before you start

You need:

- **A computer running Linux or macOS.** On Windows, install
  [WSL 2](https://learn.microsoft.com/windows/wsl/install) and follow the Linux steps inside it.
- **A terminal.** On Linux it is usually called *Terminal* or *Konsole*. On macOS, open
  *Terminal* from *Applications > Utilities*.
- **An internet connection.** The first runs download container images.
- **About 5 GB of free disk space** for container images and caches.

### How to read the commands in this documentation

Commands you type are shown in a block like this one:

```bash
echo "hello"
```

When it is useful to know what the terminal prints back, the *output* follows in a separate
block. You do not type it:

```plaintext
hello
```

- Type or paste each line of a command block into your terminal and press Enter.
- A `\` at the end of a line means the command continues on the next line. Copy the whole block,
  including the `\`, and paste it at once.
- Every code block has a copy button in its top right corner.

## Step 1: install a container runtime

Dagger runs every task inside a container, so it needs a *container runtime* on your computer.
The most common one is Docker.

1. Install Docker by following the official guide for your system:
   [Docker Engine](https://docs.docker.com/engine/install/) on Linux, or
   [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/) on macOS.
2. On macOS, open the *Docker Desktop* application once and wait until it says it is running.
3. On Linux, allow your user to run Docker without `sudo`, then **log out and log in again**
   so the change takes effect:

    ```bash
    sudo usermod -aG docker "$USER"
    ```

### Check that it worked

Run the official test image:

```bash
docker run --rm hello-world
```

The output must contain the line `Hello from Docker!`. If you see that line, Docker works and you
can continue.

If you see `permission denied`, you skipped the log out and log in part of step 3. If you see
`Cannot connect to the Docker daemon`, Docker is installed but not running: start Docker Desktop
(macOS) or run `sudo systemctl start docker` (Linux).

## Step 2: find out which Dagger version to install

Dagger evolves quickly, and Shiryu is tested against one specific version. Always install the
**same version that Shiryu uses in its CI pipelines**, so that your computer and CI behave
exactly the same.

The version is written in the CI files that Shiryu generates. This is the GitLab CI job that
installs Dagger, included here directly from the Shiryu repository so it is always up to date:

```yaml
--8<-- ".gitlab/jobs/.dagger.yml"
```

Look at the `DAGGER_VERSION=` value in the `curl` line. That is the version you need. At the
time of writing it is `1.0.0-beta.29`.

## Step 3: download and install the Dagger CLI

The Dagger CLI is a single file called `dagger`. You will install it in `~/.local/bin`, a
folder inside your home directory, so you do not need administrator rights.

1. Create the folder, in case it does not exist yet:

    ```bash
    mkdir -p "$HOME/.local/bin"
    ```

    `mkdir` creates a directory. `-p` means "do not complain if it already exists".

2. Download and run the official install script, with the version from step 2:

    ```bash
    curl -fsSL https://dl.dagger.io/dagger/install.sh \
        | DAGGER_VERSION=1.0.0-beta.29 BIN_DIR="$HOME/.local/bin" sh
    ```

    This is the same command the GitLab job above runs. Piece by piece:

    | Piece                | What it does                                               |
    |----------------------|------------------------------------------------------------|
    | `curl -fsSL <url>`   | Downloads the install script, quietly, failing on errors.  |
    | the vertical bar     | Sends the downloaded script to the next command.           |
    | `DAGGER_VERSION=...` | Tells the script which version to install.                 |
    | `BIN_DIR=...`        | Tells the script where to put the `dagger` file.           |
    | `sh`                 | Runs the script.                                           |

### Make the `dagger` command available everywhere

Your terminal only finds commands that live in one of the folders listed in the `PATH`
variable. Check whether `~/.local/bin` is already there:

```bash
echo "$PATH" | tr ':' '\n' | grep "$HOME/.local/bin"
```

If it prints a line ending in `.local/bin`, you are done: go to step 4. If it prints nothing,
add the folder to your `PATH`. First, find out which shell you use:

```bash
echo "$SHELL"
```

If the output ends in `bash`, run:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

If the output ends in `zsh` (the default on macOS), run:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

`>>` appends the line to your shell configuration file, so every new terminal picks it up.
`source` reloads the file in the terminal you already have open.

## Step 4: check the installation

Ask Dagger for its version:

```bash
dagger version
```

```plaintext
version:     v1.0.0-beta.29
commit:      84ab48ad
dirty:       no
platform:    linux/amd64
runner-host: image://registry.dagger.io/engine:v1.0.0-beta.29
```

Check two things:

- `version` matches the version from step 2. A leading `v` is normal.
- `runner-host` mentions the same version. This is the **engine** image: the container that
  will do the actual work.

Your `commit` and `platform` lines may differ. On an Apple Silicon Mac, for example, `platform`
says `darwin/arm64`.

If the terminal says `command not found: dagger`, the `PATH` change from step 3 is missing or
you have not opened a new terminal since you made it.

## Step 5: start the engine for the first time

The Dagger engine starts automatically the first time you run a command that needs it. Run a
tiny command to trigger it:

```bash
dagger -m core api call container \
    from --address=alpine:3.20 \
    with-exec --args=echo,hello \
    stdout
```

The first time, this takes a while: Dagger downloads the engine image and then a small Linux
image called Alpine. When it finishes, the last line of the output is:

```plaintext
hello
```

The engine keeps running in the background as a regular Docker container, so the next commands
start much faster. You can see it with `docker ps`:

```bash
docker ps --format '{{.Names}}'
```

```plaintext
dagger-engine-v1.0.0-beta.29
```

You do not need to manage this container yourself. Dagger starts it when needed. The next
tutorial explains what that `hello` command actually did.

## Optional: reduce the noise

Two environment variables make Dagger quieter. Shiryu's own CI and README use the first one:

- `DO_NOT_TRACK=1` turns off anonymous usage telemetry.
- `DAGGER_NO_NAG=1` hides the reminder to sign up for Dagger Cloud that appears after some
  commands.

To set them for every new terminal, add them to the same file you edited in step 3
(`~/.bashrc` or `~/.zshrc`):

```bash
echo 'export DO_NOT_TRACK=1 DAGGER_NO_NAG=1' >> ~/.bashrc
source ~/.bashrc
```

## How CI installs Dagger

You just did by hand what the CI pipelines generated by Shiryu do automatically before every
job.

**GitLab CI** runs the `curl` command you saw in step 2 inside a Docker-in-Docker job.

**GitHub Actions** uses the official `dagger/dagger-for-github` action, which installs the CLI
at the version given in `version:`. This is one of the actions Shiryu generates:

```yaml
--8<-- ".github/actions/tester_unit/action.yml"
```

Because both pipelines pin the same version you just installed, a command that works on your
computer works the same way in CI.

## Updating or removing Dagger

- **To update**, check the version in the CI files again (step 2) and re-run the install
  command from step 3 with the new `DAGGER_VERSION`. Then run `dagger version` to confirm.
- **To remove** Dagger, delete the binary and the engine container:

    ```bash
    rm "$HOME/.local/bin/dagger"
    docker rm -f dagger-engine-v1.0.0-beta.29
    ```

## Troubleshooting

**`command not found: dagger`.** `~/.local/bin` is not in your `PATH`, or you have not opened a
new terminal since you added it. Repeat the `PATH` part of step 3.

**`permission denied` in a message about Docker.** Your user is not allowed to use Docker.
Repeat step 1, then log out and log in again.

**`Cannot connect to the Docker daemon`.** Docker is installed but not running. Start Docker
Desktop (macOS) or run `sudo systemctl start docker` (Linux).

**`curl: (35) ...` or another network error.** A temporary download failure. Run the command
again.

**`dagger version` shows a different version.** Another, older `dagger` comes first in your
`PATH`. Run `which -a dagger` to see every copy, and remove the ones you do not want.

## Next steps

Dagger is installed and the engine runs. Continue with [Dagger basics](dagger-basics.md) to
learn how to run things with it and how to load Shiryu.
