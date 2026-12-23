## Development and Test Environment

### Environment

Local development and simulation machine:
- Ubuntu 24.04.4 LTS, x86_64
- Intel Core i5-12450HX, 8 cores / 12 logical CPUs
- ROS 2 Jazzy
- Gazebo Sim 8.11.0
- RViz2 and gz_ros2_control
- Git and Bash

ARM64 deployment target:
- Hostname: mro-rasp-02
- SSH user: admin
- Raspberry Pi 5 Model B
- ARM64 Cortex-A76, 4 cores, 2.4GHz
- RAM: 4GB
- NVMe: 128GB
- Host OS: Debian 12
- Host runtime: Docker and Compose are currently unavailable
- Intended runtime: ROS 2 Jazzy and Gazebo-compatible Ubuntu 24.04 container

Future target platform:
- Intel NUC
- RAM: 16GB
- AMD64

### Development Strategy

Use the local Ubuntu machine as the primary source-code, build, test and simulation environment.

Run scripts/build.sh, scripts/test.sh, scripts/validate_static.sh and scripts/test_simulation.sh locally.

Use the Raspberry Pi for ARM64 build/runtime checks and hardware integration after its container runtime is available. Do not change or reinstall the Debian host operating system as part of routine project work.

Windows may be used to edit source or run the PowerShell deployment tools, but ROS and Gazebo testing should use the Linux machine.

### Remote Development Automation

Create reusable PowerShell scripts:

- `deploy.ps1`: Synchronize source code to Raspberry Pi.
- `remote-build.ps1`: Execute Docker and ROS workspace builds remotely.
- `remote-test.ps1`: Execute automated tests remotely.
- `remote-logs.ps1`: Retrieve runtime logs and diagnostics.
- `remote-health.ps1`: Check CPU, RAM, temperature, storage and container status.
- `remote-stop.ps1`: Gracefully stop project containers and processes.

Support Git-based deployment and direct SCP synchronization.

Use configurable hostnames, usernames, remote paths and SSH settings. Do not hard-code credentials.

Exclude unnecessary build artifacts, Git metadata when appropriate, caches, secrets and temporary files from direct synchronization. Preserve remote runtime data.

Never delete remote files or overwrite user modifications without checking.

### Engineering and Deployment Workflow

The AI Agent should perform the following workflow:

1. Inspect the local repository.
2. Implement the required source code.
3. Run static checks and build locally on Ubuntu.
4. Run unit tests and headless simulation acceptance locally.
5. Analyze failures and repeat the build-test-fix cycle.
6. If the Pi runtime is available, deploy to a new or verified project path.
7. Run ARM64 build and integration checks through SSH.
8. Retrieve logs and document results, limitations and blockers.

Do not report Pi, physical sensor or RViz GUI validation without execution evidence.

Do not claim a test has passed without execution evidence.

If SSH access, target runtime or hardware availability block a check, document the blocker and continue with local checks.

Use Git to manage stable development checkpoints. Do not push to a remote repository without authorization.

### Cross-platform Requirements

All source code and container configurations must support both ARM64 and AMD64.

Separate architecture-dependent build artifacts.

The project must later migrate from Raspberry Pi to Intel NUC without rewriting application source code.

Keep all other Sprint 01 Robotics Foundation requirements unchanged.

Begin implementation immediately.
