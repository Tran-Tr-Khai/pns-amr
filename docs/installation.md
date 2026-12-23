# Cài đặt và build

Chạy các lệnh từ thư mục chứa [README](../README.md).

## Ubuntu 24.04

Máy cần ROS 2 Jazzy Desktop, Gazebo Harmonic, ros_gz, gz_ros2_control, ros2_controllers, colcon và rosdep. Nếu đã có đủ như trên máy Linux của dự án, chuyển thẳng đến bước build.

Trên máy đã cấu hình kho apt ROS 2 Jazzy, cài các gói sau.

```bash
sudo apt update
sudo apt install ros-jazzy-desktop ros-jazzy-ros-gz ros-jazzy-gz-ros2-control \
  ros-jazzy-ros2-controllers ros-jazzy-ros2-control ros-jazzy-xacro \
  python3-colcon-common-extensions python3-rosdep python3-vcstool python3-flake8 liburdfdom-tools
```

Nếu chưa khởi tạo rosdep, chạy `sudo rosdep init` một lần. Sau đó cài các phụ thuộc của workspace.

```bash
source /opt/ros/jazzy/setup.bash
rosdep update
rosdep install --from-paths robot_ws/src --ignore-src --rosdistro jazzy -r -y
```

## Build và kiểm tra

```bash
bash scripts/build.sh
bash scripts/validate_static.sh
bash scripts/test.sh
```

Tiếp theo, [mở mô phỏng và điều khiển xe](../README.md#chạy-robot). Các script tự nạp môi trường ROS.

## LiDAR thật nếu có

Mô phỏng đã có LiDAR ảo. Để dùng thiết bị thật, dừng mô phỏng và cài driver Slamtec theo phiên bản trong `third_party/ros2.repos`.

```bash
bash scripts/setup_dependencies.sh
bash scripts/build.sh
ls -l /dev/serial/by-id/
```

Với thiết bị USB, thay model và đường dẫn ví dụ bằng thông tin trên nhãn và cổng có quyền đọc ghi.

```bash
SLLIDAR_MODEL=a1 SLLIDAR_PORT=/dev/serial/by-id/THIET_BI bash scripts/run_lidar.sh
```

Với S2E, đặt `SLLIDAR_UDP_IP` và `SLLIDAR_UDP_PORT` theo cấu hình thiết bị rồi chạy `SLLIDAR_MODEL=s2e bash scripts/run_lidar.sh`. Kiểm tra dữ liệu trong terminal khác bằng `source robot_ws/install/setup.bash` rồi `ros2 topic hz /scan`. Phần này chưa được xác nhận trên LiDAR thật.

## Raspberry Pi qua Docker nếu cần

Trên Pi ARM64 có Docker Engine và Compose, mở thư mục dự án và chạy các lệnh sau. Quy trình này chưa được xác nhận trên Pi.

```bash
docker compose build amr
docker compose run --rm amr bash scripts/build.sh
docker compose run --rm amr bash scripts/run_simulation.sh headless
```
