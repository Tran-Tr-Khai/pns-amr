# Simulation

Factory world `amr_simulation/worlds/factory.sdf` có sàn, tường, hai dãy máy, đảo máy, khu kệ, trạm nạp/xuất, chướng ngại và hình học trạm sạc. World sử dụng Gazebo Harmonic, không phụ thuộc Gazebo Classic assets.

```bash
source /opt/ros/jazzy/setup.bash
source robot_ws/install/setup.bash
ros2 launch amr_bringup simulation.launch.py
```

Headless mode cho tích hợp tự động:

```bash
ros2 launch amr_bringup simulation_headless.launch.py
```

Trong Docker Compose, GUI cần profile có X11 socket:

```bash
docker compose --profile gui run --rm amr_gui bash -lc 'source /opt/ros/jazzy/setup.bash && source /workspace/robot_ws/install/setup.bash && ros2 launch amr_bringup simulation.launch.py'
```

Headless acceptance dùng service mặc định `amr`, không yêu cầu display.

Launch tạo Gazebo, `robot_state_publisher`, bridge `/clock`, LiDAR và IMU, spawn robot rồi kích hoạt joint state broadcaster trước differential drive controller. `gui:=false rviz:=false` có thể dùng với launch thường. Robot chỉ có `gz_ros2_control/GazeboSimSystem` trong Xacro.

Xacro đọc kích thước và vị trí cảm biến từ `amr_description/config/simulation_defaults.yaml`. Tham số truyền trực tiếp cho Xacro được ưu tiên. Khối lượng nằm trong các file Xacro. Khi đổi bán kính hoặc khoảng cách hai bánh, cập nhật cả `amr_control/config/controllers.yaml` để odometry khớp với mô hình.

Chưa xác minh Gazebo rendering/performance trên Raspberry Pi 5. Chạy headless trước; GUI cần display server/forwarding phù hợp. Factory models cố ý ít polygon để phù hợp máy ARM.
