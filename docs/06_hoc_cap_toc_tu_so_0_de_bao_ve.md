# 06. Cẩm Nang Học Cấp Tốc Từ Số 0 Để Bảo Vệ Đồ Án (Trọn Bộ 3 Vai Trò + Lộ Trình 7 Ngày × 8 Giờ)

> **Lưu ý riêng tư**: Tài liệu này và bộ file học phản biện (`06_...md`, `07_...md`, `hoc_nhanh_bao_ve.html`) chỉ nằm cục bộ trên máy của bạn tại `d:\HSK_AI\docs\`, **không đẩy lên GitHub**. Khi bảo vệ xong, bạn xóa đi lúc nào cũng được!
> **Mẹo học nhanh nhất**: Mở song song file **[hoc_nhanh_bao_ve.html](file:///d:/HSK_AI/docs/hoc_nhanh_bao_ve.html)** bằng trình duyệt Chrome để vừa tích tiến độ 7 ngày, vừa gõ tìm API F12 trong 1 giây, vừa lật thẻ học thuộc câu hỏi!

---

## PHẦN 1. HIỂU WEBSITE & CODE TỪ CON SỐ 0 TRONG 15 PHÚT

### 1.1. Mô hình "Nhà Hàng 3 Khu Vực" (Hiểu ngay Frontend – Backend – Database)
Nếu bạn chưa từng học lập trình web, hãy hình dung hệ thống **Xianglingo (`HSK_AI`)** giống hệt **một Nhà Hàng hiện đại có 3 khu vực tách biệt**:

```mermaid
flowchart LR
    A["1. FRONTEND (Phòng ăn & Menu)\nThư mục: frontend/\nChạy ở cổng: localhost:5173\nNgôn ngữ: React (.jsx, .js, .css)"] -- "Gửi gói tin JSON\nkèm thẻ JWT Token\nqua đường dẫn /api/..." --> B["2. BACKEND (Nhà bếp & Bếp trưởng)\nThư mục: backend/\nChạy ở cổng: localhost:8000\nNgôn ngữ: Python FastAPI (.py)"]
    B -- "Đọc / Ghi dữ liệu\nbằng câu lệnh SQL" --> C[("3. DATABASE (Tủ két sắt)\nMySQL 8: xianglingo\n24 bảng chuẩn 3NF + 4 View")]
    B -- "Nhờ chuyên gia AI\ngiải thích / chấm văn / soạn nháp" --> D["4. CỔNG AI (OpenAI)\nThư mục: backend/app/integrations/ai/"]
```

1. **Frontend (`frontend/`) — "Phòng ăn & Tờ Menu"**:
   - Là những gì mắt bạn nhìn thấy và chuột bạn bấm trên Chrome (`http://localhost:5173`).
   - File `.jsx` là khung giao diện & nút bấm; file `.css` là màu sắc, khoảng cách, phông chữ; file `.js` trong thư mục `api/` là người chạy bàn cầm phiếu yêu cầu gửi xuống bếp.
   - **Nguyên tắc vàng để nói với Thầy**: *"Frontend chỉ hiển thị giao diện và thu nhận thao tác, tuyệt đối **không tự chấm điểm, không giữ đáp án đúng trước khi nộp, không tự cộng năng lượng** — vì người dùng có thể bấm F12 trên trình duyệt để can thiệp nếu đặt logic ở Frontend."*
2. **Backend (`backend/`) — "Nhà bếp & Ông Bếp Trưởng"**:
   - Chạy ngầm ở `http://127.0.0.1:8000`, viết bằng **Python (FastAPI)**.
   - **Nắm 100% quyền quyết định (Logic nghiệp vụ)**: Kiểm tra thẻ đăng nhập, kiểm tra vai trò (Học viên / Giảng viên / Quản trị viên), rẽ nhánh câu hỏi, chấm đúng/sai, trừ/hồi năng lượng, cộng KN, kiểm tra mở khóa cấp độ, và gọi sang OpenAI khi cần.
3. **Database (`MySQL — CSDL xianglingo`) — "Tủ Két Sắt & Sổ Cái"**:
   - Gồm **24 bảng vật lý đạt chuẩn `3NF`**, **4 View** và **2 Trigger** (định nghĩa tại [xianglingo_schema.sql](file:///d:/HSK_AI/xianglingo_schema.sql)).
   - Các tệp nặng như âm thanh `.mp3/.wav`, hình ảnh `.png/.jpg` lưu ở `backend/uploads/`; tài liệu PDF bảo mật lưu ở `backend/private_uploads/`; trong bảng MySQL chỉ lưu **đường dẫn tên tệp** cho nhẹ và nhanh.

---

### 1.2. Từ điển "Đọc Code Không Sợ Tiếng Anh" cho người mới bắt đầu
Khi Thầy bảo bạn mở 1 file code lên giải thích, bạn không cần dịch từng dấu chấm phẩy — bạn chỉ cần nhận diện đúng **12 từ khóa này** là đọc hiểu bất kỳ hàm nào trong dự án:

| Ký hiệu nhìn thấy trong code | Nó có nghĩa là gì? (Hiểu đời thường) | Ví dụ thật trong dự án của bạn |
|---|---|---|
| `def ten_ham(...):` *(Python)* | **"Định nghĩa 1 hành động (Function)"** ở Backend. Thầy hỏi *"Hàm nào xử lý?"* chính là đọc cái tên ngay sau chữ `def`! | `def check_answer(db, user_id, luot_id, body):` = Hàm kiểm tra câu trả lời. |
| `export function tenHam(...)` *(JS)* | **Hàm ở Frontend** (thường là 1 màn hình React hoặc 1 hàm gọi API). | `export function checkAnswer(id, body, token)` = Hàm gửi đáp án từ trình duyệt xuống máy chủ. |
| `useState(...)` *(React .jsx)* | **"Tờ giấy nháp nhớ tạm trên màn hình"** — khi giá trị này đổi (ví dụ chọn đáp án B), màn hình tự vẽ lại ngay. | `const [picked, setPicked] = useState(null)` = Biến nhớ đáp án học viên đang chọn. |
| `useEffect(...)` *(React .jsx)* | **"Tự động chạy ngay khi vừa mở trang"** (thường dùng để gọi API tải dữ liệu ban đầu). | Vừa mở Trang chủ là `useEffect` tự gọi API lấy hồ sơ cá nhân. |
| `@router.get("/...")` / `@router.post("/...")` | **"Bảng hiệu cửa quầy nhận API"** ở Backend (`endpoints/*.py`). `GET` = xin đọc dữ liệu; `POST` = gửi hành động tạo mới/nộp bài; `PUT/PATCH` = cập nhật sửa; `DELETE` = xóa. | `@router.post("/luot/{luot_id}/kiem-tra")` = Cửa nhận yêu cầu chấm câu. |
| `Depends(require_student)` / `require_lecturer` / `require_admin` | **"Chốt bảo vệ gác cửa API"**: Bắt buộc phải có thẻ đăng nhập đúng vai trò mới cho đi tiếp, sai vai trò đuổi về lỗi `403`. | Mọi API `/api/quan-tri/...` đều gắn `Depends(require_admin)`. |
| `db.execute(text("SELECT ..."))` | **Backend đang nói chuyện với MySQL** bằng câu lệnh SQL có tham số an toàn (`:id`, `:u`) chống tin tặc chèn mã độc (SQL Injection). | Đọc/ghi vào các bảng `nguoi_dung`, `luot_lam`, `cau_hoi`... |
| `FOR UPDATE` *(trong câu SQL)* | **"Khóa dòng dữ liệu lại đang xử lý"** — nếu học viên bấm chuột đúp 2 lần cực nhanh trong 0.01 giây, lần thứ 2 phải đứng chờ lần 1 làm xong, chống trừ tiền/năng lượng 2 lần! | `SELECT ... FROM luot_lam WHERE id = :id FOR UPDATE` |
| `db.commit()` / `db.rollback()` | `commit()` = **"Đóng dấu lưu thật vào MySQL"** khi mọi bước đều êm xuôi. `rollback()` = **"Hủy sạch làm lại từ đầu"** nếu giữa chừng bị lỗi để dữ liệu không bao giờ dở dang! | Chấm bài + trừ năng lượng + ghi sổ tay cùng nằm trong 1 `db.commit()`. |
| `raise RuleError(...)` / `ConflictError(...)` / `NotFoundError(...)` | **"Báo lỗi dừng lại ngay"** khi người dùng làm sai quy tắc: `NotFoundError` → mã `404` (không tìm thấy), `ConflictError` → mã `409` (xung đột trạng thái, ví dụ nộp lại bài đã nộp), `RuleError` → mã `422` (vi phạm quy tắc nghiệp vụ, ví dụ hết năng lượng). | Định nghĩa tại [service_errors.py](file:///d:/HSK_AI/backend/app/modules/common/service_errors.py). |
| **View (`v_...`)** trong MySQL | **"Bảng ảo tự tính toán trực tiếp"** từ các bảng gốc (không tốn chỗ lưu trùng lặp, đảm bảo chuẩn `3NF`). | `v_cau_hoi`, `v_bai_on`, `v_ket_qua_hien_hanh`, `v_doi_soat_nang_luong`. |
| **Trigger (`trg_...`)** trong MySQL | **"Cảm biến tự động trong CSDL"** — hễ bảng `cau_hoi` có ai thêm/đổi file âm thanh là Trigger tự động bật chạy. | `trg_cau_hoi_bi_audio`, `trg_cau_hoi_bu_audio` tự hạ cờ kiểm tra âm thanh về `0`. |

---

## PHẦN 2. CẨM NANG THỰC CHIẾN: KHI THẦY KÊU "EM MỞ F12 LÊN RỒI MỞ CÁI API ĐÓ TRONG CODE RA!"

Đây là tình huống **99% giảng viên hướng dẫn và hội đồng sẽ kiểm tra trực tiếp trên máy của bạn** để xem bạn có thật sự hiểu hệ thống hay không. Bạn chỉ cần tập theo đúng **4 bước cố định mất 10 giây** dưới đây:

### Bước 1: Mở F12 & Bật bộ lọc API (`Fetch/XHR`)
1. Đang mở trang web `http://localhost:5173`, bấm phím **`F12`** (hoặc chuột phải chọn **Inspect / Kiểm tra**).
2. Nhìn hàng tab trên cùng của khung F12, bấm vào chữ **`Network`** (Mạng).
3. Nhìn hàng nút lọc ngay bên dưới, bấm chọn **`Fetch/XHR`** *(bước này cực quan trọng: nó ẩn hết file ảnh, font chữ, CSS rối mắt và **chỉ hiện đúng các API nói chuyện với Backend**!)*.
4. Bấm biểu tượng **🚫 (Clear)** góc trái trên của Network để xóa trắng danh sách cũ, rồi **bấm nút chức năng trên web** mà Thầy yêu cầu (ví dụ bấm nút *Đăng nhập*, *Kiểm tra đáp án*, *Khóa tài khoản*...).

### Bước 2: Đọc 5 thông số trên dòng API vừa hiện ra trong F12
Khi bạn vừa bấm nút trên web, một dòng mới sẽ hiện ra trong bảng Network. Bấm chuột vào dòng đó, bạn đọc to rành mạch cho Thầy nghe **4 tab nhỏ bên phải**:

1. **Tab `Headers` (Thông tin chung)**:
   - **`Request URL`**: ví dụ `http://localhost:5173/api/on-luyen/luot/56/kiem-tra` → Bỏ phần đầu đi, lấy phần sau chữ `/api` là biết ngay đường dẫn Backend! *(Lưu ý hay được hỏi: Sao cổng Frontend `5173` gọi được `/api` của cổng `8000`? → Trả lời: Dạ nhờ cấu hình `proxy` trong file [vite.config.js](file:///d:/HSK_AI/frontend/vite.config.js) tự chuyển tiếp mọi đường dẫn `/api` và `/media` sang `http://127.0.0.1:8000`!)*
   - **`Request Method`**: `GET` (đọc dữ liệu), `POST` (gửi xử lý/tạo mới), `PUT`/`PATCH` (sửa cập nhật), `DELETE` (xóa).
   - **`Status Code`**:
     - `200 OK` / `201 Created`: Xử lý thành công!
     - `401 Unauthorized`: Chưa đăng nhập, hết hạn thẻ JWT, hoặc tài khoản vừa bị đổi mật khẩu/khóa làm lệch `phien_ban_phien`.
     - `403 Forbidden`: Đã đăng nhập nhưng không đúng vai trò (ví dụ Học viên gọi API của Quản trị viên).
     - `404 Not Found`: Không tìm thấy bản ghi.
     - `409 Conflict`: Trạng thái bị xung đột (bài đã nộp rồi nộp lại, câu chưa kiểm tra đã đòi hỏi Xiang, báo lỗi đã có giảng viên khác nhận...).
     - `422 Unprocessable Entity`: Sai dữ liệu đầu vào (Pydantic chặn) hoặc vi phạm quy tắc nghiệp vụ (`RuleError`, ví dụ hết năng lượng, nộp bài thi thử khi còn câu bỏ trống).
     - `429 Too Many Requests`: Gửi yêu cầu quá nhanh vượt giới hạn chống spam (`enforce_request_limit.py`).
   - **`Request Headers` → dòng `Authorization: Bearer eyJhbGci...`**: Chỉ cho Thầy thấy đây chính là thẻ JWT Token do hàm `request()` trong [httpClient.js](file:///d:/HSK_AI/frontend/src/shared/api/httpClient.js#L66-L70) tự động đính kèm!
2. **Tab `Payload` (Dữ liệu Frontend gửi lên Backend)**:
   - Chỉ cho Thầy xem JSON trình duyệt gửi đi, ví dụ: `{ "cau_hoi_id": 60, "phuong_an_chon_id": 182, "thoi_gian_lam_giay": 7 }`.
3. **Tab `Preview` hoặc `Response` (Kết quả Backend trả về cho Frontend)**:
   - Chỉ cho Thầy xem JSON máy chủ trả về sau khi xử lý xong, ví dụ: `{ "dung": false, "nang_luong_con": 5, "tu_vung": {...} }`.

### Bước 3: Mở đúng cái API đó trong VS Code chỉ trong 3 giây!
Không cần học thuộc lòng đường dẫn cả trăm file! Khi đã nhìn thấy `Request URL` trong F12 (ví dụ `/api/quan-tri/tai-khoan/5/khoa` hoặc `/api/giang-vien/cham-viet/12/quyet-dinh`):
1. Mở **VS Code**, bấm tổ hợp phím **`Ctrl + Shift + F`** (Tìm kiếm trên toàn bộ dự án).
2. Gõ **đuôi chữ cố định** của URL đó vào ô tìm kiếm (bỏ các con số ID như `5`, `12` đi) — ví dụ gõ `/khoa` hoặc `quyet-dinh` hoặc `/kiem-tra`.
3. Kết quả hiện ra **ĐÚNG 2 NƠI**:
   - File nằm trong `frontend/src/features/.../api/*.js` → Chính là **nơi Frontend phát lệnh gọi API**!
   - File nằm trong `backend/app/modules/.../endpoints/*.py` → Chính là **cửa Endpoint nhận API ở Backend**!
4. Mở file `endpoints/*.py` đó lên, nhìn ngay vào thân hàm (thường chỉ dài 3–6 dòng), thấy nó gọi hàm nào (ví dụ `set_locked(...)` hay `decide(...)` hay `check_answer(...)`) → Giữ phím **`Ctrl` + bấm chuột trái** thẳng vào tên hàm đó: VS Code sẽ **nhảy thẳng tới đúng dòng code xử lý logic nghiệp vụ trong `services/*.py`**!

> **Bí quyết đỉnh cao**: Bạn chỉ cần nhớ chiêu **`F12 lấy đuôi URL` → `Ctrl + Shift + F trong VS Code` → `Ctrl + Click vào tên hàm Service`** là dù Thầy chỉ bất kỳ nút nào trong 174 API của cả Học viên, Giảng viên hay Quản trị viên, bạn đều mở trúng phóc hàm đó trong vòng 5 giây!

---

## PHẦN 3. LỘ TRÌNH BOOTCAMP 7 NGÀY × 8 TIẾNG/NGÀY (56 GIỜ) NẮM CHẮC 90%+ HỆ THỐNG

Lịch học dưới đây được thiết kế riêng cho người bắt đầu từ số 0, theo phương pháp **"Học đến đâu – Bấm Web mở F12 – Mở VS Code xem hàm – Mở phpMyAdmin xem bảng đến đó"** (không đọc chay lý thuyết suông).

### 📅 NGÀY 1 (8 tiếng): Nắm Trọn Bức Tranh Tổng Thể, Cây Thư Mục, Chuẩn 3NF & Xác Thực Đăng Nhập
- **Sáng (4 tiếng — Kiến trúc & Thư mục & CSDL 24 bảng `3NF`)**:
  - **Giờ 1–2**: Đọc kỹ **Phần 1 & Phần 2** file này + mở VS Code dạo qua toàn bộ cây thư mục `frontend/src/` và `backend/app/`. Tập thuộc lòng 5 trạm: `pages/*.jsx` → `api/*.js` → `endpoints/*.py` → `services/*.py` → `MySQL 24 bảng`.
  - **Giờ 3–4**: Mở phpMyAdmin (`xianglingo`) + file [03_thiet_ke_csdl.md](file:///d:/HSK_AI/docs/03_thiet_ke_csdl.md) và [xianglingo_schema.sql](file:///d:/HSK_AI/xianglingo_schema.sql). Nhóm 24 bảng vào **5 cụm dễ nhớ** (xem mục 4.1 bên dưới) và hiểu rõ vì sao CSDL đạt **chuẩn `3NF`**, 4 View dùng để làm gì, 2 Trigger âm thanh hoạt động ra sao.
- **Chiều (4 tiếng — Phân hệ Xác thực `auth`, Bảo mật JWT & Tra từ điển `search`)**:
  - **Giờ 5–6**: Mở web `localhost:5173`, bật `F12 -> Network -> Fetch/XHR`. Thử Đăng ký, Đăng nhập, Đăng nhập Google, Quên mật khẩu. Dùng `Ctrl + P` mở xem `login.py` → `authenticate_user.py`, `password_hasher.py`, `token_issuer.py`, `token_verifier.py`, `current_user.py`, `require_student.py`, `require_lecturer.py`, `require_admin.py`.
  - **Giờ 7–8**: Bấm nút **Tra từ** trên đầu trang, gõ `xiexie`, bấm nút Loa phát âm. Xem API `/api/tim-kiem` và `/api/tim-kiem/phat-am` trong F12 → mở `search_service.py` (`fold`, `distance` Levenshtein) và `pronounce_service.py` (`get_or_create_mp3`).

---

### 📅 NGÀY 2 (8 tiếng): Làm Chủ Nửa Đầu Phân Hệ Học Viên (Đầu Vào Thích Ứng + Trang Chủ + Ôn Luyện)
- **Sáng (4 tiếng — Đánh giá đầu vào thích ứng 8 câu `placement` & Trang chủ cá nhân hóa)**:
  - **Giờ 1–2.5**: Tạo 1 tài khoản học viên mới tinh, vừa bấm làm từng câu 1..8 của Bài đánh giá đầu vào vừa nhìn F12 (`/api/danh-gia-dau-vao/...`). Mở `adaptive_rules.py` đọc 3 hàm ngắn cực dễ hiểu: `next_pair_target_order()`, `writing_target_order()`, `propose_starting_level_order()`. Mở `placement_service.py` (`submit_step`, `replace_broken_question`) và `placement_analyzer.py` (`analyze_placement`).
  - **Giờ 2.5–4**: Vào Trang chủ `/hoc-vien`, xem gói tin `/api/on-luyen/ho-so-ca-nhan` trong F12. Mở `competency_service.py` và `recommendation_rules.py` (`select_today_lesson` — thuộc 5 mức ưu tiên chọn bài học hôm nay).
- **Chiều (4 tiếng — Lộ trình ôn 4 kỹ năng, Làm bài học, Gợi ý 2 mức, Lật thẻ 3D & Vượt thửa/cấp)**:
  - **Giờ 5–7**: Vào `/hoc-vien/on-luyen` → chọn 1 kỹ năng → bấm vào 1 bài học (`LessonPage.jsx`). Quan sát F12 khi: Bắt đầu bài → Mở Gợi ý 1, Gợi ý 2 → Bấm Kiểm tra (xem thẻ từ 3D mở khóa thế nào ở biến `flipWord`) → Bấm Làm lại bài trượt (`lam_lai` tự ẩn Pinyin chống học vẹt ra sao). Mở `lesson_service.py` (`start_lesson`, `get_attempt`, `open_hint`, `check_answer`) và `objective_grader.py` (`is_correct`).
  - **Giờ 7–8**: Thử bấm nút **Vượt thửa / Bắt đầu cấp / Vượt chặng** (`SkipTestPage.jsx`). Mở `skip_service.py`, `level_test_service.py`, `path_view.py` (`opened_levels`, `current_proficiency`).

---

### 📅 NGÀY 3 (8 tiếng): Làm Chủ Nửa Sau Phân Hệ Học Viên (Năng Lượng `5-6-8-10`, Sổ Tay, Thi Thử iBT, AI Xiang, Tài Liệu)
- **Sáng (4 tiếng — Cơ chế Năng lượng `5-6-8-10`, Sổ tay câu sai & Nhiệm vụ ngày)**:
  - **Giờ 1–2**: Mở `path_view.py` đọc hàm `max_energy_for_order()` và `sync_user_energy()`. Mở phpMyAdmin bấm vào bảng `nhat_ky_thuong` và View `v_doi_soat_nang_luong` để tận mắt thấy `so_du_luu = so_du_tinh`.
  - **Giờ 3–4**: Vào Sổ tay câu sai (`/hoc-vien/so-tay-cau-sai`) làm 1 lượt ôn và bấm Nhận nhiệm vụ ngày. Mở `notebook_service.py` (`start_review`, `check_answer`, hằng số `RECOVERY_MIN_RATIO = 0.8` hồi `+1` năng lượng) và `missions.py` (`list_missions`, `claim`).
- **Chiều (4 tiếng — Phòng Thi thử HSK iBT, Lộ trình sau thi, Hỏi Xiang, Tài liệu & Báo lỗi)**:
  - **Giờ 5–6.5**: Vào `/hoc-vien/thi-thu`, làm 1 đề thi thử bấm giờ, thử chuyển phần `Nghe -> Đọc -> Viết` rồi nộp bài xem kết quả & lộ trình gợi ý. Mở `attempt_service.py` (`start_random_exam`, `save_answer`, `advance_section`, `submit_attempt`, `score_attempt`) và `roadmap_service.py` (`get_roadmap`).
  - **Giờ 6.5–8**: Thử bấm **Hỏi Xiang** (`xiang_chat.py` + `question_context.py`), mở xem **Tài liệu PDF** (`MaterialsPage.jsx` → `published_material_file`), đổi tên/mật khẩu ở **Cá nhân** (`profile_service.py`) và bấm gửi **Báo lỗi câu hỏi** (`student_reports.py`).

---

### 📅 NGÀY 4 (8 tiếng): Làm Chủ Phân Hệ Giảng Viên — Phần 1 (Tổng Quan, Cấp Độ, Từ Vựng, Câu Hỏi Phiên Bản, AI Question Studio & Lộ Trình Bài Học)
- **Sáng (4 tiếng — Đăng nhập Giảng viên, Cấp độ, Từ vựng & Ngân hàng câu hỏi có phiên bản)**:
  - **Giờ 1–2**: Đăng nhập tài khoản Giảng viên (`/giang-vien`), bật F12 xem `/api/giang-vien/tong-quan` (`overview.py`), vào trang Cấp độ (`lecturer_levels.py`) và Từ vựng (`lecturer_vocabulary.py` — thêm từ lẻ & nhập hàng loạt).
  - **Giờ 3–4**: Vào trang Câu hỏi (`/giang-vien/cau-hoi`) và Chất lượng câu hỏi (`/giang-vien/chat-luong`). Thử sửa 1 câu hỏi đang ở trạng thái **Đã đăng** rồi nhìn bảng `cau_hoi` trong phpMyAdmin thấy nó sinh dòng `phien_ban = 2` cùng `ma_goc_id` như thế nào! Mở `save_question.py`, `question_rules.py`, `question_status.py` và `quality_service.py`.
- **Chiều (4 tiếng — AI Question Studio & Thiết kế Thửa đất / Bài ôn luyện)**:
  - **Giờ 5–6.5**: Vào `/giang-vien/cau-hoi/ai` (`AiQuestionStudioPage.jsx`), bấm nhờ AI gợi ý kế hoạch → soạn nháp câu hỏi → trao đổi sửa nháp → soát lỗi → duyệt đăng, và bấm thử nút **Trợ lý AI Giảng viên**. Mở `ai_draft_service.py` (`suggest_plan`, `generate_drafts`, `chat_about_draft`, `review_drafts`, `approve_drafts`) và `ai_assistant_service.py`.
  - **Giờ 6.5–8**: Vào `/giang-vien/bai-luyen` (`PracticePathPage.jsx` & `LessonEditorPage.jsx`), xem cấu trúc Thửa đất & Bài học 5 câu / Cuối thửa 10 câu. Mở `practice_authoring/services/path_service.py` (`create_land`, `move_land`, `create_lesson`, `set_lesson_items`, `lesson_status`).

---

### 📅 NGÀY 5 (8 tiếng): Làm Chủ Phân Hệ Giảng Viên — Phần 2 (Soạn Đề Thi, AI Exam Studio, Học Liệu, Phúc Khảo Viết & Báo Lỗi) + Toàn Bộ Quản Trị Viên (Admin)
- **Sáng (4 tiếng — Soạn Đề Thi Thử, AI Exam Studio Đèn Đỏ/Vàng/Xanh, Học Liệu, Chấm Viết & Báo Lỗi)**:
  - **Giờ 1–2.5**: Vào `/giang-vien/bo-de` và `/giang-vien/bo-de/ai` (`AiExamHomePage.jsx`, `AiExamBuilderPage.jsx`, `AiExamStudioPage.jsx`). Mở `exam_service.py`, `listening_audio.py` (`build_for_exam_db` ghép băng nghe MP3), `ai_part_service.py`, `ai_media_service.py` và `exam_job_service.py` (hiểu hệ thống đèn kiểm định **Đỏ / Vàng / Xanh** và kiểm tra từ ngoài cấp `outside_words` trong `exam_checks.py`).
  - **Giờ 2.5–4**: Vào trang Học liệu (`/giang-vien/hoc-lieu` → `material_service.py`), Chấm bài Viết (`/giang-vien/cham-viet` → `writing_review/services/review_service.py`, đọc kỹ hàm `decide()` và `_reconcile_practice_benefits()` hoàn năng lượng + bù KN!) và Báo lỗi (`/giang-vien/bao-loi` → `lecturer_reports.py`).
- **Chiều (4 tiếng — Làm Chủ 100% Phân Hệ Quản Trị Viên `/quan-tri` + Cổng AI Tập Trung)**:
  - **Giờ 5–7**: Đăng nhập tài khoản **Quản trị viên** (`/quan-tri`), bật F12 bấm thử từng trang: Tổng quan (`/quan-tri`), Tài khoản (`/quan-tri/tai-khoan` — Tạo Giảng viên mới, Gửi lại mail mời, Khóa/Mở khóa, Đổi vai trò), Vai trò (`/quan-tri/vai-tro`), Nhật ký (`/quan-tri/nhat-ky`). Mở đọc trọn vẹn 2 file rất ngắn và sạch là [admin_service.py](file:///d:/HSK_AI/backend/app/modules/admin/services/admin_service.py) (178 dòng) và [lecturer_invite.py](file:///d:/HSK_AI/backend/app/modules/admin/services/lecturer_invite.py) (120 dòng).
  - **Giờ 7–8**: Mở thư mục `backend/app/integrations/ai/` đọc `client.py`, `config.py`, `prompts.py`, `media.py` để nắm chắc cách hệ thống kết nối OpenAI và cơ chế fallback an toàn khi mất mạng AI.

---

### 📅 NGÀY 6 (8 tiếng): Luyện Phản Xạ Thực Chiến "Mở F12 – Mở Code – Sửa Thử Tham Số Nhỏ"
- **Sáng (4 tiếng — Tập bài "Bấm 20 nút bất kỳ → Tìm code trong 5 giây")**:
  - Mở trang web ở 3 tab trình duyệt (1 tab Học viên, 1 tab Giảng viên, 1 tab Quản trị viên).
  - Tự chọn ngẫu nhiên 20 thao tác, mỗi thao tác làm đúng quy trình: **Nhìn URL trong F12 → `Ctrl + Shift + F` trong VS Code → Chỉ vào Endpoint → `Ctrl + Click` vào hàm Service → Giải thích to thành tiếng bằng lời của mình hàm đó nhận gì, kiểm tra gì, lưu vào bảng nào**.
- **Chiều (4 tiếng — Luyện 5 tình huống "Thầy yêu cầu sửa nhỏ trực tiếp trên code" hay gặp khi bảo vệ)**:
  - *(Chỉ đọc hiểu chỗ sửa hoặc sửa thử rồi `Ctrl + Z` trả về nguyên trạng!)*:
    1. *"Nếu thầy muốn đổi trần năng lượng HSK 1 từ 5 lên 7 thì sửa dòng nào?"* → Mở [path_view.py](file:///d:/HSK_AI/backend/app/modules/practice/services/path_view.py#L20-L30) dòng `ENERGY_BY_ORDER = {1: 5, 2: 6, 3: 8, 4: 10}`!
    2. *"Nếu thầy muốn đổi ngưỡng hồi năng lượng Sổ tay từ 80% lên 90% thì sửa ở đâu?"* → Mở [notebook_service.py](file:///d:/HSK_AI/backend/app/modules/mistake_notebook/services/notebook_service.py#L22-L26) dòng `RECOVERY_MIN_RATIO = 0.8`!
    3. *"Nếu thầy muốn đổi số lần rời màn hình tối đa khi Thi thử từ 3 lần thành 2 lần?"* → Mở `ExamSessionPage.jsx` và `attempt_service.py`!
    4. *"Nếu thầy muốn đổi số dòng mỗi trang danh sách tài khoản của Admin từ 20 thành 10?"* → Mở [admin_service.py](file:///d:/HSK_AI/backend/app/modules/admin/services/admin_service.py#L15) dòng `PAGE_SIZE = 20`!
    5. *"Nếu thầy muốn đổi thời hạn hết hạn link đặt lại mật khẩu 15 phút?"* → Mở `auth/services/request_password_reset.py`!

---

### 📅 NGÀY 7 (8 tiếng): Thi Thử Vấn Đáp Tổng Duyệt Với Ngân Hàng 40 Câu Hỏi Hội Đồng
- **Sáng (4 tiếng)**: Mở **[hoc_nhanh_bao_ve.html](file:///d:/HSK_AI/docs/hoc_nhanh_bao_ve.html)** → sang Tab **40 Thẻ Flashcard Câu Hỏi Hội Đồng**, che đáp án đi và tự nói to câu trả lời cho từng câu từ Câu 1 đến Câu 40 (tập nói lưu loát, không ậm ừ, mỗi câu gói gọn trong 45–60 giây).
- **Chiều (4 tiếng)**:
  - **Giờ 5–7**: Giả lập buổi bảo vệ thật từ đầu đến cuối: Giới thiệu đề tài (5 phút) → Demo luồng Học viên → Demo luồng Giảng viên → Demo luồng Quản trị viên → Tự đặt 10 câu hỏi khó nhất và vừa mở F12 vừa mở VS Code trả lời trực tiếp.
  - **Giờ 7–8**: Kiểm tra lại lần cuối MySQL, Backend (`uvicorn`), Frontend (`npm run dev`), tài khoản mẫu của 3 vai trò sẵn sàng đăng nhập mượt mà, nghỉ ngơi giữ tinh thần tự tin 100%!

---

## PHẦN 4. TÓM TẮT 24 BẢNG CSDL CHUẨN `3NF` THEO 5 CỤM DỄ THUỘC NHẤT

Thay vì học vẹt 24 cái tên bảng rời rạc, bạn chỉ cần nhớ **5 cụm chức năng** sau (tổng cộng vừa tròn **24 bảng vật lý + 4 View + 2 Trigger**, đạt **chuẩn `3NF`** với **72 cột khóa ngoại**):

1. **Cụm 1 — Tài khoản, Phân quyền & Quản trị (3 bảng)**:
   - `vai_tro` (3 dòng: `hoc_vien`, `giang_vien`, `quan_tri_vien`)
   - `nguoi_dung` (thông tin đăng nhập, `phien_ban_phien`, `nang_luong`, `tong_kn`, mục tiêu HSK)
   - `nhat_ky_quan_tri` (ghi vết mọi lần Admin khóa/mở/đổi vai trò/tạo giảng viên)
2. **Cụm 2 — Danh mục Chuẩn HSK & Ngân hàng Nội dung Có Phiên bản (7 bảng)**:
   - `cap_do` (HSK 1 → HSK 4, thang điểm, điểm đạt)
   - `nhom_kien_thuc` (các chủ điểm ngữ pháp/chủ đề để chẩn đoán điểm yếu)
   - `tu_vung` (2.039 từ vựng chuẩn HSK 3.0 cấp 1–4, Pinyin phân biệt dấu, nghĩa Việt, ví dụ)
   - `cau_hoi` (ngân hàng 5.286 câu hỏi có `ma_goc_id`, `phien_ban`, `cau_cha_id` cho bài đọc/nghe chùm)
   - `phuong_an` (13.536 phương án A/B/C/D gắn với `cau_hoi_id`)
   - `bo_de` (dùng chung cấu trúc phân cấp cho cả `thua`, `bai`, `cuoi_thua`, `de_thi` có phiên bản)
   - `bo_de_cau_hoi` (bảng nối N–N gán câu hỏi vào bộ đề theo `thu_tu`, điểm số, phần thi)
   - `tai_lieu` *(cộng thêm bảng học liệu có phiên bản → tổng cụm nội dung là **8 bảng**: `cap_do`, `nhom_kien_thuc`, `tu_vung`, `cau_hoi`, `phuong_an`, `bo_de`, `bo_de_cau_hoi`, `tai_lieu`)*
3. **Cụm 3 — Làm bài, Chấm điểm & Đánh giá đầu vào (6 bảng)**:
   - `luot_lam` (mọi phiên làm bài: đầu vào, bài ôn, vượt thửa/cấp, sổ tay, thi thử)
   - `cau_tra_loi` (từng câu trong lượt làm, đáp án chọn/gõ, `seed_xao`, `muc_goi_y`, `nang_luong_tru`, `nang_luong_hoan`)
   - `ket_qua_cham` (lịch sử các lần chấm `lan = 1, 2...` của hệ thống, AI hoặc Giảng viên chấm đè)
   - `lich_su_thay_cau` (lưu vết đổi câu khi file nghe/ảnh bị lỗi ở bài đầu vào)
   - `ket_qua_dau_vao` (kết luận cấp độ đề xuất sau 8 câu đầu vào)
   - `nhan_dinh_dau_vao` + `nhan_dinh_bang_chung` *(tách bảng con bằng chứng để không lưu mảng gộp trong 1 cột → tuân thủ nghiêm ngặt `1NF → 3NF`!)* *(Cụm này 7 bảng)*
4. **Cụm 4 — Cá nhân hóa, Sổ tay, Phần thưởng & Lộ trình (3 bảng)**:
   - `so_tay` (câu làm sai của từng học viên theo `cau_hoi_goc_id`, trạng thái lặp lại ngắt quãng `can_on` / `cho_on_lai` / `da_cung_co`, `ngay_on_tiep`)
   - `nhat_ky_thuong` (sổ cái bất biến ghi mọi lần cộng KN và cộng Năng lượng)
   - `goi_y_lo_trinh` (danh sách bài học / tài liệu gợi ý sau Đánh giá đầu vào hoặc sau Thi thử)
5. **Cụm 5 — Tương tác Trợ giảng AI & Phản hồi Báo lỗi (3 bảng)**:
   - `hoi_thoai` + `tin_nhan` (lịch sử hỏi đáp với trợ giảng AI Xiang gắn với `cau_tra_loi_id`)
   - `bao_loi` (học viên báo lỗi nội dung câu hỏi hoặc yêu cầu phúc khảo bài Viết + phản hồi của Giảng viên)

*(Kiểm đếm: `3 + 8 + 7 + 3 + 3 = 24 bảng vật lý` chuẩn `3NF` + **4 View**: `v_cau_hoi`, `v_bai_on`, `v_ket_qua_hien_hanh`, `v_doi_soat_nang_luong` + **2 Trigger**: `trg_cau_hoi_bi_audio`, `trg_cau_hoi_bu_audio`!)*

---

## PHẦN 5. TRỌN BỘ "6 CÂU HỎI CỦA THẦY" CHO TẤT CẢ CHỨC NĂNG CỦA CẢ 3 VAI TRÒ

*(Trong ảnh 1, Thầy yêu cầu với MỖI chức năng phải trả lời được 6 câu: **1. Bắt đầu từ đâu? → 2. Đi qua thành phần nào? → 3. Xử lý ở đâu & như thế nào? → 4. Lưu CSDL ra sao? → 5. Đã hợp lý chưa? → 6. Đã bắt đủ ngoại lệ chưa?** Dưới đây là lời giải đầy đủ cho **Học viên, Giảng viên và Quản trị viên**!)*

---

### KHỐI A — KHÁCH & XÁC THỰC TÀI KHOẢN (`auth`, `search`)

#### A1. Đăng ký, Xác minh Email, Quên/Đặt lại Mật khẩu & Đăng nhập Google (`auth`)
1. **Bắt đầu từ đâu?** Người dùng nhập thông tin tại [RegisterPage.jsx](file:///d:/HSK_AI/frontend/src/features/auth/pages/RegisterPage.jsx), [VerifyEmailPage.jsx](file:///d:/HSK_AI/frontend/src/features/auth/pages/VerifyEmailPage.jsx), [ForgotPasswordPage.jsx](file:///d:/HSK_AI/frontend/src/features/auth/pages/ForgotPasswordPage.jsx), [ResetPasswordPage.jsx](file:///d:/HSK_AI/frontend/src/features/auth/pages/ResetPasswordPage.jsx) hoặc bấm nút Google trên [LoginPage.jsx](file:///d:/HSK_AI/frontend/src/features/auth/pages/LoginPage.jsx).
2. **Đi qua thành phần nào?** `auth/api/*.js` → các endpoint `/api/auth/register`, `/api/auth/verify-email`, `/api/auth/request-password-reset`, `/api/auth/reset-password`, `/api/auth/google`, `/api/auth/google/link` (`backend/app/modules/auth/endpoints/`) → `auth/services/`.
3. **Xử lý ở đâu & như thế nào?**
   - `register_user()` ([register_user.py](file:///d:/HSK_AI/backend/app/modules/auth/services/register_user.py)): chuẩn hóa email chữ thường, băm mật khẩu bằng `PBKDF2-SHA256` 600.000 vòng (`password_hasher.py`), tạo tài khoản vai trò `hoc_vien` với `5` năng lượng khởi tạo, cấp JWT đăng nhập ngay và đẩy việc gửi email xác minh sang tác vụ nền (`BackgroundTasks`) qua `deliver_verification_email()`.
   - `request_password_reset()` & `reset_password()`: sinh token ngẫu nhiên, **chỉ lưu mã băm `SHA-256` của token** kèm hạn 15 phút; khi đặt lại mật khẩu thành công thì tăng `phien_ban_phien + 1`.
   - `login_with_google()` & `link_google_account()`: xác thực `id_token` trực tiếp với máy chủ Google theo `GOOGLE_CLIENT_ID`; nếu email đã có tài khoản mật khẩu thì yêu cầu xác nhận mật khẩu một lần để liên kết an toàn.
4. **Lưu CSDL thế nào?** Ghi vào bảng `nguoi_dung` và ghi dòng khởi tạo `+5` năng lượng (`ly_do = 'khoi_tao'`) vào `nhat_ky_thuong`.
5. **Hợp lý chưa?** Rất hợp lý: gửi mail chạy nền giúp người dùng không phải đợi SMTP quay vòng 2–3 giây; token khôi phục trên thanh địa chỉ được hook `useOneTimeTokenFromUrl()` trong `App.jsx` xóa ngay khỏi URL tránh lộ qua lịch sử trình duyệt.
6. **Ngoại lệ đã chặn?** Chặn trùng email (`409`), chặn gửi mail liên tục (`enforce_request_limit.py` → `429`), tài khoản chỉ dùng Google bấm quên mật khẩu sẽ nhận email nhắc đăng nhập bằng Google thay vì báo lỗi làm lộ sự tồn tại của email!

#### A2. Đăng nhập, Duy trì Phiên JWT & Kiểm tra Phân quyền (`auth` + `security`)
1. **Bắt đầu từ đâu?** Người dùng nhập `email`, `mat_khau` trên [LoginPage.jsx](file:///d:/HSK_AI/frontend/src/features/auth/pages/LoginPage.jsx); và mỗi khi tải lại trang, `AuthContext.jsx` gọi `GET /api/auth/me`.
2. **Đi qua thành phần nào?** `login.js` (`POST /api/auth/login`) → [login.py](file:///d:/HSK_AI/backend/app/modules/auth/endpoints/login.py) → [authenticate_user.py](file:///d:/HSK_AI/backend/app/modules/auth/services/authenticate_user.py) → `security/token_issuer.py`, `security/token_verifier.py` & `security/current_user.py`.
3. **Xử lý ở đâu & như thế nào?**
   - `authenticate_user()`: đối chiếu mật khẩu băm `PBKDF2-SHA256` (có băm giả `_DUMMY_HASH` kể cả khi email không tồn tại để chống tin tặc đo thời gian dò email!), kiểm tra `trang_thai == ACTIVE`, rồi `create_access_token()` ký thẻ JWT chứa `sub = ma_nguoi_dung` kèm hạn dùng `exp`.
   - Mỗi lần gọi bất kỳ API cần đăng nhập nào, `get_current_user()` gọi `verify_access_token()` giải mã JWT **và truy vấn lại dòng thật trong bảng `nguoi_dung` (`find_user_by_id`)**: nếu tài khoản không tồn tại hoặc `trang_thai != ACTIVE` (đang bị khóa) thì chặn đứng ngay lập tức (`401`/`403`)!
4. **Lưu CSDL thế nào?** Đọc bảng `nguoi_dung` kết hợp `vai_tro` (xác thực không trạng thái, không tốn bảng lưu session rác).
5. **Hợp lý chưa?** Khắc phục triệt để nhược điểm kinh điển của JWT truyền thống (vốn không thu hồi được trước khi hết hạn) nhờ cơ chế đối chiếu `phien_ban_phien`.
6. **Ngoại lệ đã chặn?** Sai mật khẩu nhiều lần bị chặn theo IP/email (`429`); Học viên sửa URL sang `/giang-vien` hoặc `/quan-tri` bị chặn kép ở cả `RequireRole.jsx` (Frontend) lẫn `require_lecturer.py` / `require_admin.py` (Backend `403`).

#### A3. Từ điển Tra từ nhanh 2.039 từ chuẩn HSK 3.0 & Phát âm TTS Máy chủ (`search`)
1. **Bắt đầu từ đâu?** Khách hoặc Học viên bấm nút **Tra từ** trên Header, gõ từ khóa vào [DictionaryDialog.jsx](file:///d:/HSK_AI/frontend/src/features/search/components/DictionaryDialog.jsx) hoặc bấm nút Loa nghe phát âm.
2. **Đi qua thành phần nào?** [searchApi.js](file:///d:/HSK_AI/frontend/src/features/search/api/searchApi.js) → `GET /api/tim-kiem` và `GET /api/tim-kiem/phat-am` ([public_search.py](file:///d:/HSK_AI/backend/app/modules/search/endpoints/public_search.py)) → [search_service.py](file:///d:/HSK_AI/backend/app/modules/search/services/search_service.py) & [pronounce_service.py](file:///d:/HSK_AI/backend/app/modules/search/services/pronounce_service.py).
3. **Xử lý ở đâu & như thế nào?**
   - `search_service.search()`: dùng hàm `fold()` bỏ dấu tiếng Việt & thanh điệu Pinyin (`nǐ hǎo → ni hao`) kết hợp khoảng cách chỉnh sửa Levenshtein `distance()` để xếp hạng khớp chính xác → khớp đầu từ → gần đúng, kèm bài ôn luyện có chứa từ đó.
   - `pronounce_service.get_or_create_mp3()`: lọc sạch ký tự chữ Hán, băm `SHA-1` làm tên file cache trong `uploads/tts_dict/`; đã có thì phát ngay trong vài mili-giây, chưa có mới sinh file `.mp3` mới.
4. **Lưu CSDL thế nào?** Đọc bảng `tu_vung` (`trang_thai = 'xuat_ban'`), `cau_hoi` và `v_bai_on` (chỉ lấy câu thuộc bài Ôn luyện, tuyệt đối loại trừ câu của đề Thi thử để bảo mật đề).
5. **Hợp lý & Ngoại lệ?** Phát âm từ Backend giúp máy tính Windows/điện thoại thiếu gói giọng Trung vẫn nghe chuẩn 100%; chặn chuỗi quá dài hoặc không chứa chữ Hán ở API phát âm (`422`).

---

### KHỐI B — TOÀN BỘ CHỨC NĂNG HỌC VIÊN (`placement`, `practice`, `mistake_notebook`, `mock_tests`, `ai_tutor`, `materials`, `account_profile`, `content_reports`)

#### B1. Đánh giá trình độ đầu vào thích ứng 8 câu & AI Chẩn đoán (`placement`)
1. **Bắt đầu từ đâu?** Học viên mới đăng nhập được `StudentLayout.jsx` kiểm tra `GET /api/danh-gia-dau-vao/trang-thai` → chuyển vào [PlacementTestPage.jsx](file:///d:/HSK_AI/frontend/src/features/placement/pages/PlacementTestPage.jsx) → nộp xong xem [PlacementResultPage.jsx](file:///d:/HSK_AI/frontend/src/features/placement/pages/PlacementResultPage.jsx).
2. **Đi qua thành phần nào?** [placementApi.js](file:///d:/HSK_AI/frontend/src/features/placement/api/placementApi.js) → `/api/danh-gia-dau-vao/*` ([student_placement.py](file:///d:/HSK_AI/backend/app/modules/placement/endpoints/student_placement.py)) → `placement_service.py`, `adaptive_rules.py`, `placement_analyzer.py`.
3. **Xử lý ở đâu & như thế nào?**
   - `adaptive_rules.py`: 3 cặp câu đầu `(1-2 Từ vựng, 3-4 Đọc, 5-6 Nghe)` khởi điểm ở **HSK 2**; đúng câu lẻ nâng câu chẵn lên **HSK 3**, sai/bỏ qua hạ xuống **HSK 1** (`next_pair_target_order`). Tổng kết quả câu 1–4 quyết định cấp HSK 1..4 cho câu 7 (`dich_cau`) và câu 8 (`sap_xep`) qua `writing_target_order()`.
   - `placement_analyzer.py`: hàm `analyze_placement()` chấm câu dịch số 7 bằng OpenAI theo tiêu chí HSK, tính cấp khởi đầu thận trọng `propose_starting_level_order()`, đồng bộ trần năng lượng mới (`sync_user_energy`) và lập danh sách nhận định mạnh/yếu kèm câu bằng chứng.
4. **Lưu CSDL thế nào?** Lưu vào `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `ket_qua_dau_vao`, `nhan_dinh_dau_vao`, `nhan_dinh_bang_chung` (khóa ngoại kép) và `goi_y_lo_trinh`.
5. **Hợp lý & Ngoại lệ?** Tải lại trang F5 giữ nguyên câu đang làm (`get_session`); câu nghe hỏng file bấm đổi câu khác ghi vào `lich_su_thay_cau`; AI đứt mạng tự động chuyển sang bộ chấm từ khóa dự phòng không làm treo màn hình học viên; lọc bỏ mọi số câu bằng chứng AI bịa ngoài `1..8`.

#### B2. Trang chủ cá nhân hóa & Thuật toán chọn "Bài phù hợp hôm nay" (`practice`)
1. **Bắt đầu từ đâu?** Học viên mở `/hoc-vien` ([StudentHomePage.jsx](file:///d:/HSK_AI/frontend/src/features/home/pages/StudentHomePage.jsx)).
2. **Đi qua thành phần nào?** `practiceApi.getPersonalDashboard()` → `GET /api/on-luyen/ho-so-ca-nhan` (`student_practice.py`) → [competency_service.py](file:///d:/HSK_AI/backend/app/modules/practice/services/competency_service.py) → [recommendation_rules.py](file:///d:/HSK_AI/backend/app/modules/practice/services/recommendation_rules.py).
3. **Xử lý ở đâu & như thế nào?** `_load_competency_matrix()` tổng hợp lịch sử làm bài theo `Kỹ năng × Nhóm kiến thức` (tách tự đúng / đúng nhờ gợi ý / sai), sau đó `select_today_lesson()` xét **5 mức ưu tiên**: *(1) Lỗ hổng nền tảng `<50%` có từ 2 lỗi → (2) Sai lặp lại `<60%` → (3) Đúng nhưng lạm dụng gợi ý → (4) Bài cũ quá 7 ngày / Sổ tay đến hạn → (5) Bài mới kế tiếp trên lộ trình*.
4. **Lưu CSDL & Ngoại lệ?** Đọc trực tiếp từ `luot_lam`, `cau_tra_loi`, `v_ket_qua_hien_hanh`, `so_tay`, `bo_de` (chuẩn `3NF`); không kết luận yếu khi mới sai 1 câu lẻ; không bao giờ gợi ý bài đang khóa hoặc bản nháp.

#### B3. Lộ trình Ôn luyện 4 Kỹ năng, Làm bài học, Gợi ý 2 mức, Lật thẻ 3D & Thi Vượt thửa/cấp (`practice`)
1. **Bắt đầu từ đâu?** Học viên vào [PracticeHomePage.jsx](file:///d:/HSK_AI/frontend/src/features/practice/pages/PracticeHomePage.jsx) → [PracticeMapPage.jsx](file:///d:/HSK_AI/frontend/src/features/practice/pages/PracticeMapPage.jsx) → [LessonPage.jsx](file:///d:/HSK_AI/frontend/src/features/practice/pages/LessonPage.jsx) hoặc [SkipTestPage.jsx](file:///d:/HSK_AI/frontend/src/features/practice/pages/SkipTestPage.jsx).
2. **Đi qua thành phần nào?** `practiceApi.js` → `/api/on-luyen/*` (`student_practice.py`) → `path_view.py`, `lesson_service.py`, `skip_service.py`, `level_test_service.py` → `modules/grading/`.
3. **Xử lý ở đâu & như thế nào?**
   - **Mở khóa 3 tầng (`path_view.py`)**: Bài trước đạt mở bài sau; đạt bài Cuối thửa (10 câu) hoặc bài Vượt thửa mở thửa kế tiếp; đạt Thi thử chuẩn HSK hoặc đạt Vượt chặng đủ 4 kỹ năng mở toàn diện cấp HSK kế tiếp.
   - **Trong bài học (`lesson_service.py`)**: Trước khi bấm Kiểm tra chỉ mở tuần tự `open_hint()` mức 1 → mức 2; bấm `check_answer()` khóa `FOR UPDATE`, chấm điểm, trả đối tượng từ vựng để mở khóa **thẻ từ 3D** và nút **Hỏi Xiang**; nếu trượt bấm `lam_lai` thì `get_attempt()` **tự ẩn Pinyin** và hiện ngữ cảnh ví dụ để chống học vẹt vị trí đáp án!
   - **Vượt thửa / Bắt đầu cấp / Vượt chặng (`skip_service.py`, `level_test_service.py`)**: Không có gợi ý, nộp một lần chấm cả đề, sai không trừ năng lượng nhưng câu sai vẫn đưa vào Sổ tay; đạt ngưỡng nhận `+20 KN` và mở khóa toàn bộ các bài vượt qua.
4. **Lưu CSDL & Ngoại lệ?** Ghi `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `so_tay`, `nhat_ky_thuong` (`uq_nkt_kn_bo_de` chặn cộng trùng KN vĩnh viễn cho cùng 1 bài gốc; ôn lại bài đã đạt `on_lai` hoàn toàn miễn phí năng lượng).

#### B4. Bình Năng lượng theo cấp HSK (`5→6→8→10`), Sổ tay Lặp lại ngắt quãng & Nhiệm vụ ngày (`mistake_notebook` + `practice`)
1. **Bắt đầu từ đâu?** Tự đồng bộ khi tải trang, hoặc khi học viên vào [NotebookPage.jsx](file:///d:/HSK_AI/frontend/src/features/notebook/pages/NotebookPage.jsx), [NotebookReviewPage.jsx](file:///d:/HSK_AI/frontend/src/features/notebook/pages/NotebookReviewPage.jsx) và [DailyMissions.jsx](file:///d:/HSK_AI/frontend/src/features/notebook/components/DailyMissions.jsx).
2. **Đi qua thành phần nào?** `notebookApi.js` → `/api/so-tay/*` và `/api/nhiem-vu/*` ([student_notebook.py](file:///d:/HSK_AI/backend/app/modules/mistake_notebook/endpoints/student_notebook.py)) → `notebook_service.py`, `missions.py` và `path_view.sync_user_energy()`.
3. **Xử lý ở đâu & như thế nào?**
   - **Bình năng lượng theo trình độ**: HSK 1 = `5`, HSK 2 = `6`, HSK 3 = `8`, HSK 4 = `10` (`ENERGY_BY_ORDER`). Tự cộng phần chênh khi thăng cấp (`thang_cap_nl`) và hồi đầy bình vào đầu ngày mới (`hoi_ngay`).
   - **Sổ tay lặp lại ngắt quãng (`notebook_service.py`)**: Ôn tối đa 10 câu đến hạn, miễn phí năng lượng. Lộ trình trạng thái: `can_on` → đúng lần 1 sang `cho_on_lai` (hẹn ngày mai) → qua ngày mai làm đúng tiếp sang `da_cung_co` (`+1 KN`). Nếu cả lượt ôn đạt **từ 80% câu tự làm đúng** (`RECOVERY_MIN_RATIO = 0.8`) và bình chưa đầy → tự hồi ngay **`+1` năng lượng (`hoi_so_tay`)**!
   - **3 Nhiệm vụ ngày (`missions.py`)**: Ôn 5 câu Sổ tay / Hoàn thành 1 bài Ôn luyện / Hoàn thành 1 đề Thi thử → mỗi nhiệm vụ bấm nhận `+1` năng lượng (`nhiem_vu`).
4. **Lưu CSDL & Ngoại lệ?** Ghi biến động vào `nhat_ky_thuong` và `so_tay`, khớp 100% với View đối soát `v_doi_soat_nang_luong`; đang đầy bình bấm nhận nhiệm vụ không bị mất lượt; xem lời giải trước khi làm đúng không được tính củng cố.

#### B5. Phòng Thi thử HSK iBT ngẫu nhiên, Khóa phần thi 1 chiều, Lộ trình sau thi & Thống kê (`mock_tests`)
1. **Bắt đầu từ đâu?** Học viên vào [MockTestLobbyPage.jsx](file:///d:/HSK_AI/frontend/src/features/mock_test/pages/MockTestLobbyPage.jsx) → [ExamSessionPage.jsx](file:///d:/HSK_AI/frontend/src/features/mock_test/pages/ExamSessionPage.jsx) → [ExamResultPage.jsx](file:///d:/HSK_AI/frontend/src/features/mock_test/pages/ExamResultPage.jsx), [ExamHistoryPage.jsx](file:///d:/HSK_AI/frontend/src/features/mock_test/pages/ExamHistoryPage.jsx), [StatisticsPage.jsx](file:///d:/HSK_AI/frontend/src/features/statistics/pages/StatisticsPage.jsx).
2. **Đi qua thành phần nào?** `mockTestApi.js`, `roadmapApi.js`, `statisticsApi.js` → `/api/thi-thu/*` (`student_mock_tests.py`, `student_roadmap.py`, `student_stats.py`) → `attempt_service.py`, `roadmap_service.py`, `stats_service.py`.
3. **Xử lý ở đâu & như thế nào?**
   - Chặn toàn bộ API chọn đề theo ID (`blocked_list_exams` → `403`); `start_random_exam()` tự bốc ngẫu nhiên 1 đề đúng trình độ HSK hiện tại (ưu tiên đề chưa làm).
   - Trong phòng thi: đồng hồ đếm theo giờ gốc của MySQL Server; `advance_section()` khóa cứng phần thi theo chiều `Nghe → Đọc → Viết`; băng nghe chuẩn 1.0x chống tua; rời màn hình đủ 3 lần hoặc hết giờ tự cưỡng chế thu bài.
   - Nộp bài (`submit_attempt`): chấm khách quan + AI chấm câu `viet_mo`, quy đổi thang 200 điểm (HSK 1–2, đậu ≥ 120) hoặc 300 điểm (HSK 3–4, đậu ≥ 180); nếu đạt chuẩn tự mở khóa cấp HSK tiếp theo! Sau đó `roadmap_service.get_roadmap()` gom nhóm dạng câu yếu nhất để gợi ý bài ôn luyện và tài liệu khắc phục.
4. **Lưu CSDL & Ngoại lệ?** Lưu `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `goi_y_lo_trinh`; khóa `FOR UPDATE` chống nộp đúp lúc `00:00`; chặn nộp tay nếu còn câu bỏ trống (`422`).

#### B6. Trợ giảng AI Xiang, Thư viện Tài liệu PDF, Hồ sơ cá nhân & Báo lỗi câu hỏi (`ai_tutor`, `materials`, `account_profile`, `content_reports`)
1. **Trợ giảng AI Xiang (`POST /api/hoi-xiang` → `xiang_chat.ask_xiang`)**: Chỉ cho phép hỏi sau khi câu trả lời đã có `xac_nhan_luc IS NOT NULL` (chống nhờ AI giải hộ trước khi nộp); `build_context()` tự đính kèm đề bài + đáp án học viên chọn + đáp án đúng; lưu vào `hoi_thoai` & `tin_nhan` (có `khoa_chong_lap` và hạn mức ngày).
2. **Tài liệu ôn tập (`GET /api/tai-lieu`, `GET /api/tai-lieu/{id}/tep` → `material_service.published_material_file`)**: Danh mục đọc từ bảng `tai_lieu` (`trang_thai = 'da_dang'`), còn tệp PDF lấy từ `private_uploads/` truyền dạng Blob qua xác thực JWT nên người ngoài không thể tải trộm bằng link trực tiếp.
3. **Hồ sơ cá nhân (`/api/ca-nhan/*` → `profile_service.py`)**: Xem chuỗi ngày học liên tiếp (`streak_days`), bậc danh hiệu KN, đổi họ tên, bật/tắt giờ nhắc học, đổi mật khẩu (tự tăng `phien_ban_phien + 1` đăng xuất các máy khác).
4. **Học viên gửi Báo lỗi (`POST /api/bao-loi`, `GET /api/bao-loi/cua-toi` → `student_reports.py`)**: Cho phép báo lỗi nội dung câu hỏi (`loai = 'noi_dung'`) hoặc gửi yêu cầu giảng viên chấm phúc khảo lại câu Viết tự luận (`loai = 'cham_sai'`), lưu vào bảng `bao_loi` và theo dõi phản hồi ngay trong trang Cá nhân / Kết quả.

---

### KHỐI C — ĐẦY ĐỦ CHỨC NĂNG CỦA GIẢNG VIÊN (`lecturer_dashboard`, `hsk_levels`, `vocabulary`, `questions`, `practice_authoring`, `exam_authoring`, `materials`, `writing_review`, `content_reports`)

*(Đây là phần bạn nhấn mạnh cần nắm thật kỹ — mọi API đều có tiền tố `/api/giang-vien/...` và được chốt chặn bởi `Depends(require_lecturer)`!)*

#### C1. Bảng Tổng quan Việc cần làm của Giảng viên (`lecturer_dashboard`)
1. **Bắt đầu từ đâu?** Giảng viên đăng nhập vào `/giang-vien` ([LecturerOverviewPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/LecturerOverviewPage.jsx)).
2. **Đi qua thành phần nào?** `lecturerApi.getOverview()` → `GET /api/giang-vien/tong-quan` ([overview.py](file:///d:/HSK_AI/backend/app/modules/lecturer_dashboard/endpoints/overview.py)).
3. **Xử lý & Lưu trữ thế nào?** Hàm `overview()` truy vấn trực tiếp phiên bản mới nhất (`MAX(phien_ban)`) từ CSDL để trả về 2 khối số liệu thời gian thực:
   - **`viec_can_lam`**: số báo lỗi mới chưa ai nhận, báo lỗi đang nhận dở, yêu cầu phúc khảo bài Viết đang chờ, bài Viết AI chấm lỗi cần chấm tay, số câu hỏi nháp, đề thi nháp/thiếu câu, bài ôn nháp/thiếu câu (bài thường `<5` câu, cuối thửa `<10` câu), tài liệu nháp, từ vựng nháp.
   - **`tong_so`**: tổng câu hỏi đã đăng, đề thi đã đăng, bài ôn đã đăng, từ vựng xuất bản, tài liệu đã đăng, cấp độ đang mở.
4. **Hợp lý & Ngoại lệ?** Không lưu cột đếm thừa (chuẩn `3NF`), chỉ đếm trên phiên bản mới nhất của mỗi `ma_goc_id` nên không bị đếm trùng phiên bản cũ đã ẩn.

#### C2. Quản lý Cấp độ HSK & Ngân hàng Từ vựng (`hsk_levels`, `vocabulary`)
1. **Bắt đầu từ đâu?** Trang `/giang-vien/cap-do` ([LevelsPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/LevelsPage.jsx)) và `/giang-vien/tu-vung` ([VocabularyPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/VocabularyPage.jsx)).
2. **Đi qua thành phần nào?** `lecturerApi.js` → `/api/giang-vien/cap-do/*` ([lecturer_levels.py](file:///d:/HSK_AI/backend/app/modules/hsk_levels/endpoints/lecturer_levels.py)) và `/api/giang-vien/tu-vung/*` ([lecturer_vocabulary.py](file:///d:/HSK_AI/backend/app/modules/vocabulary/endpoints/lecturer_vocabulary.py)).
3. **Xử lý & Lưu trữ thế nào?**
   - **Cấp độ (`cap_do`)**: Thêm/sửa thông tin cấp HSK (`ma`, `ten`, `thu_tu`, `thang_diem`, `diem_dat_mac_dinh`), đăng/ẩn cấp độ. Chỉ cho xóa cấp độ đang ở trạng thái `'nhap'` và chưa có câu hỏi/từ vựng/bộ đề nào tham chiếu tới!
   - **Từ vựng (`tu_vung`)**: Tìm kiếm/lọc theo cấp & trạng thái; thêm/sửa từng từ (`chu_han`, `pinyin`, `nghia_vi`, `tu_loai`, `vi_du_han`, `vi_du_pinyin`, `vi_du_vi`); **nhập hàng loạt (`POST /api/giang-vien/tu-vung/nhap-hang-loat`)** tự động kiểm tra cặp `(chu_han, pinyin)` có phân biệt thanh điệu — từ nào trùng thì bỏ qua và báo danh sách từ bỏ qua chứ không làm sập cả lô nhập!

#### C3. Ngân hàng Câu hỏi có Phiên bản (`Versioning`), Kiểm tra Chất lượng & Trigger Audio (`questions`)
1. **Bắt đầu từ đâu?** Giảng viên thao tác trên [QuestionListPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/QuestionListPage.jsx), [QuestionEditorPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/QuestionEditorPage.jsx) và [QuestionQualityPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/QuestionQualityPage.jsx).
2. **Đi qua thành phần nào?** `lecturerApi.js` → `/api/giang-vien/cau-hoi/*`, `/api/giang-vien/chat-luong-cau-hoi`, `/api/giang-vien/cau-hoi-trung` (`lecturer_questions.py`, `lecturer_quality.py`) → `save_question.py`, `question_rules.py`, `question_status.py`, `quality_service.py`.
3. **Xử lý ở đâu & như thế nào?**
   - **Kiểm tra quy tắc chặt chẽ (`validate_question` trong `question_rules.py`)**: Câu trắc nghiệm phải có đúng 1 đáp án đúng; câu sắp xếp phải đủ mảnh từ ghép khớp đáp án; câu Nghe bắt buộc có tệp âm thanh.
   - **Cơ chế Phiên bản bất biến (`update_question_content` trong `save_question.py`)**:
     - Nếu câu đang là bản `'nhap'` và chưa có lượt làm nào → sửa trực tiếp trên dòng đó.
     - Nếu câu đã `'da_dang'` hoặc đã từng có học viên làm bài → hệ thống **tự động tạo dòng mới với `phien_ban + 1`**, giữ nguyên `ma_goc_id` (lấy qua `database/root_id.py`). Khi Giảng viên bấm **Đăng (`publish_question`)**, bản mới lên `'da_dang'`, bản cũ tự chuyển sang `'da_an'` — nhờ vậy các bài thi cũ trong lịch sử của học viên vẫn trỏ về đúng nội dung câu hỏi lúc họ thi, không bao giờ bị sai lệch!
   - **Kiểm định chất lượng & trùng lặp (`quality_service.py`)**: Hàm `item_quality()` tính tỷ lệ học viên làm sai bất thường của từng câu để phát hiện câu hỏi quá khó hoặc sai đáp án; `find_similar()` quét các câu cùng cấp & dạng có nội dung chữ Hán gần trùng trước khi lưu.
4. **Lưu CSDL & Ngoại lệ?** Lưu vào `cau_hoi` và `phuong_an`. Đặc biệt có **2 Trigger MySQL (`trg_cau_hoi_bi_audio`, `trg_cau_hoi_bu_audio`)**: hễ tệp âm thanh bị đổi là CSDL tự ép `da_kiem_tra_audio = 0`, và hàm `publish_question()` sẽ chặn `422` nếu Giảng viên chưa tích xác nhận đã nghe kiểm tra âm thanh!

#### C4. AI Question Studio (Soạn nháp lô câu hỏi bằng AI) & Trợ lý AI Giảng viên (`questions`)
1. **Bắt đầu từ đâu?** Giảng viên vào `/giang-vien/cau-hoi/ai` ([AiQuestionStudioPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/AiQuestionStudioPage.jsx)) hoặc mở hộp chat Trợ lý AI góc màn hình Giảng viên.
2. **Đi qua thành phần nào?** `lecturerApi.js` → `/api/giang-vien/cau-hoi/ai-goi-y`, `ai-soan-nhap`, `ai-trao-doi`, `ai-kiem-tra`, `ai-duyet` (`lecturer_questions.py`) → [ai_draft_service.py](file:///d:/HSK_AI/backend/app/modules/questions/services/ai_draft_service.py) và `/api/giang-vien/tro-ly-ai` → [ai_assistant_service.py](file:///d:/HSK_AI/backend/app/modules/questions/services/ai_assistant_service.py).
3. **Xử lý ở đâu & như thế nào?** Quy trình **5 bước có con người kiểm soát (Human-in-the-loop)**:
   1. `suggest_plan()`: Đếm số lượng câu thật đang thiếu ở từng cấp/kỹ năng/nhóm kiến thức trong CSDL rồi nhờ AI đề xuất kế hoạch cần soạn gì.
   2. `generate_drafts()`: AI sinh lô câu hỏi nháp kèm đáp án, lời giải và tự rà soát lỗi sơ bộ — **chưa ghi gì vào CSDL**.
   3. `chat_about_draft()`: Giảng viên yêu cầu AI sửa lại 1 câu nháp chưa ưng ý.
   4. `review_drafts()`: Sau khi Giảng viên sửa tay, nhờ AI soát lại ngữ pháp/đáp án lần nữa.
   5. `approve_drafts()`: Chỉ khi Giảng viên bấm **Duyệt**, từng câu mới được lưu vào `cau_hoi` + `phuong_an` và đăng trong giao dịch riêng kèm `nguoi_duyet_id = giảng_viên_id` (câu nào lỗi quy tắc thì báo riêng câu đó, không làm hỏng các câu hợp lệ khác!).

#### C5. Thiết kế Lộ trình Thửa đất & Bài ôn luyện 5 câu / Cuối thửa 10 câu (`practice_authoring`)
1. **Bắt đầu từ đâu?** Giảng viên vào `/giang-vien/bai-luyen` ([PracticePathPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/PracticePathPage.jsx)) và `/giang-vien/bai-luyen/bai/:id` ([LessonEditorPage.jsx](file:///d:/HSK_AI/frontend/src/features/lecturer/pages/LessonEditorPage.jsx)).
2. **Đi qua thành phần nào?** `lecturerApi.js` → `/api/giang-vien/lo-trinh`, `/api/giang-vien/thua/*`, `/api/giang-vien/bai-on/*` ([lecturer_practice.py](file:///d:/HSK_AI/backend/app/modules/practice_authoring/endpoints/lecturer_practice.py)) → [path_service.py](file:///d:/HSK_AI/backend/app/modules/practice_authoring/services/path_service.py).
3. **Xử lý & Lưu trữ thế nào?**
   - Cả Thửa đất (`loai = 'thua'`), Bài thường (`loai = 'bai'`) và Bài kiểm tra cuối thửa (`loai = 'cuoi_thua'`) đều lưu thống nhất trong bảng `bo_de` (liên kết cha-con qua `thua_cha_id`) và gán câu hỏi qua `bo_de_cau_hoi`.
   - `move_land()` cho phép đổi thứ tự thửa đất liền kề trên lộ trình; `lesson_draft()` tạo phiên bản nháp mới khi sửa bài đã có người học; `lesson_status()` kiểm tra chặt khi bấm Đăng: bài thường bắt buộc đủ câu hợp lệ cùng cấp, bài cuối thửa chuẩn 10 câu.

#### C6. Soạn Đề Thi Thử HSK, Ghép Băng Nghe Liên Tiếp & AI Exam Studio Đèn Đỏ/Vàng/Xanh (`exam_authoring`)
1. **Bắt đầu từ đâu?** Giảng viên vào `/giang-vien/bo-de` (`LecturerExamListPage.jsx`, `ExamEditorPage.jsx`) hoặc bộ 3 chế độ AI tạo đề: Ghép đề từ ngân hàng (`AiExamStudioPage.jsx`), Soạn từng phần (`AiExamBuilderPage.jsx`) và **Tạo đề hoàn chỉnh chạy nền** (`AiExamHomePage.jsx` → `AiExamReviewPage.jsx`).
2. **Đi qua thành phần nào?** `lecturerApi.js` → `/api/giang-vien/de-thi/*` (`lecturer_exams.py`, `lecturer_exam_ai.py`, `lecturer_exam_jobs.py`) → `exam_service.py`, `listening_audio.py`, `ai_exam_service.py`, `ai_part_service.py`, `ai_media_service.py`, `exam_job_service.py`, `exam_checks.py`.
3. **Xử lý ở đâu & như thế nào?**
   - **Ghép băng Nghe phòng thi tự động (`listening_audio.build_for_exam_db`)**: Ghép lời dẫn tiếng Trung chuẩn HSK + khoảng nghỉ giây theo cấp + tệp nghe từng câu (HSK 1–3 lặp 2 lần, HSK 4 đọc 1 lần) thành **1 tệp MP3 duy nhất** gắn vào `bo_de.tep_audio_chung`.
   - **AI Exam Studio chạy nền (`exam_job_service.py`)**: Khi Giảng viên bấm tạo cả đề chuẩn HSK 3.0 (40–70 câu), `create_job()` chạy tiến trình nền tự động: soạn câu theo khung chuẩn `hsk_blueprint.py` → dịch gộp mô tả cảnh (`translate_scenes_batch`) để sinh hình minh họa (`make_image`) → tổng hợp hội thoại đa giọng Nam/Nữ (`make_audio`) → chạy bộ kiểm định tự động `exam_checks.py` gắn **Đèn giao thông cho từng mục**:
     - 🔴 **Đèn Đỏ (`do`)**: Thiếu tệp hình/âm thanh, sai cấu trúc đáp án, hoặc AI giải thử lại ra đáp án khác với đáp án đề (`solve_check` phát hiện câu mơ hồ!) → **Chặn không cho duyệt** cho tới khi sửa xong!
     - 🟡 **Đèn Vàng (`vang`)**: Có từ chữ Hán vượt ra ngoài bảng từ vựng của cấp HSK đó (`outside_words` tách từ dài nhất kiểm tra đối chiếu bảng `tu_vung`) → Cảnh báo để Giảng viên xem kỹ.
     - 🟢 **Đèn Xanh (`xanh`)**: Qua sạch mọi lớp kiểm tra → Giảng viên có thể bấm `mark_green` rồi bấm `approve()` để xuất bản thành đề thi thật!
4. **Lưu CSDL & Ngoại lệ?** Chỉ khi Giảng viên bấm Duyệt (`approve`), câu hỏi mới ghi vào `cau_hoi`/`phuong_an` và đề ghi vào `bo_de`/`bo_de_cau_hoi` (có khóa chống bấm duyệt đúp 2 lần tạo trùng câu; đề đã có người thi muốn sửa phải tạo phiên bản nháp mới qua `create_draft_version()`).

#### C7. Quản lý Học liệu Riêng tư, Chấm Phúc khảo Bài Viết & Xử lý Báo lỗi Nội dung (`materials`, `writing_review`, `content_reports`)
1. **Quản lý Học liệu (`/api/giang-vien/tai-lieu/*` → `material_service.py`)**: Giảng viên tải tệp PDF/PNG/MP3 `≤ 20 MB` qua `upload_document()` lưu vào `private_uploads/`, quản lý phiên bản (`update_material` tự sinh phiên bản mới nếu tài liệu đã đăng đang được gợi ý trong lộ trình của học viên), đăng/ẩn/xóa nháp.
2. **Chấm lại / Phúc khảo Bài Viết (`writing_review` — `WritingReviewListPage.jsx` → `WritingReviewDetailPage.jsx`)**:
   - Đi qua `/api/giang-vien/cham-viet/*` (`lecturer_writing.py`) → [review_service.py](file:///d:/HSK_AI/backend/app/modules/writing_review/services/review_service.py) (`list_writing`, `get_writing_detail`, `claim_report`, `decide`).
   - **Điểm ăn điểm tuyệt đối khi bảo vệ**: Khi Giảng viên nhập điểm mới và nhận xét ở hàm `decide()`, hệ thống:
     1. Khóa `FOR UPDATE` câu trả lời, **thêm dòng mới `lan + 1, nguon = 'giang_vien'`** vào bảng `ket_qua_cham` (giữ nguyên dòng `lan = 1` của AI để đối chiếu lịch sử, View `v_ket_qua_hien_hanh` tự động lấy lần chấm cao nhất `MAX(lan)`!).
     2. Nếu là bài Thi thử: tự tính lại tổng điểm quy đổi của lượt thi và nếu vượt mốc đậu thì mở khóa cấp HSK mới luôn.
     3. Nếu là bài Ôn luyện (`_reconcile_practice_benefits`): nếu điểm mới giúp câu đó từ Sai thành Đạt, hệ thống **tự động hoàn lại năng lượng đã trừ** (`nang_luong_hoan = nang_luong_tru`, cộng lại vào `nguoi_dung.nang_luong` khớp tuyệt đối `v_doi_soat_nang_luong`), gỡ khỏi `so_tay` nếu không còn lần sai nào khác, và cộng bù `+10/+20 KN` nếu cả bài học đó đạt 100%!
3. **Xử lý Báo lỗi Nội dung (`/api/giang-vien/bao-loi/*` → `lecturer_reports.py`)**: Quy trình 3 bước `Mới → Đang xử lý (claim) → Đã xử lý (resolve: 'da_sua' | 'khong_phai_loi' + phan_hoi)`. Dùng `SELECT ... FOR UPDATE` chặn 2 giảng viên nhận trùng 1 báo lỗi (`409 Conflict`) và không cho ghi đè phản hồi đã chốt.

---

### KHỐI D — ĐẦY ĐỦ CHỨC NĂNG CỦA QUẢN TRỊ VIÊN (`admin`)

*(Mọi màn hình nằm dưới `/quan-tri/*`, gọi qua [adminApi.js](file:///d:/HSK_AI/frontend/src/features/admin/api/adminApi.js) → [admin_accounts.py](file:///d:/HSK_AI/backend/app/modules/admin/endpoints/admin_accounts.py) với chốt chặn `Depends(require_admin)`. Admin chỉ quản trị hệ thống & tài khoản, tuyệt đối không can thiệp sửa điểm hay sửa đề thi chuyên môn — đúng nguyên tắc tách biệt quyền hạn!)*

#### D1. Bảng Tổng quan Quản trị & Danh sách / Chi tiết Tài khoản (`admin_service.py`)
1. **Bắt đầu từ đâu?** Quản trị viên mở `/quan-tri` ([AdminOverviewPage.jsx](file:///d:/HSK_AI/frontend/src/features/admin/pages/AdminOverviewPage.jsx)) và `/quan-tri/tai-khoan` ([AccountsPage.jsx](file:///d:/HSK_AI/frontend/src/features/admin/pages/AccountsPage.jsx)).
2. **Đi qua thành phần nào?** `GET /api/quan-tri/tong-quan` (`overview`), `GET /api/quan-tri/tai-khoan` (`list_accounts`), `GET /api/quan-tri/tai-khoan/{user_id}` (`account_detail`).
3. **Xử lý & Lưu trữ thế nào?** Thống kê số Học viên, Giảng viên, Quản trị viên, số tài khoản đang hoạt động/bị khóa, tài khoản mới trong 7 ngày & 30 ngày, 5 nhật ký gần nhất; tìm kiếm phân trang theo email/họ tên, lọc vai trò & trạng thái, xem lịch sử tác động riêng của từng tài khoản.

#### D2. Cấp Tài khoản Giảng viên Mới & Gửi lại Thư mời qua SMTP (`lecturer_invite.py`)
1. **Bắt đầu từ đâu?** Trên [AccountsPage.jsx](file:///d:/HSK_AI/frontend/src/features/admin/pages/AccountsPage.jsx), Admin bấm **Tạo tài khoản Giảng viên** (nhập email, họ tên) hoặc bấm **Gửi lại email** cho tài khoản Giảng viên.
2. **Đi qua thành phần nào?** `POST /api/quan-tri/giang-vien` → `lecturer_invite.create_lecturer()` và `POST /api/quan-tri/tai-khoan/{user_id}/gui-lai-email` → `lecturer_invite.resend_invite()`.
3. **Xử lý & Lưu trữ thế nào?**
   - Vì Học viên tự đăng ký ngoài trang chủ chỉ được gán vai trò `hoc_vien`, tài khoản `giang_vien` bắt buộc do Admin cấp hoặc chuyển quyền.
   - `create_lecturer()`: kiểm tra cấu hình SMTP sẵn sàng trước, sinh mật khẩu tạm ngẫu nhiên an toàn, băm `bcrypt`, lưu `nguoi_dung` với `vai_tro_id = GIANG_VIEN`, `email_xac_minh_luc = NOW()`, ghi nhật ký `'tao_giang_vien'` vào `nhat_ky_quan_tri`, rồi gửi email thông báo tài khoản & liên kết đặt mật khẩu mới cho Giảng viên.
4. **Ngoại lệ đã chặn?** Trùng email báo `409`; chưa cấu hình SMTP báo lỗi rõ ràng trước khi tạo để không sinh tài khoản mồ côi không nhận được mật khẩu; `resend_invite` chỉ cho phép gửi cho đúng vai trò Giảng viên đang hoạt động.

#### D3. Khóa / Mở khóa Tài khoản, Đổi Vai trò, Quản lý Vai trò & Nhật ký Quản trị Bất biến (`admin_service.py`)
1. **Bắt đầu từ đâu?** Admin thao tác trên [AccountsPage.jsx](file:///d:/HSK_AI/frontend/src/features/admin/pages/AccountsPage.jsx), [RolesPage.jsx](file:///d:/HSK_AI/frontend/src/features/admin/pages/RolesPage.jsx) và [AdminLogPage.jsx](file:///d:/HSK_AI/frontend/src/features/admin/pages/AdminLogPage.jsx).
2. **Đi qua thành phần nào?**
   - Khóa/Mở khóa: `POST /api/quan-tri/tai-khoan/{id}/khoa` & `/mo-khoa` → `admin_service.set_locked()`.
   - Đổi vai trò: `POST /api/quan-tri/tai-khoan/{id}/vai-tro` → `admin_service.set_role()`.
   - Vai trò & Nhật ký: `GET /api/quan-tri/vai-tro`, `PUT /api/quan-tri/vai-tro/{id}` (`rename_role`), `GET /api/quan-tri/nhat-ky` (`recent_logs`).
3. **Xử lý ở đâu & như thế nào?**
   - **Khóa tài khoản tức thời (`set_locked`)**: Khóa dòng `FOR UPDATE`, đổi `trang_thai = 'khoa'` **đồng thời tăng `phien_ban_phien = phien_ban_phien + 1`** → ngay giây tiếp theo, người dùng bị khóa dù đang mở sẵn trình duyệt ở bất kỳ đâu cũng bị `get_current_user()` chặn đứng ngay lập tức!
   - **Đổi vai trò (`set_role`)**: Chỉ cho phép chuyển qua lại giữa `HOC_VIEN` và `GIANG_VIEN` (`ASSIGNABLE`), ghi rõ cả `vai_tro_cu_id` và `vai_tro_moi_id` vào nhật ký.
   - **Đổi tên hiển thị vai trò (`rename_role`)**: Cho sửa nhãn hiển thị `ten` nhưng giữ bất biến mã định danh `ma` (`hoc_vien`, `giang_vien`, `quan_tri_vien`) để không làm gãy phân quyền trong code, đồng thời chặn trùng tên (`409`).
4. **Lưu CSDL & Ngoại lệ cực chặt?**
   - Mọi thao tác đều ghi vào `nhat_ky_quan_tri` trong **cùng một `db.commit()`** với thao tác chính (không bao giờ có chuyện khóa tài khoản thành công mà thiếu dòng nhật ký!).
   - Hàm `_target()` kết hợp ràng buộc CSDL `ck_nkqt_khac_nguoi` chặn tuyệt đối **3 điều cấm**: (1) Admin không thể tự khóa/sửa chính mình; (2) Admin không thể khóa/hạ quyền một Quản trị viên khác; (3) Không ai có thể tự nâng quyền lên Quản trị viên qua giao diện web!
   - Bảng `nhat_ky_quan_tri` **chỉ có API đọc (`GET`) và ghi thêm (`INSERT`), hoàn toàn không có API sửa hay xóa** → đảm bảo tính minh bạch kiểm toán!
