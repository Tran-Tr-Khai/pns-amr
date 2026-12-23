# PNS-AMR — Agent Instructions

## Required Reading

Before implementing any changes, read the following documents completely:

- `architecture.md` — Project architecture, technical requirements, Sprint scope and acceptance criteria.
- `environment.md` — Development environment, deployment strategy, hardware configuration and remote testing workflow.

These documents are the primary source of truth for this project.

When deployment instructions conflict, `environment.md` takes precedence. For architecture and functional requirements, follow `architecture.md`.

## Engineering Rules

- Follow the approved project architecture.
- Work autonomously within the authorized scope.
- Do not ask for confirmation on minor, reversible technical decisions.
- Inspect the existing environment and source code before making changes.
- Develop, build and test locally on the Linux Ubuntu 24.04 machine with ROS 2 Jazzy and Gazebo.
- Use Raspberry Pi over SSH for ARM64 deployment and hardware integration when its runtime is available.
- Preserve the Debian 12 host operating system.
- Maintain ARM64 and AMD64 compatibility.
- Resolve build errors and test failures before declaring completion.
- Never fabricate test results or hardware validation.
- Do not perform destructive operations or activate physical actuators without authorization.
- Keep technical documentation synchronized with implementation.

## Current Mission

Complete Sprint 01 — Robotics Foundation according to `architecture.md` and `environment.md`.

Do not stop at planning or source-code generation. Execute the local implementation, build, test and simulation workflow. Test on Raspberry Pi when its ROS/Docker runtime is available.

Document all verified results, limitations and remaining blockers.

Do not implement subsequent sprints until Sprint 01 has been evaluated.
