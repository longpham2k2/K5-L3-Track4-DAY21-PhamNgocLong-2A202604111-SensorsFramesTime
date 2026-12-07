# Tự đánh giá (Reflection)

## Dùng AI

| Công cụ | Dùng cho việc gì | Chỗ AI gợi ý sai và cách bạn phát hiện |
|---|---|---|
| Antigravity | Code checkpoint 1 | Chưa sai, tôi đã đối chiếu code với mô tả hàm |
| Antigravity | Cập nhất số liệu checkpoint 1 | Chưa sai, tôi đã đối chiếu reports/cp1_sensors.json với những gì AI viết |
| Antigravity | Code checkpoint 2 | AI đã code luôn bản sửa cho lỗi được cài vào ở hàm normalize, khiến việc đánh giá lỗi sai trở nên bất khả thi, tôi phát hiện do làm sát theo CHECKPOINT.md |
| Antigravity | Cập nhất báo cáo lỗi cài sẵn của CP2 | Chưa sai, tôi đã đối chiếu nội dung với error thực bị ném ra khi chạy run.py check CP2 |
| Antigravity | Code checkpoint 3 | Chưa sai, tôi đã xem code, đối chiếu với mô tả hàm |
| Antigravity | Cập nhất báo cáo lỗi cài sẵn của CP3 | Chưa sai, tôi đã đối chiếu nội dung với error thực bị ném ra khi chạy run.py check CP3 |
| Antigravity | Code checkpoint 4 | Chưa sai, tôi đã xem code và đối chiếu với mô tả của từng hàm |
| Antigravity | Code checkpoint 5 | Không sai, tôi đã xem lại và đối chiếu với mô tả |
| Antigravity | Cập nhật báo cáo lỗi cài sẵn của CP5 | Không sai, tôi đã đối chiếu với lỗi thực tế tôi nhận được khi chạy run.py check CP5 |
| Antigravity | Điền mục 3 và mục 7 của REPORT.md | Không sai, tôi đã đối chiếu các số liệu được nhắc tới với results thật, tìm hiểu về phương pháp thử được đề xuất |
| Antigravity | Hoàn thiện REPORT.md | Không sai, tôi đã đối chiếu các số liệu được trích dẫn với nguồn của chúng |

Nếu không dùng AI, ghi "không dùng" trong bảng. Mô tả một kết quả bạn tự kiểm chứng và cách kiểm tra.

## Việc tốn nhiều thời gian nhất

Cần nhiều thời gian để đọc hiểu nội dung các số liệu được sinh ra trong bài làm, thời gian có ít nên khả năng hiểu ý nghĩa của các đại lượng được đề cập trong thời gian làm bài của tôi có hạn.

## Một điều bạn sẽ kiểm tra ngay khi làm với robot thật

Áp dụng các công thức hiệu chỉnh lên robot thật, đồng thời cũng quan sát xem các phép hiệu chỉnh vị trí, đông bộ thời gian xem mức độ tin cậy của các phép này giữa môi trường ảo và thực tế.