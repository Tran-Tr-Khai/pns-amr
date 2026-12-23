# Báo cáo Sprint 01 — Robotics Foundation

Ngày cập nhật: 2026-12-23.

## A. Implementation summary

Đã triển khai cấu trúc ROS 2 workspace với năm package: robot description, bringup, Gazebo simulation, simulation control và diagnostics. Robot Xacro có chassis, drive wheels, swivel caster, LiDAR/IMU/camera frames và hai compartment marker; mọi kích thước/khối lượng là simulation defaults. TF ownership tách `robot_state_publisher` khỏi `diff_drive_controller`; không có publisher `map -> odom`.

Simulation profile dùng `gz_ros2_control/GazeboSimSystem`, position feedback và `diff_drive_controller` Jazzy với `TwistStamped`, velocity/acceleration limits và timeout. Factory SDF có aisle, machines, storage, loading/unloading, obstacle và charging geometry. `ros_gz_bridge` ánh xạ scan, IMU và clock. RViz có cấu hình simulation và LiDAR. Diagnostics node xuất CPU/memory/disk/temp nếu có, topic freshness/frequency, clock, ROS graph và controller status.

LiDAR vendor source được tham chiếu bằng VCS commit cố định; launch model/serial path rõ ràng, S2E có nhánh UDP riêng. Không có code điều khiển motor thật. PowerShell workflow tạo deployment directory mới, remote build/test/log/health/stop scripts được thêm.

Đã sửa lỗi phát hiện khi chạy trực tiếp trên Linux. Các scripts tạm tắt Bash nounset khi nạp ROS setup files. Diagnostics serialize trường level đúng kiểu ROS 2 Jazzy. Gazebo world nạp Sensors và Imu systems, lidar dùng GPU lidar, launch tự đặt đường dẫn thư viện `gz_ros2_control`. Đảo chiều joint axis của bánh chủ động để dấu chuyển động thân xe khớp với odometry. Acceptance test chạy trong ROS domain/Gazebo partition riêng, kiểm tra chuyển động từ cả odometry lẫn pose thật của model trong Gazebo. RViz giảm kích thước scan, tắt nhãn TF và ẩn trail odometry mặc định.

## B. Environment summary

Linux local là Ubuntu 24.04 x86_64, Intel Core i5-12450HX, ROS 2 Jazzy và Gazebo Sim 8.11.0. Pi là Debian 12 ARM64, Raspberry Pi 5 Model B Rev 1.0, Cortex-A76 4 cores, 4 GiB RAM, 117 GiB root NVMe filesystem. Trên Pi, `docker`, ROS 2, `colcon` và `gz` không có trong PATH; Docker service inactive. Chi tiết ở [environment report](environment-report.md).

## C. Test and acceptance report

| Test | Expected | Actual/evidence | Status |
|---|---|---|---|
| ENV-01 target audit | Pi OS/CPU/RAM/storage/USB/ROS/Docker identified | SSH read-only checks; Debian 12, ARM64, 4 cores, 4 GiB, Docker/ROS/Gazebo absent, USB root hubs only | PASS (audit only) |
| DEP-01 SSH access | Non-destructive authenticated access | SSH session to `admin@mro-rasp-02` succeeded | PASS |
| DEP-02 deploy | Project copied to a new remote path | SCP/extract succeeded at `/home/admin/pns-amr-deploy/sprint01-20261223-152115` | PASS |
| BUILD-01 local workspace | All ROS packages build on installed Jazzy | `bash scripts/build.sh` passed; 5 packages finished on local AMD64 | PASS |
| BUILD-02 Pi image/workspace | Docker image and all ROS packages build on ARM64 Jazzy | `remote-build.ps1` cannot run because target reports `docker` unavailable | BLOCKED |
| STATIC-01 XML/YAML source | Package XML, SDF, Xacro and YAML parse | `scripts/validate_static.sh` passed on local Linux | PASS |
| STATIC-02 Python syntax | Python source compiles | `python3 -m compileall` passed as part of local validation | PASS |
| UNIT-01 diagnostics | ROS message level and status helpers pass | `colcon test` discovered and passed 5 tests locally after adding controller timeout coverage | PASS |
| STATIC-03 shell syntax | Bash scripts parse | `bash -n` passed for project shell scripts on local Linux | PASS |
| STATIC-04 PowerShell syntax | Remote scripts parse | PowerShell parser passed for 6 scripts | PASS |
| STATIC-05 Compose schema | Compose configuration is valid | Base and LiDAR overlay `docker compose config --quiet` passed; no daemon required | PASS |
| STATIC-06 YAML/lint/Xacro | Project YAML parses, Python lint passes, URDF expands/checks | `scripts/validate_static.sh` passed, including Flake8 and `check_urdf` | PASS |
| SIM-01 factory/headless spawn | Gazebo world starts and robot spawns | Gazebo Sim 8.11.0; local headless acceptance passed | PASS |
| CTRL-01 controllers | Manager and both controllers active | Both controllers reported active during acceptance | PASS |
| TF-01 frames | Required TF paths exist; no fake map edge | Acceptance checked odom/base/sensor frames and absence of map→odom | PASS |
| SENSOR-01 simulated sensors | `/scan`, `/imu/data` and clock publish | Acceptance received repeated LiDAR and IMU messages and clock | PASS |
| MOTION-01 | Directions and timeout | Latest acceptance measured odometry/Gazebo body motion of +0.180 m forward and -0.180 m reverse. Left turn was +1.080/+1.079 rad and right turn -1.079/-1.085 rad. After timeout, wheel speed reached 0.000 rad/s, Gazebo braking distance was 0.038 m, and drift over the next interval was 0.000 m. | PASS |
| DIAG-01 diagnostics | Status array tracks host, sensors, controller and clock | Diagnostics ran in Gazebo; 5 package tests passed | PASS |
| PERF-01 local host snapshot | Identify memory and CPU load sources | 11 GiB RAM, 5.2 GiB available, 1.2 GiB swap used; no sustained swap activity in follow-up samples. Gazebo GUI/server and RViz used about 1.0 GiB RSS combined and roughly 2.9 CPU cores. RTX 2050 showed 12 MiB used and no Gazebo/RViz process; Gazebo EGL warnings remained with PRIME offload env | OBSERVED |
| HW-01 physical LiDAR | Model, serial, scan rate and RViz confirmed | Pi shows only USB root hubs; no serial device | BLOCKED (hardware absent) |
| SAFE-01 motor boundary | No real hardware interface or physical command | Only Gazebo simulation system is defined; physical interface absent | PASS (source review) |

ROS runtime and headless motion acceptance are verified on the local Linux AMD64 host. Raspberry Pi build/runtime and physical LiDAR remain unverified because Docker/ROS/Gazebo and a LiDAR are unavailable on that target. The RViz configuration was cleaned up, but its visual result still needs confirmation after RViz reloads it. The local RTX 2050 was not used by Gazebo/RViz in the resource snapshot; the test logged EGL initialization warnings, and setting PRIME offload variables did not change that. No system graphics settings were modified.

## D. Quick start

On the local Ubuntu machine, use:

```bash
bash scripts/build.sh
bash scripts/test.sh
bash scripts/validate_static.sh
bash scripts/test_simulation.sh
```

An earlier source snapshot is deployed at `/home/admin/pns-amr-deploy/sprint01-20261223-152115`. After Docker is made available on the Pi, deploy the current source and then run the remote scripts:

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
- The Pi still needs Docker/Compose and an approved ROS/Gazebo runtime. The current fixes have not been deployed to the Pi.
- Physical RPLIDAR model and connection are unknown; no hardware validation is possible yet.
- RViz visual confirmation after reload and the 30-minute soak test are not verified.
- Local Gazebo/RViz hardware acceleration needs a host graphics-driver/PRIME check; no project-side renderer workaround was confirmed.
- Simulation values require mechanical measurements and controller calibration.

## F. Sprint 02 entry conditions

Before implementing a real motor profile, record motor model and rated voltage/current/gearbox/speed/torque; encoder type, voltage and counts-per-revolution; motor driver model, logic/power ranges and command interface; MCU model and firmware protocol; battery chemistry/BMS/discharge limits, fuse and isolation plan; wheel diameter/separation, chassis dimensions/mass/CoG and caster geometry. Review emergency stop and independent safety chain before any physical motion trial.

## Sprint status

Sprint 01 is **not complete**. Local AMD64 build, automated tests, Gazebo, controllers, TF, simulated sensors, and motion acceptance pass. RViz visual confirmation and ARM64 deployment on the Pi remain unverified. Hardware Validation is separately BLOCKED until a known RPLIDAR is connected and tested.

## Rà soát sâu và sửa lỗi ngày 2026-12-23

### P0 — Timestamp lệnh vận tốc trong README

Publisher ROS CLI dùng giờ mô phỏng với `--use-sim-time`. Bài thử lỗi trước đó cho thấy phiên bản dùng giờ máy di chuyển từ x=0,1266 đến x=0,2579 m sau khi publisher kết thúc. Bài thử lại với cờ mới cho vị trí x=0,132016 m ở hai lần đo cách nhau 0,5 giây, độ trôi 0 m. Lỗi tái hiện đã được sửa và xác nhận.

### P1 — Diagnostics, timestamp và đo hướng

- Cấu hình LiDAR dùng danh sách controller rỗng và khiến ROS 2 Jazzy báo `ParameterUninitializedException`. Diagnostics nay coi danh sách rỗng là không yêu cầu controller. Node chạy liên tục 4 giây với cấu hình LiDAR mà không crash.
- Acceptance gửi timestamp từ odometry của chính controller và xử lý `/clock` sau khi truy vấn Gazebo. Lượt test cuối không có cảnh báo lệnh quá hạn trong log.
- Acceptance trước đây chụp odometry trước đoạn dừng nhưng chụp pose Gazebo sau đoạn dừng, làm góc quay không cùng khoảng đo. Đã đồng bộ mốc sau dừng cho tiến/lùi/quay. Lượt cuối đo odometry/Gazebo lần lượt +1,080/+1,079 rad khi quay trái và -1,079/-1,085 rad khi quay phải.
- Diagnostics bỏ qua đúng race chuyển đổi message chỉ khi ROS đã shutdown. Log acceptance cuối không còn traceback lúc Ctrl-C.
- Truy vấn controller có timeout 2 giây. Unit test mới xác nhận yêu cầu treo xóa trạng thái `active` cũ và chuyển sang WARN.

### P2 — Timeout chuyển động và vòng đời launch

- Acceptance xác nhận bánh và thân xe đã chuyển động trước khi chờ timeout. Sau 1,2 giây mô phỏng, tốc độ bánh là 0 rad/s. Lượt cuối đo quãng phanh Gazebo từ pose sau lệnh là 0,038 m và độ trôi ở khoảng theo dõi tiếp theo là 0 m.
- Launch nay dừng các node còn lại nếu tiến trình Gazebo thoát. Thử nghiệm kill đúng tiến trình Gazebo thuộc launch test riêng và xác nhận launch đóng.
- Đã kiểm tra cả hai callback spawner bằng mã thoát giả lập 0 và 1. Khi khởi động controller lỗi, launch yêu cầu dừng. Chưa gây lỗi trực tiếp trên tiến trình spawner.
