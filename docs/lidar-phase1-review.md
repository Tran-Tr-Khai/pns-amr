# PNS-AMR | Báo cáo LiDAR giai đoạn 1

**25/12/2026 · Bản rà soát kỹ thuật và hướng phát triển**

Giữ ROS 2 và việc ghi MCAP trên Raspberry Pi. Dùng **Foxglove** làm công cụ xem scan, trạng thái và bản ghi; nối Pi bằng Foxglove Bridge chỉ lắng nghe trên loopback và SSH tunnel. Màn hình Canvas hiện tại là phương án dự phòng để quan sát nhanh. Bridge và tunnel đã khởi động; driver hiện không có scan để hiển thị.

## 1. Hiện trạng có thể kiểm chứng

| Đầu ra | Bằng chứng | Giới hạn |
|---|---|---|
| Quét trực tiếp | [Cầu nối Python](../scripts/live_lidar.py) và [màn hình Canvas](../scripts/live_lidar.html). Trước đó ba mẫu lần lượt có 952, 946, 958 điểm hợp lệ trên 1.080, khoảng 7,4–8,1 Hz. | Sau USB disconnect lúc 13:50:17, thiết bị xuất hiện lại. Driver A1 mới timeout rồi thoát; `/scan` không có publisher. `/diagnostics` báo `DISCONNECTED`. |
| Dữ liệu gốc | Metadata MCAP cục bộ (`phase1_20261225_104448/metadata.yaml`). 116 bản tin trong 14,518 giây, tương đương 115 khoảng thời gian / 14,518 ≈ 7,92 Hz. | Chỉ có /scan tại một vị trí. Không có tư thế robot để ghép các vị trí khác nhau. |
| Bản đồ tĩnh | Thống kê cục bộ (`maps/phase1_filtered/phase1_static_map_stats.json`) và YAML cục bộ (`maps/phase1_filtered/phase1_static_map.yaml`). Lưới 438 × 577 ô, 2 cm/ô, gốc dưới trái (−1,53 m, −4,39 m) trong laser_link. | Khung ảnh 8,76 × 11,54 m bao gồm cả vùng chưa biết và lề. Chưa xác định kích thước phòng. |
| Hình học | Bốn đoạn S1–S4 dài xấp xỉ 1,69 m, 0,85 m, 0,72 m và 0,82 m. | Chưa có cặp song song đủ độ chồng lấp. Cạnh bàn, tủ và tường đều có thể tạo đoạn thẳng. |

### Trạng thái kiểm chứng

| Nhãn | Kết quả |
|---|---|
| **PASS** | Ghi MCAP trên Pi trong 1.859,096 giây: 14.672 scan, khoảng 7,89 Hz, bag 122,5 MiB và có metadata. Đường dẫn Pi: `/home/admin/amr-live/recordings/phase1_reliability_20261225_1305`. |
| **PASS** | Chạy lại map từ MCAP gốc: 116 scan, 797 hướng ổn định, 4 đoạn, lưới 438 × 577 ô. |
| **PASS** | Image ARM64, static validation, colcon build, kiểm tra URDF và 8 test ROS: 0 lỗi, 0 fail, 0 skip. |
| **BLOCKED** | Bridge đang nghe ở `127.0.0.1:8765`; SSH tunnel Windows `127.0.0.1:8767` mở được. Driver A1 lặp lại `SL_RESULT_OPERATION_TIMEOUT`, nên chưa có scan để kiểm tra panel live. |
| **NOT TESTED** | Đo sai số bằng thước, thử rút USB/SSH lặp lại và bài chấp nhận mô phỏng headless. |

Ảnh cục bộ `maps/phase1_filtered/phase1_static_map.png`. Mặt cắt LiDAR đã lọc. Dấu cộng đỏ là tâm cảm biến, trắng là ô tia đi qua, đen là điểm chạm, xám là chưa rõ.

### Cách đọc chất lượng bản đồ

[Thuật toán](../scripts/build_static_map_from_mcap.py) giữ **797/1.080 hướng (73,8%)**. Có 188 hướng thiếu số lần đo hợp lệ và 95 hướng không qua điều kiện ổn định. Bản cũ giữ 953 hướng với ngưỡng 29 lần đo. Các số này mô tả tỷ lệ giữ dữ liệu, chưa chứng minh bản mới chính xác hơn.

Mỗi hướng cần ít nhất 59 mẫu đồng thuận. Thuật toán dùng trung vị và độ lệch tuyệt đối trung vị (MAD), giới hạn dung sai từ 1,5 đến 5 cm, MAD tối đa 2 cm. Từng phần tư thời gian phải có ít nhất một nửa số mẫu đồng thuận. Cách này có thể loại cả cạnh vật nhỏ hoặc bề mặt phản xạ kém. Chưa thể kết luận các điểm bị loại đều là vật di chuyển.

Ở 6 m, hai tia cách nhau khoảng 6 × 0,005823 ≈ 3,5 cm. Lưới 2 cm có thể xuất hiện khe xám dù cảm biến đứng yên. Giữ các khe đó là chưa biết. Không dùng tỷ lệ ô trắng làm diện tích phòng. Khi cảm biến di chuyển, dừng việc gộp scan theo chỉ số góc cố định.

## 2. Vì sao giao diện hiện tại khó phát triển tiếp?

- Bản tĩnh nhúng bản đồ vào HTML. Bản trực tiếp lấy vòng quét mới nhất qua HTTP mỗi 60 ms sau khi yêu cầu trước kết thúc. Hai màn hình tự quản lý phép đổi tọa độ, zoom và thước đo riêng. Sửa một bên dễ làm kết quả hai bên khác nhau.
- Dòng Hz là nghịch đảo khoảng thời gian giữa hai dấu thời gian ROS. Số ms là thời gian kể từ lúc Windows nhận gói gần nhất. Bộ đếm trên màn hình đếm các vòng được hiển thị. Cả ba đều không đo được số gói bị mất trên toàn đường truyền.
- Cầu nối dự phòng đổi khoảng cách sang mm và bỏ cường độ phản xạ. Mẫu lỗi được gửi thành `null`; dùng MCAP gốc khi phân tích. Ghi từ màn hình có thể bỏ sót scan.
- Lần kết nối lại USB đã đổi ttyUSB0 thành ttyUSB1. Container cũ còn chạy nhưng ngừng có dữ liệu. Phiên phục hồi dùng amr-lidar-live với đường dẫn by-id. Cầu nối hiện ghi cố định tên máy, tên container và cần khởi động lại khi SSH ngắt.
- [Kiến trúc dự án](architecture.md) đã có odometry và điều khiển bánh trong mô phỏng. Chưa có bằng chứng các chức năng này chạy trên xe thật.

## 3. Tham khảo giao diện và lựa chọn công cụ

Ảnh tham khảo do người dùng gửi là giao diện Foxglove đang phát dữ liệu nuScenes. Nó cho thấy các tab workspace ở trên, thanh công cụ dọc, các panel có thể đổi kích thước, bảng thông tin nguồn và timeline phát lại ở cạnh dưới. Đây là tham khảo về cách tổ chức công cụ kỹ thuật; dữ liệu camera, hộp nhận diện, point cloud 3D và tần số trong ảnh thuộc bộ dữ liệu nuScenes, không phải LiDAR PNS-AMR.

| Thành phần trong ảnh tham khảo | Áp dụng cho PNS-AMR giai đoạn hiện tại |
|---|---|
| Các tab Perception, Planning, Diagnostics | Các layout riêng `LiDAR`, `Bản đồ`, `Chẩn đoán`; bắt đầu với một layout LiDAR dễ đọc. |
| Nhiều panel ảnh và 3D | Panel 3D lớn hiển thị `/scan` nhìn từ trên xuống, đặt fixed frame là `laser_link`. Có thể xem mặt quét trong frame cảm biến; chưa thể đặt nó vào bản đồ thế giới hay gắn mô hình robot vì chưa có TF/odometry thật. |
| Data Source Info, danh sách topic và tần số | Dùng thông tin topic `/scan`, frame `laser_link`, số publisher, tần số và diagnostic state thực tế. Không điền số liệu mẫu. |
| Plot và thanh timeline | Dùng timeline khi mở MCAP. Với luồng trực tiếp, chỉ hiển thị gói mới nhất và tuổi gói; không giả lập thanh phát lại. |
| Dark theme và panel chia vùng | Giữ kiểu công cụ kỹ thuật gọn, chữ dễ đọc, trạng thái bằng nhãn cụ thể; tránh thẻ KPI trang trí và số liệu không có nguồn. |

Foxglove Bridge là đường chuẩn để Foxglove nhận ROS 2. Cấu hình trong repo giới hạn bridge ở `127.0.0.1:8765`, chỉ cho phép các topic cần xem và không bật khả năng publish từ client. DDS được đặt ở phạm vi localhost. Trên Windows, mở SSH local forward từ cổng `8767` tới `8765` trên Pi rồi kết nối `ws://127.0.0.1:8767`; không mở port bridge ra LAN.

Foxglove Web và Desktop có bước đăng nhập tài khoản. Tài liệu Foxglove mô tả tài khoản miễn phí và chế độ desktop standalone không cần đăng nhập thuộc gói Enterprise. Vì vậy, xem online qua trình duyệt cần mạng và đăng nhập; nếu môi trường xưởng không cho dùng tài khoản/cloud, cần đánh giá license và desktop standalone trước khi chốt triển khai. [ROS 2 connection](https://docs.foxglove.dev/docs/getting-started/frameworks/ros2) · [Standalone license](https://docs.foxglove.dev/docs/standalone-license)

## 4. Kiến trúc dự kiến và phạm vi thay đổi

~~~mermaid
flowchart LR
  A[LiDAR] --> B[ROS 2 /scan]
  B --> C[Recorder MCAP trên Pi]
  B --> D[Foxglove Bridge 127.0.0.1]
  D -->|SSH local forward| E[Foxglove trên Windows]
  C --> F[MCAP]
  F -->|mở bản ghi| E
  F --> G[Phân tích bản đồ tĩnh offline]
  G --> H[PGM / YAML / JSON]
  B --> I[amr_diagnostics]
  I --> D
~~~

| Thành phần đề xuất | Trách nhiệm |
|---|---|
| ROS 2 driver và recorder | Đọc `/scan` và ghi MCAP trên Pi, tách khỏi vòng đời trình xem Windows. `scripts/record_lidar.sh` chuẩn hóa thời lượng, khóa tránh recorder trùng và kiểm tra metadata khi kết thúc. |
| `foxglove_bridge` | Chuyển topic được cho phép sang Foxglove WebSocket chỉ trên loopback. Mở truy cập từ Windows qua SSH local forward. |
| `amr_diagnostics` | Theo dõi publisher, tuổi dữ liệu, frame, tỷ lệ phép đo hợp lệ và tần số để phân loại tình trạng LiDAR. |
| `build_static_map_from_mcap.py` | Phân tích dữ liệu đứng yên offline, tạo PGM/YAML và thống kê JSON. Đây chưa phải SLAM hay bản đồ định vị khi xe chạy. |

Chỉ một driver mở cổng vật lý. Nhận dạng serial bằng `/dev/serial/by-id`; khi USB đổi tty, xác minh đường dẫn và quyền thiết bị trước khi khởi động. Recorder nằm cùng vòng đời container với driver nên phải để container chạy đến khi rosbag gửi SIGINT và ghi xong `metadata.yaml`. Không lưu mật khẩu vào mã nguồn hoặc báo cáo.

## 5. Thứ tự triển khai và tiêu chí nghiệm thu đề xuất

| Ưu tiên | Công việc | Khi nào có thể đóng việc |
|---|---|---|
| P0 | Chuẩn hóa khởi động và ghi độc lập trên Pi | Phiên ghi hoàn tất trong 1.859,096 giây với 14.672 scan, xấp xỉ 7,89 Hz; bag MCAP 122,5 MiB có `metadata.yaml`. Chưa thử ngắt USB/SSH ba lần. |
| P1 | Dựng bản đồ tĩnh lặp lại từ MCAP | Đã chạy lại file gốc: 116 scan, 797 hướng giữ lại, 4 đoạn, lưới 438 × 577 ô. Chưa có đo đối chứng vật lý để xác nhận độ chính xác. |
| P2 | Hiển thị live bằng Foxglove | Static validation, colcon build và 8 test chẩn đoán đã qua. Bridge loopback chạy, tunnel mở và diagnostics báo đúng `DISCONNECTED`; driver chưa cấp scan vì timeout, nên chưa xác nhận được panel LaserScan. |
| P3 | Đánh giá sai số | Chưa đo đối chứng. Cần điền bảng dưới bằng phép đo thực địa, giữ lại cả lần đo không có kết quả. |
| P3 | Đánh giá sai số | Có bảng đo đối chứng tại nhiều khoảng cách, báo cáo cả tỷ lệ mẫu bị loại và sai số. |
| P4 | Thử ghép bản đồ khi xe di chuyển | Đo vị trí lắp LiDAR, xác nhận TF và odometry thật cùng mốc thời gian, ghi vòng đi khép kín rồi đánh giá độ lệch tại điểm trở về. |

Các tiêu chí về mất kết nối lặp lại, UI, độ trễ và sai số vẫn chưa nghiệm thu. Bài mô phỏng headless chưa chạy trong lượt này. Không suy diễn từ một lần ghi dài thành khả năng tự phục hồi sau khi USB hoặc SSH bị ngắt.

### Phiếu đo đối chứng cho P3

Cố định LiDAR nằm ngang. Đặt mặt phẳng vuông góc với hướng đo. Đo từ tâm quay đến mặt phẳng ở cùng độ cao. Ghi ba lần độc lập tại mỗi mốc, mỗi lần 15 giây. Chọn trước hướng đo và giữ nguyên khi so sánh bản cũ với bản mới. Không bỏ qua lần không có kết quả.

| Mốc dự kiến | Khoảng cách chuẩn thực đo | Trung vị LiDAR | Sai lệch có dấu | P95 sai số tuyệt đối | Tỷ lệ hợp lệ |
|---|---|---|---|---|---|
| 1 m | — | — | — | — | — |
| 3 m | — | — | — | — | — |
| 5 m nếu đủ không gian | — | — | — | — | — |

Sai lệch có dấu bằng trung vị LiDAR trừ khoảng cách chuẩn. P95 lấy trên sai số tuyệt đối từng lần đo hợp lệ. Nếu chọn mục tiêu 5 cm, thống nhất trước chỉ tiêu áp dụng và mức phủ tối thiểu. Phép đo này đánh giá khoảng cách một hướng. Sai số định vị xe cần một bài đo riêng.

## 6. Tái tạo bản đồ và mở live viewer

Chạy từ thư mục gốc dự án với môi trường Python đã cài [các thư viện](../scripts/requirements-mcap-map.txt). Lệnh dưới ghi sang thư mục mới để giữ kết quả đối chiếu.

~~~powershell
python scripts/build_static_map_from_mcap.py phase1_20261225_104448 --output maps/phase1_review --resolution 0.02 --open
~~~

Tạo SSH tunnel trong PowerShell khi bridge trên Pi đã chạy:

~~~powershell
ssh -4 -N -L 127.0.0.1:8767:127.0.0.1:8765 admin@mro-rasp-02
~~~

Trong Foxglove, thêm kết nối WebSocket `ws://127.0.0.1:8767`. Tunnel phải còn mở. Bridge đang hoạt động; panel LaserScan chưa có điểm vì driver chưa phát `/scan`. Màn hình Canvas dự phòng dùng cổng local `8766` sau khi khởi động lại script mới:

~~~powershell
python scripts/live_lidar.py
~~~

Sau đó mở `http://127.0.0.1:8766/`. Cầu nối dự phòng cần SSH tới Pi và quyền `sudo docker exec` không tương tác. Không ghi password vào file cấu hình.
