# 🎯 CẨM NANG TOÀN DIỆN RA HỘI ĐỒNG: KIẾN TRÚC, CÁCH MỞ DẪN CHỨNG CODE & TRỌN BỘ 26/26 CHỨC NĂNG HỆ THỐNG HSK 3.0

> **ĐỌC DÒNG NÀY TRƯỚC TIÊN (DÀNH CHO NGƯỜI SẮP HẾT THỜI GIAN):**
> Tài liệu này gộp **100% mọi thứ bạn cần (không bỏ sót bất kỳ chức năng nào trên toàn bộ web — đủ 26/26 chức năng của Khách, Học viên, Giảng viên, Quản trị viên)**, được viết theo phong cách **"Thuật ngữ chuyên ngành CNTT chuẩn mực để nói trước Hội đồng + Giải nghĩa bình dân trong ngoặc đơn `(...)` để bạn hiểu ngay lập tức"**.
> 👉 Mở kèm bản web [00_BAT_DAU_TU_DAY.html](file:///d:/HSK_AI/docs/00_BAT_DAU_TU_DAY.html) trên Chrome để gõ tìm nhanh bất kỳ chức năng nào trong 1 giây!

---

## PHẦN 1. GIẢI ĐÁP NGAY: KHI TRẢ LỜI "DỮ LIỆU ĐI QUA ĐÂU", CÓ CẦN MỞ FILE DẪN CHỨNG KHÔNG?

Câu trả lời chuẩn xác theo thực tế phòng bảo vệ đồ án CNTT là **CHIA LÀM 2 TRƯỜNG HỢP RÕ RÀNG**:

### Trường hợp 1: Lúc bạn đang thuyết trình hoặc mới trả lời miệng câu hỏi đầu tiên
- **KHÔNG tự mở một lúc 4–5 file** (sẽ làm rối màn hình và mất thời gian của bạn).
- Bạn chỉ cần **đọc rành mạch tên các tầng tham gia theo chuẩn chuyên ngành**:
  > *"Dạ luồng dữ liệu bắt đầu từ Component giao diện React tại thư mục `pages/`, gọi qua hàm HTTP Client ở thư mục `api/` gửi Request JSON xuống tầng `endpoints/` của FastAPI để kiểm tra xác thực JWT và Schema dữ liệu, sau đó chuyển vào hàm xử lý nghiệp vụ ở tầng `services/` để thực thi câu lệnh SQL xuống cơ sở dữ liệu MySQL ạ."*

### Trường hợp 2: Khi Thầy gật đầu bảo *"Em mở code chỗ đó chỉ cho thầy xem!"* (RẤT HAY GẶP!)
- Lúc này **BẮT BUỘC MỞ DẪN CHỨNG**, nhưng **chỉ mở đúng 3 điểm chạm theo thứ tự 1 ➔ 2 ➔ 3** (mất đúng 15 giây bằng phím `Ctrl + P` trên VS Code):
  1. **Điểm chạm 1 — Giao diện gửi đi (`pages/*.jsx`)**: Chỉ tay vào dòng sự kiện `onSubmit` / `onClick` gọi hàm API *(chứng minh "Dữ liệu bắt đầu từ đây")*.
  2. **Điểm chạm 2 — Cổng tiếp nhận & Kiểm tra quyền (`endpoints/*.py`)**: Chỉ tay vào dòng `@router.post(...)` / `@router.get(...)`, chỉ vào tham số `Depends(get_current_user)` hoặc `Depends(require_admin)` và `Schema` đầu vào *(chứng minh "Đi qua cổng kiểm soát phân quyền và định dạng ở đây")*.
  3. **Điểm chạm 3 — Xử lý Logic nghiệp vụ & Lưu CSDL (`services/*.py`)**: `Ctrl + Click` vào tên hàm service được gọi ngay bên dưới để mở file trong `services/`, chỉ vào dòng `def tên_hàm(...)` và câu lệnh `SELECT / INSERT / UPDATE` + `db.commit()` *(chứng minh "Logic nghiệp vụ và lưu xuống bảng CSDL thực hiện tại đây")*.

> 💡 **Mẹo nhớ siêu tốc nếu quên tên file ngay trên bàn thi**: Bật `F12` ➔ thẻ `Network` ➔ lọc `Fetch/XHR` ➔ bấm nút trên web ➔ copy đuôi đường dẫn API (ví dụ `/khoa`) ➔ qua VS Code bấm `Ctrl + Shift + F` dán vào là nhảy thẳng tới **Điểm chạm 2 (`endpoints/*.py`)**, rồi `Ctrl + Click` xuống **Điểm chạm 3 (`services/*.py`)** trong 10 giây!

---

## PHẦN 2. THUẬT NGỮ CHUYÊN NGÀNH CNTT KÈM GIẢI NGHĨA BÌNH DÂN (TRẢ LỜI ẢNH SỐ 2 CỦA THẦY)

| Thuật ngữ chuyên ngành (Dùng để nói với Thầy) | Giải nghĩa dễ hiểu (Để bạn nắm bản chất) | Vị trí thực tế trong dự án của bạn |
| :--- | :--- | :--- |
| **Kiến trúc Client–Server 3 tầng (`3-Tier Architecture`)** | Chia web thành 3 phần độc lập: Giao diện hiển thị, Máy chủ xử lý ngầm và Kho dữ liệu. | `frontend/` (React) ↔ `backend/` (FastAPI) ↔ **MySQL** (24 bảng chuẩn `3NF`). |
| **Tổ chức mã nguồn theo Phân hệ (`Feature / Module-based`)** | Gom code theo từng chủ đề chức năng riêng biệt thay vì trộn lẫn tất cả vào 1 chỗ. | Frontend gồm **15 thư mục** trong `frontend/src/features/`; Backend gồm **21 phân hệ** trong `backend/app/modules/`. |
| **Tầng Tiếp nhận (`API Endpoints / Controllers`)** | Cổng lễ tân nhận yêu cầu từ trình duyệt, kiểm tra thẻ đăng nhập và quyền vai trò trước khi cho vào xử lý. | Thư mục `endpoints/` bên trong mỗi phân hệ của `backend/app/modules/` (khai báo bằng `@router.get`, `@router.post`...). |
| **Lớp Kiểm tra Dữ liệu (`Pydantic Schemas / DTO`)** | Khuôn mẫu (`class`) kiểm tra dữ liệu gửi lên có đúng kiểu, đúng độ dài không (thiếu là trả lỗi `422` ngay ở cổng). | Thư mục `schemas/` hoặc các `class ...In(BaseModel)` ở đầu file `endpoints/`. |
| **Tầng Nghiệp vụ (`Business Logic / Service Layer`)** | **Trái tim xử lý mọi quy tắc của đề tài** (tính điểm, thuật toán thích ứng, trừ năng lượng, gọi AI, hậu kiểm). | **100% nằm trong thư mục `services/`** của từng phân hệ thuộc `backend/app/modules/`. |
| **Xác thực phi trạng thái (`Stateless JWT Authentication`)** | Đăng nhập xong máy chủ cấp 1 chuỗi mã chữ ký số (`JWT`); mỗi lần bấm nút trình duyệt gửi kèm chuỗi này trên Header `Authorization: Bearer ...`. | `backend/app/security/` (`token_issuer.py`, `token_verifier.py`, `current_user.py`). |
| **Kiểm soát đồng thời bi quan (`Row-level Locking — SELECT ... FOR UPDATE`)** | Khóa tạm thời dòng dữ liệu đang sửa trong vài mili-giây để nếu người dùng bấm đúp chuột 2 lần liên tiếp cũng không bị trừ 2 lần năng lượng hay nộp bài 2 lần. | Dùng xuyên suốt trong `lesson_service.py`, `attempt_service.py`, `review_service.py`, `admin_service.py`. |

---

## PHẦN 3. CHIẾN THUẬT HỌC GẤP TRONG 2 – 3 NGÀY KHI SẮP HẾT GIỜ!

Vì thời gian còn rất ít, bạn **TUYỆT ĐỐI KHÔNG đọc dàn trải từ trên xuống dưới cùng một mức độ**. Hãy chia 26 chức năng bên dưới theo quy tắc **80/20**:

- **Bước 1 (3 tiếng đầu tiên — BẮT BUỘC THUỘC)**: Thuộc lòng **Phần 1 + Phần 2** ở trên và tập thuần thục thao tác `F12 -> Network -> Ctrl+Shift+F` đúng 5 lần.
- **Bước 2 (1,5 ngày tiếp theo — HỌC KỸ 10 CHỨC NĂNG GẮN NHãn `[⭐ TRỌNG TÂM]`)**: Trong 26 chức năng dưới đây, có **10 chức năng gắn ngôi sao ⭐** chiếm tới **85% xác suất Hội đồng hỏi sâu** (*Đăng nhập JWT, Tra từ HSK 3.0, Đầu vào thích ứng 8 câu, Bài hôm nay, Làm bài & Năng lượng, Hỏi AI Xiang, Thi thử HSK 3.0, Tạo đề AI Đèn Đỏ/Vàng/Xanh, Phúc khảo Viết hoàn năng lượng, Admin khóa tài khoản*). Hãy dùng `Ctrl + P` mở xem mặt chữ các file dẫn chứng của đúng 10 chức năng này!
- **Bước 3 (Buổi cuối — ĐỌC LƯỚT 16 CHỨC NĂNG BỔ TRỢ `[📌 ĐẦY ĐỦ]`)**: Chỉ đọc lướt mỗi mục 2 phút để biết tên file và bảng lưu CSDL. Nhờ có công thức chung `endpoints -> services -> MySQL`, bạn đọc 1 lần là suy ra được toàn bộ 16 chức năng còn lại!

---

## PHẦN 4. DANH MỤC ĐẦY ĐỦ 100% (26/26 CHỨC NĂNG) THEO ĐÚNG 6 CÂU HỎI CỦA THẦY + DẪN CHỨNG DÒNG CODE

---

### KHỐI A — KHÁCH VÃNG LAI & XÁC THỰC TÀI KHOẢN (4 Chức năng)

#### [⭐ TRỌNG TÂM] A1. Đăng ký tài khoản & Xác minh Email bất đồng bộ (`auth`)
- **Dẫn chứng mở trên VS Code (`Ctrl + P`)**:
  - Giao diện: `RegisterPage.jsx` / `VerifyEmailPage.jsx` ➔ API Client: `register.js` / `verifyEmail.js`
  - Endpoint: `backend/app/modules/auth/endpoints/register.py` (`register:L21`) & `verify_email.py` (`post_verify_email:L23`) — Schema: `class RegisterRequest` (`register_request.py:L10`)
  - Service nghiệp vụ: `register_user.py` (`register_user:L26`, `deliver_verification_email:L61`) & `verify_email.py` (`verify_email:L25`)
- **6 câu trả lời chuẩn chuyên ngành**:
  1. *Khởi nguồn dữ liệu:* Người dùng nhập họ tên, email, mật khẩu tại `RegisterPage.jsx` (có kiểm tra độ mạnh mật khẩu phía Client trước khi gửi).
  2. *Thành phần đi qua:* `register.js` gửi `POST /api/auth/register` ➔ `endpoints/register.py` kiểm tra giới hạn tần suất (`enforce_request_limit.py`) và `RegisterRequest` ➔ chuyển xuống `services/register_user.py`.
  3. *Xử lý nghiệp vụ:* Chuẩn hóa email chữ thường, băm mật khẩu một chiều bằng `PBKDF2-HMAC-SHA256` (600.000 vòng + salt 16 byte tại `password_hasher.py:L17`), gán vai trò mặc định `hoc_vien`, cấp `5` năng lượng khởi tạo, phát hành `JWT` đăng nhập ngay và đẩy tác vụ gửi email xác minh qua `BackgroundTasks` (`deliver_verification_email`).
  4. *Lưu trữ CSDL:* Thêm bản ghi vào `nguoi_dung` (mã xác minh chỉ lưu bản băm `SHA-256`) và ghi bút toán `ly_do = 'khoi_tao'` vào `nhat_ky_thuong`.
  5. *Tính hợp lý:* Tách gửi SMTP sang tiến trình nền giúp thời gian phản hồi API dưới `200ms` thay vì bắt người dùng chờ máy chủ mail 2–4 giây.
  6. *Xử lý ngoại lệ:* Trùng email ném `EmailAlreadyRegisteredError` (`409`); mã xác minh hết hạn hoặc dùng lại ném `ExpiredTokenError` / `TokenAlreadyUsedError` (`400`); spam request trả `429`.

#### [⭐ TRỌNG TÂM] A2. Đăng nhập, Duy trì phiên JWT & Kiểm soát Phân quyền RBAC (`auth`, `security`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `LoginPage.jsx` & `AuthContext.jsx` ➔ Endpoint: `auth/endpoints/login.py` (`login:L22`), `me.py` (`me:L10`) — Schema: `class LoginRequest` (`login_request.py:L4`)
  - Service & Bảo mật: `authenticate_user.py` (`authenticate_user:L23`), `password_hasher.py` (`verify_password:L25`), `current_user.py` (`get_current_user:L22`), `require_lecturer.py`, `require_admin.py`
- **6 câu trả lời chuẩn chuyên ngành**:
  1. *Khởi nguồn:* Form đăng nhập `LoginPage.jsx` (và `GET /api/auth/me` khi khởi tạo `AuthContext.jsx`).
  2. *Thành phần đi qua:* `login.js` ➔ `POST /api/auth/login` ➔ `authenticate_user.py` ➔ `token_issuer.py`. Ở chiều bảo vệ các API khác: đi qua Dependency `get_current_user()` và `require_lecturer` / `require_admin`.
  3. *Xử lý nghiệp vụ:* Đối chiếu mật khẩu bằng `hmac.compare_digest` chống tấn công đo thời gian (*Timing Attack*); kiểm tra `trang_thai == 'hoat_dong'`; ký Access Token JWT chứa `sub` và `phien_ban_phien`. Mỗi request về sau, `get_current_user()` giải mã JWT và truy vấn đối chiếu lại `trang_thai` + `phien_ban_phien` thực tế trong DB.
  4. *Lưu trữ CSDL:* Truy vấn bảng `nguoi_dung` kết hợp `vai_tro` (không tốn bảng lưu trữ session trạng thái).
  5. *Tính hợp lý:* Vừa giữ ưu điểm nhẹ của Stateless JWT, vừa thu hồi phiên tức thì (*Instant Session Revocation*) ngay khi Admin khóa tài khoản hoặc người dùng đổi mật khẩu.
  6. *Xử lý ngoại lệ:* Email không tồn tại vẫn băm chuỗi giả `_DUMMY_HASH` trước khi trả `401 InvalidCredentialsError`; tài khoản khóa trả `403 AccountLockedError`; sai vai trò chặn kép ở cả `RequireRole.jsx` (Frontend) và Backend (`403`).

#### [📌 ĐẦY ĐỦ] A3. Quên mật khẩu, Đặt lại mật khẩu & Đăng nhập / Liên kết Google OAuth (`auth`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `ForgotPasswordPage.jsx`, `ResetPasswordPage.jsx`, `GoogleSignInButton.jsx`, `GoogleLinkForm.jsx`
  - Endpoint: `request_password_reset.py:L18`, `reset_password.py:L17`, `google_login.py:L30`, `google_link.py:L39`
  - Service: `request_password_reset.py:L29`, `reset_password.py:L30`, `login_with_google.py:L27`, `link_google_account.py:L36`, `id_token_verifier.py`
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Luồng & Xử lý:* Quên mật khẩu sinh token ngẫu nhiên hạn 15 phút, chỉ lưu băm `SHA-256` vào `nguoi_dung`; khi đặt lại mật khẩu thành công thì tăng `phien_ban_phien + 1` hủy mọi phiên cũ. Đăng nhập Google xác thực chữ ký `id_token` trực tiếp với khóa công khai của Google (`GOOGLE_CLIENT_ID`).
  - *Hợp lý & Ngoại lệ:* Chống dò email (*User Enumeration*) bằng cách luôn trả thông báo chung dù email có tồn tại hay không (nếu tài khoản chỉ dùng Google thì gửi mail nhắc riêng `send_google_account_notice`); nếu email đã đăng ký mật khẩu từ trước mà bấm Google lần đầu thì trả `409 AccountLinkRequiredError` bắt xác nhận mật khẩu 1 lần để chống chiếm đoạt tài khoản!

#### [⭐ TRỌNG TÂM] A4. Từ điển Tra từ 2.039 từ chuẩn HSK 3.0 & Phát âm TTS lưu đệm (`search`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `DictionaryDialog.jsx` ➔ API: `searchApi.js` ➔ Endpoint: `public_search.py` (`search:L13`, `pronounce:L18`)
  - Service: `search_service.py` (`fold:L27`, `distance:L39`, `_load:L54`, `search:L134`) & `pronounce_service.py` (`clean_pronounce_text:L20`, `get_or_create_mp3:L27`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Luồng & Xử lý:* Chuẩn hóa Unicode NFKD bỏ dấu tiếng Việt & thanh điệu Pinyin (`fold`), tính khoảng cách chỉnh sửa Levenshtein (`distance`) xếp hạng khớp chính xác ➔ tiền tố ➔ gần đúng trên bộ đệm RAM 60 giây (`_load`) chứa **2.039 từ HSK 3.0**. Phát âm dùng Edge Neural TTS băm `SHA-1` nội dung chữ Hán lưu cache tĩnh tại `uploads/tts_dict/`.
  - *CSDL & Ngoại lệ:* Đọc `tu_vung`, `cau_hoi` và View `v_bai_on` (**loại trừ hoàn toàn câu hỏi thuộc đề Thi thử** để bảo mật đề!); chặn đầu vào rỗng, quá 80 ký tự hoặc không chứa ký tự CJK (`422`).

---

### KHỐI B — HỌC VIÊN: LỘ TRÌNH CÁ NHÂN HÓA, ÔN LUYỆN, AI & THI THỬ HSK 3.0 (11 Chức năng)

#### [⭐ TRỌNG TÂM] B1. Đánh giá trình độ đầu vào thích ứng 8 câu & AI Chẩn đoán (`placement`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `PlacementTestPage.jsx`, `PlacementResultPage.jsx` ➔ Endpoint: `student_placement.py` (`start:L50`, `answer_step:L67`, `replace_broken:L77`, `run_analysis:L90`)
  - Service: `adaptive_rules.py` (`next_pair_target_order:L26`, `writing_target_order:L44`, `propose_starting_level_order:L109`), `placement_service.py` (`start_placement:L229`, `submit_step:L419`, `replace_broken_question:L518`), `placement_analyzer.py` (`analyze_placement:L803`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Luồng & Xử lý:* Điều phối thích ứng theo cặp câu (`Computerized Adaptive Testing` rút gọn): 3 cặp câu đầu khởi điểm HSK 2, trả lời đúng tăng lên HSK 3, sai/bỏ qua hạ xuống HSK 1; câu 7 (`dich_cau`) và câu 8 (`sap_xep`) tính cấp đích theo số câu đúng 1–4. Khi phân tích, gọi `db.rollback()` giải phóng kết nối MySQL trước khi gọi OpenAI chấm câu 7 theo tiêu chí và sinh nhận định, sau đó hậu kiểm loại bỏ mọi tham chiếu câu ngoài `1..8` hoặc câu gặp lỗi kỹ thuật.
  - *CSDL & Ngoại lệ:* Ghi vào `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `lich_su_thay_cau`, `ket_qua_dau_vao`, `nhan_dinh_dau_vao`, `nhan_dinh_bang_chung` (chuẩn `3NF`), `goi_y_lo_trinh`; có cơ chế đổi câu lỗi media tại chỗ và bộ chấm tất định dự phòng (`_heuristic_translation_grade`) khi AI quá hạn 60 giây.

#### [⭐ TRỌNG TÂM] B2. Trang chủ Học viên, Đề xuất "Bài phù hợp hôm nay" & Nhiệm vụ ngày (`practice`, `mistake_notebook`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `PracticeHomePage.jsx`, `DailyMissions.jsx` ➔ Endpoint: `student_practice.py` (`overview:L45`), `student_notebook.py` (`get_missions:L81`)
  - Service: `path_view.py` (`overview:L555`), `recommendation_rules.py` (`select_today_lesson:L62`), `missions.py` (`list_missions:L59`, `claim:L77`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý nghiệp vụ:* Hàm `select_today_lesson()` xét 5 tầng ưu tiên tất định: (1) Phiên bài ôn đang dở ➔ (2) Nhóm kiến thức sai lặp lại $\ge 2$ lần trong 14 ngày ➔ (3) Bài trong `goi_y_lo_trinh` ➔ (4) Bài mở kế tiếp trên lộ trình ➔ (5) Bài ôn tập củng cố. Module `missions.py` tự thích ứng nhiệm vụ hàng ngày (nếu học viên mới chưa có câu sai trong Sổ tay thì tự đổi nhiệm vụ ôn Sổ tay sang nhiệm vụ làm bài học mới để không bị kẹt nhiệm vụ!).
  - *CSDL & Ngoại lệ:* Đọc `luot_lam`, `cau_tra_loi`, `goi_y_lo_trinh`, ghi thưởng nhiệm vụ vào `nhat_ky_thuong` (chặn nhận thưởng trùng trong cùng ngày bằng khóa kiểm tra giao dịch).

#### [⭐ TRỌNG TÂM] B3. Bản đồ Lộ trình 61 thửa & Làm bài Ôn luyện (Gợi ý 2 tầng, Sổ cái Năng lượng) (`practice`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `PracticeMapPage.jsx`, `LessonPage.jsx` ➔ Endpoint: `student_practice.py` (`path:L50`, `start:L56`, `check:L66`, `open_hint:L71`)
  - Service: `lesson_service.py` (`start_lesson:L64`, `open_hint:L406`, `check_answer:L436`), `path_view.py` (`build_map:L329`, `max_energy_for_order:L27`, `sync_user_energy:L443`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Luồng & Xử lý:* Dựng cây lộ trình 4 kỹ năng × 4 cấp HSK 3.0 (61 thửa, 244 bài học). Trong `LessonPage.jsx`, mở gợi ý (`open_hint`) cập nhật `muc_goi_y` (1 hoặc 2) để phân tách năng lực tự làm và làm có trợ giúp. Khi nộp từng câu (`check_answer`), nếu sai thì khóa dòng `SELECT ... FOR UPDATE` trên `nguoi_dung` trừ `1` năng lượng (hồi tự động mỗi ngày theo trần cấp độ `15/20/25/30` qua `sync_user_energy`) và ghi nhận câu sai vào `so_tay`; hoàn thành bài đạt chuẩn cộng `+10/+20 KN`.
  - *CSDL & Ngoại lệ:* Ghi `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `nhat_ky_thuong`, `so_tay`; đối soát toàn vẹn qua View `v_doi_soat_nang_luong`; hết năng lượng (`0`) chặn làm câu mới nhưng vẫn cho phép xem giải thích và tra cứu học liệu.

#### [📌 ĐẦY ĐỦ] B4. Thi Vượt thửa & Kiểm tra Bắt đầu cấp / Chuyển giai đoạn (`practice`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `SkipTestPage.jsx`, `LevelTestCard.jsx` ➔ Endpoint: `student_practice.py`
  - Service: `skip_service.py` (`start_skip:L67`, `submit_skip:L226`), `level_test_service.py` (`start_info:L53`, `stage_info:L74`, `start:L97`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & CSDL:* Cho phép học viên có nền tảng rút đề kiểm tra tổng hợp để mở khóa nhanh nhiều thửa (`skip_service.py` đánh dấu các bài được vượt thành `da_vuot` và mở thửa đích khi đạt ngưỡng điểm) hoặc làm bài kiểm tra mở cấp cao hơn (`level_test_service.py`), lưu vào `luot_lam` và `cau_tra_loi`.
  - *Ngoại lệ:* Chặn thi vượt vào thửa đã mở sẵn hoặc cấp chưa đủ điều kiện tiên quyết (`409`/`422`).

#### [⭐ TRỌNG TÂM] B5. Trợ giảng AI Xiang theo ngữ cảnh câu hỏi — Cấm giải hộ (`ai_tutor`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `XiangChat.jsx` ➔ API: `askXiang.js` ➔ Endpoint: `student_ai_tutor.py` (`ask:L23`)
  - Service: `xiang_chat.py` (`class AiBusy:L31`, `ask_xiang:L77`), `question_context.py` (`build_context:L48`), `stateless_tutor.py` (`ask_stateless_xiang:L66`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Luồng & Xử lý:* `build_context()` nạp nội dung câu hỏi và trạng thái trả lời thực tế của học viên. Nếu câu chưa chấm xong, hệ thống **loại bỏ đáp án đúng khỏi ngữ cảnh gửi LLM** và áp System Prompt sư phạm chỉ giải thích từ vựng / cấu trúc ngữ pháp gợi mở.
  - *CSDL & Ngoại lệ:* Lưu hội thoại gắn với `cau_tra_loi_id` tại `hoi_thoai` & `tin_nhan`; **chặn cứng `403` nếu câu hỏi thuộc phiên Thi thử đang diễn ra**; giới hạn 20 lượt hỏi/câu và khóa đồng bộ `_acquire` trả `429 AiBusy` khi gửi liên tiếp.

#### [📌 ĐẦY ĐỦ] B6. Sổ tay lỗi sai & Ôn tập lặp lại ngắt quãng (`mistake_notebook`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `NotebookPage.jsx`, `NotebookReviewPage.jsx` ➔ Endpoint: `student_notebook.py` (`get_notebook:L26`, `start_review:L32`, `check:L48`)
  - Service: `notebook_service.py` (`list_notebook:L56`, `start_review:L91`, `check_answer:L229`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & CSDL:* Gom lỗi sai theo khóa gốc `cau_hoi_goc_id` trong bảng `so_tay` (đảm bảo câu hỏi cập nhật phiên bản mới không bị trùng lặp bản ghi). Vận hành máy trạng thái 3 bước (*Spaced Repetition*): `can_on` ➔ trả lời đúng chuyển `cho_on_lai` (đặt `ngay_on_tiep`) ➔ đúng tiếp chuyển `da_cung_co`; trả lời sai lập tức quay về `can_on`. Miễn trừ năng lượng khi ôn Sổ tay.

#### [⭐ TRỌNG TÂM] B7. Phòng chờ & Làm bài Thi thử chuẩn HSK 3.0 (Khóa phần 1 chiều, Chống gian lận, AI chấm Viết) (`mock_tests`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `MockTestLobbyPage.jsx`, `ExamSessionPage.jsx`, `ProctoredAudioPlayer.jsx` ➔ Endpoint: `student_mock_tests.py` (`get_lobby:L62`, `start_random:L67`, `get_attempt:L81`)
  - Service: `attempt_service.py` (`get_exam_lobby:L219`, `start_random_exam:L284`, `advance_section:L546`, `submit_attempt:L651`, `score_attempt:L734`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Luồng & Xử lý:* Xác định tự động cấp HSK hiện tại của học viên, rút ngẫu nhiên 1 đề chuẩn HSK 3.0 hợp lệ (`40 / 60 / 70 / 70 câu`, ưu tiên đề chưa từng thi), che giấu mã đề gốc và tên cấp trong suốt phiên thi (`_mask_exam_during_session`). Phát 1 băng MP3 liên tiếp (`tep_audio_chung`); chuyển kỹ năng `Nghe ➔ Đọc ➔ Viết` qua `advance_section()` khóa cứng phần trước không cho sửa lại. Khi nộp bài (`submit_attempt`), giải phóng giao dịch DB để gọi AI chấm câu Viết mở (`_prepare_writing_grades`), sau đó khóa dòng `luot_lam FOR UPDATE` ghi điểm quy đổi thang `200` (HSK 1) / `300` (HSK 2–4).
  - *CSDL & Ngoại lệ:* Ghi `luot_lam`, `cau_tra_loi`, `ket_qua_cham`. Tải lại trang `F5` giữ nguyên đề và thời gian thực từ máy chủ; chặn nộp tay khi còn câu trống; tự động thu bài (`ly_do_nop = 'het_gio'` hoặc `'vi_pham'` khi rời chế độ toàn màn hình đủ 3 lần).

#### [📌 ĐẦY ĐỦ] B8. Kết quả Thi thử, Lịch sử thi & Gợi ý Lộ trình sau thi chống ảo giác AI (`mock_tests`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `ExamResultPage.jsx`, `ExamHistoryPage.jsx`, `RoadmapCard.jsx` ➔ Endpoint: `student_mock_tests.py` (`history:L76`), `student_roadmap.py` (`roadmap:L14`)
  - Service: `attempt_service.py` (`get_result:L778`, `history:L838`), `roadmap_service.py` (`group_scores:L76`, `get_roadmap:L335`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & CSDL:* `group_scores()` phân rã tỷ lệ đúng theo từng cặp `(kỹ năng × dạng câu)` khớp tên phần HSK 3.0, lọc tối đa 3 nhóm dưới `60%`, dùng code Python truy vấn bài ôn (`bo_de`) và học liệu (`tai_lieu`) đang mở có thật trong MySQL trước, rồi chỉ gọi LLM sinh lời nhận xét ngắn lưu vào `goi_y_lo_trinh` — triệt tiêu hoàn toàn nguy cơ AI ảo giác (*Hallucination*) bịa đường dẫn bài học!

#### [📌 ĐẦY ĐỦ] B9. Thống kê Điểm số & Hồ sơ Năng lực Cá nhân 4 Kỹ năng (`mock_tests`, `practice`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `StatisticsPage.jsx`, `ScoreChart.jsx`, `StudentStats.jsx` ➔ Endpoint: `student_stats.py` (`my_stats:L13`), `student_practice.py` (`personal_dashboard:L20`)
  - Service: `stats_service.py` (`student_stats:L18`), `competency_service.py` (`get_personal_dashboard:L235`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & CSDL:* Tổng hợp chuỗi thời gian biến thiên điểm Thi thử theo từng cấp độ, tỷ lệ độ vững từng chủ điểm `nhom_kien_thuc`, tách biệt tỷ lệ tự làm đúng ngay lần đầu và đúng nhờ mở gợi ý từ `luot_lam`, `cau_tra_loi`, `v_ket_qua_hien_hanh`.

#### [📌 ĐẦY ĐỦ] B10. Tra cứu Học liệu PDF chuẩn HSK 3.0 bảo mật đường dẫn riêng tư (`materials`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `MaterialsPage.jsx` ➔ Endpoint: `student_materials.py` (`list_published:L28`, `material_file:L52`)
  - Service: `material_service.py` (`published_material_file:L69`), `storage/private_files.py`
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & Hợp lý:* Toàn bộ 20 tệp PDF học liệu HSK 3.0 **không đặt ở thư mục public tĩnh**, mà lưu trong `private_uploads/`; học viên phải đăng nhập hợp lệ thì Endpoint `material_file` mới kiểm tra trạng thái `da_dang` rồi stream luồng byte PDF về trình duyệt (chặn tải lậu trực tiếp bằng URL).

#### [📌 ĐẦY ĐỦ] B11. Hồ sơ cá nhân (Mục tiêu HSK, Nhắc học, Đổi mật khẩu) & Báo lỗi câu hỏi (`account_profile`, `content_reports`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `ProfilePage.jsx`, `ReportQuestionButton.jsx`, `MyReports.jsx`
  - Endpoint & Service: `student_profile.py` ➔ `profile_service.py` (`get_profile:L37`, `update_name:L56`, `update_reminder:L65`, `change_password:L74`); `student_placement.py` (`save_target_level:L596`); `student_reports.py` (`post_report:L51`, `my_reports:L80`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & Ngoại lệ:* Đổi mật khẩu xác minh mật khẩu hiện tại (chặn thử sai liên tục bằng `TooManyAttemptsError`), băm mật khẩu mới và tăng `phien_ban_phien + 1`. Khi học viên bấm Báo lỗi câu hỏi hoặc Xin phúc khảo câu Viết (`post_report`), lưu vào bảng `bao_loi` và chặn gửi trùng báo lỗi đang chờ xử lý trên cùng một câu hỏi (`409`).

---

### KHỐI C — GIẢNG VIÊN: QUẢN TRỊ NỘI DUNG CÓ PHIÊN BẢN, AI STUDIO & PHÚC KHẢO (8 Chức năng)

#### [📌 ĐẦY ĐỦ] C1. Bảng điều khiển Tổng quan Giảng viên & Trợ lý AI Chuyên môn (`lecturer_dashboard`, `questions`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `LecturerOverviewPage.jsx`, `LecturerAssistant.jsx` ➔ Endpoint: `lecturer_dashboard/endpoints/overview.py` (`overview:L17`), `lecturer_assistant.py` (`post_assistant:L14`) ➔ Service: `ai_assistant_service.py` (`ask_assistant:L32`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý:* Thống kê số lượng câu hỏi/đề thi/bài ôn theo cấp độ, số bài Viết đang chờ phúc khảo và số báo lỗi nội dung chưa xử lý từ CSDL để Giảng viên điều phối công việc ngay khi đăng nhập, kèm hộp thoại Trợ lý AI hỗ trợ tra cứu chuyên môn biên soạn.

#### [📌 ĐẦY ĐỦ] C2. Quản lý Cấp độ HSK động & Kho Từ vựng 2.039 từ HSK 3.0 (`hsk_levels`, `vocabulary`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `LevelsPage.jsx`, `VocabularyPage.jsx` ➔ Endpoint: `lecturer_levels.py` (`create_level:L74`, `update_level:L97`, `delete_level:L147`), `lecturer_vocabulary.py` (`list_words:L63`, `create_word:L114`, `import_words:L155`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & Ngoại lệ:* Cho phép cấu hình động mã cấp, thứ tự, tổng điểm tối đa và điểm đạt ngay trong bảng `cap_do` (nhờ vậy mở rộng thêm HSK 5–6 hay khung mới không cần sửa code!). Quản lý từ vựng (`tu_vung`) hỗ trợ nhập hàng loạt (`import_words`), tự xóa cache tìm kiếm ngay khi cập nhật, và chặn xóa cấp độ / từ vựng nếu đã có dữ liệu con tham chiếu.

#### [📌 ĐẦY ĐỦ] C3. Quản lý Ngân hàng Câu hỏi có Phiên bản, Upload Media & Kiểm định chất lượng (`questions`, `media`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `QuestionListPage.jsx`, `QuestionEditorPage.jsx`, `QuestionQualityPage.jsx` ➔ Endpoint: `lecturer_questions.py` (`post_question:L123`, `put_question:L129`), `lecturer_quality.py` (`get_item_quality:L25`, `post_similar:L36`), `upload_media.py` (`upload_media:L32`)
  - Service: `save_question.py` (`create_question:L60`, `update_question_content:L79`), `question_rules.py` (`validate_question:L109`), `question_status.py` (`publish_question:L29`), `quality_service.py` (`item_quality:L84`, `find_similar:L169`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & Ngoại lệ:* Kiểm tra chặt quy tắc từng dạng câu (`chon_mot`, `dung_sai`, `ngu_lieu` cha-con, `sap_xep`, `dien_chu`, `viet_mo`) tại `validate_question()` và Trigger kiểm chứng âm thanh MySQL (`trg_cau_hoi_bi_audio`). Câu hỏi đã có lượt làm bài khi sửa sẽ tự sinh phiên bản mới (`phien_ban + 1`) theo `ma_goc_id`. Trang Chất lượng câu hỏi (`quality_service.py`) tính tỷ lệ làm sai thực tế để phát hiện câu quá khó/mơ hồ và dò câu trùng lặp ngữ nghĩa (`find_similar`).

#### [📌 ĐẦY ĐỦ] C4. Soạn Câu hỏi lẻ hàng loạt bằng AI & Duyệt nháp vào Ngân hàng (`questions`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `AiQuestionStudioPage.jsx` ➔ Endpoint: `lecturer_questions.py` (`post_ai_drafts:L99`, `post_ai_chat:L105`, `post_ai_approve:L117`) ➔ Service: `ai_draft_service.py` (`generate_drafts:L311`, `chat_about_draft:L420`, `approve_drafts:L478`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & Hợp lý:* AI sinh lô câu hỏi nháp theo chủ điểm `nhom_kien_thuc` và cấp HSK (chưa ghi vào CSDL), tự động dò trùng với ngân hàng hiện có; Giảng viên chỉnh sửa/trao đổi lại với AI rồi bấm Duyệt (`approve_drafts`) mới lưu chính thức vào `cau_hoi` và `phuong_an`.

#### [📌 ĐẦY ĐỦ] C5. Quản lý Lộ trình Thửa đất & Bài Ôn luyện có Phiên bản (`practice_authoring`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `PracticePathPage.jsx`, `LessonEditorPage.jsx` ➔ Endpoint: `lecturer_practice.py` (`post_land:L57`, `post_land_move:L69`, `post_land_status:L76`) ➔ Service: `path_service.py` (`create_land:L119`, `move_land:L155`, `create_lesson:L229`, `set_lesson_items:L283`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & Ngoại lệ:* Tổ chức cây 2 cấp trong bảng `bo_de` (`loai = 'thua'` chứa các `loai = 'bai'` và `'cuoi_thua'` qua khóa `thua_id`); cho phép hoán đổi vị trí thửa trên bản đồ (`move_land`), bắt buộc bài cuối thửa đủ 10 câu cùng cấp mới cho xuất bản, và tự tạo phiên bản mới khi chỉnh sửa bài học đã có học viên làm.

#### [📌 ĐẦY ĐỦ] C6. Quản lý Đề thi thử HSK 3.0 thủ công & Tự động ghép băng Nghe MP3 (`exam_authoring`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `LecturerExamListPage.jsx`, `ExamEditorPage.jsx` ➔ Endpoint: `lecturer_exams.py` (`post_exam:L70`, `post_draft:L90`, `post_build_listening_tape:L97`, `post_publish:L115`)
  - Service: `exam_service.py` (`create_draft_version:L96`, `set_exam_items:L123`, `publish_exam:L148`), `listening_audio.py` (`build_for_exam_db:L181`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & Ngoại lệ:* Đề đã đăng muốn sửa phải bấm tạo phiên bản nháp mới (`create_draft_version` sinh `phien_ban + 1`); khi xuất bản (`publish_exam`), nếu đề có câu Nghe mà chưa có băng nghe chung thì tự gọi `build_for_exam_db()` ghép toàn bộ câu nghe + lời dẫn tiếng Trung + khoảng nghỉ thành 1 tệp `.mp3` duy nhất gắn vào `bo_de.tep_audio_chung`, đồng thời chuyển phiên bản cũ sang `da_an` để bảo toàn lịch sử thi của học viên cũ!

#### [⭐ TRỌNG TÂM] C7. Bộ 3 chế độ Tạo đề chuẩn HSK 3.0 bằng AI & Kiểm định Đèn Đỏ / Vàng / Xanh (`exam_authoring`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `AiExamHomePage.jsx`, `AiExamReviewPage.jsx`, `AiExamBuilderPage.jsx`, `AiExamStudioPage.jsx`
  - Endpoint: `lecturer_exam_jobs.py` (`post_job:L40`, `get_job:L47`), `lecturer_exam_ai.py` (`get_blueprint:L30`, `post_generate_part:L37`, `post_approve_part:L49`)
  - Service: `hsk_blueprint.py` (`BLUEPRINT` HSK 3.0), `exam_job_service.py` (`create_job:L463`, `light:L172`), `exam_checks.py` (`solve_check:L70`, `outside_words:L120`, `image_check:L153`, `audio_check:L180`), `ai_exam_service.py` (`compose_exam:L91`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Luồng & Xử lý:* Chạy tiến trình nền 6 bước lưu trạng thái tạm bằng JSON tại `private_uploads/ai_de/`: soạn câu theo khung `BLUEPRINT` HSK 3.0 (`40 / 60 / 70 / 70 câu`) ➔ sinh tranh minh họa & âm thanh đa giọng ➔ chạy 4 lớp kiểm định tự động gắn nhãn **Đèn giao thông** (`light()`):
    - **Đèn Đỏ (`do`)**: Lượt AI độc lập giải mù đáp án (`solve_check`) ra kết quả khác đáp án gốc, hoặc thiếu tệp hình/âm thanh ➔ **Chặn cứng nút Duyệt**!
    - **Đèn Vàng (`vang`)**: Thuật toán tách từ dài nhất `outside_words()` phát hiện chữ Hán vượt ngoài kho từ vựng HSK 3.0 của cấp ➔ Cảnh báo Giảng viên rà soát.
    - **Đèn Xanh (`xanh`)**: Đạt mọi kiểm định ➔ Duyệt xong mới ghi vào `cau_hoi`, `phuong_an`, `bo_de`, `bo_de_cau_hoi` và ghép 1 băng nghe MP3 liên tiếp!

#### [⭐ TRỌNG TÂM] C8. Quản lý Học liệu riêng tư, Chấm phúc khảo bài Viết (Hoàn Năng lượng) & Xử lý Báo lỗi (`materials`, `writing_review`, `content_reports`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `MaterialListPage.jsx`, `MaterialEditorPage.jsx`, `WritingReviewListPage.jsx`, `WritingReviewDetailPage.jsx`, `ContentReportsPage.jsx`
  - Endpoint & Service: `lecturer_materials.py` ➔ `material_service.py` (`create_material:L152`, `update_material:L168`); `lecturer_writing.py` ➔ `review_service.py` (`claim_report:L149`, `_reconcile_practice_benefits:L171`, `decide:L277`); `lecturer_reports.py` (`claim:L81`, `resolve:L100`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý ăn điểm tuyệt đối:* Khi Giảng viên chấm lại bài Viết (`decide`), hệ thống khóa `FOR UPDATE`, **thêm bản ghi mới `lan = lan + 1, nguon = 'giang_vien'`** vào `ket_qua_cham` (giữ nguyên điểm `lan = 1` của AI để đối chiếu lịch sử, View `v_ket_qua_hien_hanh` tự chiếu ra lần chấm mới nhất). Nếu câu bài ôn đổi từ Không đạt sang Đạt, hàm `_reconcile_practice_benefits()` tự động **hoàn trả 1 năng lượng đã trừ** vào `nguoi_dung`, gỡ khỏi `so_tay` và cộng bù KN — giữ `v_doi_soat_nang_luong` cân bằng 100%!

---

### KHỐI D — QUẢN TRỊ VIÊN: TÀI KHOẢN, VAI TRÒ & NHẬT KÝ BẤT BIẾN (3 Chức năng)

#### [📌 ĐẦY ĐỦ] D1. Tổng quan Quản trị & Tra cứu Hồ sơ Tài khoản bảo vệ quyền riêng tư (`admin`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `AdminOverviewPage.jsx`, `AccountsPage.jsx`, `AccountDetail.jsx` ➔ Endpoint: `admin_accounts.py` (`get_overview:L74`, `get_accounts:L79`) ➔ Service: `admin_service.py` (`overview:L19`, `list_accounts:L38`, `account_detail:L162`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & Hợp lý:* Thống kê cơ cấu tài khoản, lọc/phân trang theo vai trò & trạng thái, xem phương thức đăng nhập và trạng thái Đánh giá đầu vào. Tuân thủ nguyên tắc tách biệt trách nhiệm (*Separation of Duties*): **Admin không có API xem bài làm, điểm thi hay Sổ tay cá nhân của học viên** và không can thiệp nội dung chuyên môn của Giảng viên.

#### [⭐ TRỌNG TÂM] D2. Khóa/Mở tài khoản thu hồi phiên tức thì, Đổi vai trò & Cấp tài khoản Giảng viên (`admin`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `AccountsPage.jsx` ➔ Endpoint: `admin_accounts.py` (`lock_account:L86`, `unlock_account:L91`, `change_role:L96`)
  - Service: `admin_service.py` (`_target:L63`, `set_locked:L80`, `set_role:L96`), `lecturer_invite.py` (`create_lecturer:L59`, `resend_invite:L94`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Luồng & Xử lý:* Khóa dòng `nguoi_dung FOR UPDATE`, đổi `trang_thai` hoặc `vai_tro_id` (Học viên ↔ Giảng viên) và **tăng `phien_ban_phien + 1`** làm mất hiệu lực tức thì mọi JWT đang hoạt động. Khi thêm Giảng viên mới (`create_lecturer`), hệ thống tạo tài khoản không mật khẩu gốc và gửi link đặt mật khẩu qua email để chính Admin cũng không biết mật khẩu của Giảng viên!
  - *CSDL & Ngoại lệ:* Ghi vết vào `nhat_ky_quan_tri`; hàm `_target()` chặn cứng 3 luật bảo vệ: **cấm tự sửa/khóa chính mình**, **cấm tác động Admin khác**, và **cấm nâng bất kỳ ai lên vai trò Admin** qua giao diện web!

#### [📌 ĐẦY ĐỦ] D3. Quản lý Vai trò mở rộng & Nhật ký Quản trị bất biến (`admin`)
- **Dẫn chứng mở trên VS Code**:
  - Giao diện: `RolesPage.jsx`, `AdminLogPage.jsx` ➔ Endpoint: `admin_accounts.py` (`get_logs:L101`) ➔ Service: `admin_service.py` (`recent_logs:L112`, `list_roles:L141`, `rename_role:L148`)
- **6 câu trả lời chuẩn chuyên ngành**:
  - *Xử lý & CSDL:* Tách bảng `vai_tro` riêng đạt chuẩn `3NF` cho phép đổi tên hiển thị không trùng lặp (`rename_role`); bảng `nhat_ky_quan_tri` hoạt động theo cơ chế **chỉ thêm mới (`Append-only Audit Log`)** — không có bất kỳ Endpoint xóa hay sửa nhật ký nào, đảm bảo tính minh bạch và chống chối bỏ thao tác!
