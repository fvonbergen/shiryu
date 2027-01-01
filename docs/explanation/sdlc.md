---
title: The SDLC behind Shiryu
---

A software development life cycle (SDLC) is the framework a team follows to plan, design, build,
test, deploy and maintain software predictably.

There is no single way to apply it. An API, a user interface, firmware and a data pipeline share
the phases, but not the tools or the tests. Shiryu applies the SDLC to one kind of component:
**Python libraries and applications**.

## The problem it addresses

| Area              | Problem                                                              |
|-------------------|----------------------------------------------------------------------|
| Quality           | Slow onboarding, inconsistent repositories, unmanaged technical debt |
| Security          | Leaked credentials, vulnerable dependencies, hard audits             |
| Delivery          | Slow feedback, environment drift, testing bottlenecks                |
| Innovation and AI | Boilerplate work, no shared AI practice, slow review queues          |

Shiryu does not solve all of them. It has no secret scanner and no AI tooling today.

## The six phases

| Phase                   | Purpose                                          |
|-------------------------|--------------------------------------------------|
| 1. Requirements         | Scope, feasibility and acceptance criteria       |
| 2. Design               | Components, interfaces, security and operability |
| 3. Implementation       | Write, review and document code                  |
| 4. Testing              | Catch defects and regression before release      |
| 5. Build and deployment | Package and release safely                       |
| 6. Operations           | Fix defects, patch and observe                   |

## The four stages

Phases describe the work. Stages are the parts of it that a pipeline can run. Shiryu has four:

```mermaid
flowchart LR
  Q[Quality] --> R[Release]
  R -->|version tag| P[Publish]
  R -->|version tag| D[Deploy]
```

| Stage   | Question it answers         | Phase                   |
|---------|-----------------------------|-------------------------|
| Quality | Is this change good enough? | Implementation, Testing |
| Release | Which version is this?      | Build and deployment    |
| Publish | What can others install?    | Build and deployment    |
| Deploy  | What is live for users?     | Build and deployment    |

**Quality** runs on pull requests (merge requests on GitLab) and on pushes to `main`, while the
change is still fresh. It covers the commit messages, code, documentation, types, tests,
dependencies and the package build.

**Release** is started by a person. It reads the commits, chooses the version, updates the
changelog and creates the tag. Deciding when to release stays with the team.

**Publish** makes a version available for others to consume: the package goes to a package index.
Nothing starts running, and each user decides when to install it.

**Deploy** puts something into an environment where it is live and used. Today that is the
documentation site, not your application.

A library usually only needs to be published. A service also has to be deployed.

Release does not wait for Quality. Check that Quality passed on `main` before you start a release.

## Where Shiryu starts and stops

The four stages cover phases 3 to 5. Shiryu also supports phase 2 by generating a standard
repository layout.

Phases 1 and 6 depend mostly on people and running systems. Sign-off, acceptance criteria,
monitoring and incident response stay with the team. The
[policy table](../reference/sdlc-policies.md) shows the line for each rule.
