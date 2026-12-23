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

Thông số mặc định của thân, khối lượng, bánh và sensor offsets nằm trong Xacro và `amr_description/config/simulation_defaults.yaml`; chúng chỉ là hình học mô phỏng. Wheel radius/separation trong `amr_control/config/controllers.yaml` phải khớp với Xacro. Cập nhật cả hai khi hiệu chỉnh.

Chưa xác minh Gazebo rendering/performance trên Raspberry Pi 5. Chạy headless trước; GUI cần display server/forwarding phù hợp. Factory models cố ý ít polygon để phù hợp máy ARM.
