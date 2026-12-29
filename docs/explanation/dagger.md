---
title: Dagger
---

Dagger is a programmable CI/CD engine. Pipelines are typed code, here Python, and each step runs in
a container.

## Why it was picked

- **Same run everywhere**: debug a pipeline locally before you push.
- **Less CI lock-in**: GitHub and GitLab call the same functions.
- **Caching**: unchanged steps are reused.
- **Reuse**: one module serves many repositories.
- **Reviewable logic**: pipelines code can be linted, typed and tested like other code.

## Isolation and secrets

A step does not inherit your environment variables, shell or file system. Access to sockets,
services or secrets must be passed explicitly. Shiryu passes release and publication tokens as
[Dagger secrets](https://docs.dagger.io/config/secrets/), which keeps them out of logs and image
layers.

## Cost

The Dagger Engine runs as a [privileged container](https://docs.dagger.io/self-hosting), so run it
only on machines you trust.
