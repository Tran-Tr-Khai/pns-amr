# Báo cáo môi trường

Ngày kiểm tra: 2026-12-23. Development machine và robot target là hai máy khác nhau.

## Development machine — Windows

| Hạng mục | Kết quả đã quan sát |
|---|---|
| OS/architecture | Windows kernel `10.0.26300.0`, x64 |
| CPU | Intel Core i5-13400; 16 logical processors báo bởi .NET |
| RAM | 31.7 GiB total, khoảng 10.96 GiB available tại lúc kiểm tra (Windows GlobalMemoryStatusEx) |
| Storage | `C:` 204.48 GiB total / 3.97 GiB free; `D:` 271.43 GiB / 43.16 GiB free |
| Python/Git | Python 3.10.11 qua `py`; Git 2.50.0.windows.1 |
| Docker | CLI 29.5.3, Compose 5.1.4; `docker compose config --quiet` passed; Docker engine pipe bị Access denied |
| ROS/Gazebo/build | Không tìm thấy `ros2`, `colcon`, `gz`, `cmake`, `gcc` trong PATH; không cài trên Windows theo workflow |
| Serial | Windows liệt kê COM3 và COM4; không liên hệ chúng với RPLIDAR |
| USB/GPU/network | WMI/PnP và adapter query bị Access denied; không thể xác nhận thiết bị/accelerator từ phiên này |
| Repository | Ban đầu chỉ có `agent.md`, `architecture.md`, `environment.md`; chưa có `.git` hoặc remote |

Windows là máy phát triển, không phải Intel NUC. Local Docker Desktop engine cũng không dùng được trong phiên do quyền pipe. Repo không cài ROS/Gazebo trực tiếp lên Windows.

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
| Project checkout | Final Sprint 01 source deployed to `/home/admin/pns-amr-deploy/sprint01-20261223-152115`; Python/Bash/XML checks and 3 pure helper tests passed there |

SSH authentication hoạt động sau khi người dùng cấp thông tin xác thực trực tiếp. Mật khẩu không được ghi vào repo hoặc script. Target Pi chưa phải môi trường ROS Jazzy khả dụng vì Docker runtime đang thiếu. Không cài Docker hoặc thay đổi system service vì đó là thay đổi hệ thống ngoài checkout và chưa được cấp quyền rõ ràng.

## Intel NUC

NUC chưa được kết nối trong phiên. OS, CPU, RAM, storage, GPU, ROS 2 Jazzy và Gazebo Harmonic chưa được xác minh. Cần audit riêng trước khi xem đây là target AMD64 sẵn sàng.

## Kết luận

Windows dùng cho source editing. Pi là ARM64 target và source đã được deploy; build/test ROS bị BLOCKED cho tới khi Docker Engine và Compose plugin hoạt động trên Debian host. Repository có Dockerfile/Compose cho ARM64 và AMD64 để dùng sau khi runtime được cấp. Hardware LiDAR validation bị BLOCKED do không có LiDAR gắn vào Pi.
