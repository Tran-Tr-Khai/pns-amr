# PNS-AMR

Mô phỏng robot hai bánh chủ động trên ROS 2 Jazzy, Gazebo Harmonic và RViz2.

[Cài đặt và build](docs/installation.md) · [Kiến trúc đã triển khai](docs/architecture.md)

## Chạy robot

Mở hai terminal tại thư mục gốc dự án. Trong terminal thứ nhất, chạy Gazebo và RViz.

```bash
bash scripts/run_simulation.sh gui
```

Chờ robot xuất hiện và Gazebo ở trạng thái Play. Trong terminal thứ hai, chạy bộ điều khiển.

```bash
bash scripts/teleop.sh
```

Giữ phím trong **terminal thứ hai**. Khi xe di chuyển, tọa độ hoặc tốc độ quay trên terminal sẽ thay đổi.

| Phím | Thao tác |
|---|---|
| ↑ / ↓ hoặc `i` / `,` | Tiến / lùi |
| ← / → hoặc `j` / `l` | Quay trái / phải |
| `q` / `z` | Tăng / giảm tốc độ |
| Space hoặc `k` | Dừng |

Để thoát, nhấn Space rồi Ctrl+C ở terminal điều khiển và Ctrl+C ở terminal mô phỏng.

## Chạy không có giao diện

Dùng `bash scripts/run_simulation.sh headless` thay cho lệnh mở giao diện. Vẫn có thể điều khiển từ terminal thứ hai.

Để tự kiểm tra cảm biến, chuyển động và khả năng dừng khi mất lệnh, chạy `bash scripts/test_simulation.sh`. Script tự mở và đóng phiên Gazebo riêng. Khi đạt, dòng cuối ghi `All headless simulation acceptance checks passed.`
