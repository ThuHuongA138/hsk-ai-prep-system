# Quy tắc làm việc trong repo này

## 1. KISS — bắt buộc

- **Sửa ít nhất có thể.** Ưu tiên sửa file có sẵn hơn tạo file mới; ưu tiên xoá code hơn thêm code.
- **Một lần một việc.** Không sửa kèm file không liên quan, không refactor nhân tiện, không đổi tên hàng loạt.
- **Không thêm thư viện/dependency** nếu code hiện có làm được. Không thêm lớp trừu tượng cho một chỗ dùng.
- **Không thêm cờ cấu hình, không thêm cột CSDL, không thêm bảng** nếu có thể giải quyết bằng dữ liệu sẵn có.
- Trước khi viết mới: hỏi "có chỗ nào đã làm việc này chưa?" — tìm bằng `grep` trước.
- Trả lời ngắn. Nêu rõ cái gì đã kiểm chứng, cái gì chưa.

## 2. Bất biến nghiệp vụ — không được sửa

- Luật **vượt cấp `>=`** trong `backend/app/modules/practice/services/path_view.py` là chủ đích thiết kế, không phải lỗi.
- Bài Đánh giá đầu vào: **10 câu tự luận**, không trắc nghiệm. AI chỉ chấm nhị phân, không tự quyết định cấp; cấp do luật tất định tính.
- Học viên cũ đã có tiến độ học thật không bị ép làm lại khảo sát.

## 3. Chạy và kiểm chứng

- Python: `.\.venv\Scripts\python.exe` (gọi `python` trần thường thiếu sqlalchemy).
- Test: `.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -t backend`
- Frontend **không build được** trong môi trường này (`vite build` chết vì `spawn EPERM`) → không được nói "đã kiểm tra giao diện" khi chưa nhìn thấy màn hình thật.

## 4. Gu giao diện

- **Một hệ màu duy nhất.** Khu học viên dùng biến `--teal-*`, `--ink-*`, `--surface` trong `shared/navigation/siteShell.css`. Không hard-code mã màu mới.
- **Thang chữ cố định: 12 / 14 / 16 / 20 / 28 / 36 px.** Không dùng 11.5, 13.8, 14.5.
- **Tối đa 3 khối chính trên một màn hình.** Khối phụ dồn xuống dưới hoặc vào trang riêng.
- **Không inline style** trong JSX mới; đưa vào file CSS của feature.
- **Không dùng emoji làm icon** — dùng `shared/components/Icon.jsx`.
- Bo góc, bóng, khoảng cách lấy từ biến có sẵn, không tự đặt số mới.
- Mỗi trang phải có đủ 3 trạng thái: đang tải, rỗng, lỗi.
- Không đặt văn bản giải thích luật nghiệp vụ lên trang chủ học viên — để trong tooltip hoặc trang Lộ trình.

## 5. Cách trả lời

- Tiếng Việt, thẳng, không mở bài dài dòng, không liệt kê 5 phương án khi chỉ cần 1 khuyến nghị.
- Nói rõ khi làm sai hoặc khi bị chặn (ví dụ lệnh bị từ chối), không im lặng bỏ qua.
