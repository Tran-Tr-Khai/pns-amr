# Tích hợp RPLIDAR

Driver `sllidar_ros2` là dependency ngoài, được lấy từ Slamtec và pin theo commit trong `third_party/ros2.repos`; repo không chép mã vendor. Mỗi model-specific launch vendor đặt baud/mode phù hợp với model đó. Model phần cứng phải được đọc trước, không dùng mặc định của A1 cho thiết bị chưa xác định.

1. Kiểm tra nhãn model và dây nguồn/data của LiDAR.
2. Trên Pi/container có thiết bị, dùng `lsusb` và `ls -l /dev/serial/by-id/` để xác định kết nối.
3. Xác minh path, owner/group và quyền read/write; không dùng `chmod 777`.
4. Ghi lại group ID của device bằng `stat -c %g /dev/serial/by-id/<verified-device>`.
5. Cấp device passthrough cho container theo quy trình quản trị Docker đã duyệt nếu cần. Đặt `SLLIDAR_DEVICE_PATH` và `SLLIDAR_GID` trong `.env` cục bộ (không commit file này), rồi chạy compose với overlay:

```bash
docker compose -f compose.yaml -f compose.lidar.yaml run --rm amr bash -lc \
  'source /opt/ros/jazzy/setup.bash && source /workspace/robot_ws/install/setup.bash && bash /workspace/scripts/run_lidar.sh'
```

Overlay ánh xạ đúng thiết bị host vào `/dev/sllidar` và thêm group ID của device cho container; nó không đổi quyền node thiết bị.

Hoặc nếu đã ở trong workspace ROS 2 đã build:

```bash
SLLIDAR_MODEL=<verified-model-code> SLLIDAR_PORT=/dev/sllidar bash scripts/run_lidar.sh
```

Wrapper hỗ trợ model codes có launch file vendor: `a1`, `a2m7`, `a2m8`, `a2m12`, `a3`, `c1`, `s1`, `s2`, `s2e`, `s3`, `t1`. Serial models require `serial_port`; S2E requires verified `udp_ip` and `udp_port`. `frame_id` is set to `laser_link`; the driver publishes `/scan`.

For a verified RPLIDAR S2E network connection, run `ros2 launch amr_bringup lidar.launch.py model:=s2e udp_ip:=<verified-ip> udp_port:=<verified-port> rviz:=true`. The endpoint comes from the device setup and vendor instructions; no default address is assumed. The compose device overlay is not needed for S2E.

Kiểm tra:

```bash
lsusb
ls -l /dev/serial/by-id/
ros2 topic list
ros2 topic info /scan
ros2 topic hz /scan
ros2 topic echo /scan --once
```

RPLIDAR model/baud/scan frequency cụ thể vẫn chưa được xác minh. Các thông số theo model phải kiểm tra nhãn và tài liệu Slamtec trước lần chạy phần cứng. LiDAR thông thường không phải safety-rated scanner.
