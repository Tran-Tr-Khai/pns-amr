# Chọn test và tìm file cần sửa

Chạy từ thư mục gốc trên Ubuntu đã có ROS 2 Jazzy và Gazebo. Xem [4 lệnh kiểm tra](../README.md#bắt-đầu-trên-ubuntu-đã-có-ros-2-jazzy-và-gazebo).

| Bạn muốn kiểm tra gì? | Lệnh sau khi build | Dấu hiệu đạt |
|---|---|---|
| Cú pháp, cấu hình, mô hình | `bash scripts/validate_static.sh` | Flake8 không báo lỗi, URDF có gốc `base_footprint` |
| Logic diagnostics | `bash scripts/test.sh` | 5 test, 0 lỗi, 0 bỏ qua |
| Cảm biến, TF, controller và chuyển động | `bash scripts/test_simulation.sh` | Các dòng PASS, kiểm tra cả odometry và pose thân xe từ Gazebo; không mở cửa sổ |
| Quan sát robot | `bash scripts/run_simulation.sh gui` | Gazebo hiện nhà máy, RViz hiện robot và dữ liệu quét |

Chạy lại `bash scripts/build.sh` sau khi thêm, đổi tên hay xóa file. Khi chỉ sửa logic Python đã liên kết bằng symlink, bạn có thể chạy lại test tương ứng. Nếu test mô phỏng lỗi, mở file log in ở dòng đầu. Bài test mô phỏng tự tạo ROS domain và Gazebo partition riêng để không nhận lệnh từ phiên GUI khác.

## Đọc mã theo đường chạy

Các đường dẫn dưới đây tính từ [robot_ws/src](../robot_ws/src).

1. [simulation.launch.py](../robot_ws/src/amr_bringup/launch/simulation.launch.py) khởi động Gazebo, tạo robot và chạy các node. `simulation_headless.launch.py` gọi lại file này với GUI và RViz tắt.
2. `amr_simulation/worlds/factory.sdf` định nghĩa nhà máy và plugin cảm biến. `amr_description/urdf/amr.urdf.xacro` ghép thân, bánh và cảm biến từ các Xacro bên cạnh.
3. `amr_bringup/config/bridge.yaml` chuyển dữ liệu Gazebo sang ROS trên `/clock`, `/scan` và `/imu/data`.
4. `amr_control/config/controllers.yaml` đặt kích thước bánh cho controller, giới hạn vận tốc và thời gian dừng khi mất lệnh.
5. `amr_diagnostics/amr_diagnostics/node.py` theo dõi tình trạng hệ thống. [simulation_acceptance.py](simulation_acceptance.py) gửi lệnh mô phỏng và kiểm tra phản hồi.

## File nào cần giữ?

- `CMakeLists.txt`, `package.xml`, `setup.py`, `setup.cfg` và file đánh dấu trong `resource/` giúp ROS tìm và cài package.
- `robot_ws/build`, `install` và `log` do colcon sinh. Chỉ sửa mã trong `src`. Giữ `install` để chạy phiên bản đã build.
- Các file LiDAR thật, Docker và PowerShell phục vụ phần cứng, CI hoặc triển khai Pi. Bạn có thể bỏ qua chúng khi học mô phỏng cục bộ.
