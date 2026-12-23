# Danh mục phần cứng

| Thiết bị | Hiện có theo project brief | Xác minh trong phiên | Cần làm tiếp |
|---|---|---|---|
| Raspberry Pi 5 Model B | ARM64 target | Model B Rev 1.0; Debian 12; Cortex-A76 4 cores | Docker runtime unavailable in audit |
| Intel NUC | RAM 16 GB theo brief | Không truy cập từ phiên này | Audit CPU/OS/GPU và ROS/Gazebo khi được kết nối |
| RPLIDAR | SLAMTEC, model chưa biết | Không có USB sensor trên Pi; chỉ thấy USB root hubs; không có `/dev/serial/by-id`/ttyUSB/ttyACM | Đọc model, serial, baud theo model, permission, frequency và RViz |
| DC motors | 2, có vẻ có encoder | Chưa kiểm tra vật lý | Model, điện áp, dòng, gearbox, torque, tốc độ |
| Motor driver | Có module | Chưa kiểm tra vật lý | Model, logic/power voltage, current, command protocol, safety |
| Encoder | Tích hợp có vẻ có | Chưa xác nhận | PPR/CPR, quadrature, voltage, wiring |
| MCU | Chưa xác định | Chưa kiểm tra | Model, firmware interface, failsafe |
| Battery | 3S5P, 12 V/10 Ah theo brief | Chưa đo/xác minh | Hóa học, BMS, discharge, voltage range, fuse/isolation |
| Wheels/mechanics | Hai bánh chủ động | Chưa đo | Wheel diameter, separation, chassis/mass/CoG, caster |
| Webcam / WECON VBOX | Có theo brief | Chưa kiểm tra kết nối | Model, driver/interface, network safety scope |

Thông tin trong project brief không thay thế đo thực tế hoặc nhận dạng nhãn.
