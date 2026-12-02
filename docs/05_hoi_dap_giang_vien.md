# Hỏi đáp với Giảng viên — Xianglingo

> Bản rút gọn để trả lời nhanh. Chi tiết xem `docs/00_HOC_BAO_VE_NHANH.md`. Các đường dẫn dưới đây đã kiểm tra tồn tại trong repo.

## 1. Kiến trúc tổng thể và vai trò FE – BE – CSDL

**Trả lời:** Web 3 tầng. Frontend React chạy trên trình duyệt chỉ lo hiển thị và gọi API. Backend FastAPI giữ toàn bộ quyền và nghiệp vụ. MySQL lưu dữ liệu (24 bảng, xem `xianglingo_schema.sql`). Backend có thể gọi thêm dịch vụ AI.

**Chỉ vào code:**
- FE: `frontend/src/app/App.jsx` (định tuyến), `frontend/src/shared/api/httpClient.js` (gọi API).
- BE: `backend/app/main.py`, `backend/app/api/router.py` (router tổng).
- CSDL: `xianglingo_schema.sql`, `backend/app/database/session.py` (`get_db`).

**Vì sao không để nghiệp vụ ở FE:** mã FE chạy trên máy người dùng, có thể bị sửa. Chấm điểm, quyền và cấp HSK phải kiểm tra ở BE.

## 2. Tổ chức mã nguồn

**Trả lời:** Gốc dự án chia 3 phần: `frontend/` (React), `backend/` (FastAPI), `xianglingo_schema.sql` (cấu trúc CSDL). Backend chia theo mô-đun nghiệp vụ.

**Chỉ vào code:** `backend/app/modules/<mô-đun>/` gồm:
- `endpoints/`: nhận HTTP, gắn quyền, trả response.
- `services/`: nghiệp vụ và truy vấn CSDL.
- `repositories/`: truy vấn riêng (một số mô-đun).

Ví dụ mô-đun: `practice`, `placement`, `mock_tests`, `ai_tutor`, `grading`, `auth`.

**Ranh giới cần nói trung thực:** không phải mọi file tách hoàn hảo. Nói cụ thể luồng được hỏi thay vì khẳng định tuyệt đối.

## 3. Logic nghiệp vụ nằm ở đâu? Dữ liệu đi thế nào khi bấm nút?

**Trả lời:** Nguyên tắc: `.jsx` không giữ nghiệp vụ, endpoint không viết nghiệp vụ, nghiệp vụ nằm trong `services/`.

**Ví dụ có thể chỉ trực tiếp: nộp bài thi thử**
1. Trang thi gọi API nộp bài qua `httpClient.js`.
2. `backend/app/modules/mock_tests/endpoints/student_mock_tests.py` nhận yêu cầu, xác thực học viên.
3. Gọi `submit_attempt()` trong `mock_tests/services/attempt_service.py`.
4. `_submit_locked()` ghi kết quả trong một transaction. Truy vấn có `FOR UPDATE` để chống nộp trùng.
5. Response trả về; FE cập nhật màn hình.

**Ví dụ thứ hai: đánh giá đầu vào**
- `placement/services/adaptive_rules.py`: `compute_slot_target_order()` chọn mức mục tiêu cho câu tiếp theo; `propose_starting_level_order()` tính cấp khởi điểm.
- Luật tất định tính cấp. AI chỉ chấm nhị phân một số câu tự luận, không quyết định cấp.

## 4. Kiểm soát mã nguồn (có dùng AI) và xử lý ngoại lệ

**Trả lời:** Có dùng AI hỗ trợ viết code dựa trên đặc tả nghiệp vụ và lược đồ CSDL do em tự thiết kế. Kiến trúc phân tầng và các chốt an toàn em tự đối chiếu trên mã nguồn. Không chấp nhận code chỉ vì AI viết.

**Các chốt an toàn đã có trong code:**
- **Quyền ở BE:** endpoint gắn `Depends(require_student)` / `require_lecturer` / `require_admin`. Ẩn nút ở FE không phải là bảo vệ.
- **Đáp án không lộ cho trợ giảng AI:** `ai_tutor/services/question_context.py` (`build_context`) kiểm tra trạng thái câu/lượt từ CSDL trước khi ghép ngữ cảnh gửi AI.
- **Chống nộp trùng:** `FOR UPDATE` trong `attempt_service.py`.
- **File riêng tư:** lưu trong `backend/private_uploads/` qua `backend/app/storage/private_files.py`, không phục vụ công khai.
- **Kiểm thử:** `backend/tests/` — chạy `.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -t backend`, kết quả gần nhất 95 test OK.

**Ngoại lệ:**
- Lỗi đầu vào, lỗi quyền: BE trả 4xx qua `HTTPException`.
- AI lỗi: tùy chức năng — có chỗ dùng luật code thay thế, có chỗ báo lỗi hoặc chờ Giảng viên chấm. Không khẳng định mọi chức năng đều chạy như thường khi AI tắt.

## 5. Chức năng → API → file → hàm (đã đối chiếu code)

Mỗi dòng: API là điểm vào; file endpoint nhận request; hàm service chứa nghiệp vụ. Tất cả đều là `backend/app/modules/<mô-đun>/` trừ khi ghi khác.

| Chức năng | API | Endpoint (file, hàm) | Service (file, hàm) |
|---|---|---|---|
| Đăng nhập | `POST /api/auth/login` | `auth/endpoints/login.py`, `login` | logic xác thực trong `login.py`; giới hạn thử đăng nhập lưu RAM |
| Đánh giá đầu vào: trả lời bước | `POST /api/danh-gia-dau-vao/luot/{id}/tra-loi` | `placement/endpoints/student_placement.py`, `answer_step` | `placement/services/placement_service.py`, `submit_step` |
| Đầu vào: phân tích kết quả | `POST /api/danh-gia-dau-vao/luot/{id}/phan-tich` | `student_placement.py`, `run_analysis` | `placement/services/placement_analyzer.py`, `analyze_placement` |
| Luật cấp khởi điểm | — (nội bộ) | — | `placement/services/adaptive_rules.py`, `propose_starting_level_order`, `compute_slot_target_order` |
| Bắt đầu bài ôn | `POST /api/on-luyen/bai/{ma_goc_id}/bat-dau` | `practice/endpoints/student_practice.py`, `start` | `practice/services/lesson_service.py`, `start_lesson` |
| Kiểm tra đáp án bài ôn | `POST /api/on-luyen/luot/{id}/kiem-tra` | `student_practice.py`, `check` | `practice/services/lesson_service.py`, `check_answer` |
| Gợi ý / xem lời giải | `/api/on-luyen/luot/{id}/goi-y`, `.../xem-loi-giai` | `student_practice.py`, `open_hint`, `mark_solution_viewed` | `lesson_service.py`, `open_hint`, `mark_solution_viewed` |
| Bài học hôm nay | `GET /api/on-luyen/lo-trinh` | `student_practice.py`, `path` | `practice/services/recommendation_rules.py`, `select_today_lesson`; `practice/services/path_view.py` |
| Cấp đang học / cấp đã mở | — (dùng trong trang chủ, lộ trình) | — | `path_view.py`, `current_proficiency`, `opened_levels` |
| Vượt thửa (bỏ qua bài) | `POST /api/on-luyen/vuot/{ma_goc}/bat-dau` | `student_practice.py`, `start_skip` | `practice/services/skip_service.py` |
| Thi thử: nộp bài | `POST /api/thi-thu/luot/{id}/nop` | `mock_tests/endpoints/student_mock_tests.py`, `submit` | `mock_tests/services/attempt_service.py`, `submit_attempt` → `_submit_locked` |
| Hỏi Xiang (trợ giảng AI) | `POST /api/hoi-xiang` | `ai_tutor/endpoints/student_ai_tutor.py`, `ask` | `ai_tutor/services/xiang_chat.py`, `ask_xiang`; `ai_tutor/services/question_context.py`, `build_context` |
| Giảng viên soạn câu hỏi | `POST /api/giang-vien/cau-hoi`; `POST .../{id}/dang` | `questions/endpoints/lecturer_questions.py`, `post_question` / `put_question` / `post_publish` | `questions/services/`: `question_rules.py`, `save_question.py`, `question_status.py` |

**Lưu ý khi trình bày:** đường dẫn API đầy đủ có tiền tố `/api` (gắn ở `backend/app/api/router.py`). Trước buổi báo cáo nên mở `/docs` của backend và đối chiếu lại đường dẫn và tên hàm.

## Giới hạn cần nói thẳng

- Frontend chưa build được trong môi trường hiện tại (`vite build` lỗi `spawn EPERM`); chưa kiểm tra giao diện bằng mắt sau các lần sửa gần nhất.
- Test hiện chủ yếu là unit test backend, chưa phủ đầy đủ luồng tích hợp.
- Bộ đếm rời tab thi thử nằm ở trình duyệt, chỉ là biện pháp giám sát, không phải bảo mật tuyệt đối.
- Rate limit đăng nhập lưu trong RAM, chưa phù hợp khi chạy nhiều tiến trình.
