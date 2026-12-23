# Cài đặt và phát triển

## Máy Windows

Windows chỉ lưu mã nguồn và chạy các script SSH/SCP. Không cài ROS 2 hoặc Gazebo trực tiếp trên Windows. Cần OpenSSH Client, PowerShell 5.1+ và một cấu hình SSH khả dụng. Không lưu mật khẩu/private key vào repository. Các mặc định host/user có thể thay bằng `PNS_AMR_HOST`, `PNS_AMR_USER`, `PNS_AMR_REMOTE_ROOT`.

Mặc định, deployment tạo thư mục `sprint01-<timestamp>` mới trong `/home/admin/pns-amr-deploy` bằng archive/SCP; không ghi đè checkout cũ. Archive bỏ `.git`, cache, thư mục build, file môi trường và khóa. `-Mode Git -GitRef <branch>` có thể clone ref đã được publish trên `origin`; nó không push commit. Repo phiên hiện tại chưa có origin, vì vậy SCP được dùng cho source changes trong working tree. Ví dụ:

```powershell
$env:PNS_AMR_HOST = 'mro-rasp-02'
$env:PNS_AMR_USER = 'admin'
./scripts/deploy.ps1
./scripts/remote-health.ps1
./scripts/remote-build.ps1 -ProjectPath /home/admin/pns-amr-deploy/sprint01-<timestamp>
./scripts/remote-test.ps1 -ProjectPath /home/admin/pns-amr-deploy/sprint01-<timestamp>
```

SSH password prompt có thể xuất hiện nếu chưa cấu hình SSH agent/key. Dùng SSH config/agent cho các lần chạy lặp lại.

## Pi và Docker

Pi host giữ Debian 12. Nếu Docker chưa có, người quản trị host cần cài/khôi phục Docker Engine và Compose plugin theo quy trình hệ thống đã duyệt. Các script không cài package hệ thống hoặc gọi `sudo`.

Tại checkout đã deploy, cấu hình platform nếu cần rồi build image và workspace:

```bash
cd /home/admin/pns-amr-deploy/sprint01-<timestamp>
cp .env.example .env
docker compose build amr
docker compose run --rm amr bash -lc 'source /opt/ros/jazzy/setup.bash && cd /workspace/robot_ws && rosdep install --from-paths src --ignore-src --rosdistro jazzy -r -y && colcon build --symlink-install'
```

`compose.yaml` mặc định là ARM64. Chọn `PNS_AMR_PLATFORM=linux/amd64` cho Intel NUC. Container mặc định dùng UID/GID 1000 để artifact trong bind mount thuộc tài khoản `admin`; có thể đặt `PNS_AMR_UID`/`PNS_AMR_GID` nếu host dùng ID khác. Dữ liệu ROS nằm trong named volume; workspace được bind mount để artifact được lưu trong checkout. Container dùng network host cho ROS 2 DDS.

Chạy build/test/health/log/stop từ Windows bằng `remote-build.ps1`, `remote-test.ps1`, `remote-health.ps1`, `remote-logs.ps1` và `remote-stop.ps1`. `remote-stop.ps1` chỉ gọi `docker compose stop amr`, không xóa volume hoặc thư mục dự án.

## Dependency

Image cài ROS 2 Jazzy, Gazebo/`ros_gz`, `gz_ros2_control`, controller packages, RViz2, rosdep, colcon và pytest. Workspace dependency được cài bằng:

```bash
rosdep install --from-paths robot_ws/src --ignore-src --rosdistro jazzy -r -y
```

Nếu rosdep yêu cầu package mới, build trong container với quyền container. Không cài ROS/Gazebo lên Debian host để thay Docker runtime.
