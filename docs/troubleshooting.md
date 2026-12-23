# Xử lý sự cố

| Triệu chứng | Kiểm tra | Hướng xử lý |
|---|---|---|
| SSH yêu cầu password hoặc từ chối | `ssh -v admin@mro-rasp-02` trong terminal người quản trị | Cấu hình key/agent hoặc xác thực interactive ngoài repo; không commit credential. |
| `docker: command not found` trên Pi | `command -v docker`, `systemctl is-active docker` | Yêu cầu quản trị viên khôi phục Docker Engine/Compose theo chính sách host. Script không cài bằng sudo. |
| ROS command không tìm thấy | `source /opt/ros/jazzy/setup.bash`; sau đó `source robot_ws/install/setup.bash` | Build trong Ubuntu 24.04 container. |
| `rosdep` thiếu dependency | Chạy `rosdep install --from-paths robot_ws/src --ignore-src --rosdistro jazzy -r -y` trong container | Xem tên package, xác minh apt source/container architecture và build lại. |
| Gazebo controller manager chưa sẵn | Log Gazebo, plugin `libgz_ros2_control-system.so`, `/controller_manager` | Xác minh container có `ros-jazzy-gz-ros2-control`; kiểm tra robot spawn trước khi spawner timeout. |
| Không có `/scan` mô phỏng | `gz topic -l`, `ros2 topic list`, log bridge | Kiểm tra SDF sensor, Gazebo sensors system và bridge config. |
| LiDAR driver không thấy serial | `lsusb`, `ls -l /dev/serial/by-id/`, container devices | Xác minh model, cable/device passthrough và dialout/udev group. Không dùng chmod 777. |
| Scan có nhưng RViz trống | `ros2 topic echo /scan --once`, `ros2 run tf2_ros tf2_echo base_link laser_link` | Xác minh frame id là `laser_link`, fixed frame và timestamp. |
| Robot trôi/không dừng | `ros2 topic info /diff_drive_controller/cmd_vel`, inspect controller state | Jazzy command is `TwistStamped`; xác minh time stamp, feedback, wheel geometry, timeout và không có publisher khác. |
| ROS 2 DDS không thấy peer | `ROS_DOMAIN_ID`, network namespace, firewall | Compose dùng host networking; xác minh cùng domain ID và multicast policy. |
