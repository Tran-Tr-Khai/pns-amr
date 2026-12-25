# Kiến trúc PNS-AMR đã triển khai

[Hướng dẫn cài đặt](installation.md) · [Chạy mô phỏng](../README.md)

[Báo cáo LiDAR giai đoạn 1 và lộ trình phát triển ứng dụng đo](lidar-phase1-review.md)

## Luồng điều khiển và cảm biến

```mermaid
flowchart LR
  K["Bàn phím"] -->|TwistStamped| D["diff_drive_controller"]
  D -->|Vận tốc bánh| G["Gazebo + gz_ros2_control"]
  G -->|Vị trí bánh| D
  G --> J["joint_state_broadcaster"]
  J -->|/joint_states| R["robot_state_publisher"]
  R -->|TF thân xe và cảm biến| V["RViz2"]
  D -->|TF odom| V
  D -->|Odometry| K
  G --> B["ros_gz_bridge"]
  B -->|/scan| V
  B -->|/scan, /imu/data, /clock| A["amr_diagnostics"]
  J -->|/joint_states| A
```

## Mã nguồn

| Package trong `robot_ws/src` | Chức năng |
|---|---|
| [amr_bringup](../robot_ws/src/amr_bringup) | Khởi động mô phỏng hoặc LiDAR thật, cấu hình cầu nối Gazebo và ROS |
| [amr_description](../robot_ws/src/amr_description) | Mô hình URDF/Xacro, vị trí bánh và cảm biến, cấu hình RViz |
| [amr_simulation](../robot_ws/src/amr_simulation) | Môi trường nhà máy trong `worlds/factory.sdf` |
| [amr_control](../robot_ws/src/amr_control) | Cấu hình hai controller trong `config/controllers.yaml` |
| [amr_diagnostics](../robot_ws/src/amr_diagnostics) | Theo dõi tài nguyên máy, cảm biến, đồng hồ và controller qua `/diagnostics` |

## Chuyển động và tọa độ

Bàn phím gửi `TwistStamped` đến `/diff_drive_controller/cmd_vel` theo giờ mô phỏng. Controller giới hạn tốc độ tiến/lùi ở 0,30 m/s và tốc độ quay ở 0,80 rad/s. Khi lệnh quá 0,5 giây, controller đưa vận tốc mục tiêu về 0.

Controller tính quãng đường từ phản hồi bánh xe, phát `/diff_drive_controller/odom` ở 50 Hz và cập nhật phép biến đổi `odom → base_footprint`. Từ đó, `robot_state_publisher` nối tới `base_link`, các bánh và cảm biến. RViz dùng màu đỏ cho X hướng trước, xanh lá cho Y hướng trái và xanh dương cho Z hướng lên theo từng hệ tọa độ.

LiDAR mô phỏng phát `/scan` trong hệ `laser_link`, IMU phát `/imu/data` trong hệ `imu_link`. Khi chạy riêng LiDAR thật, driver Slamtec cung cấp `/scan`.

Kích thước và khối lượng hiện dùng giá trị mô phỏng. Hệ thống chưa có điều khiển động cơ thật hoặc định vị trên bản đồ.
