---
title: Explanation
---

## An SDLC with Dagger and Shiryu

Building reliable software takes more than writing code. Teams need a shared understanding of how
work is planned, designed, verified, delivered, and maintained. Shiryu aims to make the
engineering practices behind that work consistent and repeatable across projects.

The **Software Development Life Cycle (SDLC)** provides the overall framework. **Dagger** provides
an engine for expressing and running automation as code. **Shiryu** builds on Dagger to package
repository conventions and development workflows that support the SDLC.

## What is an SDLC?

An SDLC is a structured framework for planning, designing, building, testing, deploying, and
maintaining software. It makes the work and its quality expectations explicit, so teams can deliver
software more predictably and improve it over time.

![Six SDLC phases: requirements and planning, architecture and design, implementation and coding,
testing and verification, build and deployment, and operations and maintenance.](../assets/sdlc-phases.png)

*The six phases from the R&D Software SDLC methodology presentation.*

The phases provide a shared vocabulary, not a rigid waterfall process. Teams can revisit them as
they learn, and apply them differently depending on the software component:

1. **Requirements and planning:** define the problem, scope, feasibility, and testable acceptance
   criteria.
2. **Architecture and design:** establish component boundaries, interfaces, technology choices,
   security considerations, and operational needs.
3. **Implementation and coding:** write and review code, maintain documentation, and apply
   engineering and security standards.
4. **Testing and verification:** use appropriate automated and manual tests to find defects and
   regressions and verify requirements.
5. **Build and deployment:** package and release software through controlled workflows, with
   deployment and rollback strategies appropriate to the component.
6. **Operations and maintenance:** observe the software, respond to incidents, fix defects, and
   deliver updates.

Quality, security, and delivery practices cut across these phases. They are not a single tool or
one final gate. The R&D methodology focuses on software delivery rather than attempting to define
every enterprise or cross-departmental process.

## Why use Dagger?

The same quality checks often end up implemented separately in local scripts and CI configuration.
Those implementations can drift, forcing developers to push changes just to find out why a
pipeline fails. Different environments, dependencies, and tool versions can make feedback harder
to reproduce.

[Dagger](https://dagger.io/) lets us define automation as code and run it in isolated containers
through its engine. The same workflow can be invoked locally or from CI, with benefits including:

- **Earlier feedback:** developers can run and debug checks before submitting changes.
- **Consistent execution:** workflows use defined container environments instead of depending on
  each developer's local tool installation.
- **Portable CI:** reusable workflow logic can be called from platforms such as GitHub Actions and
  GitLab CI, rather than being rewritten for each one.
- **Reusable automation:** typed modules encapsulate common tasks, while caching can avoid
  repeating unchanged work.

Running the same workflow reduces environment drift; it does not eliminate differences in inputs,
credentials, platforms, external services, or permissions. Production access and deployment
approvals remain responsibilities of the surrounding platform and team.

## Why Shiryu?

Dagger supplies the execution engine, but it does not prescribe a team's repository structure,
toolchain, quality standards, or release process. Without a shared implementation, each project
must choose and maintain these conventions separately. That increases onboarding effort, creates
inconsistent repositories, and can leave quality or security checks to be reinvented.

Shiryu was created to turn shared engineering practices into reusable Dagger workflows and
project conventions. Its goal is to help teams move from a new repository toward a maintainable
delivery process with less repeated setup:

- **Standard project foundations:** generate repository configuration, documentation skeletons,
  and CI workflows.
- **Common quality checks:** provide commands for linting, type checking, tests, and dependency
  auditing.
- **Repeatable delivery tasks:** support building, documenting, and releasing projects with
  shared workflows.
- **Local and CI alignment:** invoke the same Shiryu functions on a developer's machine and from
  generated CI workflows.

The current implementation centers on the Python SDK. Shiryu supports parts of the SDLC, especially
implementation, verification, and delivery automation; it is not a complete SDLC by itself.
Requirements, architectural decisions, reviews, production operations, and component-specific
testing still require teams to define and carry out the appropriate practices. AI-assisted
workflows and broader security or operational controls are areas the methodology can address, not
capabilities to assume are fully implemented by Shiryu.

## Further reading

- [What is Dagger?](what-is-dagger.md) explains the engine, modules, and functions.
- [What is Shiryu?](what-is-shiryu.md) explains the project conventions and available SDK modules.
