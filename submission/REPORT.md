# Báo cáo Lab Day 21: Cảm biến, hệ toạ độ và thời gian

## 1. Dự đoán

Điền mục này **trước** khi viết mã, và không sửa lại sau đó. Bạn sẽ đối chiếu dự đoán với kết quả ở mục 6.

| # | Câu hỏi | Dự đoán và lý do |
|---|---|---|
| 1 | Robot đứng yên mà điểm LiDAR vẫn lệch khỏi cọc trong ảnh. Nguyên nhân là gì? | Khả năng cao đây là lỗi hiệu chuẩn hoặc phép chiếu hình học giữa LiDAR và Camera |
| 2 | Khi robot chạy, điểm LiDAR lệch thêm theo hướng chạy. Nguyên nhân là gì? | Sai đồng bộ thời gian hoặc thiếu bù chuyển động |
| 3 | Loại lệch nào thay đổi theo khoảng cách tới vật, và thay đổi thế nào? | Sai lệch do Translation (tịnh tiến) thay đổi rõ rệt theo khoảng cách tới vật thể. Vật càng gần thì độ lệch trên ảnh càng lớn, vật càng xa thì độ lệch càng nhỏ |
| 4 | Loại lệch nào thay đổi theo vận tốc, và thay đổi thế nào? | Sai lệch do đồng bộ thời gian thay đổi theo vận tốc của robot. Robot chạy càng nhanh thì độ lệch càng lớn |
| 5 | Đoạn nào (S0 đứng yên, S1 chạy 1,5 m/s, S2 chạy 0,75 m/s, S3 quay 90°/s) đo độ lệch thời gian rõ nhất? | S3 thường là đoạn thể hiện độ lệch thời gian rõ nhất, vì sai lệch thời gian khi robot quay tạo ra sai lệch góc, ảnh hưởng đến các điểm chiếu trên ảnh kể cả khi vật ở xa. |
| 6 | Khi mất GNSS 30 s, nguồn nào đáng tin nhất: IMU, encoder hay giữ nguyên mẫu GNSS cuối? | Kết hợp nhiều nguồn là đáng tin nhất, nhưng nếu phải chọn một nguồn thì ưu tiên encoder |

## 2. Cảm biến (CP1)

Lấy số từ `results/cp1_sensors.json`:

| Luồng | Tần số đo được (Hz) | Khoảng mất mẫu (thời điểm, độ dài) | Độ cũ p95 của mẫu khi có ảnh (ms) |
|---|---|---|---|
| camera | 30.00 | 2 khoảng: (2.740 s, 0.067 s), (4.307 s, 0.066 s) | — |
| LiDAR | 10.00 | Không có (0) | 83.79 |
| odom | 100.00 | Không có (0) | 9.85 |
| GNSS | 10.00 | 1 khoảng: (11.950 s, 3.100 s) | 2051.99 |

Sai số vị trí sau 30 s mất GNSS (m): IMU 15.98, encoder 0.28, giữ mẫu GNSS cuối 45.00.

Vì sao sai số vị trí của IMU tăng theo t²: Gia tốc kế có sai lệch hằng số (bias $b_a$). Khi tích phân lần thứ nhất ra vận tốc, sai số vận tốc tăng tuyến tính theo thời gian ($\Delta v = b_a t$); khi tích phân lần thứ hai ra vị trí, sai số vị trí tích luỹ theo bình phương thời gian ($\Delta p = \frac{1}{2} b_a t^2$), nên thời gian gấp đôi thì sai số tăng gấp bốn.

## 3. Bảng chẩn đoán (CP4, CP5)

| Triệu chứng | Nguyên nhân | Phép thử để phân biệt | Số đo trên log của bạn | Cách sửa | Sửa ở đâu |
|---|---|---|---|---|---|
| Đứng yên: lệch _(điền)_ px | _(điền)_ | _(điền)_ | θ = _(điền)_°, d = _(điền)_ cm; RMS tái chiếu trước/sau khi sửa: _(điền)_ px | _(điền)_ | _(điền)_ |
| Khi chạy: lệch _(điền)_ m | _(điền)_ | _(điền)_ | τ = _(điền)_ ms; độ dịch ở S1/S2 = _(điền)_ | _(điền)_ | _(điền)_ |

Hình dẫn chứng: `results/fig_cp4_du_vs_Z.png`, `results/fig_cp5_cost.png`.

## 4. Đo được và không đo được

1. Vì sao từ dữ liệu này chỉ xác định được ᶜT_L, mà không tách được lỗi của ᴮT_L với lỗi của ᴮT_C? _(điền)_
2. Vì sao đường cost theo τ phẳng ở S0, đáy thoải ở S2 và đáy nhọn ở S3? Dẫn đường `curves.S0`–`curves.S3` trong `results/cp5_time.json` và hình cost. _(điền)_
3. Nếu chỉ có log đứng yên thì tìm được gì, không tìm được gì? Muốn hiệu chuẩn lại sau va chạm thì log cần có những đoạn chuyển động nào? _(điền)_
4. Trong `results/cp5_time.json`, τ theo calib ban đầu (`tau_initial_calib_ms`) là _(điền)_ ms. Chênh lệch ban đầu trừ đã sửa (`tau_delta_initial_minus_corrected_ms`) là _(điền)_ ms. Giải thích kết quả: _(điền)_

## 5. Bốn lỗi cài sẵn

| Lỗi | Triệu chứng (thông báo của test trước khi sửa) | Nguyên nhân | Cách sửa |
|---|---|---|---|
| B1 `camera.normalize` | `test_normalize_b1` (cùng `test_backproject_roundtrip`, `test_ray_slide21`) fail: `normalize` trả `[0.45, -0.3]` thay vì `[0.1, 0.05]` với ảnh `1280×720` | Tráo nhầm `cx` (`K[0, 2]`) và `cy` (`K[1, 2]`) trong công thức `(u - cx)/fx`, `(v - cy)/fy` | Đổi lại đúng `K[0, 2]` cho `x` và `K[1, 2]` cho `y` |
| B2 `frames.chain` | `test_chain_order_b2` (cùng `test_lidar_to_camera_slide36`, `test_lidar_to_camera_random`) fail: `chain(A, B)` ra cột tịnh tiến `[1, 2]` thay vì `[-1, 0]` | Nhân ngược thứ tự `T @ out` (thành `B @ A`) thay vì `out @ T` (`A @ B`) | Đổi lại thành `out = out @ np.asarray(T, float)` |
| B3 `frames.R_B_from_C` | `test_R_B_from_C_slide29_b3` fail: `(1, 0.5, 10)` đổi ra `[10, 1, -0.5]` thay vì `[10, -1, -0.5]` | Sai dấu ở hàng 2 của ma trận xoay: ghi `[1, 0, 0]` (`y_B = +x_C`) thay vì `[-1, 0, 0]` (`y_B = -x_C`), làm `det = -1` | Sửa hàng 2 thành `[-1.0, 0.0, 0.0]` |
| B4 `timing.camera_time` | _(điền)_ | _(điền)_ | _(điền)_ |

## 6. Đối chiếu dự đoán

Với từng dự đoán ở mục 1: đúng hay sai, và vì sao (dẫn số đo). _(điền)_

## 7. Deskew

RMS khoảng cách từ điểm tường tới đường thẳng, trước/sau deskew: _(điền)_ / _(điền)_ m (`results/cp5_deskew.json`).

Deskew sửa được gì, không sửa được gì: _(điền)_

## 8. Giới hạn

Log mô phỏng này khác robot thật ở những điểm nào, và các khác biệt đó ảnh hưởng thế nào tới kết luận của bạn? _(điền)_
