# Shiryu

Source code:

- [Shiryu (GitHub)](https://github.com/fvonbergen/shiryu)
- [Shiryu (GitLab)](https://gitlab.com/fvonbergen1/shiryu)

## For users

### Prerequisites

> [!IMPORTANT]
>
> **VCS:** Shiryu runs on projects initialized with `git`. Shiryu executes version control commands
internally and depends on the `.git/` directory and `.gitignore` configuration.
>
To install the Dagger CLI, follow the official instructions at
[https://docs.dagger.io/install/](https://docs.dagger.io/install/).

### Installation & Execution

Install Shiryu into your workspace running:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger               \
  module                                            \
    install                                         \
      https://github.com/fvonbergen/shiryu.git
```

Once installed, invoke functions directly via the Dagger CLI:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
  api                                 \
    call                              \
      shiryu                          \
        <shiryu_function>
```

For initializing a project:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
  generate
```

For running checks:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
  check
```

Update a project:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
  api                                 \
    call                              \
      shiryu                          \
        generate                      \
          --is-update
```

List commands:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger \
  api                                 \
    call                              \
      shiryu                          \
        --help
```

Alternatively, you can run functions directly from the remote reference without
prior installation:

```bash
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger                             \
  api                                                             \
    call                                                          \
      --load-module=https://github.com/fvonbergen/shiryu.git  \
      <shiryu_function>
```

### With GitHub

Assumes the Dagger Cloud token is in a repository secret named
`DAGGER_CLOUD_TOKEN` set via the GitHub UI/CLI.

### With GitLab

Assumes the Dagger Cloud token is in a repository CI/CD variable named
`DAGGER_CLOUD_TOKEN` set via the GitLab UI.

## For developers

### Local Execution & Testing

To run Shiryu locally when cloned from source:

```bash
git clone https://github.com/fvonbergen/shiryu.git
cd shiryu
DAGGER_NO_NAG=1 DO_NOT_TRACK=1 dagger   \
  api                                   \
    call                                \
      --load-module=.                   \
      <shiryu_function>
```
