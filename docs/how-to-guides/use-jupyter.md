---
title: Experiment with Jupyter notebooks
---

This guide shows how to start a Jupyter notebook server with your project already importable,
use it from your browser, and bring the notebooks you create back to your project.

Like everything in Shiryu, Jupyter runs in a container: you do not need to install Jupyter or
Python on your computer.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.
- Port `8888` free on your computer, or another port of your choice.

## How it works

Jupyter does not edit your project folder directly. Shiryu copies the project into a **cache
volume** (a folder that Dagger keeps between runs) and starts Jupyter there. When you finish,
you bring the changes back with a second command. This keeps your project safe from
half-finished experiments, and you decide what to keep.

## Step 1: start Jupyter

```bash
dagger --progress=plain api call shiryu python jupyter service \
  up --ports=8888:8888
```

- `jupyter service` returns the Jupyter server as a Dagger **service**.
- `up` starts it and keeps it running until you stop it.
- `--ports=8888:8888` connects port 8888 on your computer to port 8888 of the service, in the
  form `<your port>:<service port>`.
- `--progress=plain` shows the Jupyter logs, which contain the access link.

The first run takes a few minutes. When it is ready, the logs show the link to open:

```plaintext
[I 2026-12-01 18:51:21.261 ServerApp] Jupyter Server 2.21.1 is running at:
[I 2026-12-01 18:51:21.261 ServerApp] http://0.0.0.0:8888/tree?token=d8384178...
[I 2026-12-01 18:51:21.261 ServerApp]     http://127.0.0.1:8888/tree?token=d8384178...
```

## Step 2: open it in your browser

Copy the `http://127.0.0.1:8888/tree?token=...` link from **your** terminal (the token changes
every time) and open it in your browser.

You see the files of your project. Open `notebooks/playground.ipynb`, created by Shiryu, and run
its cells. Your package is installed, so you can import it:

```python
from hello_shiryu.greeting import greet

greet("Ada")
```

## Step 3: stop Jupyter

Press `Ctrl+C` in the terminal where Jupyter is running. Save your notebooks in Jupyter before
stopping it.

Your work is not lost when Jupyter stops: it stays in the cache volume, and the next time you
start Jupyter you find it again.

## Step 4: bring your notebooks back to the project

`jupyter changeset` compares the cache volume with your project and returns the differences as a
Changeset. Preview which files would be added or modified:

```bash
dagger -s api call shiryu python jupyter changeset added-paths
dagger -s api call shiryu python jupyter changeset modified-paths
```

For example, after creating a file `notebooks/experiment.py` in Jupyter:

```plaintext
notebooks/experiment.py
```

Apply the changes (answer `y`, or add `-y` after `api call`):

```bash
dagger api call shiryu python jupyter changeset
```

Review them with `git status` and `git diff`, and commit what you want to keep.

## Start from a fresh copy

Changes in your project are copied into the cache volume when Jupyter starts, but files you
already have there are **not** overwritten. To discard everything in the cache volume and start
again from your current project, use `--prune`:

```bash
dagger --progress=plain api call shiryu python jupyter service \
  --prune \
  up --ports=8888:8888
```

Bring back anything you want to keep with `jupyter changeset` before you prune: pruning deletes
it.

## Use another port

If port 8888 is busy on your computer, map another one, for example 9999:

```bash
dagger --progress=plain api call shiryu python jupyter service \
  up --ports=9999:8888
```

Then open the link from the logs, replacing `8888` with `9999`.

## Related

- [Run unit tests](run-unit-tests.md): turn your experiments into tests.
