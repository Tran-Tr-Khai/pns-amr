# Báo cáo môi trường

Ngày kiểm tra: 2026-12-23. Máy Linux local dùng để phát triển và chạy simulation, Raspberry Pi là target ARM64.

## Development machine — Linux local

| Hạng mục | Kết quả đã quan sát |
|---|---|
| OS/kernel | Ubuntu 24.04.4 LTS, kernel 7.0.0-44-generic |
| Architecture/CPU | x86_64; Intel Core i5-12450HX, 8 cores / 12 logical CPUs |
| RAM/swap | 11 GiB RAM, 4 GiB swap |
| GPU | NVIDIA GeForce RTX 2050, 4 GiB; Gazebo/RViz were not listed as GPU clients in the later resource snapshot |
| Storage | Root NVMe filesystem 468 GiB total, 377 GiB available lúc kiểm tra |
| ROS/Gazebo | ROS 2 Jazzy, Gazebo Sim 8.11.0, `gz_ros2_control` và RViz2 có sẵn |
| Validation | `colcon build`, 5 package tests, static validation, Xacro/URDF và headless simulation acceptance pass |
| Physical hardware | Chưa xác minh LiDAR thật trên máy local |

Build và simulation local chạy trực tiếp trên ROS 2, không cần Docker. Pi deployment chưa dùng phiên bản sửa lỗi cuối cùng.

## Raspberry Pi target — `mro-rasp-02`

Thông tin được đọc qua SSH; không sửa host OS.

| Hạng mục | Kết quả đã quan sát |
|---|---|
| Hardware | Raspberry Pi 5 Model B Rev 1.0 |
| OS/kernel | Debian GNU/Linux 12 (bookworm), kernel `6.6.62+rpt-rpi-2712` |
| CPU | ARM64 Cortex-A76, 4 cores, max 2.4 GHz |
| RAM | 4.0 GiB total; khoảng 3.4 GiB available lúc kiểm tra; swap 511 MiB |
| Storage | Root NVMe filesystem 117 GiB total, 106 GiB free lúc kiểm tra |
| GPU/display | `/dev/dri` tồn tại; Gazebo rendering/acceleration chưa chạy thử; thermal zone temp file không tìm thấy |
| Network | `eth0` và `wlan0` UP |
| USB/serial | Chỉ thấy USB root hubs; không thấy thiết bị USB ngoài, `/dev/serial/by-id`, `/dev/ttyUSB*` hay `/dev/ttyACM*` |
| Docker/ROS/Gazebo | `docker`, `ros2`, `colcon`, `gz` không có trong PATH; Docker service inactive; `/opt/ros` chưa được kiểm chứng do Docker/container không tồn tại |
| Project checkout | Earlier pre-fix source snapshot deployed to `/home/admin/pns-amr-deploy/sprint01-20261223-152115`; it did not include the current Linux fixes |

SSH authentication hoạt động sau khi người dùng cấp thông tin xác thực trực tiếp. Mật khẩu không được ghi vào repo hoặc script. Target Pi chưa phải môi trường ROS Jazzy khả dụng vì Docker runtime đang thiếu. Không cài Docker hoặc thay đổi system service vì đó là thay đổi hệ thống ngoài checkout và chưa được cấp quyền rõ ràng.

## Intel NUC

NUC chưa được kết nối trong phiên. OS, CPU, RAM, storage, GPU, ROS 2 Jazzy và Gazebo Harmonic chưa được xác minh. Cần audit riêng trước khi xem đây là target AMD64 sẵn sàng.

## Kết luận

Linux local là môi trường build, test và simulation đã xác minh trên AMD64. Pi vẫn là target ARM64 nhưng build/runtime chưa xác minh vì Docker Engine và Compose plugin chưa sẵn sàng. Source đã được deploy trước các sửa đổi hiện tại. Hardware LiDAR validation trên Pi bị BLOCKED do chưa có LiDAR kết nối.
