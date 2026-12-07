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
| Đứng yên: lệch 16.84 px | Sai số lắp đặt ngoại tham (extrinsics) giữa LiDAR và camera (gồm cả lệch xoay θ và lệch tịnh tiến d) | Đo $\Delta u$ theo khoảng cách $Z$ ở đoạn đứng yên `S0` và fit $\Delta u = a + b/Z$: lệch xoay làm $\Delta u$ gần như không đổi theo $Z$, lệch tịnh tiến làm $\Delta u \propto 1/Z$ | θ = -1.06°, d = -2.26 cm; RMS tái chiếu trước/sau khi sửa: 16.84 / 0.10 px | Cập nhật lại $T_{B\_L}$ theo quy ước $R_{\text{mới}} = R_z(\theta) R_{\text{cũ}}$, $t_{\text{mới}} = t_{\text{cũ}} + (0, d, 0)$ (giữ nguyên $T_{B\_C}$) | Trong tệp cấu hình hiệu chuẩn (`results/calib_corrected.json`, trường `T_B_L`) qua `extrinsics.refine_extrinsics` |
| Khi chạy: lệch 0.116 m (tại 1.5 m/s) | Độ trễ timestamp $\tau$ của driver LiDAR (và thiếu bù chuyển động / nội suy pose giữa thời điểm đo LiDAR và camera) | So sánh độ dời vị trí cọc ở các vận tốc khác nhau (`S1` 1.5 m/s vs `S2` 0.75 m/s: $\Delta x \approx v\tau$ tỉ lệ thuận với $v$) và quét đường cost theo $\tau$ (đặc biệt đoạn quay `S3`) | τ = 77.25 ms; độ dịch ở S1/S2 = 0.116 m / 0.056 m (tỉ lệ 2.06) | Bù trễ thời gian $t_{\text{point}} = \text{scan\_stamp} - \tau + t_{\text{rel}}$, ghép pose nội suy tại $t_{\text{point}}$ và $t_{\text{cam}}$, và deskew điểm quét | Trong pipeline đồng bộ thời gian & deskew (`timing.project_center_at_camera_time`, `timing.deskew_scan`) dùng giá trị $\tau$ đã ước lượng |

Hình dẫn chứng: `results/fig_cp4_du_vs_Z.png`, `results/fig_cp5_cost.png`.

## 4. Đo được và không đo được

1. Vì sao từ dữ liệu này chỉ xác định được ᶜT_L, mà không tách được lỗi của ᴮT_L với lỗi của ᴮT_C? Khi đối chiếu điểm LiDAR với pixel camera (ở trạng thái đứng yên `S0` hoặc thông qua tái chiếu), phép biến đổi xuất hiện trong phương trình chiếu là $T_{C\_L} = (T_{B\_C})^{-1} \cdot T_{B\_L}$. Nếu ta nhân cùng một phép biến đổi $E$ vào bên trái cả $T_{B\_C}$ và $T_{B\_L}$ ($T'_{B\_C} = E \cdot T_{B\_C}$, $T'_{B\_L} = E \cdot T_{B\_L}$) thì $T'_{C\_L}$ vẫn hoàn toàn không đổi. Do đó chỉ từ hai cảm biến LiDAR và camera không thể tách riêng sai số của $T_{B\_L}$ với sai số của $T_{B\_C}$ (muốn tách phải đối chiếu thêm với chuyển động của khung đế `{B}` từ odometry/IMU khi robot chạy/quay).
2. Vì sao đường cost theo τ phẳng ở S0, đáy thoải ở S2 và đáy nhọn ở S3? Dẫn đường `curves.S0`–`curves.S3` trong `results/cp5_time.json` và hình cost.
   - Ở `S0` (đứng yên): pose robot không đổi theo thời gian ($v = 0, \omega = 0$), nên thay đổi $\tau$ không làm thay đổi pose nội suy; đường `curves.S0` gần như phẳng (dao động rất nhỏ từ `0.84 px` đến `0.94 px`, biên độ `0.10 px`), không đo được $\tau$.
   - Ở `S2` (chạy thẳng chậm `0.75 m/s` dọc trục nhìn): chuyển động tịnh tiến dọc trục quang chỉ làm thay đổi độ sâu $Z$ một lượng nhỏ $\Delta Z \approx v \Delta\tau$, nên độ lệch pixel theo phương ngang rất nhỏ; đường `curves.S2` có đáy rất thoải (dao động `0.90–1.68 px`, biên độ `0.78 px`). Trong khi đó `curves.S1` (`1.5 m/s`) thay đổi rõ hơn (`1.06–21.50 px`).
   - Ở `S3` (quay tại chỗ `90°/s`): sai lệch thời gian $\Delta\tau$ tạo ra sai lệch góc quay $\Delta\psi = \omega \Delta\tau$ quanh trục đứng, làm mọi điểm trên ảnh dịch ngang một lượng lớn $\Delta u \approx f \cdot \omega \Delta\tau$ không phụ thuộc vào khoảng cách $Z$; do đó đường `curves.S3` (và hình `results/fig_cp5_cost.png`) có đáy cực nhọn (`1.84–303.69 px`, biên độ `301.85 px`), giúp xác định $\tau$ chính xác nhất.
3. Nếu chỉ có log đứng yên thì tìm được gì, không tìm được gì? Muốn hiệu chuẩn lại sau va chạm thì log cần có những đoạn chuyển động nào? Nếu chỉ có log đứng yên (`S0`), ta tìm được phép biến đổi tương đối giữa hai cảm biến $T_{C\_L}$ (gồm góc lệch $\theta$ và độ dịch $d$ khi quy ước cố định $T_{B\_C}$), nhưng **không** tìm được độ trễ thời gian $\tau$, không tách được lỗi $T_{B\_L}$ khỏi $T_{B\_C}$, và không phát hiện được méo quét (motion distortion). Sau va chạm, để hiệu chuẩn lại đầy đủ cần log gồm ít nhất: (a) một đoạn đứng yên để tách sai số extrinsics không bị nhiễu bởi $\tau$, và (b) các đoạn chuyển động có **quay tại chỗ** (nhạy nhất với $\tau$ và lỗi lắp đặt so với khung `{B}`) kết hợp **chạy thẳng** ở tốc độ khác nhau để kiểm chứng $\Delta x \propto v\tau$.
4. Trong `results/cp5_time.json`, τ theo calib ban đầu (`tau_initial_calib_ms`) là 89.25 ms. Chênh lệch ban đầu trừ đã sửa (`tau_delta_initial_minus_corrected_ms`) là 12.00 ms. Giải thích kết quả: Sai số extrinsics chưa sửa ($\theta = -1.06^\circ$, $d = -2.26\text{ cm}$) gây ra một độ lệch ngang cố định trên ảnh; khi tối ưu $\tau$ trên đoạn quay `S3` (`ω = 90°/s ≈ 1.57 rad/s`), thuật toán tìm $\tau$ vô tình dịch chuyển $\tau$ đi một khoảng $\Delta\tau \approx -\theta / \omega \approx 1.06^\circ / 90^\circ/\text{s} \approx 11.8\text{ ms}$ (khớp với `12.00 ms` đo được!) để "bù chéo" cho sai số góc $\theta$ của extrinsics. Vì vậy phải hiệu chỉnh extrinsics trên đoạn đứng yên `S0` trước rồi mới ước lượng $\tau$ trên các đoạn chuyển động.

## 5. Bốn lỗi cài sẵn

| Lỗi | Triệu chứng (thông báo của test trước khi sửa) | Nguyên nhân | Cách sửa |
|---|---|---|---|
| B1 `camera.normalize` | `test_normalize_b1` (cùng `test_backproject_roundtrip`, `test_ray_slide21`) fail: `normalize` trả `[0.45, -0.3]` thay vì `[0.1, 0.05]` với ảnh `1280×720` | Tráo nhầm `cx` (`K[0, 2]`) và `cy` (`K[1, 2]`) trong công thức `(u - cx)/fx`, `(v - cy)/fy` | Đổi lại đúng `K[0, 2]` cho `x` và `K[1, 2]` cho `y` |
| B2 `frames.chain` | `test_chain_order_b2` (cùng `test_lidar_to_camera_slide36`, `test_lidar_to_camera_random`) fail: `chain(A, B)` ra cột tịnh tiến `[1, 2]` thay vì `[-1, 0]` | Nhân ngược thứ tự `T @ out` (thành `B @ A`) thay vì `out @ T` (`A @ B`) | Đổi lại thành `out = out @ np.asarray(T, float)` |
| B3 `frames.R_B_from_C` | `test_R_B_from_C_slide29_b3` fail: `(1, 0.5, 10)` đổi ra `[10, 1, -0.5]` thay vì `[10, -1, -0.5]` | Sai dấu ở hàng 2 của ma trận xoay: ghi `[1, 0, 0]` (`y_B = +x_C`) thay vì `[-1, 0, 0]` (`y_B = -x_C`), làm `det = -1` | Sửa hàng 2 thành `[-1.0, 0.0, 0.0]` |
| B4 `timing.camera_time` | `test_camera_time_b4` (cùng `test_estimate_tau[P1]`, `[P2]`) fail: trả `[1.03, 2.03]` thay vì `[1.0, 2.0]`, làm ước lượng `τ` bị hụt ~30 ms | Dùng `cam["t_recv"]` (thời điểm nhận ảnh, trễ hơn ~30 ms) thay vì `cam["t_meas"]` (thời điểm đo giữa phơi sáng) | Đổi thành `return cam["t_meas"]` |

## 6. Đối chiếu dự đoán

Với từng dự đoán ở mục 1: đúng hay sai, và vì sao (dẫn số đo).
1. **Đúng:** Đứng yên vẫn lệch (`16.84 px`) do sai số hiệu chuẩn ngoại tham giữa LiDAR và camera ($\theta = -1.06^\circ$, $d = -2.26\text{ cm}$); sau khi sửa `T_B_L` thì RMS giảm xuống `0.10 px`.
2. **Đúng:** Khi chạy lệch thêm theo hướng chạy do độ trễ timestamp $\tau = 77.25\text{ ms}$ và thiếu nội suy/deskew (gây lệch `0.116 m` ở `1.5 m/s` và méo tường `0.1401 m` khi quay).
3. **Đúng:** Sai lệch tịnh tiến $d$ gây lệch $\Delta u \propto 1/Z$ (giảm theo khoảng cách, rõ ở các cọc gần: cọc 1 ở $Z = 5.71\text{ m}$ lệch `-19.17 px`, cọc 5 ở $Z = 29.75\text{ m}$ còn `-15.66 px` tiệm cận phần lệch xoay $f \tan\theta \approx -14.80\text{ px}$).
4. **Đúng:** Độ lệch không gian do trễ thời gian tỉ lệ thuận với vận tốc ($\Delta x \approx v\tau$): ở `S1` (`1.5 m/s`) lệch `0.116 m`, ở `S2` (`0.75 m/s`) lệch `0.056 m`, tỉ lệ `2.06 ≈ 2.0`.
5. **Đúng:** `S3` (quay `90°/s`) cho đường cost theo $\tau$ nhọn nhất (`1.84–303.69 px`), vì lệch thời gian khi quay tạo sai số góc đồng đều ở mọi khoảng cách, trong khi `S2` chỉ cho đáy rất thoải (`0.90–1.68 px`).
6. **Đúng:** Khi mất GNSS 30 s trên quãng đường thật `45.00 m`, **encoder** sai ít nhất (`0.28 m`), vượt trội so với IMU (`15.98 m` do trôi bậc hai $t^2$) và giữ mẫu GNSS cuối (`45.00 m`).

## 7. Deskew

RMS khoảng cách từ điểm tường tới đường thẳng, trước/sau deskew: 0.1401 / 0.0167 m (`results/cp5_deskew.json`).

Deskew sửa được gì, không sửa được gì: Deskew sửa được méo hình học nội tại trong **phạm vi một vòng quét** (motion distortion) do robot di chuyển hoặc quay trong khi LiDAR đang quét (đưa tất cả điểm về cùng mốc thời gian $t_0$ đầu vòng quét, làm đường tường thẳng lại). Deskew **không** sửa được độ trễ tổng thể $\tau$ giữa LiDAR và camera, không sửa được sai số ngoại tham ($\theta, d$) giữa hai cảm biến, và cũng không sửa được sai số của bản thân odometry dùng để nội suy pose.

## 8. Giới hạn

Log mô phỏng này khác robot thật ở những điểm nào, và các khác biệt đó ảnh hưởng thế nào tới kết luận của bạn?
- **Odometry được coi là chuẩn tuyệt đối (ground truth):** Ngoài thực tế, odometry có trượt bánh (wheel slip), sai số tỉ lệ bánh xe và trôi khi quay, làm giảm độ chính xác khi nội suy pose để ước lượng $\tau$ và deskew.
- **Độ trễ $\tau$ là hằng số, không có jitter lớn hoặc trễ thay đổi theo tải CPU/mạng:** Trên robot thật, $\tau$ có thể dao động theo từng gói tin, và camera có thể dùng rolling shutter thay vì global shutter.
- **Các cọc phản quang đứng yên đã được phân đoạn sẵn, hình học lý tưởng, camera không méo ảnh (`dist = 0`):** Thực tế cần chạy detector (có nhiễu bounding box, lệch tâm 2D không trùng đúng tâm 3D hình trụ) và phải xử lý biến dạng thấu kính, điểm động (người đi bộ di chuyển) cũng như sai lệch độ cao mặt đất (pitch/roll khi robot xóc).
- **Ảnh hưởng tới kết luận:** Quy trình tách chẩn đoán (đứng yên $\to$ extrinsics; quay/chạy $\to \tau$ và deskew) vẫn đúng về nguyên lý, nhưng trên robot thật ngưỡng chấp nhận RMS tái chiếu sẽ lớn hơn `0.10 px`, cần lọc ngoại lai (RANSAC/Huber) và có thể phải hiệu chỉnh thêm góc pitch/roll thay vì chỉ 2 tham số $(\theta, d)$.
