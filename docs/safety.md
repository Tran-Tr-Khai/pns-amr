# Giới hạn an toàn

- Sprint 01 không phải hệ thống đủ điều kiện vận hành sản xuất.
- Không cấp điện cho motor, gửi lệnh chuyển động tới robot thật, hoặc điều khiển PLC.
- Không kết nối pin vào NUC/Pi trước khi xác minh điện áp, polarity và power path.
- Mọi lệnh vận tốc trong tài liệu nhắm tới controller được tạo bởi Gazebo simulation launch.
- Xacro chỉ khai báo `gz_ros2_control/GazeboSimSystem`; không có serial/CAN/MCU hardware plugin.
- Hardware driver, wheel radius/separation và sensor offset thật chưa được xác minh.
- Không chạy thử robot trong khu vực có công nhân.
- RPLIDAR không được coi là safety-rated scanner; ROS 2, Nav2 hay MCU phổ thông không thay thế hệ thống an toàn độc lập.
- Không tuyên bố phù hợp ISO 3691-4, ISO 12100 hay ISO 13849-1.

Sprint tiếp theo cần thiết kế safety chain độc lập, emergency stop và đánh giá rủi ro trước khi thử nghiệm truyền động vật lý.
