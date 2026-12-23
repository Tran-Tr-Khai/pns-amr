# Báo cáo Sprint 01 — Robotics Foundation

Ngày cập nhật: 2026-12-23.

## A. Implementation summary

Đã triển khai cấu trúc ROS 2 workspace với năm package: robot description, bringup, Gazebo simulation, simulation control và diagnostics. Robot Xacro có chassis, drive wheels, swivel caster, LiDAR/IMU/camera frames và hai compartment marker; mọi kích thước/khối lượng là simulation defaults. TF ownership tách `robot_state_publisher` khỏi `diff_drive_controller`; không có publisher `map -> odom`.

Simulation profile dùng `gz_ros2_control/GazeboSimSystem`, position feedback và `diff_drive_controller` Jazzy với `TwistStamped`, velocity/acceleration limits và timeout. Factory SDF có aisle, machines, storage, loading/unloading, obstacle và charging geometry. `ros_gz_bridge` ánh xạ scan, IMU và clock. RViz có cấu hình simulation và LiDAR. Diagnostics node xuất CPU/memory/disk/temp nếu có, topic freshness/frequency, clock, ROS graph và controller status.

LiDAR vendor source được tham chiếu bằng VCS commit cố định; launch model/serial path rõ ràng, S2E có nhánh UDP riêng. Không có code điều khiển motor thật. PowerShell workflow tạo deployment directory mới, remote build/test/log/health/stop scripts được thêm. Build/runtime chưa xác minh trên Pi.

## B. Environment summary

Pi là Debian 12 ARM64, Raspberry Pi 5 Model B Rev 1.0, Cortex-A76 4 cores, 4 GiB RAM, 117 GiB root NVMe filesystem. `docker`, ROS 2, `colcon` và `gz` không có trong PATH; Docker service inactive. Windows dev là x64 i5-13400, Python 3.10.11, Git 2.50; WMI/PnP/Docker engine permissions hạn chế. Chi tiết ở [environment report](environment-report.md).

## C. Test and acceptance report

| Test | Expected | Actual/evidence | Status |
|---|---|---|---|
| ENV-01 target audit | Pi OS/CPU/RAM/storage/USB/ROS/Docker identified | SSH read-only checks; Debian 12, ARM64, 4 cores, 4 GiB, Docker/ROS/Gazebo absent, USB root hubs only | PASS (audit only) |
| DEP-01 SSH access | Non-destructive authenticated access | SSH session to `admin@mro-rasp-02` succeeded | PASS |
| DEP-02 deploy | Project copied to a new remote path | SCP/extract succeeded at `/home/admin/pns-amr-deploy/sprint01-20261223-152115` | PASS |
| BUILD-01 image/workspace | Docker image and all ROS packages build on ARM64 Jazzy | `remote-build.ps1` attempted; target reports `docker` command unavailable | BLOCKED |
| STATIC-01 XML source | Package XML, SDF and Xacro source parse | Python stdlib parsed 11 XML files on Windows and Pi | PASS |
| STATIC-02 Python syntax | Python source compiles | `py_compile` locally and `python3 -m compileall` on deployed Pi sources | PASS |
| UNIT-01 diagnostics helpers | Status threshold/aggregate tests pass | 3 `unittest` cases passed locally and on the Pi host | PASS |
| STATIC-03 shell syntax | Bash scripts parse | Git for Windows Bash `-n` and Pi Bash `-n` passed over 8 scripts | PASS |
| STATIC-04 PowerShell syntax | Remote scripts parse | PowerShell parser passed for 6 scripts | PASS |
| STATIC-05 Compose schema | Compose configuration is valid | Base and LiDAR overlay `docker compose config --quiet` passed; no daemon required | PASS |
| STATIC-06 YAML/lint/Xacro | Project YAML parses, Python lint passes, URDF expands/checks | Windows Python lacks PyYAML and flake8; ROS/Xacro unavailable | BLOCKED |
| SIM-01 factory/headless spawn | Gazebo Harmonic world starts and robot spawns | Not executable without Docker/ROS/Gazebo | BLOCKED |
| CTRL-01 controllers | Manager and both controllers active | Not executable | BLOCKED |
| TF-01 frames | Dynamic/static frame paths valid; no fake map edge | Launch and frame config authored; runtime tf2 check not run | BLOCKED |
| SENSOR-01 simulated sensors | `/scan`, `/imu/data` and clock publish | Gazebo bridge configured; runtime not run | BLOCKED |
| MOTION-01 forward/reverse/turn | Simulation moves with correct signs and stops on timeout | Automated headless acceptance script prepared; not run | BLOCKED |
| DIAG-01 diagnostics | Status array tracks host, sensors, controller and clock | Node/config/unit tests authored; ROS tests not run | BLOCKED |
| HW-01 physical LiDAR | Model, serial, scan rate and RViz confirmed | Pi shows only USB root hubs; no serial device | BLOCKED (hardware absent) |
| SAFE-01 motor boundary | No real hardware interface or physical command | Only Gazebo simulation system is defined; physical interface absent | PASS (source review) |

There are no PASS claims for ROS runtime or physical hardware. The pure diagnostics helper tests passed locally and on the deployed Pi host; the complete ROS automated suite and simulation acceptance have not run because Docker/ROS/Gazebo are unavailable on the Pi.

## D. Quick start

The current source is deployed at `/home/admin/pns-amr-deploy/sprint01-20261223-152115`. After Docker is made available on the Pi, build/test it from Windows:

```powershell
./scripts/deploy.ps1
./scripts/remote-health.ps1
./scripts/remote-build.ps1 -ProjectPath /home/admin/pns-amr-deploy/sprint01-20261223-152115
./scripts/remote-test.ps1 -ProjectPath /home/admin/pns-amr-deploy/sprint01-20261223-152115
```

Inside the project container, build and test with:

```bash
cd /workspace
bash scripts/setup_dependencies.sh
bash scripts/validate_static.sh
bash scripts/build.sh
bash scripts/test.sh
bash scripts/test_simulation.sh
```

After a successful build: launch `ros2 launch amr_bringup simulation.launch.py`, run RViz through that launch, and publish `geometry_msgs/msg/TwistStamped` to `/diff_drive_controller/cmd_vel` as documented in the root README. For LiDAR, set model and verified serial path, or verified S2E UDP endpoint, then launch `amr_bringup lidar.launch.py`.

## E. Remaining issues

- Pi Docker Engine/Compose must be restored or installed by the authorized host administrator; no `sudo` changes were made.
- Remote deployment passed. Build, package tests, simulation acceptance, and runtime integration are blocked until Docker/ROS/Gazebo are available on the Pi.
- Physical RPLIDAR model and connection are unknown; no hardware validation is possible yet.
- RViz/Gazebo rendering and 30-minute soak test are not verified.
- The local Python launcher lacks PyYAML and flake8; these dependencies are included in the project container for static validation.
- Simulation values require mechanical measurements and controller calibration.

## F. Sprint 02 entry conditions

Before implementing a real motor profile, record motor model and rated voltage/current/gearbox/speed/torque; encoder type, voltage and counts-per-revolution; motor driver model, logic/power ranges and command interface; MCU model and firmware protocol; battery chemistry/BMS/discharge limits, fuse and isolation plan; wheel diameter/separation, chassis dimensions/mass/CoG and caster geometry. Review emergency stop and independent safety chain before any physical motion trial.

## Sprint status

Sprint 01 is **not complete**. The software architecture and source foundation have been written, but Definition of Done build, Gazebo, controller, motion, sensor and automated tests remain BLOCKED until the Raspberry Pi has the approved Docker/ROS Jazzy container runtime and a software integration run passes. Hardware Validation is separately BLOCKED until a known RPLIDAR is connected.
