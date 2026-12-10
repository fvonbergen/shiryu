---
title: Build and publish the documentation
---

This guide shows how to write pages for your project's documentation, build the site, look at it
locally, and publish it on GitHub Pages or GitLab Pages.

Shiryu builds the documentation with [Zensical](https://zensical.org/) and the Material theme.
It also generates an API reference from the docstrings in `src/`, so documenting your code also
documents your site.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.

## How the documentation is organized

Shiryu creates a `docs/` folder that follows [Diátaxis](https://diataxis.fr/), which splits
documentation into four kinds of pages:

| Folder               | Kind of page   | Answers                                  |
|----------------------|----------------|------------------------------------------|
| `docs/tutorials/`    | Tutorials      | "Teach me, step by step."                |
| `docs/how-to-guides/`| How-to guides  | "How do I do this specific task?"        |
| `docs/reference/`    | Reference      | "What exactly does this do?"             |
| `docs/explanation/`  | Explanation    | "Why is it like this?"                   |

Each folder has an `index.md` that explains its kind of page, with examples. The navigation menu
is defined in `docs/SUMMARY.md`, and the site settings are in `zensical.toml`.

## Add a page

1. Create the file in the right folder, for example `docs/how-to-guides/configure-logging.md`:

    ```markdown
    ---
    title: Configure logging
    ---

    This guide shows how to ...
    ```

2. Add it to the navigation in `docs/SUMMARY.md`, indented under its section:

    ```markdown
    * [How-To Guides](how-to-guides/index.md)
        * [Configure logging](how-to-guides/configure-logging.md)
    ```

3. Check the Markdown style, as explained in [Lint documentation](lint-documentation.md).

Pages that are not listed in `SUMMARY.md` are still built, but they do not appear in the menu.

## Build the site

`documenter document` builds the site and returns its files. Export them to the `site/` folder:

```bash
dagger api call shiryu python documenter document export --path=./site
```

Always use `export --path=./site`. Applying the result directly (with `-y` or by answering `y`)
writes the site files into the root of your project instead of into `site/`.

`site/` is in `.gitignore`, so the built site is never committed.

## Look at the site locally

Open `site/index.html` in your browser. Most things work, but some features, such as search,
need the pages to be served over HTTP. To do that, start a small web server in the `site/`
folder:

```bash
python3 -m http.server --directory site 8000
```

Then open <http://localhost:8000>. Press `Ctrl+C` in the terminal to stop the server. This uses
the Python that comes with most Linux and macOS systems; it is not related to your project's
Python.

Rebuild the site with `documenter document` every time you want to see your changes.

### Serve the site with uv

If you have [uv](https://docs.astral.sh/uv/) installed, you can also run Zensical directly on
your computer, without Dagger. The `documenter` dependency group of your project already
includes it:

```bash
uv run --group documenter zensical serve --config-file=zensical.toml
```

The first run takes a little longer, because uv installs Zensical and its plugins in your
project's virtual environment. Then open <http://localhost:8000>.

Unlike the static server above, `zensical serve` watches your files: when you save a page in
`docs/`, it rebuilds the site and reloads the browser. Press `Ctrl+C` to stop it.

To build the site once into `site/`, without serving it, use `build` instead of `serve`:

```bash
uv run --group documenter zensical build --config-file=zensical.toml
```

The result is the same as with `documenter document`, but it uses the Python and the packages
of your computer instead of a container. Use `documenter document` when you want to see exactly
what CI publishes.

## Document your code in the API reference

The **Reference** section includes an API reference generated from your code. Every public
module, class and function in `src/` gets a page, built from its docstring and type hints. Write
Google style docstrings (see [Lint code](lint-code.md)) and they appear there automatically.

To check that your docstrings match the code, see [Audit docstrings with AI](audit-docstrings-with-ai.md).

## Publish the site

The generated pipelines build and publish the site when you push to `main` or push a version
tag. You only need to enable Pages once in your repository.

**GitHub Pages.**

1. Open **Settings > Pages** in your repository.
2. Under **Build and deployment > Source**, select **GitHub Actions**.

The `deploy` workflow builds the site and deploys it. The URL appears in the summary of the
workflow run.

**GitLab Pages.** No setup is needed. The `deploy` stage builds the site into a `public` folder
and the `pages` job publishes it. Find the URL in **Deploy > Pages**.

See [Configure CI](configure-ci.md) for the rest of the CI setup.

## Related

- [Lint and fix documentation](lint-documentation.md)
- [Audit docstrings with AI](audit-docstrings-with-ai.md)
- [Configure CI](configure-ci.md)
