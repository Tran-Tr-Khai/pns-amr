## Development Workflow — Windows to Remote Raspberry Pi

### Environment

Development machine:
- Windows
- VS Code
- AI Coding Agent
- Git
- PowerShell
- OpenSSH Client

Remote execution machine:
- Hostname: mro-rasp-02
- SSH user: admin
- Raspberry Pi 5 Model B
- ARM64 Cortex-A76, 4 cores, 2.4GHz
- RAM: 4GB
- NVMe: 128GB
- Host OS: Debian 12
- Runtime: Docker + ROS 2 Jazzy + Ubuntu 24.04 container

Future target platform:
- Intel NUC
- RAM: 16GB
- AMD64

### Development Strategy

Windows is the primary source-code development environment.

Raspberry Pi is the remote build, execution, integration and testing environment.

Do not install ROS 2 or Gazebo directly on Windows. Do not reinstall the Raspberry Pi operating system.

Implement all source code on Windows, synchronize the repository to Raspberry Pi, and execute Robotics workloads remotely through SSH.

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

### Autonomous Engineering Loop

The AI Agent must actively perform the following workflow:

1. Inspect the local repository.
2. Implement the required source code.
3. Validate local files.
4. Synchronize source code to Raspberry Pi.
5. Execute build commands through SSH.
6. Run automated tests remotely.
7. Retrieve execution logs.
8. Analyze and resolve errors.
9. Repeat the build-test-fix cycle.
10. Produce a verified implementation report.

Do not stop after generating source code.

Do not claim a test has passed without execution evidence.

If SSH access, permissions or hardware availability block a task, document the blocker and continue with independent tasks.

Use Git to manage stable development checkpoints. Do not push to a remote repository without authorization.

### Cross-platform Requirements

All source code and container configurations must support both ARM64 and AMD64.

Separate architecture-dependent build artifacts.

The project must later migrate from Raspberry Pi to Intel NUC without rewriting application source code.

Keep all other Sprint 01 Robotics Foundation requirements unchanged.

Begin implementation immediately.