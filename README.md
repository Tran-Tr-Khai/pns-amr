# PNS-AMR

Nền tảng Robotics Foundation cho AMR truyền động vi sai. Sprint 01 cung cấp ROS 2 Jazzy workspace, mô tả robot tham số hóa, môi trường Gazebo Harmonic, `ros2_control` cho mô phỏng, tích hợp driver SLAMTEC có cấu hình theo model, diagnostics và kiểm thử tự động.

> Kích thước và khối lượng robot trong repo là simulation defaults, chưa phải phép đo phần cứng. Sprint 01 chưa điều khiển động cơ thật và chưa đủ điều kiện vận hành trong nhà máy.

## Bắt đầu trên Ubuntu đã có ROS 2 Jazzy và Gazebo

Mở terminal tại thư mục chứa README này. Chạy từng lệnh và dừng nếu có lỗi.

```bash
bash scripts/build.sh
bash scripts/validate_static.sh
bash scripts/test.sh
bash scripts/test_simulation.sh
```

Bạn sẽ thấy 5 package build xong, cây URDF có gốc `base_footprint`, 5 test đạt và cuối cùng là `All headless simulation acceptance checks passed.` Lệnh cuối tự mở và đóng mô phỏng. Đường dẫn log xuất hiện ở đầu lần chạy.

Muốn xem robot, chạy `bash scripts/run_simulation.sh gui`. Dùng Ctrl+C để đóng trước khi chạy test tự động. Xem [bản đồ file và cách chọn test](tests/README.md).

## Kiến trúc

```mermaid
flowchart LR
  GZ[Gazebo Harmonic<br/>factory world + robot physics] -->|joint feedback| GC[gz_ros2_control]
  GC --> CM[controller_manager]
  CM --> JSB[joint_state_broadcaster]
  CM --> DDC[diff_drive_controller]
  DDC -->|TwistStamped| W[simulated wheel joints]
  DDC -->|Odometry + odom to base_footprint TF| O["/diff_drive_controller/odom"]
  GZ -->|LaserScan, IMU, clock| BR[ros_gz_bridge]
  BR --> S[/scan]
  BR --> I[/imu/data]
  RSP[robot_state_publisher] --> TF[TF: base_footprint to sensors and wheels]
  D[amr_diagnostics] --> DIAG[/diagnostics]
  S --> D
  I --> D
  JSB --> D
```

Packages in `robot_ws/src`:

- `amr_description`: Xacro robot, sensor frames and RViz configurations.
- `amr_bringup`: simulation and explicitly configured physical LiDAR launch files.
- `amr_simulation`: low-complexity factory world for headless and GUI simulation.
- `amr_control`: simulation controller parameters only.
- `amr_diagnostics`: host resource, ROS graph, controller, clock and sensor health.

`map` is reserved for a later localization/SLAM provider. Sprint 01 does not publish a fake `map -> odom` transform. Hardware control is intentionally absent until motor driver, encoders and MCU are identified and a reviewed hardware interface is implemented.

## Hardware and platform

- Remote development/test target: Raspberry Pi 5, ARM64, Debian 12 host, Ubuntu 24.04 ROS 2 Jazzy container.
- Future compute target: Intel NUC, AMD64. `compose.yaml` supports `PNS_AMR_PLATFORM=linux/amd64`.
- Optional physical sensor: SLAMTEC RPLIDAR. The model and persistent serial path must be read from the connected device before launch.
- A physical motor driver, MCU, battery and encoder setup is not accessed by Sprint 01 launch files.

## Technology

ROS 2 Jazzy, C++-compatible ament/colcon workspace, Python 3, Xacro/URDF, Gazebo Harmonic, `ros_gz`, `gz_ros2_control`, `diff_drive_controller`, RViz2, rosdep and pytest.

## Install and build

On Raspberry Pi, use the Windows-to-Pi PowerShell workflow described in [installation](docs/installation.md). The Pi host remains Debian 12. ROS and Gazebo run in the project Ubuntu 24.04 container.

```powershell
./scripts/deploy.ps1
./scripts/remote-health.ps1
./scripts/remote-build.ps1 -ProjectPath /home/admin/pns-amr-deploy/sprint01-<timestamp>
./scripts/remote-test.ps1 -ProjectPath /home/admin/pns-amr-deploy/sprint01-<timestamp>
```

`deploy.ps1` uses direct SCP by default, so it can publish uncommitted working-tree files without pushing to a Git remote. `-Mode Git -GitRef <published-branch>` is available when `origin` exists and that ref is reachable by the Pi; Git deployment never pushes. The current checkout has no origin remote.

The current Pi audit found Docker unavailable. Build and test commands therefore remain blocked until Docker is made available on the host; no system packages were installed as part of this sprint.

Inside an approved ROS Jazzy container, the documented commands are:

```bash
cd /workspace
rosdep install --from-paths robot_ws/src --ignore-src --rosdistro jazzy -r -y
source /opt/ros/jazzy/setup.bash
cd robot_ws && colcon build --symlink-install
source install/setup.bash
colcon test
colcon test-result --verbose
bash scripts/test_simulation.sh
```

## Run simulation

GUI simulation and RViz2:

```bash
cd /workspace
source /opt/ros/jazzy/setup.bash
source robot_ws/install/setup.bash
ros2 launch amr_bringup simulation.launch.py
```

Headless integration run:

```bash
ros2 launch amr_bringup simulation_headless.launch.py
```

The simulation publishes `/scan` (`sensor_msgs/msg/LaserScan`, `laser_link`), `/imu/data` (`sensor_msgs/msg/Imu`, `imu_link`), `/joint_states`, `/diff_drive_controller/odom` (`nav_msgs/msg/Odometry`), `/tf`, `/tf_static`, `/clock`, and `/diagnostics` (`diagnostic_msgs/msg/DiagnosticArray`). Gazebo sensor output is bridged from Gazebo Transport to ROS. The controller velocity input is `/diff_drive_controller/cmd_vel` with `geometry_msgs/msg/TwistStamped`; its timeout is configured to 0.5 seconds.

## Control the simulated robot

Only issue motion commands while the simulation is running. Send stamped commands to the simulation controller:

```bash
ros2 topic pub --use-sim-time --rate 10 /diff_drive_controller/cmd_vel geometry_msgs/msg/TwistStamped "{header: {stamp: now, frame_id: base_footprint}, twist: {linear: {x: 0.10}, angular: {z: 0.0}}}"
```

Use negative `linear.x` to reverse, or zero `linear.x` and positive/negative `angular.z` to rotate. Stop the publisher with Ctrl+C; the controller command timeout also stops stale commands. This command is for the simulation profile only.

## LiDAR

First read the model label and inspect the Pi USB/serial path. For a serial model, set `SLLIDAR_MODEL` and `SLLIDAR_PORT` and run:

```bash
export SLLIDAR_MODEL=a1
export SLLIDAR_PORT=/dev/serial/by-id/<verified-device>
ros2 launch amr_bringup lidar.launch.py model:="$SLLIDAR_MODEL" serial_port:="$SLLIDAR_PORT"
```

Replace the example model with the verified label. The official model-specific launch provides its serial baud default. For S2E, provide verified `udp_ip`/`udp_port` launch arguments. The launch refuses an empty model or connection path. See [LiDAR setup](docs/lidar-setup.md).

## Test and validation

```bash
cd /workspace
source /opt/ros/jazzy/setup.bash
source robot_ws/install/setup.bash
cd robot_ws
colcon test --event-handlers console_direct+
colcon test-result --verbose
```

This repo includes diagnostics helper unit tests and a headless launch/motion acceptance script. The report records individual build, launch, motion, sensor and hardware acceptance outcomes; none are marked PASS without execution evidence. Current verification status is in [Sprint 01 report](docs/sprint-01-report.md).

## Known limitations and safety

- Gazebo and ROS integration is not yet built or runtime-verified on the Pi because Docker is missing there.
- LiDAR hardware is not connected to the Pi. Model, baud behavior, scan rate and RViz data remain unverified.
- Physical dimensions, wheel separation, wheel radius, masses and sensor offsets are simulation defaults.
- No physical motor interface, battery wiring, PLC control, SLAM, navigation, fleet service or dashboard is included.
- Do not energize motors or send commands to the real robot. RPLIDAR is not a safety-rated scanner; ROS 2 and this software are not an independent safety system.
- No ISO compliance or certification is claimed.

## Roadmap

Sprint 01: Robotics Foundation. Sprint 02 is gated on identification and measurement of motor/encoder specifications, motor driver and MCU, power and electrical interfaces, and mechanical dimensions. See the Sprint report. No Sprint 02 work is included here.
