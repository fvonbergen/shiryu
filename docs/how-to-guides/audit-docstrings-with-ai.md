---
title: Audit docstrings with AI
---

This guide shows how to use a large language model (LLM) to review whether your docstrings
describe what your code really does.

The linter already checks that docstrings **exist** and are **well formed** (see
[Lint code](lint-code.md)). It cannot tell whether they are **true**: a docstring can list an
argument that no longer exists, forget an exception the function raises, or describe the wrong
return value. `documenter audit` asks an LLM to find those problems.

The audit is not a check and does not run in CI. It costs quota or tokens on every run, so run
it on demand, typically before opening a merge request.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.
- Access to an LLM provider: a GitHub Copilot subscription, or an API key for Google Gemini,
  Anthropic or OpenAI.

## Step 1: give Dagger access to your LLM provider

Dagger reads the credentials from environment variables. Set the one for your provider:

| Provider       | `--provider` value | Environment variable   |
|----------------|--------------------|------------------------|
| GitHub Copilot | `github-copilot`   | `COPILOT_GITHUB_TOKEN` |
| Google Gemini  | `google`           | `GEMINI_API_KEY`       |
| Anthropic      | `anthropic`        | `ANTHROPIC_API_KEY`    |
| OpenAI         | `openai`           | `OPENAI_API_KEY`       |

For example, for Gemini:

```bash
export GEMINI_API_KEY="<your key>"
```

Keys are sent to the Dagger engine as secrets, never as plain values.

### Or connect your account interactively

Instead of exporting a variable, you can let Dagger ask for the token. Start Dagger's interactive
agent prompt:

```bash
dagger agent
```

If no LLM provider is configured yet, the setup starts by itself. Otherwise, type `/setup` at the
prompt and follow the steps to connect your AI account. Other useful commands at the same
prompt:

| Command   | What it does                                            |
|-----------|---------------------------------------------------------|
| `/setup`  | Connects an AI account and saves its token.             |
| `/model`  | Chooses a model and, optionally, saves it as default.   |
| `/logout` | Disconnects a saved account.                            |
| `/help`   | Lists the other commands.                               |

## Step 2: choose what to audit

By default, the audit only looks at the Python files in `src/` that **changed** compared with a
Git reference, given with `--target-branch`. This keeps the request small, and so cheaper.

Always pass `--target-branch` explicitly. Its default value, `feat/add-python-sdk`, is a branch
of the Shiryu repository that your project does not have, and the audit fails with
`exit code 128` if the reference does not exist.

| You want to audit…                               | Use                           |
|--------------------------------------------------|-------------------------------|
| what your branch changed, before a merge request | `--target-branch=origin/main` |
| every Python file in `src/`                      | `--target-branch=""`          |

New files that are not committed yet are included too. If nothing changed, the audit returns an
empty report right away, without calling the LLM (shown here on several lines):

```plaintext
{"summary": {"total_files": 0, "total_issues": 0, "health_score": 100},
 "issues": []}
```

## Step 3: run the audit

With the default provider and model (GitHub Copilot, `gpt-4.1`):

```bash
dagger -s api call shiryu python documenter audit \
  --target-branch=origin/main
```

With another provider, pass `--provider` and a `--model` that the provider offers:

```bash
dagger -s api call shiryu python documenter audit \
  --target-branch=origin/main \
  --provider=google \
  --model=<model name>
```

Save the report to a file to read it calmly or to compare runs:

```bash
dagger -s api call shiryu python documenter audit \
  --target-branch=origin/main > audit-report.json
```

## Step 4: read the report

The report is a JSON document with a `summary` (number of files and issues, and a health score
from 0 to 100) and a list of `issues`. The LLM is asked to follow this shape:

```json
{
  "summary": {"total_files": 1, "total_issues": 1, "health_score": 90},
  "issues": [
    {
      "file_path": "src/hello_shiryu/greeting.py",
      "location": "greet",
      "line_number": 4,
      "severity": "MEDIUM",
      "message": "Description of the discrepancy",
      "suggested_fix": "Corrected docstring snippet"
    }
  ]
}
```

`severity` is `HIGH`, `MEDIUM` or `LOW`. Start with the `HIGH` ones.

Treat the report as a review from a colleague, not as the truth: LLMs make mistakes. Check each
issue against the code before changing anything, and then run the checks again:

```bash
dagger check
```

## How it works

The audit runs in two parts:

1. Inside a container, it lists the files to audit and dumps their content with line numbers.
2. It sends that content to the LLM, together with fixed instructions. The instructions are
   generated from `documenter_audit_system_prompt.txt.jinja2` and
   `documenter_audit_prompt.txt.jinja2`, in Shiryu's templates. They focus on what the linter
   cannot see: arguments, exceptions, return values and descriptions that contradict the code.

Your code is sent to the LLM provider you choose. Make sure that is allowed for your project.

## Related

- [Lint and fix code](lint-code.md)
- [Build and publish the documentation](build-documentation.md)
