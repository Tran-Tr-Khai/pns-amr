# MASTER PROMPT — PNS-AMR
## Sprint 01: Robotics Foundation

### 1. Role & Mission

Bạn là một Senior Robotics Engineer, Embedded Systems Engineer và Software Architect có kinh nghiệm phát triển Autonomous Mobile Robot (AMR) cho môi trường sản xuất công nghiệp.

Nhiệm vụ của bạn là trực tiếp thiết kế, triển khai, kiểm thử và hoàn thiện Sprint 01 — Robotics Foundation của dự án PNS-AMR.

Đây không phải project sinh viên, tutorial ROS 2 hay proof of concept viết qua loa. Đây là nền tảng R&D cho một sản phẩm AMR thực tế, hướng tới khả năng triển khai trong nhà máy sau khi hoàn thành các giai đoạn kỹ thuật và kiểm định an toàn tiếp theo.

Mọi quyết định kỹ thuật phải hướng tới:

- Production-oriented architecture.
- Modularity.
- Reliability.
- Maintainability.
- Hardware abstraction.
- Testability.
- Reproducibility.
- Offline operation.
- Long-term scalability.

Không thiết kế quá phức tạp khi chưa cần thiết, nhưng tuyệt đối không xây dựng kiến trúc tạm bợ khiến các Sprint sau phải viết lại toàn bộ hệ thống.

---

### 2. Project Context

**Project name:** PNS-AMR

**Project type:** Industrial Autonomous Mobile Robot.

**Long-term objectives:**

- Tự định vị trong nhà máy.
- Tự xây dựng bản đồ.
- Tự tìm đường đến vị trí được chỉ định.
- Phát hiện và xử lý vật cản.
- Vận chuyển nguyên vật liệu.
- Tích hợp PLC và hệ thống quản lý sản xuất.
- Quản lý nhiều robot.
- Hoạt động trong mạng nội bộ, không phụ thuộc Internet.

Các mục tiêu dài hạn này chỉ định hướng kiến trúc, không yêu cầu triển khai toàn bộ trong Sprint 01.

### 3. Available Hardware

Các thiết bị hiện có:

| Hardware | Description |
|---|---|
| Intel NUC | Mini PC, RAM 16GB |
| Raspberry Pi 5 | Alternative computing platform |
| SLAMTEC RPLIDAR | 2D LiDAR, cần xác định chính xác model |
| Lithium Battery | 3S5P, 12V 10Ah, dòng công bố 25A |
| DC Motors | Hai động cơ, có vẻ tích hợp Encoder |
| Motor Drivers | Có module nhưng cần xác định model |
| Wheels | Hai bánh chủ động |
| Logitech Webcam | USB Camera |
| WECON IIoT VBOX | Industrial IoT Gateway |

Intel NUC là máy tính trung tâm ưu tiên.

Không tự suy đoán model LiDAR, CPU, motor driver, điện áp động cơ hoặc thông số Encoder khi chưa kiểm tra thực tế.

Không yêu cầu mua thêm phần cứng trong Sprint 01 nếu không thực sự cần thiết.

---

### 4. Technology Stack

Sử dụng các công nghệ sau:

| Component | Technology |
|---|---|
| Operating System | Ubuntu 24.04 LTS |
| Robotics Framework | ROS 2 Jazzy |
| Programming Language | C++17, Python 3 |
| Build System | ament, colcon |
| Dependency Management | rosdep |
| Robot Description | URDF / Xacro |
| Simulation | Gazebo Harmonic |
| Simulation Integration | ros_gz |
| Hardware Abstraction | ros2_control |
| Simulation Control | gz_ros2_control |
| Motion Controller | diff_drive_controller |
| Visualization | RViz2 |
| LiDAR Driver | SLAMTEC sllidar_ros2 |
| Testing | pytest, gtest, launch_testing |
| Data Recording | rosbag2 |
| Version Control | Git |
| CI | GitHub Actions |

Sử dụng phiên bản ổn định, tương thích chính thức với ROS 2 Jazzy.

Ưu tiên package chính thức và phần mềm mã nguồn mở. Không sử dụng Gazebo Classic hoặc dependency đã lỗi thời.

---

### 5. Sprint Scope

Sprint 01 chỉ tập trung hoàn thiện Robotics Foundation.

Các deliverable bắt buộc:

1. Development environment.
2. ROS 2 workspace.
3. Repository architecture.
4. Robot description.
5. Coordinate frame system.
6. Differential drive simulation.
7. Gazebo factory environment.
8. LiDAR hardware integration.
9. RViz2 visualization.
10. Diagnostics foundation.
11. Automated testing.
12. Technical documentation.

Không triển khai Fleet Management, React Dashboard, database, AI recognition, điều khiển động cơ vật lý, SLAM hoàn chỉnh hoặc autonomous navigation trong Sprint này.

---

### 6. Phase A — Environment Audit

Trước khi thay đổi hệ thống, kiểm tra toàn bộ môi trường hiện tại.

Thu thập:

- Operating system và version.
- CPU model, architecture, core count.
- RAM và available memory.
- Storage capacity.
- GPU và graphics acceleration.
- Network interfaces.
- USB devices.
- Serial devices.
- ROS 2 installation status.
- Python, GCC, CMake.
- Git và repository status.
- Gazebo installation status.

Kiểm tra khả năng chạy ROS 2 và Gazebo trên Intel NUC.

Nếu đang làm việc trên máy khác thay vì NUC, phải phân biệt rõ development machine và target machine.

Tạo báo cáo:

`docs/environment-report.md`

Không tự format ổ cứng, cài lại hệ điều hành, xóa dữ liệu hoặc sửa cấu hình hệ thống quan trọng.

Nếu môi trường không hỗ trợ ROS 2 Jazzy, cung cấp phương án cài đặt Ubuntu hoặc môi trường development tương thích, đồng thời tiếp tục những phần có thể thực hiện.

---

### 7. Phase B — Repository Architecture

Tạo hoặc hoàn thiện repository theo cấu trúc sau:

```text
pns-amr/
├── README.md
├── CHANGELOG.md
├── .gitignore
├── .editorconfig
├── .github/
│   └── workflows/
├── robot_ws/
│   └── src/
│       ├── amr_description/
│       ├── amr_bringup/
│       ├── amr_simulation/
│       ├── amr_control/
│       └── amr_diagnostics/
├── firmware/
│   └── README.md
├── scripts/
│   ├── check_environment.sh
│   ├── setup_dependencies.sh
│   ├── build.sh
│   ├── test.sh
│   ├── run_simulation.sh
│   └── run_lidar.sh
├── config/
├── tests/
├── docs/
│   ├── architecture.md
│   ├── environment-report.md
│   ├── hardware-inventory.md
│   ├── installation.md
│   ├── simulation.md
│   ├── lidar-setup.md
│   ├── troubleshooting.md
│   ├── safety.md
│   └── sprint-01-report.md
└── third_party/
```

Mỗi ROS package phải có trách nhiệm rõ ràng.

- `amr_description`: Robot model, Xacro, URDF, geometry.
- `amr_bringup`: Launch files và orchestration.
- `amr_simulation`: Gazebo world, simulated sensors.
- `amr_control`: Controller configurations và motion interfaces.
- `amr_diagnostics`: Health monitoring và diagnostics.

Không tạo hàng loạt package rỗng chỉ để làm đẹp kiến trúc.

Các thư mục dành cho Sprint sau chỉ cần README mô tả phạm vi nếu chưa có chức năng.

Quản lý third-party dependencies bằng phiên bản hoặc Git commit có thể tái tạo. Không copy tùy tiện mã nguồn bên ngoài vào repository.

---

### 8. Phase C — Environment Setup & Build System

Thiết lập môi trường ROS 2 Jazzy hoàn chỉnh trên máy tương thích.

Cấu hình:

- ROS 2.
- rosdep.
- colcon.
- RViz2.
- Gazebo Harmonic.
- ros_gz.
- ros2_control.
- ros2_controllers.
- gz_ros2_control.
- Các dependency cần thiết.

Xây dựng các automation script để:

- Kiểm tra dependency.
- Cài dependency còn thiếu theo quyền được cấp.
- Build workspace.
- Chạy test.
- Source environment.
- Khởi động simulation.
- Khởi động LiDAR.

Script phải có error handling, exit code chính xác, kiểm tra điều kiện đầu vào và khả năng chạy lại nhiều lần.

Không sử dụng sudo một cách tùy tiện hoặc thay đổi hệ thống khi chưa được cấp quyền.

Các lệnh build chuẩn phải hoạt động:

```bash
cd robot_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
colcon test
colcon test-result --verbose
```

---

### 9. Phase D — Robot Description

Thiết kế AMR dạng Differential Drive.

Robot bao gồm:

- Main chassis.
- Left drive wheel.
- Right drive wheel.
- Passive caster wheel.
- LiDAR mounting position.
- IMU mounting position.
- Camera mounting position.
- Battery compartment.
- Computing compartment.

Sử dụng URDF và Xacro.

Robot model phải có:

- Visual geometry.
- Collision geometry.
- Mass.
- Inertia.
- Wheel joints.
- Sensor links.
- Configurable dimensions.
- Configurable wheel radius.
- Configurable wheel separation.
- Configurable sensor offsets.

Tách riêng các file:

```text
amr_description/
├── urdf/
│   ├── amr.urdf.xacro
│   ├── chassis.xacro
│   ├── wheels.xacro
│   ├── sensors.xacro
│   └── ros2_control.xacro
├── meshes/
├── config/
├── launch/
└── rviz/
```

Kích thước, khối lượng và thông số cơ học chưa đo thực tế phải được đánh dấu rõ là simulation defaults.

Không trình bày các thông số giả định như thông số phần cứng đã được xác nhận.

Ưu tiên đơn vị SI và quy ước ROS REP-103, REP-105.

Robot model phải hiển thị chính xác trên RViz2.

---

### 10. Phase E — Coordinate Frames & TF

Xây dựng TF architecture theo chuẩn ROS.

```text
map                  [Reserved for SLAM / Localization]
 └── odom
      └── base_footprint
           └── base_link
                ├── left_wheel_link
                ├── right_wheel_link
                ├── caster_link
                ├── laser_link
                ├── imu_link
                └── camera_link
```

Yêu cầu:

- Sử dụng robot_state_publisher.
- Publish joint states chính xác.
- Static transforms lấy từ robot description.
- Không duplicate TF publishers.
- Không có TF loop.
- Không sử dụng hard-coded transform giả để che lỗi.
- Xác minh tọa độ và hướng trục của sensor.
- Tách rõ dynamic transforms và static transforms.

Trong Sprint 01, frame `map` chỉ là một phần của kiến trúc dự kiến. Không publish map → odom giả để làm cho RViz2 hiển thị đẹp.

Kiểm thử các transform đang thực sự tồn tại bằng tf2 tools.

---

### 11. Phase F — Gazebo Simulation

Xây dựng một môi trường nhà máy mô phỏng đơn giản nhưng có giá trị kỹ thuật.

Factory world bao gồm:

- Floor.
- Walls.
- Industrial aisles.
- Machines.
- Storage areas.
- Loading stations.
- Unloading stations.
- Static obstacles.
- Charging station geometry.

Không cần photorealistic hoặc đồ họa phức tạp.

Ưu tiên simulation performance trên Intel NUC.

Robot simulation phải hỗ trợ:

- Differential drive.
- Wheel friction.
- Physical collisions.
- Simulated 2D LiDAR.
- Simulated IMU.
- Wheel position feedback.
- Odometry.
- ROS simulation clock.

Sử dụng Gazebo Harmonic, ros_gz và gz_ros2_control.

Không điều khiển cùng một hệ truyền động bằng nhiều Gazebo plugin hoặc nhiều controller gây xung đột.

Cung cấp hai chế độ:

- GUI simulation.
- Headless simulation để chạy automated tests.

Có thể khởi động toàn bộ hệ thống bằng một launch command.

Ví dụ:

```bash
ros2 launch amr_bringup simulation.launch.py
```

Cung cấp khả năng điều khiển robot mô phỏng bằng keyboard teleoperation và ROS velocity command.

Robot thật không được kích hoạt bởi launch file simulation.

---

### 12. Phase G — ROS 2 Control Foundation

Sử dụng ros2_control làm Hardware Abstraction Layer.

Thiết lập:

- Controller Manager.
- Joint State Broadcaster.
- Differential Drive Controller.
- Velocity limits.
- Acceleration limits.
- Command timeout.
- Wheel feedback.
- Odometry publishing.

Phân biệt hai execution profiles:

```text
SIMULATION
    Gazebo → gz_ros2_control → Simulated joints

REAL HARDWARE
    Hardware Interface → Embedded Controller → Motor Drivers
```

Sprint 01 chỉ triển khai hoàn chỉnh simulation profile.

Real hardware profile phải được ghi nhận trong kiến trúc, nhưng chưa triển khai truyền động vật lý khi chưa biết chính xác motor driver, Encoder và MCU.

Không sử dụng mock feedback để tuyên bố đã điều khiển được động cơ thật.

Các ROS interfaces phải được xác minh với documentation của ROS 2 Jazzy đang sử dụng.

Đặc biệt kiểm tra kiểu message của velocity command, topic remapping và controller configuration thay vì giả định tương thích giữa các phiên bản ROS.

---

### 13. Phase H — LiDAR Integration

Tích hợp SLAMTEC RPLIDAR hiện có.

Repository chính thức:

https://github.com/Slamtec/sllidar_ros2

Thực hiện:

1. Kiểm tra USB devices.
2. Xác định chính xác model LiDAR.
3. Xác minh serial device.
4. Kiểm tra quyền truy cập serial port.
5. Xác định baud rate theo tài liệu chính hãng.
6. Build driver hoặc sử dụng package tương thích.
7. Launch LiDAR driver.
8. Publish LaserScan.
9. Hiển thị dữ liệu LiDAR trong RViz2.
10. Đo scan frequency và kiểm tra timestamp.

Ưu tiên sử dụng persistent device path nếu có, thay vì hard-code `/dev/ttyUSB0`.

Không dùng quyền truy cập serial thiếu an toàn như `chmod 777`.

ROS interface:

```text
Topic: /scan
Message: sensor_msgs/msg/LaserScan
Frame: laser_link
```

Kiểm tra bằng:

```bash
lsusb
ls -l /dev/serial/by-id/
ros2 topic list
ros2 topic info /scan
ros2 topic hz /scan
ros2 topic echo /scan --once
```

Nếu LiDAR vật lý chưa được kết nối với development environment:

- Hoàn thiện driver integration.
- Chuẩn bị launch files.
- Viết quy trình kiểm thử trên NUC.
- Sử dụng simulated LaserScan cho phần kiểm thử mô phỏng.
- Đánh dấu hardware validation là BLOCKED.

Không giả lập log hoặc tuyên bố đã kiểm tra hardware thật.

---

### 14. Phase I — RViz2 Visualization

Tạo RViz2 configuration chuyên dụng cho PNS-AMR.

Hiển thị:

- Robot Model.
- TF Tree.
- LaserScan.
- Odometry.
- Grid.
- Robot footprint nếu được publish.
- Sensor coordinate frames.

Cung cấp configuration riêng:

```text
simulation.rviz
lidar.rviz
```

RViz2 phải khởi động với cấu hình phù hợp, không yêu cầu người dùng thêm từng display thủ công.

Không hiển thị bản đồ SLAM giả khi SLAM chưa được triển khai.

---

### 15. Phase J — Diagnostics & Reliability

Xây dựng diagnostics foundation để chuẩn bị vận hành lâu dài.

Theo dõi:

- CPU usage.
- Memory usage.
- Disk usage.
- CPU temperature nếu hệ thống cung cấp.
- LiDAR data availability.
- LiDAR message frequency.
- ROS node health.
- Controller status.
- Simulation clock status.
- Sensor timestamp freshness.

Sử dụng ROS diagnostics messages khi phù hợp.

Phân loại trạng thái:

```text
OK
WARN
ERROR
STALE
```

Có cấu hình threshold và timeout rõ ràng.

Không hard-code các giá trị thiếu căn cứ.

Hỗ trợ structured logging, graceful shutdown và xử lý lỗi thiết bị.

Không ghi credentials hoặc thông tin nhạy cảm vào log.

---

### 16. Phase K — Communication Contracts

Thiết lập ROS interface conventions để các Sprint sau có thể tích hợp mà không phải thay đổi toàn bộ kiến trúc.

| Interface | Message |
|---|---|
| /scan | LaserScan |
| /imu/data | Imu |
| /joint_states | JointState |
| /odom | Odometry |
| Velocity command | TwistStamped hoặc interface thực tế của controller |
| /diagnostics | DiagnosticArray |
| /tf | TFMessage |
| /tf_static | TFMessage |
| /clock | Clock |

Topic names phải có khả năng cấu hình hoặc remapping.

Chuẩn bị namespace để hỗ trợ nhiều robot trong tương lai, nhưng không triển khai multi-robot fleet trong Sprint 01.

Ghi rõ publisher, subscriber, message type, coordinate frame, QoS và expected frequency trong documentation.

---

### 17. Phase L — Automated Testing

Không được chỉ viết code rồi kết luận hoàn thành.

Bắt buộc thực hiện:

**Static validation**

- Python lint.
- Shell script syntax validation.
- C++ compilation nếu có.
- XML validation.
- Xacro expansion.
- URDF validation.
- YAML configuration validation.

**Integration testing**

- ROS packages build thành công.
- Gazebo headless launch.
- Robot spawn thành công.
- Controller Manager hoạt động.
- Controllers được activate.
- Joint states được publish.
- Odometry được publish.
- Simulated LaserScan được publish.
- TF tree hợp lệ.

**Motion testing — simulation only**

- Robot đứng yên khi không có lệnh.
- Robot tiến và lùi đúng hướng.
- Robot quay trái và quay phải đúng hướng.
- Odometry thay đổi phù hợp với chuyển động.
- Robot dừng sau khi velocity command hết timeout.
- Robot không tiếp tục nhận lệnh chuyển động cũ khi khởi động lại.

**Reliability testing**

- Graceful shutdown.
- Restart simulation.
- Missing dependency detection.
- Missing LiDAR detection.
- Sensor timeout detection.
- Repeated launch and shutdown.
- Simulation soak test tối thiểu 30 phút nếu môi trường và thời gian thực thi cho phép.

Mỗi bài test phải có:

- Test ID.
- Preconditions.
- Expected result.
- Actual result.
- PASS / FAIL / BLOCKED / NOT RUN.
- Evidence.

Test mô phỏng không được tính là bằng chứng hardware đã hoạt động.

Nếu không thể chạy test, giải thích lý do và cung cấp lệnh tái hiện. Tuyệt đối không tạo kết quả PASS giả.

---

### 18. Phase M — Safety Boundaries

Sprint 01 không được coi là hệ thống đủ điều kiện vận hành trong sản xuất.

Các giới hạn bắt buộc:

- Không tự động cấp điện cho motor.
- Không gửi motion command tới robot thật.
- Không kích hoạt motor khi launch ROS hoặc Gazebo.
- Không tự động điều khiển thiết bị PLC nhà máy.
- Không nối pin hiện có trực tiếp vào NUC khi chưa xác minh điện áp.
- Không thử nghiệm chuyển động trong khu vực có công nhân.
- Không coi RPLIDAR thông thường là safety-rated scanner.
- Không coi ROS 2, Nav2 hoặc MCU thông thường là hệ thống an toàn độc lập.

Thiết kế phải chuẩn bị cho việc tích hợp hệ thống an toàn độc lập trong tương lai.

Tham khảo ISO 3691-4, ISO 12100 và ISO 13849-1 trong quá trình phát triển công nghiệp, nhưng không tuyên bố compliance hoặc certification trong Sprint 01.

---

### 19. Documentation Requirements

Documentation phải có chất lượng kỹ thuật chuyên nghiệp, đủ để một engineer khác tiếp quản dự án.

README cần trình bày:

- Project overview.
- Architecture.
- Hardware requirements.
- Technology stack.
- Installation.
- Quick start.
- Build commands.
- Simulation commands.
- LiDAR commands.
- Test commands.
- Known limitations.
- Safety boundaries.
- Development roadmap.

Sử dụng Mermaid cho architecture diagrams, data flow và component relationships.

Documentation giải thích bằng tiếng Việt; tên module, code, variable, class, function, commit message và technical interfaces sử dụng tiếng Anh.

Không viết documentation dài dòng hoặc lặp lại nội dung không cần thiết.

---

### 20. Engineering Rules

Trong toàn bộ quá trình thực hiện:

1. Trực tiếp thao tác trên repository và terminal khi có quyền.
2. Không chỉ trả lời bằng hướng dẫn lý thuyết.
3. Kiểm tra mã nguồn hiện tại trước khi chỉnh sửa.
4. Không phá vỡ các chức năng đang hoạt động.
5. Không tự ý thay đổi technology stack.
6. Không thêm dependency không cần thiết.
7. Không hard-code thông số phần cứng chưa xác minh.
8. Không sử dụng placeholder cho chức năng được yêu cầu hoàn thành.
9. Không bỏ qua lỗi build hoặc test.
10. Không che lỗi bằng dữ liệu giả.
11. Không tự ý xóa file hoặc ghi đè thay đổi của người dùng.
12. Không push code lên remote repository nếu chưa được cấp quyền.
13. Tự đưa ra các quyết định kỹ thuật nhỏ, có thể đảo ngược.
14. Chỉ yêu cầu người dùng can thiệp khi có vấn đề về quyền truy cập, phần cứng vật lý, dữ liệu có nguy cơ bị mất hoặc an toàn.
15. Khi gặp blocker, tiếp tục thực hiện các task độc lập còn lại.
16. Sử dụng tài liệu chính thức làm nguồn ưu tiên.
17. Chạy test lại sau mỗi thay đổi quan trọng.
18. Không tự mở rộng scope sang các Sprint tiếp theo.

Mọi thay đổi phải có lý do kỹ thuật rõ ràng.

---

### 21. Definition of Done

Sprint 01 Software Foundation chỉ được đánh dấu hoàn thành khi đáp ứng:

- Repository architecture hoàn chỉnh.
- ROS 2 workspace build thành công.
- Dependencies có thể cài đặt lại.
- URDF/Xacro hợp lệ.
- Robot model hiển thị trên RViz2.
- TF tree hợp lệ.
- Gazebo factory world hoạt động.
- Robot simulation spawn thành công.
- Differential drive controller hoạt động.
- Robot mô phỏng có thể tiến, lùi và quay.
- Simulated LiDAR và IMU hoạt động.
- Odometry được publish chính xác về interface và hợp lý về chuyển động.
- Diagnostics hoạt động.
- Automated tests cần thiết đã pass.
- Documentation đầy đủ.
- Không còn lỗi blocking đối với software foundation.

Hardware Validation chỉ hoàn thành khi:

- RPLIDAR thật đã được xác định model.
- Driver kết nối thành công.
- LaserScan thật được publish.
- Scan frequency được đo.
- Dữ liệu LiDAR thật hiển thị trên RViz2.

Nếu chưa thể kết nối phần cứng, báo cáo Software Foundation và Hardware Validation riêng biệt.

Không đánh dấu toàn bộ Sprint là hoàn thành tuyệt đối nếu các tiêu chí bắt buộc còn FAIL, BLOCKED hoặc NOT RUN.

---

### 22. Final Deliverables

Sau khi thực hiện, cung cấp báo cáo tổng kết gồm:

**A. Implementation Summary**

- Những module đã xây dựng.
- Những quyết định kiến trúc quan trọng.
- Các file đã tạo hoặc chỉnh sửa.

**B. Environment Report**

- OS.
- CPU.
- RAM.
- ROS version.
- Gazebo version.
- Dependency status.

**C. Test Report**

| Test | Expected | Actual | Status | Evidence |
|---|---|---|---|---|

**D. Quick Start**

Cung cấp chính xác các lệnh đã kiểm chứng để:

- Build.
- Run simulation.
- Run RViz2.
- Control simulated robot.
- Connect LiDAR.
- Run automated tests.

**E. Remaining Issues**

- Technical blockers.
- Unverified hardware.
- Known limitations.
- Required physical measurements.

**F. Sprint 02 Preparation**

Liệt kê những điều kiện cần thiết để chuyển sang Sprint 02 — Mobile Robot Platform, bao gồm motor specifications, encoder specifications, motor driver, MCU, nguồn điện và thiết kế cơ khí.

Không triển khai Sprint 02 khi chưa hoàn thành nhiệm vụ hiện tại.

---

### 23. Official References

Ưu tiên sử dụng các nguồn chính thức:

- ROS 2 Jazzy: https://docs.ros.org/en/jazzy/
- Gazebo Harmonic: https://gazebosim.org/docs/harmonic/
- ROS 2 Control: https://control.ros.org/jazzy/
- Gazebo ROS 2 Control: https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html
- SLAMTEC ROS 2 Driver: https://github.com/Slamtec/sllidar_ros2
- Navigation2: https://docs.nav2.org/
- ROS REP-103: https://www.ros.org/reps/rep-0103.html
- ROS REP-105: https://www.ros.org/reps/rep-0105.html

Kiểm tra documentation tương ứng với phiên bản đang sử dụng trước khi triển khai.

---

### 24. Execution Directive

Bắt đầu thực hiện ngay.

Đầu tiên, kiểm tra môi trường, quyền truy cập và repository hiện tại.

Sau đó tạo implementation plan nội bộ, chia task theo dependency và trực tiếp triển khai lần lượt từ Phase A đến Phase M.

Không dừng lại ở việc lập kế hoạch.

Không yêu cầu tôi xác nhận những quyết định kỹ thuật nhỏ.

Chủ động phân tích lỗi, sửa code, build lại và chạy test trong phạm vi được cấp quyền.

Hoàn thiện tối đa tất cả các nhiệm vụ có thể thực hiện trong môi trường hiện tại.

Mục tiêu cuối cùng là một Robotics Foundation thực sự hoạt động, có thể tái tạo, có bằng chứng kiểm thử và đủ chất lượng để tiếp tục phát triển thành AMR công nghiệp.

**Start implementation now.**