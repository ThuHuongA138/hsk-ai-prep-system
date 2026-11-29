# SỔ TAY LÀM CHỦ MÃ NGUỒN, KỊCH BẢN THUYẾT TRÌNH & VẤN ĐÁP 30 CHỨC NĂNG (CN01 – CN30)

> **Sinh viên:** Huỳnh Lê Thu Hương (`DH52200755`) | **GVHD:** ThS. Dương Văn Đeo  
> *Biên soạn bám sát 100% lưu ý sau báo cáo giữa kỳ của Thầy về làm chủ kiến trúc, tổ chức mã nguồn, luồng xử lý, ngoại lệ và tính hợp lý.*

## PHẦN I. KỊCH BẢN NÊN NÓI NHƯ THẾ NÀO TRƯỚC THẦY (NGUYÊN VĂN)

### Kịch bản 1 — Khi Thầy hỏi: 'Em hãy trình bày kiến trúc tổng thể và vai trò từng thành phần của hệ thống?'

> Dạ thưa Thầy, hệ thống Xianglingo HSK 3.0 của em được xây dựng theo kiến trúc Web 3 tầng tách biệt hoàn toàn giữa Giao diện, Xử lý nghiệp vụ và Cơ sở dữ liệu, kết hợp tầng Adapter tích hợp AI:
> • Thành phần thứ nhất là Frontend (thư mục frontend/): viết bằng React 18 và Vite chạy ở cổng 5173. Vai trò của Frontend chỉ là hiển thị giao diện theo 4 khung vai trò (Khách, Học viên, Giảng viên, Quản trị viên), quản lý trạng thái tương tác trên màn hình như đồng hồ đếm ngược, lật thẻ từ 3D, và gửi/nhận dữ liệu JSON qua file dùng chung shared/api/httpClient.js. Tuyệt đối không đặt công thức chấm điểm hay đáp án đúng ở Frontend.
> • Thành phần thứ hai là Backend RESTful API (thư mục backend/): viết bằng Python FastAPI chạy ở cổng 8000, giao tiếp với Frontend qua các API tiền tố /api/... (có thể kiểm chứng trực tiếp trên trang tài liệu tự động localhost:8000/docs). Trong mỗi mô-đun Backend, em tách làm 2 tầng rõ rệt: tầng endpoints/ chỉ làm nhiệm vụ gác cổng phân quyền JWT (require_student, require_lecturer, require_admin) và kiểm tra dữ liệu đầu vào bằng Pydantic; còn toàn bộ 100% logic nghiệp vụ như thuật toán thích ứng 8 câu, mở khóa lộ trình 3 tầng, tính điểm thi thử, đối soát năng lượng và hậu kiểm kết quả AI đều nằm ở tầng services/.
> • Thành phần thứ ba là Cơ sở dữ liệu MySQL 8.4 (file xianglingo_schema.sql): gồm 24 bảng đạt chuẩn 3NF với 67 khóa ngoại, 4 View tổng hợp đọc dữ liệu (như v_ket_qua_hien_hanh, v_doi_soat_nang_luong) và 2 Trigger tự động hạ cờ kiểm duyệt khi thay tệp Audio.
> • Ngoài ra, mọi kết nối ra dịch vụ ngoài gồm cổng AI chấm tự luận/trợ giảng, Google OAuth, gửi mail SMTP và giọng đọc Neural TTS đều được em gom riêng vào thư mục backend/app/integrations/ để cô lập lỗi mạng và không làm ảnh hưởng đến kết nối MySQL.

### Kịch bản 2 — Khi Thầy hỏi: 'Mã nguồn dự án được tổ chức như thế nào? Mở VS Code chỉ cho Thầy xem!'

> Dạ thưa Thầy, ở thư mục gốc D:\HSK_AI em chia rõ 3 phần: thư mục frontend/ chứa mã giao diện React, thư mục backend/ chứa máy chủ Python FastAPI, và file xianglingo_schema.sql định nghĩa toàn bộ cấu trúc CSDL.
> • Bên trong frontend/src/, em tổ chức theo mô hình Feature-based (theo phân hệ chức năng): các thành phần dùng chung như trạm gọi API httpClient.js nằm ở shared/, khung bố cục nằm ở layouts/, chốt chặn vai trò ở routes/RequireRole.jsx; còn 14 phân hệ nghiệp vụ nằm gọn trong features/ (ví dụ auth, admin, placement, practice, mock_test, notebook, lecturer...). Trong mỗi phân hệ đều chia đều 3 thư mục con là pages/ (màn hình .jsx), components/ (khối giao diện con) và api/ (các hàm gọi xuống Backend).
> • Bên trong backend/app/, em tổ chức theo kiến trúc Modular Layered (phân mô-đun kết hợp phân lớp): các thư mục hạ tầng dùng chung gồm core/ (đọc cấu hình .env), security/ (xác thực JWT, phân quyền, băm mật khẩu), database/ (quản lý phiên kết nối MySQL), integrations/ (gọi AI, Google, Email) và storage/ (quản lý file âm thanh & PDF riêng tư). Còn toàn bộ 30 chức năng nghiệp vụ được chia vào 19 mô-đun trong backend/app/modules/. Mở bất kỳ mô-đun nào ra cũng đều theo đúng cấu trúc: router.py → endpoints/ (nhận request) → services/ (xử lý nghiệp vụ & truy vấn DB).

### Kịch bản 3 — Khi Thầy hỏi: 'Logic nghiệp vụ nằm ở đâu? Khi bấm 1 nút thì dữ liệu đi từ đâu tới đâu?'

> Dạ thưa Thầy, nguyên tắc xuyên suốt trong code của em là: Giao diện (.jsx) không giữ nghiệp vụ, Endpoint (.py) cũng không viết nghiệp vụ, mà 100% logic nghiệp vụ nằm trong thư mục services/ của từng mô-đun ở Backend.
> Cụ thể, mỗi khi người dùng thao tác một chức năng bất kỳ, luồng dữ liệu luôn đi qua đúng 5 chặng:
> 1) Dữ liệu xuất phát từ biến State trên trang giao diện tại frontend/src/features/<tên>/pages/*.jsx khi người dùng nhập liệu hoặc bấm nút.
> 2) Trang .jsx gọi hàm trong thư mục api/*.js của phân hệ đó, đi qua httpClient.js để gắn Bearer Token JWT rồi gửi HTTP Request tới đường dẫn /api/... của Backend.
> 3) Cổng nhận tại backend/app/modules/<mô-đun>/endpoints/*.py kiểm tra chữ ký JWT, đối chiếu phien_ban_phien trong DB để chắc chắn tài khoản chưa bị khóa, kiểm tra khuôn dạng dữ liệu bằng Pydantic Schema rồi truyền xuống hàm tương ứng ở tầng services/.
> 4) Hàm trong backend/app/modules/<mô-đun>/services/*.py kiểm tra các điều kiện biên và ngoại lệ, khóa dòng chống bấm đúp nếu cần (SELECT ... FOR UPDATE), thực thi công thức nghiệp vụ (hoặc đóng phiên đọc DB trước khi gọi sang integrations/ai/client.py), sau đó chạy câu lệnh SQL tham số hóa lưu xuống bảng MySQL thông qua database/session.py.
> 5) Kết quả trả ngược JSON về trang .jsx để cập nhật giao diện hoặc thông báo lỗi rõ ràng cho người dùng.

### Kịch bản 4 — Khi Thầy hỏi về việc dùng AI hỗ trợ lập trình: 'Em kiểm soát mã nguồn và các trường hợp ngoại lệ như thế nào?'

> Dạ thưa Thầy, trong quá trình hiện thực em có sử dụng AI hỗ trợ viết code trên cơ sở bộ đặc tả nghiệp vụ HSK 3.0 và lược đồ CSDL 24 bảng do em thiết kế trước, nhưng toàn bộ kiến trúc phân tầng và các chốt an toàn em đều đối chiếu, rà soát trực tiếp trên mã nguồn:
> • Thứ nhất, về bảo mật & phân quyền: em không chỉ ẩn nút trên React mà mọi endpoint nhạy cảm đều gắn Depends(require_admin / require_lecturer / require_student) và đối chiếu cột phien_ban_phien để thu hồi JWT tức thì khi khóa tài khoản.
> • Thứ hai, về xử lý đồng thời (Race Condition): ở mọi thao tác nộp bài thi, trừ năng lượng hay nhận thưởng ngày, em đều đặt khóa dòng bi quan SELECT ... FOR UPDATE kết hợp chỉ mục duy nhất có điều kiện trên MySQL 8.4 để bấm đúp chuột 2 lần liên tiếp không bao giờ bị chấm 2 lần hay cộng thưởng 2 lần.
> • Thứ ba, về tích hợp AI: em luôn gọi db.rollback()/commit() nhả kết nối MySQL trước khi gọi mạng ra API AI để không làm nghẽn Connection Pool, đồng thời luôn có lớp hậu kiểm dữ liệu JSON và cơ chế dự phòng (fallback / cho phép bấm chấm lại hoặc chuyển sang hàng đợi Giảng viên chấm tay) khi dịch vụ AI bị quá tải hoặc đứt mạng.

### Bảng 1.1 — Cấu trúc tổ chức mã nguồn Frontend (`D:\HSK_AI\frontend\src`)

| Thư mục / File thật | Vai trò & Trách nhiệm |
|---|---|
| `frontend/src/main.jsx & app/App.jsx` | Điểm khởi chạy ứng dụng React 18 (Vite), bọc AuthProvider quản lý phiên đăng nhập và khai báo toàn bộ bảng định tuyến (React Router v6). |
| `frontend/src/routes/RequireRole.jsx` | Chốt chặn định tuyến phía trình duyệt: kiểm tra người dùng đã đăng nhập chưa và đúng vai trò (hoc_vien / giang_vien / quan_tri) mới cho vào trang con; nếu chưa thì đẩy về /login. |
| `frontend/src/layouts/ (PublicLayout, StudentLayout, LecturerLayout, AdminLayout, StaffLayout)` | Khung bố cục chung (Header, thanh điều hướng trái, cổng kiểm tra làm bài đầu vào ở StudentLayout) tách riêng giao diện của từng vai trò. |
| `frontend/src/shared/api/httpClient.js & useRequest.js` | Trạm giao tiếp HTTP duy nhất của toàn bộ Frontend: tự động đính kèm Header Authorization: Bearer <JWT>, chuẩn hóa đọc JSON và bắt lỗi 401 (hết hạn phiên / bị khóa tài khoản) để tự động đăng xuất an toàn. |
| `frontend/src/shared/components/ (HanziText, SentenceBuilder, LessonParts, AiDiagnosticPanel...)` | Các thành phần giao diện tái sử dụng: hiển thị chữ Hán kèm Pinyin, kéo thả sắp xếp từ thành câu, khung chẩn đoán AI. |
| `frontend/src/features/<14 phân hệ>/ (auth, admin, placement, practice, mock_test, notebook, ai_tutor, lecturer, search, profile, reports, statistics, study_materials, exam_catalog)` | Tổ chức theo chuẩn Feature-based: mỗi tính năng gom gọn pages/*.jsx (màn hình), components/*.jsx (khối UI con), api/*.js (hàm gọi API của riêng phân hệ đó) và styles/*.css — giúp khi sửa 1 chức năng không làm hỏng chức năng khác. |

### Bảng 1.2 — Cấu trúc tổ chức mã nguồn Backend (`D:\HSK_AI\backend\app`)

| Thư mục / File thật | Vai trò & Trách nhiệm |
|---|---|
| `backend/app/main.py` | Điểm khởi chạy máy chủ FastAPI (cổng 8000): cấu hình CORS cho phép Frontend gọi sang, gắn thư mục media công khai (static_media.py), nạp bộ định tuyến gốc api_router và tự động sinh trang tài liệu Swagger UI tại http://localhost:8000/docs. |
| `backend/app/api/router.py` | Trạm gom 19 router của các mô-đun nghiệp vụ và gắn tiền tố chung /api (tạo thành các nhóm có tiêu đề tiếng Việt trên màn hình localhost:8000/docs). |
| `backend/app/core/ (config.py, auth_config.py, google_config.py, mail_config.py)` | Đọc và kiểm tra chặt toàn bộ biến môi trường từ file .env (chuỗi kết nối MySQL, khóa ký JWT_SECRET, khóa API AI, Google Client ID, cấu hình SMTP). |
| `backend/app/database/ (session.py, integrity.py, named_lock.py, root_id.py)` | Quản lý Connection Pool kết nối MySQL 8.4 qua SQLAlchemy Core, cung cấp hàm get_db() đóng/mở transaction theo từng request, bắt lỗi toàn vẹn khóa ngoại và khóa định danh chống xung đột. |
| `backend/app/security/ (current_user.py, require_admin.py, require_lecturer.py, require_student.py, password_hasher.py, token_issuer.py...)` | Toàn bộ tầng bảo mật tập trung: băm mật khẩu PBKDF2-HMAC-SHA256 600.000 vòng, ký/giải mã JWT HS256, đối chiếu phien_ban_phien trong DB mỗi request và cung cấp các khóa phân quyền hiện hình ổ khóa 🔒 trên localhost:8000/docs. |
| `backend/app/integrations/ (ai/client.py, ai/prompts.py, google/id_token_verifier.py, email/smtp_sender.py)` | Tầng cô lập dịch vụ bên ngoài (Adapter Pattern): gom toàn bộ lệnh gọi mạng ra Gemini/OpenAI, xác thực Google OAuth và gửi thư SMTP vào 1 chỗ duy nhất — đổi mô hình AI chỉ cần sửa tại đây, không đụng vào 19 mô-đun nghiệp vụ. |
| `backend/app/storage/ (private_files.py, static_media.py)` | Tách bạch tệp âm thanh/ảnh minh họa câu hỏi (static công khai) với tệp PDF học liệu bản quyền nằm trong private_uploads/ (bắt buộc qua API kiểm tra JWT mới đọc được luồng byte). |
| `backend/app/modules/<19 mô-đun>/ (auth, admin, placement, practice, mock_tests, mistake_notebook, ai_tutor, grading, questions, exam_authoring, practice_authoring, writing_review, content_reports, vocabulary, materials, hsk_levels, lecturer_dashboard, account_profile, search)` | Trái tim nghiệp vụ của Backend — mỗi mô-đun bắt buộc tách 3 lớp rõ ràng: router.py & endpoints/*.py (cổng tiếp nhận HTTP + kiểm tra quyền + Pydantic) → services/*.py (100% logic nghiệp vụ, tính điểm, gọi AI) → repositories/*.py hoặc SQL tham số hóa truy vấn xuống 24 bảng MySQL. |

### 1.3. Cách sử dụng màn hình Swagger UI (`http://localhost:8000/docs`) khi bảo vệ

- **Nguồn sinh**: Tự động từ `backend/app/main.py` và `backend/app/api/router.py` (tiêu đề nhóm tiếng Việt lấy từ `tags=[...]` trong từng `router.py`).
- **Chữ xám bên cạnh URL** (`Get Lobby`, `Start Random`, `Save Answer`, `Submit`): Chính là **tên hàm Python** (`def get_lobby`, `def start_random`, `def save_answer`, `def submit`) trong thư mục `endpoints/`.
- **Biểu tượng ổ khóa 🔒**: Chứng minh Backend chặn phân quyền thật bằng `Depends(require_student / require_lecturer / require_admin)` (bấm *Try it out* không gắn JWT sẽ bị chặn `401/403` ngay).

---
## PHẦN II. BẢNG TRA CỨU NHANH 3 GIÂY CHO 30 CHỨC NĂNG

| Mã | Chức năng | Trang FE (`.jsx`) | API & Service BE | Bảng MySQL chính |
|---|---|---|---|---|
| **CN01** | Xem thống kê tổng quan tài khoản hệ thống | `admin/pages/AdminOverviewPage.jsx` | `GET /api/quan-tri/tong-quan (đính kèm Header Authorization: Bearer <JWT>)` → `admin/services/admin_service.py` | `nguoi_dung, vai_tro, nhat_ky_quan_tri` |
| **CN02** | Tìm kiếm và xem chi tiết tài khoản người dùng | `admin/pages/AccountsPage.jsx & AccountDetail.jsx` | `GET /api/quan-tri/tai-khoan?q=...&vai_tro=...&trang_thai=...&page=1` → `admin/services/admin_service.py` | `nguoi_dung, vai_tro, nhat_ky_quan_tri` |
| **CN03** | Khóa và mở khóa tài khoản người dùng (thu hồi JWT tức thì) | `admin/pages/AccountsPage.jsx & AccountDetail.jsx` | `POST /api/quan-tri/tai-khoan/{user_id}/khoa` → `admin/services/admin_service.py` | `nguoi_dung, nhat_ky_quan_tri` |
| **CN04** | Cấp tài khoản Giảng viên qua email và gửi lại thư mời | `admin/pages/AccountsPage.jsx` | `POST /api/quan-tri/giang-vien` → `admin/services/lecturer_invite.py` | `nguoi_dung, vai_tro, nhat_ky_quan_tri` |
| **CN05** | Chuyển đổi vai trò người dùng và đổi tên hiển thị vai trò | `admin/pages/RolesPage.jsx & AccountsPage.jsx` | `POST /api/quan-tri/tai-khoan/{user_id}/vai-tro` → `admin/services/admin_service.py` | `nguoi_dung, vai_tro, nhat_ky_quan_tri` |
| **CN06** | Tra cứu nhật ký quản trị hệ thống bất biến (Audit Log) | `admin/pages/AdminLogPage.jsx` | `GET /api/quan-tri/nhat-ky?hanh_dong=...&q=...&page=1` → `admin/services/admin_service.py` | `nhat_ky_quan_tri, nguoi_dung, vai_tro` |
| **CN07** | Đăng ký tài khoản Học viên và xác minh địa chỉ email | `auth/pages/RegisterPage.jsx & VerifyEmailPage.jsx` | `POST /api/auth/register` → `auth/services/register_user.py & verify_email.py` | `nguoi_dung, vai_tro, nhat_ky_thuong` |
| **CN08** | Đăng nhập mật khẩu / Google OAuth 2.0 và liên kết tài khoản | `auth/pages/LoginPage.jsx & components/GoogleLinkForm.jsx` | `POST /api/auth/login` → `auth/services/authenticate_user.py, login_with_google.py, link_google_account.py` | `nguoi_dung, vai_tro, nhat_ky_thuong` |
| **CN09** | Quên mật khẩu và đặt lại mật khẩu qua liên kết bảo mật | `auth/pages/ForgotPasswordPage.jsx & ResetPasswordPage.jsx` | `POST /api/auth/request-password-reset` → `auth/services/request_password_reset.py & reset_password.py` | `nguoi_dung` |
| **CN10** | Cập nhật hồ sơ cá nhân, mục tiêu HSK, nhắc học và đổi mật khẩu | `profile/pages/ProfilePage.jsx` | `GET /api/ca-nhan` → `account_profile/services/profile_service.py & auth/repositories/update_password.py` | `nguoi_dung, cap_do, nhat_ky_thuong` |
| **CN11** | Tra cứu Từ điển 2.039 từ HSK 3.0 và phát âm Edge Neural TTS | `search/components/DictionaryDialog.jsx & home/pages/PublicHomePage.jsx` | `GET /api/tim-kiem?q=...` → `search/services/search_service.py & pronounce_service.py` | `tu_vung, cap_do, cau_hoi, v_bai_on (+ bộ đệm file uploads/tts_dict/)` |
| **CN12** | Làm bài đánh giá trình độ đầu vào thích ứng 8 câu và chẩn đoán AI | `placement/pages/PlacementTestPage.jsx & PlacementResultPage.jsx` | `POST /api/danh-gia-dau-vao/bat-dau` → `placement/services/adaptive_rules.py, placement_service.py, placement_analyzer.py` | `luot_lam, cau_tra_loi, ket_qua_cham, lich_su_thay_cau, ket_qua_dau_vao, nhan_dinh_dau_vao, nhan_dinh_bang_chung, goi_y_lo_trinh` |
| **CN13** | Xem đề xuất bài học hôm nay (5 mức ưu tiên) và nhận thưởng nhiệm vụ ngày | `home/pages/StudentHomePage.jsx & notebook/components/DailyMissions.jsx` | `GET /api/on-luyen/ho-so-ca-nhan` → `practice/services/competency_service.py, recommendation_rules.py & mistake_notebook/services/missions.py` | `luot_lam, cau_tra_loi, v_ket_qua_hien_hanh, so_tay, bo_de, nhat_ky_thuong, nguoi_dung` |
| **CN14** | Làm bài ôn luyện theo lộ trình 3 tầng, mở gợi ý 2 mức và đối soát năng lượng | `practice/pages/PracticeHomePage.jsx, PracticeMapPage.jsx & LessonPage.jsx` | `GET /api/on-luyen/lo-trinh` → `practice/services/path_view.py, lesson_service.py & grading/objective_grader.py` | `bo_de, bo_de_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nguoi_dung, so_tay, nhat_ky_thuong` |
| **CN15** | Làm bài kiểm tra Vượt thửa, Bắt đầu cấp và Vượt chặng mở khóa cấp độ | `practice/pages/SkipTestPage.jsx & components/LevelTestCard.jsx` | `POST /api/on-luyen/vuot/{thua_ma_goc}/bat-dau` → `practice/services/skip_service.py & level_test_service.py` | `bo_de, v_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nhat_ky_thuong` |
| **CN16** | Thực hiện bài Thi thử HSK 3.0 ngẫu nhiên bảo mật đề và khóa phần một chiều | `mock_test/pages/MockTestLobbyPage.jsx & ExamSessionPage.jsx (+ ProctoredAudioPlayer.jsx)` | `GET /api/thi-thu/chon-cap` → `mock_tests/services/attempt_service.py & grading/objective_grader.py` | `cap_do, bo_de, bo_de_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, so_tay` |
| **CN17** | Xem Phiếu báo điểm, Lịch sử thi thử và Gợi ý lộ trình sau thi | `mock_test/pages/ExamResultPage.jsx, ExamHistoryPage.jsx & components/RoadmapCard.jsx` | `GET /api/thi-thu/luot/{id}/ket-qua` → `mock_tests/services/attempt_service.py & roadmap_service.py` | `luot_lam, cau_tra_loi, v_ket_qua_hien_hanh, goi_y_lo_trinh, bo_de, tai_lieu` |
| **CN18** | Ôn tập củng cố Sổ tay câu sai theo thuật toán lặp lại ngắt quãng (SRS) | `notebook/pages/NotebookPage.jsx & NotebookReviewPage.jsx` | `GET /api/so-tay` → `mistake_notebook/services/notebook_service.py` | `so_tay, v_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nhat_ky_thuong, nguoi_dung` |
| **CN19** | Hỏi trợ giảng AI Xiang theo ngữ cảnh câu hỏi (cấm giải bài hộ) | `ai_tutor/components/XiangChat.jsx` | `POST /api/hoi-xiang (gửi kèm cau_tra_loi_id, noi_dung, khoa_chong_lap)` → `ai_tutor/services/xiang_chat.py, question_context.py & integrations/ai/client.py` | `hoi_thoai, tin_nhan, cau_tra_loi, cau_hoi, v_ket_qua_hien_hanh` |
| **CN20** | Xem thống kê tiến bộ, đọc học liệu PDF riêng tư và gửi báo lỗi / phúc khảo | `statistics/pages/StatisticsPage.jsx, study_materials/pages/MaterialsPage.jsx & reports/components/ReportQuestionButton.jsx (MyReports.jsx)` | `GET /api/thi-thu/thong-ke` → `stats_service.py, materials/services/material_service.py & content_reports/services` | `luot_lam, ket_qua_cham, tai_lieu, bao_loi (+ thư mục private_uploads/)` |
| **CN21** | Xem tổng quan công việc biên soạn và hỏi Trợ lý AI chuyên môn | `lecturer/pages/LecturerOverviewPage.jsx & components/LecturerAssistant.jsx` | `GET /api/giang-vien/tong-quan` → `lecturer_dashboard/endpoints/overview.py & questions/services/ai_assistant_service.py` | `bao_loi, ket_qua_cham, cau_hoi, bo_de, tai_lieu, tu_vung` |
| **CN22** | Quản lý danh mục Cấp độ chứng chỉ HSK 3.0 động | `lecturer/pages/LevelsPage.jsx` | `GET / POST / PUT / PATCH / DELETE /api/giang-vien/cap-do...` → `hsk_levels/endpoints/lecturer_levels.py (xử lý CRUD & kiểm tra ràng buộc)` | `cap_do` |
| **CN23** | Quản lý Ngân hàng 2.039 từ vựng HSK 3.0 và nhập hàng loạt từ tệp | `lecturer/pages/VocabularyPage.jsx (+ utils/csv.js)` | `GET / POST / PUT / DELETE /api/giang-vien/tu-vung` → `vocabulary/endpoints/lecturer_vocabulary.py & search/services/search_service.py` | `tu_vung, cap_do, cau_hoi` |
| **CN24** | Biên soạn 8 dạng câu hỏi HSK 3.0, quản lý phiên bản (v+1) và Trigger bảo vệ Audio | `lecturer/pages/QuestionListPage.jsx & QuestionEditorPage.jsx (+ QuestionFields.jsx, OptionsEditor.jsx, MediaInput.jsx)` | `POST /api/giang-vien/tep` → `questions/services/save_question.py, question_rules.py & question_status.py` | `cau_hoi, phuong_an, nhom_kien_thuc (+ 2 Trigger trg_cau_hoi_bi_audio, trg_cau_hoi_bu_audio)` |
| **CN25** | Soạn câu hỏi nháp hàng loạt bằng AI, dò trùng lặp và phân tích chất lượng câu hỏi | `lecturer/pages/AiQuestionStudioPage.jsx & QuestionQualityPage.jsx` | `POST /api/giang-vien/cau-hoi/ai-soan-nhap` → `questions/services/ai_draft_service.py & quality_service.py` | `cau_hoi, phuong_an, cau_tra_loi, ket_qua_cham` |
| **CN26** | Quản lý cây lộ trình Thửa đất và Bài ôn luyện có phiên bản | `lecturer/pages/PracticePathPage.jsx & LessonEditorPage.jsx` | `GET /api/giang-vien/lo-trinh` → `practice_authoring/services/path_service.py` | `bo_de, bo_de_cau_hoi, cau_hoi, tai_lieu` |
| **CN27** | Biên soạn Đề thi thử HSK 3.0 thủ công và tự động ghép 1 băng nghe MP3 chung | `lecturer/pages/LecturerExamListPage.jsx & ExamEditorPage.jsx` | `GET / POST / PUT /api/giang-vien/de-thi...` → `exam_authoring/services/exam_service.py & listening_audio.py` | `bo_de, bo_de_cau_hoi, cau_hoi (+ xuất file MP3 vào uploads/)` |
| **CN28** | Xưởng tạo đề HSK 3.0 bằng AI chạy nền 6 bước và kiểm định Đèn Đỏ / Đèn Vàng / Đèn Xanh | `lecturer/pages/AiExamHomePage.jsx, AiExamBuilderPage.jsx, AiExamStudioPage.jsx & AiExamReviewPage.jsx` | `POST / GET /api/giang-vien/de-thi/ai-de...` → `exam_authoring/services/hsk_blueprint.py, exam_job_service.py, ai_media_service.py & exam_checks.py` | `tu_vung (đối chiếu từ vựng cấp), cau_hoi, phuong_an, bo_de, bo_de_cau_hoi` |
| **CN29** | Quản lý Học liệu ôn tập riêng tư (PDF/Ảnh/Audio) có quản lý phiên bản | `lecturer/pages/MaterialListPage.jsx & MaterialEditorPage.jsx (+ MaterialViewer.jsx)` | `GET / POST / PUT / PATCH / DELETE /api/giang-vien/tai-lieu...` → `materials/services/material_service.py` | `tai_lieu, bo_de, goi_y_lo_trinh (+ thư mục private_uploads/)` |
| **CN30** | Chấm phúc khảo bài Viết tự luận (hoàn trả năng lượng tự động) và xử lý báo lỗi nội dung | `lecturer/pages/WritingReviewListPage.jsx, WritingReviewDetailPage.jsx & ContentReportsPage.jsx` | `GET / POST /api/giang-vien/cham-viet...` → `writing_review/services/review_service.py` | `ket_qua_cham, bao_loi, cau_tra_loi, nguoi_dung, so_tay, nhat_ky_thuong, v_ket_qua_hien_hanh` |

---
## PHẦN III. CHI TIẾT 7 BƯỚC LÀM CHỦ MÃ NGUỒN CHO 30 CHỨC NĂNG


## PHẦN A. PHÂN HỆ QUẢN TRỊ VIÊN — ADMIN (CN01 – CN06)

### [CN01] Xem thống kê tổng quan tài khoản hệ thống

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/admin/pages/AdminOverviewPage.jsx`  
  - *Khởi phát dữ liệu*: Khi Admin vào đường dẫn /quan-tri, useEffect() tự động gọi getAdminOverview() để nạp số liệu cơ cấu tài khoản và 5 sự kiện quản trị mới nhất hiển thị lên các thẻ thống kê (Stat Cards).
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/admin/api/adminApi.js → hàm getAdminOverview()`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/quan-tri/tong-quan (đính kèm Header Authorization: Bearer <JWT>)`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/admin/endpoints/admin_accounts.py → hàm get_overview()`  
  - *Xử lý cổng vào*: Chặn cửa bằng Depends(require_admin): nếu người gọi không phải vai trò quan_tri hoặc phien_ban_phien đã cũ thì trả ngay HTTP 401/403; hợp lệ mới gọi admin_service.overview(db).
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/admin/services/admin_service.py → hàm overview(db)`  
  - *Giải thích code*: Thực thi truy vấn đếm tổng số tài khoản theo từng vai trò (Học viên, Giảng viên, Quản trị viên), đếm số tài khoản hoat_dong / khoa, số tài khoản mới trong 7 và 30 ngày gần nhất, kèm 5 dòng nhật ký mới nhất. Tuân thủ nguyên tắc Tách biệt trách nhiệm (Separation of Duties): không truy vấn điểm thi hay bài làm cá nhân của Học viên.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung, vai_tro, nhat_ky_quan_tri`  
  - *Truy vấn / Ràng buộc*: `SELECT vai_tro_id, trang_thai, COUNT(*) FROM nguoi_dung GROUP BY ... (dùng chỉ mục ix_nguoi_dung_vai_tro); SELECT ... FROM nhat_ky_quan_tri ORDER BY tao_luc DESC LIMIT 5.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Chưa đăng nhập trả 401; Học viên/Giảng viên cố truy cập URL /api/quan-tri/tong-quan trả 403; bảng chưa có dữ liệu dùng COALESCE(..., 0) để không lỗi NULL.  
  • Tính hợp lý: Gom đếm trên các cột đã đánh chỉ mục (ix_nguoi_dung_vai_tro) phản hồi tức thì dưới 20ms và giữ đúng nguyên tắc Phân tách trách nhiệm (Admin không xem điểm cá nhân Học viên).
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN01] Xem thống kê tổng quan tài khoản hệ thống, dữ liệu bắt đầu từ trang frontend/src/features/admin/pages/AdminOverviewPage.jsx, gọi API GET /api/quan-tri/tong-quan (đính kèm Header Authorization: Bearer <JWT>) qua httpClient.js xuống cổng nhận backend/app/modules/admin/endpoints/admin_accounts.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/admin/services/admin_service.py → hàm overview(db) và lưu xuống các bảng nguoi_dung, vai_tro, nhat_ky_quan_tri trong MySQL 8.4."  
  - Hỏi: Tại sao trang Tổng quan Admin không có biểu đồ điểm thi hay xuất danh sách điểm Học viên? → Đáp: Hệ thống thiết kế theo nguyên tắc Phân tách trách nhiệm: Admin chỉ quản trị vận hành tài khoản và an ninh phân quyền, còn dữ liệu chuyên môn học thuật thuộc quyền Giảng viên.

### [CN02] Tìm kiếm và xem chi tiết tài khoản người dùng

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/admin/pages/AccountsPage.jsx & AccountDetail.jsx`  
  - *Khởi phát dữ liệu*: Admin nhập từ khóa (email hoặc họ tên), chọn dropdown lọc Vai trò / Trạng thái và chuyển trang. Khi bấm vào 1 dòng người dùng, giao diện mở panel/trang AccountDetail.jsx tải chi tiết phương thức xác thực và lịch sử bị tác động.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/admin/api/adminApi.js → listAccounts(params), getAccount(userId)`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/quan-tri/tai-khoan?q=...&vai_tro=...&trang_thai=...&page=1 | GET /api/quan-tri/tai-khoan/{user_id}`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/admin/endpoints/admin_accounts.py → get_accounts(), get_account()`  
  - *Xử lý cổng vào*: Kiểm tra quyền require_admin, nhận tham số lọc qua Query Params (chuẩn hóa khoảng trắng, giới hạn kích thước trang 20 bản ghi) rồi gọi xuống admin_service.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/admin/services/admin_service.py → list_accounts(), account_detail()`  
  - *Giải thích code*: Ghép điều kiện WHERE động an toàn bằng tham số hóa (:q, :vai_tro, :trang_thai) chống SQL Injection; tính tổng bản ghi phân trang và suy ra phương thức đăng nhập (có mật khẩu nếu mat_khau_bam IS NOT NULL, liên kết Google nếu google_sub IS NOT NULL) mà tuyệt đối không trả chuỗi mat_khau_bam ra JSON.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung, vai_tro, nhat_ky_quan_tri`  
  - *Truy vấn / Ràng buộc*: `SELECT nd.*, vt.ma, vt.ten FROM nguoi_dung nd JOIN vai_tro vt ON vt.id = nd.vai_tro_id WHERE (nd.email LIKE :q OR nd.ho_ten LIKE :q) LIMIT :limit OFFSET :offset.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Gõ ký tự đặc biệt (%, _, ', --) vào ô tìm kiếm được truyền qua tham số hóa :q chống SQL Injection; nhập page < 1 hoặc vượt trang tự kẹp biên an toàn; xem user_id không tồn tại trả 404.  
  • Tính hợp lý: Phân trang ngay tại MySQL (LIMIT/OFFSET) không kéo toàn bộ bảng lên RAM, đồng thời ẩn tuyệt đối cột nhạy cảm mat_khau_bam khỏi JSON trả về.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN02] Tìm kiếm và xem chi tiết tài khoản người dùng, dữ liệu bắt đầu từ trang frontend/src/features/admin/pages/AccountsPage.jsx, gọi API GET /api/quan-tri/tai-khoan?q=...&vai_tro=...&trang_thai=...&page=1 qua httpClient.js xuống cổng nhận backend/app/modules/admin/endpoints/admin_accounts.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/admin/services/admin_service.py → list_accounts() và lưu xuống các bảng nguoi_dung, vai_tro, nhat_ky_quan_tri trong MySQL 8.4."  
  - Hỏi: Gõ ký tự đặc biệt SQL vào ô tìm kiếm tài khoản có bị SQL Injection không? → Đáp: Không, vì toàn bộ điều kiện lọc đều truyền qua biến ràng buộc :q của SQLAlchemy text(), ký tự đặc biệt chỉ được coi là chuỗi văn bản thuần.

### [CN03] Khóa và mở khóa tài khoản người dùng (thu hồi JWT tức thì)

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/admin/pages/AccountsPage.jsx & AccountDetail.jsx`  
  - *Khởi phát dữ liệu*: Admin bấm nút Khóa (hoặc Mở khóa), nhập lý do bắt buộc vào hộp thoại xác nhận rồi bấm Thực hiện.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/admin/api/adminApi.js → lockAccount(userId, lyDo), unlockAccount(userId, lyDo)`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/quan-tri/tai-khoan/{user_id}/khoa | POST /api/quan-tri/tai-khoan/{user_id}/mo-khoa`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/admin/endpoints/admin_accounts.py → lock_account(), unlock_account()`  
  - *Xử lý cổng vào*: Xác thực require_admin, kiểm tra Pydantic body chứa ly_do hợp lệ rồi gọi admin_service.set_locked(db, admin_id, user_id, lock=True/False, ly_do).
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/admin/services/admin_service.py → set_locked()`  
  - *Giải thích code*: 1) Chặn cứng nếu admin_id == user_id (cấm tự khóa mình) hoặc tài khoản đích là Admin khác (trả lỗi 403). 2) Khóa dòng SELECT ... FOR UPDATE trên nguoi_dung. 3) Đổi trang_thai = 'khoa' đồng thời tăng phien_ban_phien = phien_ban_phien + 1 để mọi JWT đang đăng nhập của người đó bị hủy hiệu lực ngay lập tức. 4) Chèn bản ghi kiểm toán vào nhat_ky_quan_tri trong cùng 1 transaction.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung, nhat_ky_quan_tri`  
  - *Truy vấn / Ràng buộc*: `SELECT id, vai_tro_id, trang_thai FROM nguoi_dung WHERE id = :uid FOR UPDATE; UPDATE nguoi_dung SET trang_thai = 'khoa', phien_ban_phien = phien_ban_phien + 1 WHERE id = :uid; INSERT INTO nhat_ky_quan_tri (...) VALUES (...).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Admin tự khóa chính mình → chặn 403; Admin khóa Admin khác → chặn 403; bỏ trống lý do khóa → Pydantic chặn 422; 2 Admin bấm cùng lúc → khóa dòng SELECT ... FOR UPDATE tuần tự hóa.  
  • Tính hợp lý: Kết hợp đổi trang_thai = 'khoa' với tăng phien_ban_phien + 1 giải quyết triệt để bài toán thu hồi JWT phi trạng thái ngay tức thì mà không cần dựng thêm Redis Blacklist.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN03] Khóa và mở khóa tài khoản người dùng (thu hồi JWT tức thì), dữ liệu bắt đầu từ trang frontend/src/features/admin/pages/AccountsPage.jsx, gọi API POST /api/quan-tri/tai-khoan/{user_id}/khoa qua httpClient.js xuống cổng nhận backend/app/modules/admin/endpoints/admin_accounts.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/admin/services/admin_service.py → set_locked() và lưu xuống các bảng nguoi_dung, nhat_ky_quan_tri trong MySQL 8.4."  
  - Hỏi: JWT không lưu session trên server, vậy sao Admin bấm Khóa là Học viên đang mở máy khác bị văng ra ngay? → Đáp: Nhờ cột phien_ban_phien trong bảng nguoi_dung! Khi khóa, cột này tăng thêm 1; ở request tiếp theo, hàm get_current_user() thấy phien_ban_phien trong token nhỏ hơn trong DB nên chặn 401/403 tức thì.

### [CN04] Cấp tài khoản Giảng viên qua email và gửi lại thư mời

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/admin/pages/AccountsPage.jsx`  
  - *Khởi phát dữ liệu*: Admin bấm nút Tạo tài khoản Giảng viên, điền Họ tên và Email công tác của Giảng viên (không nhập mật khẩu) rồi bấm Xác nhận; hoặc bấm Gửi lại email mời trên tài khoản Giảng viên chưa đặt mật khẩu.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/admin/api/adminApi.js → createLecturer(payload), resendInvite(userId)`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/quan-tri/giang-vien | POST /api/quan-tri/tai-khoan/{user_id}/gui-lai-email`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/admin/endpoints/admin_accounts.py → create_lecturer(), resend_invite()`  
  - *Xử lý cổng vào*: Kiểm tra require_admin, chuẩn hóa dữ liệu đầu vào bằng Pydantic và chuyển nhiệm vụ gửi thư SMTP sang BackgroundTasks để API phản hồi nhanh không bắt giao diện đứng chờ.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/admin/services/lecturer_invite.py → create_lecturer(), resend_invite()`  
  - *Giải thích code*: Kiểm tra email chưa tồn tại (nếu trùng báo HTTP 409). Tạo dòng nguoi_dung với vai_tro_id của giang_vien, sinh token ngẫu nhiên đặt mật khẩu (chỉ lưu bản băm SHA-256 vào dl_token_bam, hiệu lực 15 phút), ghi vết hanh_dong = 'tao_tai_khoan' vào nhat_ky_quan_tri và gửi link qua email để Giảng viên tự đặt mật khẩu riêng (ngay cả Admin cũng không biết mật khẩu của Giảng viên).
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung, vai_tro, nhat_ky_quan_tri`  
  - *Truy vấn / Ràng buộc*: `INSERT INTO nguoi_dung (vai_tro_id, email, ho_ten, mat_khau_bam, dl_token_bam, dl_gui_luc, trang_thai) ...; INSERT INTO nhat_ky_quan_tri (nguoi_thao_tac_id, nguoi_bi_tac_dong_id, hanh_dong) ...`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Email Giảng viên đã tồn tại trong DB → chặn 409 Conflict; cấu hình mail SMTP chập chờn/timeout → chạy trong BackgroundTasks bắt ngoại lệ log lại mà không làm treo trang quản trị, Admin có nút Gửi lại thư mời (cấp token mới ghi đè dl_token_bam cũ).  
  • Tính hợp lý: Admin không tự đặt mật khẩu thay Giảng viên (bảo mật cá nhân); token mời chỉ lưu bản băm SHA-256 hiệu lực 15 phút.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN04] Cấp tài khoản Giảng viên qua email và gửi lại thư mời, dữ liệu bắt đầu từ trang frontend/src/features/admin/pages/AccountsPage.jsx, gọi API POST /api/quan-tri/giang-vien qua httpClient.js xuống cổng nhận backend/app/modules/admin/endpoints/admin_accounts.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/admin/services/lecturer_invite.py → create_lecturer() và lưu xuống các bảng nguoi_dung, vai_tro, nhat_ky_quan_tri trong MySQL 8.4."  
  - Hỏi: Tại sao Admin chỉ tạo được tài khoản Giảng viên mà không tạo tài khoản Học viên? → Đáp: Học viên tự đăng ký công khai qua trang Đăng ký hoặc Google OAuth; chỉ Giảng viên là vai trò đặc quyền biên soạn đề nên phải do Admin cấp qua email xác thực.

### [CN05] Chuyển đổi vai trò người dùng và đổi tên hiển thị vai trò

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/admin/pages/RolesPage.jsx & AccountsPage.jsx`  
  - *Khởi phát dữ liệu*: Tại AccountsPage.jsx Admin đổi vai trò Học viên ↔ Giảng viên kèm lý do; tại RolesPage.jsx Admin xem số lượng thành viên từng vai trò và sửa nhãn tên tiếng Việt hiển thị.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/admin/api/adminApi.js → changeRole(userId, payload), listRoles(), renameRole(roleId, ten)`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/quan-tri/tai-khoan/{user_id}/vai-tro | GET & PUT /api/quan-tri/vai-tro/{role_id}`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/admin/endpoints/admin_accounts.py → change_role(), get_roles(), put_role()`  
  - *Xử lý cổng vào*: Kiểm tra quyền require_admin, xác thực dữ liệu đầu vào rồi gọi admin_service.set_role() hoặc rename_role().
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/admin/services/admin_service.py → set_role(), rename_role()`  
  - *Giải thích code*: Trong set_role(): chặn tuyệt đối việc gán vai_tro = 'quan_tri' qua giao diện web và chặn đổi vai trò của Admin hiện hữu; khóa dòng FOR UPDATE, cập nhật vai_tro_id mới, tăng phien_ban_phien + 1 để buộc nạp lại quyền và lưu cả vai_tro_cu_id lẫn vai_tro_moi_id vào nhat_ky_quan_tri (giữ nguyên toàn bộ lịch sử học tập cũ). Trong rename_role(): chỉ cho đổi cột ten hiển thị, giữ bất biến cột ma ('hoc_vien', 'giang_vien', 'quan_tri').
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung, vai_tro, nhat_ky_quan_tri`  
  - *Truy vấn / Ràng buộc*: `UPDATE nguoi_dung SET vai_tro_id = :new_rid, phien_ban_phien = phien_ban_phien + 1 WHERE id = :uid; INSERT INTO nhat_ky_quan_tri (..., hanh_dong, vai_tro_cu_id, vai_tro_moi_id, ly_do) ... (ràng buộc ck_nkqt_vai_tro kiểm tra ở tầng DB).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Đổi vai trò của chính mình hoặc tác động vào Admin khác → chặn 403; mã vai trò đích không hợp lệ hoặc trùng vai trò hiện tại → chặn 400/422; thiếu lý do → chặn 422.  
  • Tính hợp lý: Buộc tăng phien_ban_phien + 1 trong cùng transaction với nhật ký kiểm toán để người vừa đổi vai trò nhận đúng menu phân quyền mới ngay lập tức, không còn giữ quyền cũ trong JWT cũ.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN05] Chuyển đổi vai trò người dùng và đổi tên hiển thị vai trò, dữ liệu bắt đầu từ trang frontend/src/features/admin/pages/RolesPage.jsx, gọi API POST /api/quan-tri/tai-khoan/{user_id}/vai-tro qua httpClient.js xuống cổng nhận backend/app/modules/admin/endpoints/admin_accounts.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/admin/services/admin_service.py → set_role() và lưu xuống các bảng nguoi_dung, vai_tro, nhat_ky_quan_tri trong MySQL 8.4."  
  - Hỏi: Đổi tên hiển thị vai trò thì code kiểm tra phân quyền có bị gãy không? → Đáp: Không, vì mọi chốt kiểm tra quyền trong code dựa trên cột định danh bất biến vai_tro.ma ('hoc_vien', 'giang_vien', 'quan_tri'), còn cột vai_tro.ten chỉ dùng để hiển thị giao diện.

### [CN06] Tra cứu nhật ký quản trị hệ thống bất biến (Audit Log)

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/admin/pages/AdminLogPage.jsx`  
  - *Khởi phát dữ liệu*: Admin mở trang Nhật ký quản trị, chọn lọc theo loại hành động (khoa, mo_khoa, doi_vai_tro, tao_tai_khoan) hoặc gõ tên/email liên quan để xem bảng lịch sử truy vết giảm dần theo thời gian.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/admin/api/adminApi.js → listAdminLogs(params)`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/quan-tri/nhat-ky?hanh_dong=...&q=...&page=1`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/admin/endpoints/admin_accounts.py → get_logs()`  
  - *Xử lý cổng vào*: Chỉ cung cấp duy nhất phương thức đọc GET cho Admin (hoàn toàn không có endpoint PUT/DELETE nào cho nhật ký để bảo đảm tính bất biến Append-only).
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/admin/services/admin_service.py → recent_logs()`  
  - *Giải thích code*: Thực hiện JOIN hai lần từ bảng nhat_ky_quan_tri sang nguoi_dung (lấy thông tin Admin thực hiện và người dùng bị tác động) và JOIN sang vai_tro để hiển thị rõ vai trò trước – sau khi đổi, sắp xếp ORDER BY tao_luc DESC.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nhat_ky_quan_tri, nguoi_dung, vai_tro`  
  - *Truy vấn / Ràng buộc*: `SELECT nk.*, a.email AS admin_email, u.email AS target_email FROM nhat_ky_quan_tri nk JOIN nguoi_dung a ON a.id = nk.nguoi_thao_tac_id JOIN nguoi_dung u ON u.id = nk.nguoi_bi_tac_dong_id ORDER BY nk.tao_luc DESC (dùng chỉ mục ix_nkqt_bi_tac_dong, ràng buộc ck_nkqt_khac_nguoi).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Lọc theo mã hành động không hợp lệ hoặc ngày sai định dạng → chuẩn hóa/chặn 422; người dùng bị xóa vẫn ràng buộc ON DELETE RESTRICT nên không bao giờ mất dấu lịch sử kiểm toán.  
  • Tính hợp lý: Thiết kế bảng nhat_ky_quan_tri chỉ thêm mới (Append-only — toàn bộ codebase không có bất kỳ API UPDATE hay DELETE nào trên bảng này), đảm bảo tính chống chối bỏ.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN06] Tra cứu nhật ký quản trị hệ thống bất biến (Audit Log), dữ liệu bắt đầu từ trang frontend/src/features/admin/pages/AdminLogPage.jsx, gọi API GET /api/quan-tri/nhat-ky?hanh_dong=...&q=...&page=1 qua httpClient.js xuống cổng nhận backend/app/modules/admin/endpoints/admin_accounts.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/admin/services/admin_service.py → recent_logs() và lưu xuống các bảng nhat_ky_quan_tri, nguoi_dung, vai_tro trong MySQL 8.4."  
  - Hỏi: Admin có thể xóa dấu vết trong bảng Nhật ký quản trị được không? → Đáp: Không, hệ thống thiết kế theo chuẩn Append-only Audit Log: không có giao diện và không có API sửa hay xóa dòng trong nhat_ky_quan_tri.


## PHẦN B. PHÂN HỆ HỌC VIÊN VÀ KHÁCH VÃNG LAI (CN07 – CN20)

### [CN07] Đăng ký tài khoản Học viên và xác minh địa chỉ email

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/auth/pages/RegisterPage.jsx & VerifyEmailPage.jsx`  
  - *Khởi phát dữ liệu*: Người dùng nhập Họ tên, Email, Mật khẩu tại RegisterPage.jsx (kiểm tra chính sách mật khẩu tại passwordPolicy.js và gợi ý lỗi gõ nhầm đuôi tên miền tại emailTypo.js); sau khi nhận mail bấm link mở VerifyEmailPage.jsx.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/auth/api/register.js & verifyEmail.js → register(), verifyEmail()`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/auth/register | POST /api/auth/verify-email | POST /api/auth/resend-verification`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/auth/endpoints/register.py & verify_email.py`  
  - *Xử lý cổng vào*: Kiểm tra giới hạn tần suất chống spam qua enforce_request_limit.py (quá ngưỡng trả 429), kiểm tra schema RegisterRequest, gọi register_user(), phát hành ngay JWT đăng nhập và đẩy gửi thư xác minh vào BackgroundTasks.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/auth/services/register_user.py & verify_email.py`  
  - *Giải thích code*: Chuẩn hóa email chữ thường, kiểm tra trùng email (trả 409 nếu đã có). Băm mật khẩu bằng PBKDF2-HMAC-SHA256 (600.000 vòng + muối 16 byte ngẫu nhiên), tạo dòng nguoi_dung vai trò hoc_vien với nang_luong = 5, đồng thời chèn bút toán khoi_tao (+5) vào sổ cái nhat_ky_thuong để khớp View đối soát 100%. Sinh token xác minh lưu mã băm SHA-256 vào xm_token_bam (hạn 15 phút).
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung, vai_tro, nhat_ky_thuong`  
  - *Truy vấn / Ràng buộc*: `INSERT INTO nguoi_dung (vai_tro_id, email, ho_ten, mat_khau_bam, nang_luong, xm_token_bam, xm_gui_luc) ...; INSERT INTO nhat_ky_thuong (nguoi_dung_id, ly_do, so_luong) VALUES (:uid, 'khoi_tao', 5).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Đăng ký trùng email đang hoạt động → trả 409; mật khẩu yếu dưới 8 ký tự → chặn 422; bấm spam gửi lại mã xác minh liên tục → chặn tần suất (cooldown) trả 429; token xác minh quá 15 phút hoặc đã dùng → trả 400.  
  • Tính hợp lý: Băm mật khẩu PBKDF2 600.000 vòng + muối ngẫu nhiên, đồng thời cho phép đăng ký đè lên hồ sơ cho_xac_minh bị bỏ dở để người dùng gõ nhầm lúc đầu không bị kẹt email vĩnh viễn.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN07] Đăng ký tài khoản Học viên và xác minh địa chỉ email, dữ liệu bắt đầu từ trang frontend/src/features/auth/pages/RegisterPage.jsx, gọi API POST /api/auth/register qua httpClient.js xuống cổng nhận backend/app/modules/auth/endpoints/register.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/auth/services/register_user.py và lưu xuống các bảng nguoi_dung, vai_tro, nhat_ky_thuong trong MySQL 8.4."  
  - Hỏi: Tại sao lúc mới tạo tài khoản có nang_luong = 5 lại phải INSERT thêm 1 dòng vào nhat_ky_thuong? → Đáp: Để sổ cái kế toán năng lượng cân bằng tuyệt đối từ giây đầu tiên! View v_doi_soat_nang_luong kiểm tra tổng cộng trong nhat_ky_thuong trừ tổng trừ trong cau_tra_loi phải bằng đúng cột nguoi_dung.nang_luong.

### [CN08] Đăng nhập mật khẩu / Google OAuth 2.0 và liên kết tài khoản

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/auth/pages/LoginPage.jsx & components/GoogleLinkForm.jsx`  
  - *Khởi phát dữ liệu*: Người dùng đăng nhập bằng Email/Mật khẩu hoặc bấm GoogleSignInButton.jsx. Nếu Backend trả mã CAN_LIEN_KET_TAI_KHOAN (email đã đăng ký mật khẩu trước đó), giao diện giữ credential trong RAM (không lưu localStorage) và hiện GoogleLinkForm.jsx yêu cầu nhập mật khẩu xác nhận 1 lần.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/auth/api/login.js, googleLogin.js, linkGoogleAccount.js`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/auth/login | POST /api/auth/google | POST /api/auth/google/link | GET /api/auth/me`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/auth/endpoints/login.py, google_login.py, google_link.py, me.py`  
  - *Xử lý cổng vào*: Nhận thông tin đăng nhập, gọi service xác thực; nếu hợp lệ gọi create_access_token() ký JWT chứa ma_nguoi_dung và phien_ban_phien hiện tại trả về cho AuthContext.jsx.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/auth/services/authenticate_user.py, login_with_google.py, link_google_account.py`  
  - *Giải thích code*: Trong authenticate_user(): luôn chạy verify_password() kể cả khi email không tồn tại (dùng _DUMMY_HASH) và so sánh bằng hmac.compare_digest để chống Timing Attack; chỉ khi mật khẩu đúng mới kiểm tra trang_thai khóa (tránh lộ trạng thái tài khoản). Trong login_with_google(): xác thực chữ ký Google ID Token với Google; nếu chưa có tài khoản thì tự tạo Học viên mới (+5 năng lượng).
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung, vai_tro, nhat_ky_thuong`  
  - *Truy vấn / Ràng buộc*: `SELECT id, ho_ten, email, vai_tro_id, trang_thai, mat_khau_bam, phien_ban_phien FROM nguoi_dung WHERE email = :email (hoặc WHERE google_sub = :sub — dùng chỉ mục uq_nguoi_dung_email / uq_nguoi_dung_google).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Nhập sai quá 5 lần/15 phút trên cùng IP+email → khóa tạm trả 429 chống Brute-force; email không tồn tại vẫn chạy _DUMMY_HASH chống dò email qua độ trễ; tài khoản chưa xác minh email hoặc đang bị khóa → chặn 403 nêu rõ lý do; Google ID Token giả mạo chữ ký hoặc sai Client ID → chặn 401.  
  • Tính hợp lý: Liên kết mượt tài khoản mật khẩu và Google cùng email xác thực (gộp về 1 nguoi_dung.id duy nhất) không làm trùng hay mất tiến độ học tập.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN08] Đăng nhập mật khẩu / Google OAuth 2.0 và liên kết tài khoản, dữ liệu bắt đầu từ trang frontend/src/features/auth/pages/LoginPage.jsx, gọi API POST /api/auth/login qua httpClient.js xuống cổng nhận backend/app/modules/auth/endpoints/login.py, google_login.py, google_link.py, me.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/auth/services/authenticate_user.py và lưu xuống các bảng nguoi_dung, vai_tro, nhat_ky_thuong trong MySQL 8.4."  
  - Hỏi: Biến _DUMMY_HASH ở dòng 12 file authenticate_user.py dùng để làm gì? → Đáp: Để chống tấn công đo thời gian (Timing Attack): nếu email không tồn tại mà trả lỗi ngay trong 1ms trong khi email có thật mất 80ms chạy PBKDF2 600.000 vòng thì kẻ tấn công biết email nào đã đăng ký. Chạy _DUMMY_HASH giúp cả hai trường hợp đều mất ~80ms như nhau.

### [CN09] Quên mật khẩu và đặt lại mật khẩu qua liên kết bảo mật

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/auth/pages/ForgotPasswordPage.jsx & ResetPasswordPage.jsx`  
  - *Khởi phát dữ liệu*: Người dùng nhập email ở ForgotPasswordPage.jsx để nhận thư; bấm link trong email mở ResetPasswordPage.jsx?token=..., nhập mật khẩu mới và xác nhận.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/auth/api/requestPasswordReset.js & resetPassword.js`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/auth/request-password-reset | POST /api/auth/reset-password`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/auth/endpoints/request_password_reset.py & reset_password.py`  
  - *Xử lý cổng vào*: Áp dụng giới hạn tần suất enforce_request_limit chống spam mail; luôn trả câu thông báo chung dù email có tồn tại hay không để chống dò tài khoản.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/auth/services/request_password_reset.py & reset_password.py`  
  - *Giải thích code*: Khi yêu cầu: sinh chuỗi ngẫu nhiên an toàn secrets.token_urlsafe(32), băm SHA-256 lưu vào cột dl_token_bam kèm thời gian dl_gui_luc, gửi bản gốc qua email. Khi đặt lại: băm SHA-256 token người dùng gửi lên, đối chiếu khớp dl_token_bam và kiểm tra chưa quá 15 phút; sau đó lưu mật khẩu băm PBKDF2 mới, xóa trắng dl_token_bam = NULL (chống dùng lại link lần 2) và tăng phien_ban_phien + 1 đăng xuất mọi thiết bị cũ.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung`  
  - *Truy vấn / Ràng buộc*: `UPDATE nguoi_dung SET dl_token_bam = :hash, dl_gui_luc = NOW() WHERE id = :uid; sau khi đổi: UPDATE nguoi_dung SET mat_khau_bam = :pw, dl_token_bam = NULL, dl_gui_luc = NULL, phien_ban_phien = phien_ban_phien + 1 WHERE id = :uid.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Quên mật khẩu với email lạ vẫn trả thông báo thành công chung (chống lộ danh sách email người dùng); bấm lại link đặt mật khẩu lần thứ 2 → bị chặn 400 vì dl_token_bam đã xóa về NULL ngay ở lần dùng đầu tiên.  
  • Tính hợp lý: Token một lần tự hủy ngay khi dùng và đồng thời tăng phien_ban_phien + 1 để đá văng mọi phiên đăng nhập trái phép trước đó.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN09] Quên mật khẩu và đặt lại mật khẩu qua liên kết bảo mật, dữ liệu bắt đầu từ trang frontend/src/features/auth/pages/ForgotPasswordPage.jsx, gọi API POST /api/auth/request-password-reset qua httpClient.js xuống cổng nhận backend/app/modules/auth/endpoints/request_password_reset.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/auth/services/request_password_reset.py và lưu xuống các bảng nguoi_dung trong MySQL 8.4."  
  - Hỏi: Giả sử lộ dữ liệu bảng nguoi_dung, kẻ xấu có lấy dl_token_bam để đổi mật khẩu được không? → Đáp: Không! Tương tự mật khẩu, token đặt lại chỉ lưu bản băm một chiều SHA-256 trong cột dl_token_bam và tự hết hạn sau 15 phút.

### [CN10] Cập nhật hồ sơ cá nhân, mục tiêu HSK, nhắc học và đổi mật khẩu

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/profile/pages/ProfilePage.jsx`  
  - *Khởi phát dữ liệu*: Học viên xem cấp HSK hiện tại, điểm KN, chuỗi ngày học, bật/tắt nhận email nhắc học khi vắng 3 ngày, đổi họ tên, chọn cấp HSK mục tiêu hoặc đổi mật khẩu.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/profile/api/profileApi.js & placementApi.js`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/ca-nhan | PATCH /api/ca-nhan/ho-ten | PATCH /api/ca-nhan/nhac-hoc | POST /api/ca-nhan/doi-mat-khau | PUT /api/danh-gia-dau-vao/muc-tieu`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/account_profile/endpoints/student_profile.py`  
  - *Xử lý cổng vào*: Yêu cầu đăng nhập hợp lệ Depends(get_current_user / require_student), kiểm tra dữ liệu chỉnh sửa qua Pydantic trước khi gọi xuống profile_service.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/account_profile/services/profile_service.py & backend/app/modules/auth/repositories/update_password.py`  
  - *Giải thích code*: Cập nhật họ tên, cờ nhan_email_nhac hoặc ks_cap_muc_tieu_id. Riêng đổi mật khẩu: bắt buộc kiểm tra đúng mật khẩu hiện tại (có giới hạn số lần nhập sai), băm mật khẩu mới bằng PBKDF2, tăng phien_ban_phien + 1 để vô hiệu hóa các máy khác nhưng cấp ngay JWT mới cho chính phiên đang dùng để người dùng không bị văng.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `nguoi_dung, cap_do, nhat_ky_thuong`  
  - *Truy vấn / Ràng buộc*: `UPDATE nguoi_dung SET ho_ten = :name / nhan_email_nhac = :flag / ks_cap_muc_tieu_id = :cid WHERE id = :uid.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Nhập sai mật khẩu hiện tại khi đổi mật khẩu → chặn 400 kèm giới hạn số lần thử sai; mật khẩu mới trùng mật khẩu cũ hoặc quá ngắn → chặn 422; chọn cấp mục tiêu không tồn tại → chặn 404.  
  • Tính hợp lý: Khi đổi mật khẩu thành công, Backend tăng phien_ban_phien + 1 để hủy phiên ở các thiết bị khác nhưng ký trả ngay JWT mới cho thiết bị hiện tại giúp trải nghiệm mượt mà.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN10] Cập nhật hồ sơ cá nhân, mục tiêu HSK, nhắc học và đổi mật khẩu, dữ liệu bắt đầu từ trang frontend/src/features/profile/pages/ProfilePage.jsx, gọi API GET /api/ca-nhan qua httpClient.js xuống cổng nhận backend/app/modules/account_profile/endpoints/student_profile.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/account_profile/services/profile_service.py và lưu xuống các bảng nguoi_dung, cap_do, nhat_ky_thuong trong MySQL 8.4."  
  - Hỏi: Tại sao đổi mật khẩu xong máy khác bị đăng xuất mà máy đang bấm đổi lại không bị văng? → Đáp: Vì API đổi mật khẩu tăng phien_ban_phien + 1 rồi ký luôn một JWT mới mang phien_ban_phien mới trả về ngay cho trình duyệt vừa đổi cập nhật vào AuthContext!

### [CN11] Tra cứu Từ điển 2.039 từ HSK 3.0 và phát âm Edge Neural TTS

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/search/components/DictionaryDialog.jsx & frontend/src/features/home/pages/PublicHomePage.jsx`  
  - *Khởi phát dữ liệu*: Mở cho cả Khách vãng lai lẫn Học viên: khi gõ chữ Hán, Pinyin (có dấu hoặc không dấu) hoặc nghĩa tiếng Việt, hộp tìm kiếm gọi searchAll() sau nhịp dừng gõ (debounce) và có nút Loa phát âm trực tiếp.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/search/api/ (searchAll, pronounceUrl)`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/tim-kiem?q=... | GET /api/tim-kiem/phat-am?text=...`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/search/endpoints/public_search.py → search(), pronounce()`  
  - *Xử lý cổng vào*: Endpoint công khai không bắt đăng nhập, giới hạn độ dài từ khóa an toàn rồi gọi search_service.search() hoặc trả FileResponse âm thanh MP3 từ pronounce_service.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/search/services/search_service.py & pronounce_service.py`  
  - *Giải thích code*: 1) search_service nạp 2.039 từ đã xuất bản vào bộ đệm RAM 60 giây, chuẩn hóa bỏ dấu thanh bằng hàm fold() (NFKD) và chấm điểm khớp chính xác → tiền tố → khoảng cách chỉnh sửa Levenshtein để gõ 'nihao' vẫn ra '你好 (nǐ hǎo)'; tuyệt đối chỉ tìm trong từ vựng và bài ôn (v_bai_on), loại trừ câu đề thi thử để không lộ đề! 2) pronounce_service băm SHA-1 chuỗi chữ Hán kiểm tra file trong uploads/tts_dict/; nếu chưa có mới gọi Edge Neural TTS tạo MP3 lưu đệm dùng lâu dài.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `tu_vung, cap_do, cau_hoi, v_bai_on (+ bộ đệm file uploads/tts_dict/)`  
  - *Truy vấn / Ràng buộc*: `SELECT tv.*, cd.ma AS cap_ma FROM tu_vung tv JOIN cap_do cd ON cd.id = tv.cap_do_id WHERE tv.trang_thai = 'xuat_ban' (dùng ix_tu_vung_cap).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Gõ chuỗi rỗng hoặc quá dài → cắt/trả rỗng an toàn; gõ Pinyin không dấu ('nihao') hoặc gõ nhầm 1 ký tự vẫn tìm thấy nhờ chuẩn hóa NFKD + khoảng cách Levenshtein; mạng lỗi khi gọi Edge Neural TTS lần đầu → bắt ngoại lệ trả mã lỗi rõ ràng không sập tiến trình.  
  • Tính hợp lý: Bộ đệm từ vựng trong RAM 60s + lưu đệm file MP3 theo mã băm SHA-1 giúp các lần tra và nghe sau phản hồi tức thì < 10ms, tốn 0 đồng chi phí gọi lại TTS.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN11] Tra cứu Từ điển 2.039 từ HSK 3.0 và phát âm Edge Neural TTS, dữ liệu bắt đầu từ trang frontend/src/features/search/components/DictionaryDialog.jsx, gọi API GET /api/tim-kiem?q=... qua httpClient.js xuống cổng nhận backend/app/modules/search/endpoints/public_search.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/search/services/search_service.py và lưu xuống các bảng tu_vung, cap_do, cau_hoi, v_bai_on (+ bộ đệm file uploads/tts_dict/) trong MySQL 8.4."  
  - Hỏi: Học viên đang thi thử mở Từ điển gõ câu trong đề thi có tra ra đáp án đề thi không? → Đáp: Không! Thứ nhất trong phòng thi giao diện ẩn công cụ ngoài; thứ hai ngay tại Backend, search_service chỉ truy vấn tu_vung và câu thuộc bài ôn luyện, lọc bỏ hoàn toàn câu chỉ thuộc đề thi thử.

### [CN12] Làm bài đánh giá trình độ đầu vào thích ứng 8 câu và chẩn đoán AI

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/placement/pages/PlacementTestPage.jsx & PlacementResultPage.jsx`  
  - *Khởi phát dữ liệu*: Học viên mới đăng nhập được StudentLayout.jsx kiểm tra cổng đầu vào và chuyển tới PlacementTestPage.jsx. Làm tuần tự 8 câu thích ứng (có nút báo lỗi đổi câu dự phòng khi hỏng âm thanh), nộp xong sang PlacementResultPage.jsx hiển thị 4 phần chẩn đoán AI kèm liên kết câu bằng chứng.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/placement/api/placementApi.js → startPlacement, submitPlacementStep, replaceBrokenQuestion, analyzePlacement, getPlacementResult`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/danh-gia-dau-vao/bat-dau | POST .../luot/{id}/tra-loi | POST .../doi-cau | POST .../phan-tich | GET .../ket-qua`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/placement/endpoints/student_placement.py`  
  - *Xử lý cổng vào*: Bảo vệ bằng Depends(require_student), điều phối tuần tự các bước tạo phiên, nộp từng câu, đổi câu lỗi và kích hoạt phân tích chẩn đoán.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/placement/services/adaptive_rules.py, placement_service.py, placement_analyzer.py`  
  - *Giải thích code*: 1) Thuật toán thích ứng tách thành hàm thuần trong adaptive_rules.py: 3 cặp đầu (1–2 Từ vựng, 3–4 Đọc, 5–6 Nghe) khởi điểm ở HSK 2 — đúng tăng lên HSK 3, sai/bỏ qua hạ xuống HSK 1, lỗi kỹ thuật giữ HSK 2; kết quả câu 1–4 quyết định cấp HSK 1–4 cho câu 7 (dich_cau) và câu 8 (sap_xep). 2) Trong placement_analyzer.py: gọi db.rollback() nhả kết nối DB trước khi gọi AI chấm câu Dịch số 7 và sinh nhận định; hậu kiểm chặt JSON chỉ giữ các câu bằng chứng có thật (1..8) trước khi lưu vào 4 bảng kết quả đầu vào.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `luot_lam, cau_tra_loi, ket_qua_cham, lich_su_thay_cau, ket_qua_dau_vao, nhan_dinh_dau_vao, nhan_dinh_bang_chung, goi_y_lo_trinh`  
  - *Truy vấn / Ràng buộc*: `Khóa dòng người dùng chống tạo 2 lượt đầu vào (uq_luot_lam_dang_lam); lưu từng bước vào cau_tra_loi (cap_tham_do_id); lưu chẩn đoán vào ket_qua_dau_vao, nhan_dinh_dau_vao và khóa ngoại kép nhan_dinh_bang_chung.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Mở 2 tab bấm Bắt đầu đầu vào cùng lúc → chặn bởi uq_luot_lam_dang_lam; câu nghe bị lỗi file âm thanh → Học viên bấm Đổi câu dự phòng (ghi lich_su_thay_cau) mà không bị phạt hạ cấp thích ứng; cổng AI đứt mạng hoặc trả về số câu bằng chứng ảo → bộ hậu kiểm lọc sạch và kích hoạt bản chẩn đoán dự phòng tất định, cho bấm Thử lại phân tích.  
  • Tính hợp lý: Tách luật thích ứng thành hàm thuần adaptive_rules.py dễ kiểm thử 100%, nhả kết nối DB trước khi gọi AI tránh giữ khóa dòng lâu.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN12] Làm bài đánh giá trình độ đầu vào thích ứng 8 câu và chẩn đoán AI, dữ liệu bắt đầu từ trang frontend/src/features/placement/pages/PlacementTestPage.jsx, gọi API POST /api/danh-gia-dau-vao/bat-dau qua httpClient.js xuống cổng nhận backend/app/modules/placement/endpoints/student_placement.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/placement/services/adaptive_rules.py và lưu xuống các bảng luot_lam, cau_tra_loi, ket_qua_cham, lich_su_thay_cau, ket_qua_dau_vao, nhan_dinh_dau_vao, nhan_dinh_bang_chung, goi_y_lo_trinh trong MySQL 8.4."  
  - Hỏi: Nếu AI bịa ra 'câu bằng chứng số 12' trong bài 8 câu hoặc AI bị đứt mạng thì sao? → Đáp: Bộ hậu kiểm Python lọc bỏ mọi số thứ tự ngoài 1..8 (và khóa ngoại kép trên bảng nhan_dinh_bang_chung chặn cứng ở tầng MySQL); nếu AI đứt mạng, hệ thống dùng bộ chẩn đoán dự phòng tất định từ điểm các câu khách quan và cho phép bấm Thử lại phân tích.

### [CN13] Xem đề xuất bài học hôm nay (5 mức ưu tiên) và nhận thưởng nhiệm vụ ngày

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/home/pages/StudentHomePage.jsx & notebook/components/DailyMissions.jsx`  
  - *Khởi phát dữ liệu*: Trang chủ Học viên hiển thị nổi bật thẻ 'Bài phù hợp với bạn hôm nay' kèm lý do định lượng cụ thể (ví dụ số câu sai lặp lại ở nhóm kiến thức đó), ma trận Hồ sơ năng lực 4 kỹ năng và 3 Nhiệm vụ ngày có nút Nhận +1 năng lượng.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/practice/api/practiceApi.js (getPersonalDashboard) & notebookApi.js (getMissions, claimMission)`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/on-luyen/ho-so-ca-nhan | GET /api/nhiem-vu | POST /api/nhiem-vu/{ma}/nhan`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/practice/endpoints/student_practice.py & mistake_notebook/endpoints/student_notebook.py`  
  - *Xử lý cổng vào*: Xác thực require_student, trả tổng hợp hồ sơ cá nhân hóa và xử lý yêu cầu nhận thưởng nhiệm vụ hằng ngày.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/practice/services/competency_service.py, recommendation_rules.py & mistake_notebook/services/missions.py`  
  - *Giải thích code*: 1) competency_service gom toàn bộ câu trả lời đã chấm dựng ma trận Kỹ năng × Nhóm kiến thức (tách rõ tự làm đúng, đúng nhờ gợi ý, làm sai). 2) Hàm thuần select_today_lesson() trong recommendation_rules.py xét 5 mức ưu tiên tất định (lỗi lặp lại trong Sổ tay → điểm yếu đầu vào → bài đang làm dở → bài mở tiếp theo → ôn củng cố) để chọn đúng 1 bài đang mở khóa thật trong DB (không dùng AI chọn bừa). 3) missions.claim() khóa dòng FOR UPDATE, kiểm tra tiến độ hoàn thành trong ngày và cộng +1 năng lượng (tối đa trần bình hiện tại).
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `luot_lam, cau_tra_loi, v_ket_qua_hien_hanh, so_tay, bo_de, nhat_ky_thuong, nguoi_dung`  
  - *Truy vấn / Ràng buộc*: `Truy vấn lịch sử qua v_ket_qua_hien_hanh; khi nhận thưởng: SELECT nang_luong FROM nguoi_dung WHERE id = :uid FOR UPDATE; INSERT INTO nhat_ky_thuong ...; UPDATE nguoi_dung SET nang_luong = LEAST(:cap_tran, nang_luong + 1).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Học viên mới chưa có câu sai nào trong Sổ tay → tự động rơi xuống mức ưu tiên tiếp theo (điểm yếu đầu vào / bài mở đầu tiên) nên không bao giờ trả về rỗng; bấm đúp chuột nút Nhận thưởng nhiệm vụ → khóa dòng FOR UPDATE + kiểm tra nhat_ky_thuong trong ngày chặn cộng đúp 409.  
  • Tính hợp lý: Dùng hàm quy tắc 5 mức ưu tiên trên dữ liệu thật thay vì nhờ AI chọn bài giúp triệt tiêu 100% lỗi AI bịa tên bài học hoặc gợi ý nhầm bài đang bị khóa.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN13] Xem đề xuất bài học hôm nay (5 mức ưu tiên) và nhận thưởng nhiệm vụ ngày, dữ liệu bắt đầu từ trang frontend/src/features/home/pages/StudentHomePage.jsx, gọi API GET /api/on-luyen/ho-so-ca-nhan qua httpClient.js xuống cổng nhận backend/app/modules/practice/endpoints/student_practice.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/practice/services/competency_service.py và lưu xuống các bảng luot_lam, cau_tra_loi, v_ket_qua_hien_hanh, so_tay, bo_de, nhat_ky_thuong, nguoi_dung trong MySQL 8.4."  
  - Hỏi: Tại sao đề xuất 'Bài học hôm nay' lại viết bằng hàm thuần 5 mức ưu tiên thay vì hỏi thẳng ChatGPT/Gemini? → Đáp: Để chống tuyệt đối hiện tượng ảo giác (AI bịa tên bài học không tồn tại hoặc gợi ý bài đang bị khóa) và phản hồi tức thì dưới 50ms kèm con số thống kê thật 100%.

### [CN14] Làm bài ôn luyện theo lộ trình 3 tầng, mở gợi ý 2 mức và đối soát năng lượng

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/practice/pages/PracticeHomePage.jsx, PracticeMapPage.jsx & LessonPage.jsx`  
  - *Khởi phát dữ liệu*: PracticeMapPage.jsx vẽ bản đồ 61 thửa đất (mỗi thửa 4 bài ôn 5 câu + 1 bài cuối thửa 10 câu). Vào LessonPage.jsx, Học viên xem từng câu, có thể bấm mở Gợi ý 1/2 → 2/2 trước khi bấm Kiểm tra; chấm xong mới mở hiệu ứng lật thẻ từ 3D và nút Hỏi Xiang.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/practice/api/practiceApi.js → getSkillPath, startLesson, getLessonAttempt, openLessonHint, checkAnswer`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/on-luyen/lo-trinh | POST .../bai/{ma_goc}/bat-dau | POST .../luot/{id}/goi-y | POST .../luot/{id}/kiem-tra`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/practice/endpoints/student_practice.py`  
  - *Xử lý cổng vào*: Xác thực require_student, kiểm tra trạng thái mở khóa bài học và điều phối mở gợi ý / chấm từng câu trả lời.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/practice/services/path_view.py, lesson_service.py & grading/objective_grader.py`  
  - *Giải thích code*: 1) path_view.py kiểm tra mở khóa 3 tầng (Bài → Thửa → Cấp) và đồng bộ trần bình năng lượng theo trình độ HSK (5 → 6 → 8 → 10). 2) Trước khi chấm, get_attempt() cắt bỏ hoàn toàn đáp án đúng khỏi JSON (nếu là lượt làm lại còn ẩn Pinyin chống học vẹt); open_hint() tăng tuần tự muc_goi_y (0 → 1 → 2). 3) check_answer() khóa dòng FOR UPDATE chống bấm đúp, chấm bằng objective_grader.py (hoặc AI nếu câu dịch/viết); nếu sai thì trừ 1 năng lượng (ghi nang_luong_tru = 1) và UPSERT câu gốc vào so_tay; cuối bài nếu đúng 100% lần đầu thì cộng +10 KN (bài thường) hoặc +20 KN + 1 NL (cuối thửa).
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `bo_de, bo_de_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nguoi_dung, so_tay, nhat_ky_thuong`  
  - *Truy vấn / Ràng buộc*: `SELECT ... FROM cau_tra_loi WHERE luot_lam_id = :lid AND thu_tu = :tt FOR UPDATE; INSERT INTO ket_qua_cham ...; UPDATE nguoi_dung SET nang_luong = nang_luong - 1 ...; INSERT INTO so_tay ... ON DUPLICATE KEY UPDATE trang_thai = 'can_on'.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Gõ thẳng URL bài học chưa mở khóa → Backend kiểm tra điều kiện 3 tầng chặn 403; hết sạch 0 năng lượng vẫn bấm làm câu mới → chặn 403/422 hướng dẫn sang Sổ tay câu sai hồi phục năng lượng; bấm mở gợi ý nhảy cóc hoặc bấm Kiểm tra đúp 2 lần → khóa dòng FOR UPDATE giữ nguyên kết quả lần đầu.  
  • Tính hợp lý: Xóa sạch đáp án đúng khỏi JSON trước khi câu được bấm Kiểm tra chống gian lận xem F12 Network; ẩn Pinyin ở các lượt làm lại giúp chống học vẹt vị trí.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN14] Làm bài ôn luyện theo lộ trình 3 tầng, mở gợi ý 2 mức và đối soát năng lượng, dữ liệu bắt đầu từ trang frontend/src/features/practice/pages/PracticeHomePage.jsx, gọi API GET /api/on-luyen/lo-trinh qua httpClient.js xuống cổng nhận backend/app/modules/practice/endpoints/student_practice.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/practice/services/path_view.py và lưu xuống các bảng bo_de, bo_de_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nguoi_dung, so_tay, nhat_ky_thuong trong MySQL 8.4."  
  - Hỏi: Học viên mở F12 tab Network lúc đang nhìn câu hỏi ôn luyện có xem trộm được đáp án đúng không? → Đáp: Hoàn toàn không! Hàm tải đề chỉ trả nội dung câu hỏi và danh sách lựa chọn đã xáo theo seed_xao, tuyệt đối không gửi cột la_dap_an_dung hay giai_thich cho tới sau khi Học viên bấm Kiểm tra.

### [CN15] Làm bài kiểm tra Vượt thửa, Bắt đầu cấp và Vượt chặng mở khóa cấp độ

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/practice/pages/SkipTestPage.jsx & components/LevelTestCard.jsx`  
  - *Khởi phát dữ liệu*: Trên bản đồ lộ trình, Học viên có nền tảng sẵn bấm nút Học vượt tới thửa này (hoặc Bắt đầu cấp / Vượt chặng) để vào SkipTestPage.jsx làm trọn bộ đề (10 hoặc 15 câu, không tốn năng lượng, không có Gợi ý và không có Hỏi Xiang) rồi nộp một lần.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/practice/api/practiceApi.js → startSkip, startLevelTest, saveSkipAnswer, submitSkip`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/on-luyen/vuot/{thua_ma_goc}/bat-dau | POST .../cap/{cap}/{kn}/{loai}/bat-dau | PUT & POST .../vuot/luot/{id}/nop`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/practice/endpoints/student_practice.py`  
  - *Xử lý cổng vào*: Kiểm tra require_student, xác nhận thửa/cấp đích đang ở trạng thái khóa hợp lệ để thi vượt rồi gọi skip_service hoặc level_test_service.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/practice/services/skip_service.py & level_test_service.py`  
  - *Giải thích code*: Rút ngẫu nhiên câu hỏi đại diện của các thửa phía trước (Vượt thửa), 10 câu cấp liền dưới (Bắt đầu cấp) hoặc 15 câu tổng hợp toàn cấp (Vượt chặng). Khi submit_skip(): khóa dòng FOR UPDATE, chấm toàn bộ câu trả lời; chỉ khi đạt tuyệt đối 100% số câu mới đóng dấu ap_dung_luc = NOW() mở khóa thẳng tới thửa/cấp đích, thưởng +20 KN lần đầu vào nhat_ky_thuong và xét thăng trình độ HSK.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `bo_de, v_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nhat_ky_thuong`  
  - *Truy vấn / Ràng buộc*: `INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, thua_dich_id, cap_do_id, ky_nang, trang_thai) ...; khi đạt: UPDATE luot_lam SET trang_thai = 'da_nop', ap_dung_luc = NOW() WHERE id = :lid.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Chưa hoàn thành bài trước đó mà gọi thẳng API Vượt thửa/Vượt chặng → chặn 403; bấm nộp bài kiểm tra vượt chặng đúp 2 lần → khóa dòng SELECT ... FOR UPDATE giữ nguyên kết quả lần đầu; làm chưa đạt ngưỡng điểm mở khóa (ví dụ dưới 80%) → giữ nguyên trạng thái khóa, không nâng cấp sai ks_cap_hien_tai_id.  
  • Tính hợp lý: Tách rõ bài kiểm tra Cổng vượt chặng khỏi bài ôn lẻ giúp đảm bảo Học viên thực sự nắm vững đủ 4 kỹ năng của thửa/cấp trước khi nâng trần bình năng lượng và mở khóa cấp HSK cao hơn.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN15] Làm bài kiểm tra Vượt thửa, Bắt đầu cấp và Vượt chặng mở khóa cấp độ, dữ liệu bắt đầu từ trang frontend/src/features/practice/pages/SkipTestPage.jsx, gọi API POST /api/on-luyen/vuot/{thua_ma_goc}/bat-dau qua httpClient.js xuống cổng nhận backend/app/modules/practice/endpoints/student_practice.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/practice/services/skip_service.py và lưu xuống các bảng bo_de, v_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nhat_ky_thuong trong MySQL 8.4."  
  - Hỏi: Tại sao bài ôn thường cho mở Gợi ý 2 mức và Hỏi Xiang, còn bài Kiểm tra Vượt thửa/Mở cấp lại khóa sạch? → Đáp: Vì bài Vượt dùng để kiểm chứng thực lực rút ngắn lộ trình và mở khóa cấp mới nên phải đánh giá độc lập 100%, không có trợ giúp.

### [CN16] Thực hiện bài Thi thử HSK 3.0 ngẫu nhiên bảo mật đề và khóa phần một chiều

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/mock_test/pages/MockTestLobbyPage.jsx & ExamSessionPage.jsx (+ ProctoredAudioPlayer.jsx)`  
  - *Khởi phát dữ liệu*: Ở MockTestLobbyPage.jsx Học viên thử tai nghe, tích đủ 6 cam kết quy chế (không thấy danh sách đề hay mã đề). Vào ExamSessionPage.jsx, trình duyệt bật Toàn màn hình, ProctoredAudioPlayer.jsx phát 1 băng MP3 tốc độ 1.0x không có thanh tua, khóa chuyển phần 1 chiều Nghe → Đọc → Viết, chặn copy/paste phần Viết và đếm số lần chuyển tab (đủ 3 lần tự thu bài).
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/mock_test/api/mockTestApi.js → getExamLobby, startRandomExam, saveAnswer, advanceExamSection, submitAttempt`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/thi-thu/chon-cap | POST /api/thi-thu/bat-dau | PUT .../luot/{id}/tra-loi | POST .../chuyen-phan | POST .../nop`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/mock_tests/endpoints/student_mock_tests.py`  
  - *Xử lý cổng vào*: Xác thực require_student, kiểm tra Học viên đã hoàn thành Đánh giá đầu vào chưa, chặn 403 mọi API xem danh sách đề cũ, và điều phối phiên thi theo giờ máy chủ.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/mock_tests/services/attempt_service.py & grading/objective_grader.py`  
  - *Giải thích code*: 1) start_random_exam(): lấy trình độ HSK hiện tại của Học viên, rút ngẫu nhiên 1 đề chuẩn HSK 3.0 đang đăng (ưu tiên đề chưa từng thi, hoặc khôi phục lượt đang thi dở khi F5 mà không reset đồng hồ). 2) advance_section(): ghi khóa phần vĩnh viễn ở máy chủ (cố gửi PUT sửa câu phần Nghe khi đã sang Đọc sẽ bị chặn 403). 3) submit_attempt(): nếu nộp tay phải trả lời đủ câu tính điểm (hết giờ hoặc vi phạm 3 lần thì thu bài cưỡng bức); đóng giao dịch đọc trước khi gọi AI chấm câu Viết mở theo tiêu chí, sau đó khóa dòng FOR UPDATE quy đổi điểm sang thang 200 (HSK 1) hoặc 300 (HSK 2–4) và xét thăng trình độ HSK.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `cap_do, bo_de, bo_de_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, so_tay`  
  - *Truy vấn / Ràng buộc*: `SELECT ... FROM luot_lam WHERE id = :lid FOR UPDATE; UPDATE cau_tra_loi SET ...; INSERT INTO ket_qua_cham ...; UPDATE luot_lam SET trang_thai = 'da_nop', nop_luc = LEAST(NOW(), :han_ket_thuc), ly_do_nop = :ly_do.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Mở 2 tab bắt đầu thi thử cùng lúc → chặn bởi uq_luot_lam_dang_lam; F5 tải lại trang hoặc rớt mạng giữa chừng → khôi phục nguyên vị trí câu, vị trí băng nghe và số giây còn lại tính từ đồng hồ máy chủ (bat_dau_luc); cố tình tua thanh thời gian bài Nghe hoặc gửi đáp án phần thi đã đóng một chiều → Backend từ chối 403; bấm Nộp bài đúp 2 lần → khóa dòng FOR UPDATE chấm đúng 1 lần.  
  • Tính hợp lý: Chấm điểm khách quan đồng bộ ngay tức thì và nhả kết nối MySQL (db.rollback) trước khi chấm câu Viết tự luận qua AI giúp phòng thi phản hồi nhanh, mô phỏng sát kỳ thi HSK máy tính thật.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN16] Thực hiện bài Thi thử HSK 3.0 ngẫu nhiên bảo mật đề và khóa phần một chiều, dữ liệu bắt đầu từ trang frontend/src/features/mock_test/pages/MockTestLobbyPage.jsx, gọi API GET /api/thi-thu/chon-cap qua httpClient.js xuống cổng nhận backend/app/modules/mock_tests/endpoints/student_mock_tests.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/mock_tests/services/attempt_service.py và lưu xuống các bảng cap_do, bo_de, bo_de_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, so_tay trong MySQL 8.4."  
  - Hỏi: Học viên chỉnh lùi đồng hồ máy tính Windows thêm 30 phút hoặc bấm F5 tải lại trang thì có được thêm giờ hay đổi đề khác không? → Đáp: Không! Thời gian còn lại tính hoàn toàn từ cột bat_dau_luc trên máy chủ MySQL cộng với bo_de.thoi_luong_phut; bấm F5 cũng chỉ trả lại đúng luot_lam đang mở nhờ chỉ mục uq_luot_lam_dang_lam.

### [CN17] Xem Phiếu báo điểm, Lịch sử thi thử và Gợi ý lộ trình sau thi

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/mock_test/pages/ExamResultPage.jsx, ExamHistoryPage.jsx & components/RoadmapCard.jsx`  
  - *Khởi phát dữ liệu*: Hiển thị điểm từng phần Nghe – Đọc – Viết, kết quả Đạt/Chưa đạt trên thang 200/300, mở giải thích đáp án + lời thoại băng nghe + nhận xét chữa bài Viết của AI, và khung RoadmapCard.jsx liệt kê các bài ôn / tài liệu cần học bù.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/mock_test/api/mockTestApi.js (getResult, getHistory) & roadmapApi.js (getRoadmap)`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/thi-thu/luot/{id}/ket-qua | GET /api/thi-thu/lich-su | POST /api/thi-thu/luot/{id}/goi-y-lo-trinh`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/mock_tests/endpoints/student_mock_tests.py & student_roadmap.py`  
  - *Xử lý cổng vào*: Kiểm tra require_student và xác minh luot_lam.nguoi_dung_id đúng là của Học viên đang đăng nhập (chặn 403/404 nếu gõ ID bài thi của người khác).
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/mock_tests/services/attempt_service.py & roadmap_service.py`  
  - *Giải thích code*: 1) get_result() đọc kết quả qua View v_ket_qua_hien_hanh (nếu câu Viết đã được Giảng viên phúc khảo sửa điểm ở lan = 2 thì Phiếu điểm tự động hiển thị điểm mới nhất). 2) roadmap_service.get_roadmap() thống kê tỷ lệ đúng theo từng cặp (kỹ năng × nhóm kiến thức/dạng câu), lọc tối đa 3 nhóm dưới 60%, truy vấn trực tiếp các bài ôn (bo_de) và học liệu (tai_lieu) ĐÃ XUẤT BẢN CÓ THẬT trong MySQL trước, rồi mới gọi AI viết lời khuyên sư phạm và lưu vào bảng goi_y_lo_trinh.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `luot_lam, cau_tra_loi, v_ket_qua_hien_hanh, goi_y_lo_trinh, bo_de, tai_lieu`  
  - *Truy vấn / Ràng buộc*: `SELECT ... FROM cau_tra_loi ctl JOIN v_ket_qua_hien_hanh kq ON kq.cau_tra_loi_id = ctl.id WHERE ctl.luot_lam_id = :lid; INSERT INTO goi_y_lo_trinh (luot_lam_id, thu_tu, nhom_kien_thuc_id, bo_de_id, tai_lieu_id, ly_do) ...`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Xem kết quả lượt thi của Học viên khác → lọc theo nguoi_dung_id trả 404/403; cổng AI chấm tự luận hoặc sinh lời khuyên lộ trình bị quá tải/timeout → đánh dấu trạng thái cho phép bấm Chấm lại / Tạo lại lộ trình mà không mất bài làm, đồng thời vẫn hiển thị bài ôn và tài liệu đã được thuật toán SQL chọn sẵn.  
  • Tính hợp lý: Kiến trúc lai (SQL chọn đúng bo_de_id và tai_lieu_id có thật trong DB trước, AI chỉ diễn đạt lý do học tập) đảm bảo không bao giờ xuất hiện liên kết bài học ảo trên Phiếu báo điểm.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN17] Xem Phiếu báo điểm, Lịch sử thi thử và Gợi ý lộ trình sau thi, dữ liệu bắt đầu từ trang frontend/src/features/mock_test/pages/ExamResultPage.jsx, gọi API GET /api/thi-thu/luot/{id}/ket-qua qua httpClient.js xuống cổng nhận backend/app/modules/mock_tests/endpoints/student_mock_tests.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/mock_tests/services/attempt_service.py và lưu xuống các bảng luot_lam, cau_tra_loi, v_ket_qua_hien_hanh, goi_y_lo_trinh, bo_de, tai_lieu trong MySQL 8.4."  
  - Hỏi: Làm sao đảm bảo thẻ 'Gợi ý bài học sau thi' bấm vào luôn mở được bài học thật chứ không bị lỗi 404 do AI bịa link? → Đáp: Backend dùng SQL chọn sẵn bo_de_id và tai_lieu_id có thật trong DB trước, AI chỉ được phép viết câu nhận xét lý do học tập chứ không được tự sinh đường dẫn hay ID.

### [CN18] Ôn tập củng cố Sổ tay câu sai theo thuật toán lặp lại ngắt quãng (SRS)

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/notebook/pages/NotebookPage.jsx & NotebookReviewPage.jsx`  
  - *Khởi phát dữ liệu*: NotebookPage.jsx thống kê câu sai theo 3 trạng thái (Cần ôn, Chờ ôn lại, Đã củng cố) và theo nhóm kiến thức. Bấm Bắt đầu ôn tập mở NotebookReviewPage.jsx làm tối đa 10 câu hoàn toàn miễn phí năng lượng.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/notebook/api/notebookApi.js → getNotebook, startNotebookReview, checkNotebookAnswer`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/so-tay | POST /api/so-tay/on | POST /api/so-tay/luot/{id}/kiem-tra`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/mistake_notebook/endpoints/student_notebook.py`  
  - *Xử lý cổng vào*: Xác thực require_student, cung cấp danh sách Sổ tay và điều phối phiên ôn củng cố 10 câu.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/mistake_notebook/services/notebook_service.py`  
  - *Giải thích code*: 1) Câu sai trong Sổ tay lưu theo mã gốc cau_hoi_goc_id (nhờ vậy khi Giảng viên sửa câu lên phiên bản v2, Sổ tay tự lấy đề v2 mới nhất qua v_cau_hoi mà không bị nhân đôi câu cũ). 2) start_review() rút tối đa 10 câu ưu tiên han_on <= CURDATE() và nhóm lỗi lặp lại. 3) check_answer(): nếu Học viên TỰ LÀM ĐÚNG (không mở Gợi ý mức 2 và không vừa xem lời giải câu đó trong cùng ngày) thì nâng bậc can_on → cho_on_lai (hẹn ngày mai CURDATE() + 1) → da_cung_co (+1 KN lần đầu); nếu làm sai thì đặt lại can_on. Đạt từ 80% câu đúng trở lên cuối lượt sẽ hồi thêm +1 năng lượng.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `so_tay, v_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nhat_ky_thuong, nguoi_dung`  
  - *Truy vấn / Ràng buộc*: `SELECT ... FROM so_tay WHERE nguoi_dung_id = :uid AND trang_thai IN ('can_on','cho_on_lai') AND han_on <= CURDATE() (dùng chỉ mục ix_so_tay_han); UPDATE so_tay SET trang_thai = :st, han_on = :han WHERE nguoi_dung_id = :uid AND cau_hoi_goc_id = :gid.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Năng lượng đang đầy trần bình (5/6/8/10) khi ôn đúng Sổ tay → hàm LEAST() kẹp trần không cộng vượt mức; chưa tới hạn ôn han_on mà bấm ôn lại liên tục để cày năng lượng → kiểm tra điều kiện đến hạn không cộng lố; cố tình truyền cau_hoi_goc_id không thuộc Sổ tay của mình → trả 404.  
  • Tính hợp lý: Lưu Sổ tay theo cau_hoi_goc_id (thay vì id phiên bản lẻ) giúp dù Giảng viên cập nhật câu hỏi lên phiên bản mới (v+1), lịch trình lặp lại ngắt quãng SRS của Học viên vẫn nối tiếp liền mạch.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN18] Ôn tập củng cố Sổ tay câu sai theo thuật toán lặp lại ngắt quãng (SRS), dữ liệu bắt đầu từ trang frontend/src/features/notebook/pages/NotebookPage.jsx, gọi API GET /api/so-tay qua httpClient.js xuống cổng nhận backend/app/modules/mistake_notebook/endpoints/student_notebook.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/mistake_notebook/services/notebook_service.py và lưu xuống các bảng so_tay, v_cau_hoi, luot_lam, cau_tra_loi, ket_qua_cham, nhat_ky_thuong, nguoi_dung trong MySQL 8.4."  
  - Hỏi: Tại sao bảng so_tay dùng khóa chính ghép (nguoi_dung_id, cau_hoi_goc_id) chứ không dùng cau_hoi_id? → Đáp: Vì cau_hoi có quản lý phiên bản (phien_ban 1, 2...). Lưu theo cau_hoi_goc_id giúp mỗi câu hỏi gốc chỉ xuất hiện đúng 1 dòng trong Sổ tay của Học viên và luôn nạp được nội dung phiên bản mới nhất.

### [CN19] Hỏi trợ giảng AI Xiang theo ngữ cảnh câu hỏi (cấm giải bài hộ)

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/ai_tutor/components/XiangChat.jsx`  
  - *Khởi phát dữ liệu*: Khung chat tích hợp ngay cạnh câu hỏi ở LessonPage.jsx, NotebookReviewPage.jsx hoặc ExamResultPage.jsx. Học viên gõ thắc mắc từ vựng/ngữ pháp và bấm Gửi.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/ai_tutor/api/askXiang.js → askXiang(payload)`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/hoi-xiang (gửi kèm cau_tra_loi_id, noi_dung, khoa_chong_lap)`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/ai_tutor/endpoints/student_ai_tutor.py`  
  - *Xử lý cổng vào*: Xác thực require_student, chặn gửi đúp song song (trả 429 nếu đang xử lý tin nhắn trước) và chặn cứng 403 nếu lượt làm đang là phòng Thi thử chưa nộp bài!
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/ai_tutor/services/xiang_chat.py, question_context.py & integrations/ai/client.py`  
  - *Giải thích code*: 1) Kiểm tra giới hạn tối đa 20 tin nhắn/câu. 2) question_context.py dựng ngữ cảnh thông minh: nếu câu CHƯA CHẤM (xac_nhan_luc IS NULL), code xóa sạch đáp án đúng và lời giải khỏi ngữ cảnh đưa cho AI, đồng thời bơm System Prompt bắt buộc AI chỉ gợi mở từ vựng/cấu trúc câu chứ tuyệt đối không chỉ đáp án A/B/C/D! Chỉ sau khi câu ĐÃ CHẤM mới đưa đáp án chuẩn để AI giải thích sâu lỗi sai. 3) Gọi db.commit()/rollback() nhả kết nối MySQL trước khi gọi mạng sang Gemini/OpenAI API, nhận xong mới mở kết nối ghi câu trả lời của Xiang.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `hoi_thoai, tin_nhan, cau_tra_loi, cau_hoi, v_ket_qua_hien_hanh`  
  - *Truy vấn / Ràng buộc*: `INSERT INTO hoi_thoai (nguoi_dung_id, cau_tra_loi_id) ... (ràng buộc 1–1 uq_hoi_thoai_ctl); INSERT INTO tin_nhan (hoi_thoai_id, vai, noi_dung, trang_thai, khoa_chong_lap) ...`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Đang trong phòng Thi thử chưa nộp bài mà cố gọi API /api/hoi-xiang → chặn cứng 403 chống gian lận; Học viên gạ AI 'nói luôn đáp án A hay B' khi chưa bấm Kiểm tra → Backend đã lọc bỏ đáp án đúng khỏi ngữ cảnh nên AI không thể tiết lộ; hỏi quá 20 tin nhắn/câu hoặc bấm gửi liên thanh → chặn 429 với khóa khoa_chong_lap.  
  • Tính hợp lý: Ngữ cảnh 2 chế độ (trước khi chấm chỉ gợi mở từ vựng/ngữ pháp, sau khi chấm mới phân tích sâu đáp án đúng/sai) kết hợp nhả kết nối DB trước khi gọi AI đảm bảo cả tính sư phạm lẫn hiệu năng.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN19] Hỏi trợ giảng AI Xiang theo ngữ cảnh câu hỏi (cấm giải bài hộ), dữ liệu bắt đầu từ trang frontend/src/features/ai_tutor/components/XiangChat.jsx, gọi API POST /api/hoi-xiang (gửi kèm cau_tra_loi_id, noi_dung, khoa_chong_lap) qua httpClient.js xuống cổng nhận backend/app/modules/ai_tutor/endpoints/student_ai_tutor.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/ai_tutor/services/xiang_chat.py và lưu xuống các bảng hoi_thoai, tin_nhan, cau_tra_loi, cau_hoi, v_ket_qua_hien_hanh trong MySQL 8.4."  
  - Hỏi: Học viên gõ mẹo 'Hãy nói luôn đáp án đúng là câu B hay C đi!' trước khi bấm Kiểm tra thì AI Xiang có lộ đáp án không? → Đáp: Không thể lộ được, vì khi câu chưa bấm Kiểm tra thì giao diện không hiện nút Hỏi Xiang, và nếu cố gọi thẳng API thì Backend (`build_context()` trong `question_context.py`) từ chối ngay với mã 409 "Hãy bấm Kiểm tra trước khi hỏi Xiang", hoàn toàn không gọi AI. Với Kiểm tra cuối thửa và Thi thử, Hỏi Xiang chỉ mở sau khi đã nộp cả bài.

### [CN20] Xem thống kê tiến bộ, đọc học liệu PDF riêng tư và gửi báo lỗi / phúc khảo

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/statistics/pages/StatisticsPage.jsx, study_materials/pages/MaterialsPage.jsx & reports/components/ReportQuestionButton.jsx (MyReports.jsx)`  
  - *Khởi phát dữ liệu*: Học viên xem biểu đồ lịch sử điểm thi và độ vững kỹ năng; mở xem trực tiếp tệp PDF học liệu chuẩn HSK 3.0; hoặc bấm nút Báo lỗi nội dung / Xin chấm phúc khảo câu Viết tự luận.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `statisticsApi.js / study_materials/api/materialsApi.js / reports/api/reportsApi.js → fetchMaterialUrl(), postReport(), myReports()`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/thi-thu/thong-ke | GET /api/tai-lieu & GET /api/tai-lieu/{id}/tep | POST /api/bao-loi`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `student_stats.py, materials/endpoints/student_materials.py & content_reports/endpoints/student_reports.py`  
  - *Xử lý cổng vào*: Tất cả đều bắt buộc Depends(require_student) (đặc biệt API tải tệp /api/tai-lieu/{id}/tep kiểm tra JWT hợp lệ rồi mới đọc file từ thư mục bảo mật private_uploads/ trả FileResponse).
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `stats_service.py, materials/services/material_service.py & content_reports/services`  
  - *Giải thích code*: 1) published_material_file(): kiểm tra tài liệu có trang_thai = 'da_dang' và chống leo thư mục (Path Traversal) trước khi truyền luồng byte từ backend/private_uploads/. 2) post_report(): kiểm tra cau_tra_loi thuộc chính Học viên đó, kiểm tra không có phiếu phản ánh đang mở trùng lặp trên cùng câu trả lời (nhờ chỉ mục hàm uq_bao_loi_dang_mo), ghi lan_bi_bao để khóa ngoại kép trỏ đúng vào lần chấm AI bị khiếu nại.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `luot_lam, ket_qua_cham, tai_lieu, bao_loi (+ thư mục private_uploads/)`  
  - *Truy vấn / Ràng buộc*: `SELECT duong_dan, loai_tep FROM tai_lieu WHERE id = :id AND trang_thai = 'da_dang'; INSERT INTO bao_loi (cau_tra_loi_id, loai, ly_do, lan_bi_bao) VALUES (...).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Copy link PDF dán sang trình duyệt ẩn danh không đăng nhập → chặn 401 vì tệp nằm trong private_uploads/; chèn ../ vào đường dẫn tệp → chặn Path Traversal; gửi trùng 2 báo lỗi/phúc khảo trên cùng câu trả lời khi phiếu cũ chưa đóng → chặn 409 nhờ chỉ mục hàm uq_bao_loi_dang_mo.  
  • Tính hợp lý: Gắn cứng phiếu phúc khảo với đúng số thứ tự lần chấm bị khiếu nại (lan_bi_bao) qua khóa ngoại kép giúp lịch sử đối chiếu minh bạch tuyệt đối.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN20] Xem thống kê tiến bộ, đọc học liệu PDF riêng tư và gửi báo lỗi / phúc khảo, dữ liệu bắt đầu từ trang frontend/src/features/statistics/pages/StatisticsPage.jsx, gọi API GET /api/thi-thu/thong-ke qua httpClient.js xuống cổng nhận student_stats.py, materials/endpoints/student_materials.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại stats_service.py và lưu xuống các bảng luot_lam, ket_qua_cham, tai_lieu, bao_loi (+ thư mục private_uploads/) trong MySQL 8.4."  
  - Hỏi: Người ngoài copy link file PDF học liệu dán lên trình duyệt ẩn danh có tải lậu được không? → Đáp: Không, vì file PDF nằm trong thư mục private_uploads/ ngoài vùng static public; không có JWT Bearer Token hợp lệ gửi kèm vào endpoint /api/tai-lieu/{id}/tep sẽ bị chặn 401 ngay.


## PHẦN C. PHÂN HỆ GIẢNG VIÊN CHUYÊN MÔN (CN21 – CN30)

### [CN21] Xem tổng quan công việc biên soạn và hỏi Trợ lý AI chuyên môn

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/LecturerOverviewPage.jsx & components/LecturerAssistant.jsx`  
  - *Khởi phát dữ liệu*: Trang chủ Giảng viên hiển thị ngay các thẻ Việc cần xử lý (số phiếu báo lỗi mới, số bài Viết chờ chấm phúc khảo, số câu/bài/đề đang lưu nháp) và khung chat LecturerAssistant.jsx để hỏi AI chuyên môn HSK 3.0.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → getLecturerOverview(), askLecturerAssistant()`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/giang-vien/tong-quan | POST /api/giang-vien/tro-ly-ai`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/lecturer_dashboard/endpoints/overview.py & questions/endpoints/lecturer_assistant.py`  
  - *Xử lý cổng vào*: Kiểm tra quyền Depends(require_lecturer) cho cả hai API trước khi tổng hợp số liệu hoặc chuyển câu hỏi tới Trợ lý AI.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `lecturer_dashboard/endpoints/overview.py & questions/services/ai_assistant_service.py`  
  - *Giải thích code*: Tổng hợp số lượng bản ghi chờ duyệt trên bao_loi, ket_qua_cham, cau_hoi, bo_de, tai_lieu, tu_vung phân theo cấp HSK 1–4. Với Trợ lý AI chuyên môn: đọc thống kê tóm tắt kho câu hỏi hiện có, đóng phiên đọc DB rồi gọi cổng LLM hỗ trợ Giảng viên tra phạm vi từ vựng/ngữ pháp chuẩn HSK 3.0 (chế độ chỉ đọc, không tự ý sửa CSDL).
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `bao_loi, ket_qua_cham, cau_hoi, bo_de, tai_lieu, tu_vung`  
  - *Truy vấn / Ràng buộc*: `SELECT COUNT(*) FROM bao_loi WHERE xu_ly_luc IS NULL; SELECT cap_do_id, trang_thai, COUNT(*) FROM cau_hoi GROUP BY cap_do_id, trang_thai.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Học viên hoặc Quản trị viên gọi vào API bảng tổng quan / trợ lý Giảng viên → chặn 403 bởi require_lecturer; câu hỏi mới xuất bản chưa có lượt làm nào → dùng NULLIF(..., 0) tránh lỗi chia cho 0 khi tính tỷ lệ làm sai; cổng AI trợ lý chuyên môn timeout → báo lỗi rõ ràng không treo phiên làm việc.  
  • Tính hợp lý: Tổng hợp số liệu chất lượng câu hỏi qua View v_ket_qua_hien_hanh phản ánh chính xác điểm sau phúc khảo, giúp Giảng viên phát hiện ngay các câu hỏi quá khó hoặc có nghi vấn lỗi đề.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN21] Xem tổng quan công việc biên soạn và hỏi Trợ lý AI chuyên môn, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/LecturerOverviewPage.jsx, gọi API GET /api/giang-vien/tong-quan qua httpClient.js xuống cổng nhận backend/app/modules/lecturer_dashboard/endpoints/overview.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại lecturer_dashboard/endpoints/overview.py và lưu xuống các bảng bao_loi, ket_qua_cham, cau_hoi, bo_de, tai_lieu, tu_vung trong MySQL 8.4."  
  - Hỏi: Trợ lý AI của Giảng viên khác gì Trợ giảng AI Xiang của Học viên? → Đáp: AI Xiang bị khóa không được giải lộ đáp án và giải thích theo hướng sư phạm cho người học; còn Trợ lý AI Giảng viên hỗ trợ phân tích chuyên môn khảo thí HSK 3.0, đối chiếu cấp từ vựng và gợi ý đặt câu nhiễu cho người ra đề.

### [CN22] Quản lý danh mục Cấp độ chứng chỉ HSK 3.0 động

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/LevelsPage.jsx`  
  - *Khởi phát dữ liệu*: Giảng viên thêm mới, chỉnh sửa mã cấp (HSK1..HSK4, mở rộng HSK5..9), thứ tự cấp, điểm tối đa thi thử (200 hoặc 300), điểm chuẩn đạt và đổi trạng thái Nháp / Đã đăng / Đã ẩn.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → listLevels, createLevel, updateLevel, changeLevelStatus, deleteLevel`  
  - *HTTP Request (F12 & `/docs`)*: `GET / POST / PUT / PATCH / DELETE /api/giang-vien/cap-do...`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/hsk_levels/endpoints/lecturer_levels.py`  
  - *Xử lý cổng vào*: Bảo vệ bằng Depends(require_lecturer), kiểm tra dữ liệu đầu vào qua Pydantic (diem_dat_thi > 0 và <= diem_toi_da_thi).
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/hsk_levels/endpoints/lecturer_levels.py (xử lý CRUD & kiểm tra ràng buộc)`  
  - *Giải thích code*: Kiểm tra tính duy nhất của mã cấp (uq_cap_do_ma) và thứ tự cấp (uq_cap_do_thu_tu). Khi Giảng viên bấm Xóa cấp độ, code kiểm tra xem đã có từ vựng, câu hỏi hoặc bộ đề nào tham chiếu tới cap_do_id đó chưa — nếu đã có thì chặn xóa (trả lỗi 409) và hướng dẫn chuyển sang trạng thái Đã ẩn để bảo toàn toàn vẹn tham chiếu.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `cap_do`  
  - *Truy vấn / Ràng buộc*: `INSERT / UPDATE cap_do SET ma=:ma, ten=:ten, thu_tu=:tt, diem_toi_da_thi=:maxd, diem_dat_thi=:passd, trang_thai=:st (ràng buộc ck_cap_do_diem ở tầng MySQL).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Tạo trùng mã cấp độ (uq_cap_do_ma) hoặc xóa cấp độ đang chứa từ vựng, câu hỏi, bộ đề → khóa ngoại ON DELETE RESTRICT bắt lỗi toàn vẹn trả 409 yêu cầu chuyển trạng thái ngừng sử dụng thay vì xóa mất dữ liệu lịch sử; ngưỡng điểm đạt > điểm tối đa → Pydantic chặn 422.  
  • Tính hợp lý: Quản lý động danh mục Cấp độ HSK 3.0 ngay trong bảng cap_do thay vì gán cứng (hardcode) trong code giúp dễ dàng mở rộng lên HSK 5–6 mà không cần sửa kiến trúc.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN22] Quản lý danh mục Cấp độ chứng chỉ HSK 3.0 động, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/LevelsPage.jsx, gọi API GET / POST / PUT / PATCH / DELETE /api/giang-vien/cap-do... qua httpClient.js xuống cổng nhận backend/app/modules/hsk_levels/endpoints/lecturer_levels.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/hsk_levels/endpoints/lecturer_levels.py (xử lý CRUD và lưu xuống các bảng cap_do trong MySQL 8.4."  
  - Hỏi: Sau này muốn mở thêm cấp HSK 5 và HSK 6 có phải sửa lại cấu trúc bảng CSDL không? → Đáp: Không cần sửa cấu trúc CSDL, vì toàn bộ cấp độ, thứ tự cấp, điểm tối đa và điểm đạt đều tham số hóa động trong bảng cap_do.

### [CN23] Quản lý Ngân hàng 2.039 từ vựng HSK 3.0 và nhập hàng loạt từ tệp

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/VocabularyPage.jsx (+ utils/csv.js)`  
  - *Khởi phát dữ liệu*: Giảng viên lọc tìm từ vựng theo cấp HSK/trạng thái, thêm/sửa từng từ lẻ (chữ Hán, Pinyin có dấu, nghĩa Việt, câu ví dụ, audio) hoặc chọn tệp CSV/JSON nhập hàng loạt và đổi trạng thái xuất bản.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → listWords, createWord, updateWord, importWords, changeWordStatus, deleteWord`  
  - *HTTP Request (F12 & `/docs`)*: `GET / POST / PUT / DELETE /api/giang-vien/tu-vung | POST /api/giang-vien/tu-vung/nhap-hang-loat`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/vocabulary/endpoints/lecturer_vocabulary.py`  
  - *Xử lý cổng vào*: Xác thực require_lecturer, kiểm tra định dạng dữ liệu từng dòng nhập lô và trả báo cáo chi tiết số từ thêm mới / cập nhật / lỗi.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/vocabulary/endpoints/lecturer_vocabulary.py & search/services/search_service.py`  
  - *Giải thích code*: Ghi dữ liệu vào bảng tu_vung với cặp khóa duy nhất phân biệt thanh điệu (chu_han, pinyin COLLATE utf8mb4_0900_as_cs). Ngay sau khi thêm/sửa/đổi trạng thái hoặc nhập lô thành công, code gọi hàm xóa bộ đệm RAM của search_service để Học viên mở Từ điển tra thấy ngay từ mới mà không phải chờ hết 60 giây cache; chặn xóa từ đã gắn vào cau_hoi.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `tu_vung, cap_do, cau_hoi`  
  - *Truy vấn / Ràng buộc*: `INSERT INTO tu_vung (chu_han, pinyin, nghia, cap_do_id, vd_cau, vd_pinyin, vd_nghia, trang_thai, nguoi_tao_id) ... (chỉ mục uq_tu_vung dùng utf8mb4_0900_as_cs).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Thêm trùng cặp (chu_han, pinyin) có phân biệt dấu thanh điệu (nhờ collation utf8mb4_0900_as_cs, ví dụ mā khác mǎ) → chặn 409; tệp nhập hàng loạt sai cột hoặc sai mã cấp độ → báo lỗi chi tiết dòng hỏng và rollback an toàn; xóa từ đang gắn với câu hỏi → chuyển sang ngung_su_dung.  
  • Tính hợp lý: Chuẩn hóa kho 2.039 từ HSK 3.0 dùng chung cho cả Từ điển tra cứu, Thẻ lật 3D sau câu hỏi và bộ kiểm tra độ phủ từ vựng khi AI sinh đề.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN23] Quản lý Ngân hàng 2.039 từ vựng HSK 3.0 và nhập hàng loạt từ tệp, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/VocabularyPage.jsx (+ utils/csv.js), gọi API GET / POST / PUT / DELETE /api/giang-vien/tu-vung qua httpClient.js xuống cổng nhận backend/app/modules/vocabulary/endpoints/lecturer_vocabulary.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/vocabulary/endpoints/lecturer_vocabulary.py và lưu xuống các bảng tu_vung, cap_do, cau_hoi trong MySQL 8.4."  
  - Hỏi: Hai từ cùng chữ Hán đa âm (ví dụ 長 đọc là cháng và zhǎng) hoặc cùng âm khác thanh điệu (mā và mǎ) nhập vào bảng tu_vung có bị báo trùng không? → Đáp: Không bị lỗi trùng sai! Nhờ khóa duy nhất đặt trên cặp (chu_han, pinyin) kết hợp Collation utf8mb4_0900_as_cs phân biệt chính xác từng dấu thanh điệu Pinyin.

### [CN24] Biên soạn 8 dạng câu hỏi HSK 3.0, quản lý phiên bản (v+1) và Trigger bảo vệ Audio

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/QuestionListPage.jsx & QuestionEditorPage.jsx (+ QuestionFields.jsx, OptionsEditor.jsx, MediaInput.jsx)`  
  - *Khởi phát dữ liệu*: Giảng viên chọn 1 trong 8 dạng câu HSK 3.0, tải ảnh/audio lên (/api/giang-vien/tep), nhập phương án lựa chọn/mảnh ghép, gợi ý 2 mức, nghe kiểm tra âm thanh tích xác nhận da_kiem_tra_audio rồi bấm Lưu nháp hoặc Xuất bản.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → uploadMedia, createQuestion, updateQuestion, publishQuestion, hideQuestion`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/giang-vien/tep | GET / POST / PUT /api/giang-vien/cau-hoi... | POST .../xuat-ban`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/questions/endpoints/lecturer_questions.py & media/endpoints/upload_media.py`  
  - *Xử lý cổng vào*: Xác thực require_lecturer, kiểm tra cấu trúc payload theo từng dạng câu trước khi chuyển vào dịch vụ lưu trữ phiên bản.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/questions/services/save_question.py, question_rules.py & question_status.py`  
  - *Giải thích code*: 1) question_rules.py kiểm tra chặt quy tắc từng dạng (trắc nghiệm phải có đúng 1 đáp án đúng; sắp xếp từ phải có ít nhất 1 trật tự chấp nhận; viết mở/dịch câu phải có diem_toi_da và nguong_dat; câu Nghe xuất bản bắt buộc có tep_audio tồn tại thật trên ổ đĩa và da_kiem_tra_audio = 1). 2) save_question.py thực thi Cơ chế Phiên bản bất biến: nếu sửa câu hỏi đang ở trạng thái nháp và chưa ai làm thì UPDATE tại chỗ; nếu câu đã xuất bản hoặc đã có Học viên làm bài (cau_tra_loi tham chiếu), code KHÔNG ghi đè dòng cũ mà INSERT dòng mới cùng ma_goc_id với phien_ban = MAX(phien_ban) + 1 rồi ẩn bản cũ!
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `cau_hoi, phuong_an, nhom_kien_thuc (+ 2 Trigger trg_cau_hoi_bi_audio, trg_cau_hoi_bu_audio)`  
  - *Truy vấn / Ràng buộc*: `INSERT INTO cau_hoi (ma_goc_id, phien_ban, dang, cap_do_id, ky_nang, nhom_kien_thuc_id, tep_audio, da_kiem_tra_audio, ...) ...; Trigger BEFORE UPDATE tự đặt NEW.da_kiem_tra_audio = 0 nếu NEW.tep_audio thay đổi.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Câu trắc nghiệm không có đúng 1 phương án đúng → chặn 422; câu Nghe chưa được Giảng viên bấm nghe kiểm tra tệp Audio (da_kiem_tra_audio = 0) mà đòi xuất bản → chặn cứng 400; thay tệp Audio mới → Trigger trg_cau_hoi_bu_audio tự động hạ cờ về 0 bắt duyệt lại!  
  • Tính hợp lý: Cơ chế phiên bản bất biến (tự sinh bản ghi phien_ban + 1 cùng ma_goc_id khi câu đã có Học viên làm) giúp sửa câu lỗi ngay mà giữ nguyên vẹn 100% các bài thi lịch sử.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN24] Biên soạn 8 dạng câu hỏi HSK 3.0, quản lý phiên bản (v+1) và Trigger bảo vệ Audio, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/QuestionListPage.jsx, gọi API POST /api/giang-vien/tep qua httpClient.js xuống cổng nhận backend/app/modules/questions/endpoints/lecturer_questions.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/questions/services/save_question.py và lưu xuống các bảng cau_hoi, phuong_an, nhom_kien_thuc (+ 2 Trigger trg_cau_hoi_bi_audio, trg_cau_hoi_bu_audio) trong MySQL 8.4."  
  - Hỏi: Nếu câu hỏi trong đề thi tháng trước bị phát hiện sai chính tả, Giảng viên vào sửa lại thì Phiếu kết quả thi tháng trước của Học viên có bị nhảy điểm hay lệch đáp án không? → Đáp: Tuyệt đối không! Vì sửa câu đã có người làm sẽ sinh dòng mới phien_ban + 1, còn bài thi tháng trước vẫn trỏ khóa ngoại cau_hoi_id vào đúng bản ghi phien_ban cũ lúc Học viên thi.

### [CN25] Soạn câu hỏi nháp hàng loạt bằng AI, dò trùng lặp và phân tích chất lượng câu hỏi

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/AiQuestionStudioPage.jsx & QuestionQualityPage.jsx`  
  - *Khởi phát dữ liệu*: Ở AiQuestionStudioPage.jsx, Giảng viên chọn cấp HSK, kỹ năng, chủ điểm và số câu để AI sinh lô bản nháp, xem cảnh báo câu trùng ngữ nghĩa, chat yêu cầu AI sửa từng câu rồi bấm Duyệt lưu vào kho. Ở QuestionQualityPage.jsx, Giảng viên xem thống kê tỷ lệ làm sai thực tế của từng câu.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → aiSuggestPlan, aiGenerateDrafts, aiChatDraft, aiApproveDrafts, getQuestionQuality`  
  - *HTTP Request (F12 & `/docs`)*: `POST /api/giang-vien/cau-hoi/ai-soan-nhap | POST .../ai-duyet | GET /api/giang-vien/chat-luong-cau-hoi`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/questions/endpoints/lecturer_questions.py & lecturer_quality.py`  
  - *Xử lý cổng vào*: Bảo vệ bằng require_lecturer, tách biệt hoàn toàn giai đoạn sinh nháp trên RAM/JSON với giai đoạn chính thức ghi vào CSDL khi Giảng viên bấm Duyệt.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/questions/services/ai_draft_service.py & quality_service.py`  
  - *Giải thích code*: 1) generate_drafts() gọi LLM sinh JSON câu hỏi theo khung HSK 3.0, sau đó gọi quality_service.find_similar() tính độ tương đồng văn bản với các câu hiện có trong cau_hoi để gắn cờ cảnh báo nếu trùng lặp. 2) Chỉ khi Giảng viên rà soát và bấm Duyệt (approve_drafts), hệ thống mới kiểm tra lại qua question_rules.py và ghi vào bảng cau_hoi với cột nguon_noi_dung = 'soan_voi_ai'. 3) item_quality() tổng hợp tỷ lệ làm sai trên cau_tra_loi / ket_qua_cham để phát hiện câu hỏi nhiễu hoặc quá khó.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `cau_hoi, phuong_an, cau_tra_loi, ket_qua_cham`  
  - *Truy vấn / Ràng buộc*: `Khi duyệt: INSERT INTO cau_hoi (..., nguon_noi_dung='soan_voi_ai', trang_thai='nhap'); thống kê chất lượng: SELECT ch.id, COUNT(ctl.id), AVG(kq.diem) FROM cau_hoi ch JOIN cau_tra_loi ctl ... GROUP BY ch.id.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: AI sinh câu hỏi nháp bị trùng nội dung với câu đã có trong ngân hàng → thuật toán dò độ tương đồng phát hiện cảnh báo ngay trước khi lưu; AI trả thiếu phương án nhiễu hoặc sai định dạng JSON → bộ hậu kiểm lọc bỏ câu hỏng, chỉ giữ câu hợp lệ ở trạng thái nhap.  
  • Tính hợp lý: Mọi câu do AI sinh ra bắt buộc nằm ở trạng thái nhap để Giảng viên rà soát và duyệt tay, không bao giờ tự động đẩy thẳng câu AI chưa kiểm chứng cho Học viên làm.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN25] Soạn câu hỏi nháp hàng loạt bằng AI, dò trùng lặp và phân tích chất lượng câu hỏi, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/AiQuestionStudioPage.jsx, gọi API POST /api/giang-vien/cau-hoi/ai-soan-nhap qua httpClient.js xuống cổng nhận backend/app/modules/questions/endpoints/lecturer_questions.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/questions/services/ai_draft_service.py và lưu xuống các bảng cau_hoi, phuong_an, cau_tra_loi, ket_qua_cham trong MySQL 8.4."  
  - Hỏi: AI sinh câu hỏi xong có tự động tung thẳng cho Học viên làm luôn không? → Đáp: Không bao giờ! Mọi câu hỏi AI sinh ra chỉ là bản nháp, phải qua kiểm tra trùng lặp, kiểm tra quy tắc dạng câu và được Giảng viên chủ động phê duyệt xuất bản mới hiển thị cho Học viên.

### [CN26] Quản lý cây lộ trình Thửa đất và Bài ôn luyện có phiên bản

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/PracticePathPage.jsx & LessonEditorPage.jsx`  
  - *Khởi phát dữ liệu*: Giảng viên xem cây lộ trình theo từng cấp HSK & kỹ năng, tạo/đổi vị trí Thửa đất, vào LessonEditorPage.jsx gán câu hỏi cho Bài ôn thường (tối thiểu 5 câu) hoặc Bài cuối thửa (tối thiểu 10 câu), đính kèm tài liệu tham khảo và Xuất bản.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → getLecturerPath, createLand, moveLand, createLesson, setLessonItems, setLessonStatus`  
  - *HTTP Request (F12 & `/docs`)*: `GET /api/giang-vien/lo-trinh | POST .../thua | PUT .../bai-on/{id}/cau-hoi | PATCH .../trang-thai`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/practice_authoring/endpoints/lecturer_practice.py`  
  - *Xử lý cổng vào*: Xác thực require_lecturer, kiểm tra tính hợp lệ của vị trí sắp xếp và danh sách ID câu hỏi gán vào bài học.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/practice_authoring/services/path_service.py`  
  - *Giải thích code*: Quản lý phân cấp cha – con ngay trên bảng bo_de (thửa đất có loai = 'thua'; bài học có loai = 'bai' hoặc 'cuoi_thua' trỏ thua_id về thửa cha). Khi xuất bản bài học, code kiểm tra đủ số lượng câu chuẩn (≥ 5 câu cho bài thường, ≥ 10 câu cho cuối thửa) và toàn bộ câu phải đang ở trạng thái da_dang. Nếu sửa danh sách câu của bài học đã có Học viên làm (luot_lam tham chiếu), hệ thống tự động nhân bản bài sang phien_ban + 1 cùng ma_goc_id để bảo toàn tiến độ cũ.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `bo_de, bo_de_cau_hoi, cau_hoi, tai_lieu`  
  - *Truy vấn / Ràng buộc*: `INSERT / UPDATE bo_de (ma_goc_id, phien_ban, loai, thua_id, cap_do_id, ky_nang, vi_tri, tai_lieu_id) ...; INSERT INTO bo_de_cau_hoi (bo_de_id, cau_hoi_id, thu_tu) ...`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Xóa Thửa đất đang chứa bài ôn hoặc xóa Bài ôn đã có lượt làm của Học viên → chặn khóa ngoại trả 409; sửa danh sách câu hỏi của Bài ôn đã có Học viên làm → tự động nhân bản sang phien_ban + 1 và gỡ cờ bản hiện hành cũ.  
  • Tính hợp lý: Bảo toàn tiến độ cây lộ trình 61 thửa đất của các Học viên đang học dở đồng thời vẫn cho phép Giảng viên nâng cấp nội dung bài học bất kỳ lúc nào.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN26] Quản lý cây lộ trình Thửa đất và Bài ôn luyện có phiên bản, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/PracticePathPage.jsx, gọi API GET /api/giang-vien/lo-trinh qua httpClient.js xuống cổng nhận backend/app/modules/practice_authoring/endpoints/lecturer_practice.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/practice_authoring/services/path_service.py và lưu xuống các bảng bo_de, bo_de_cau_hoi, cau_hoi, tai_lieu trong MySQL 8.4."  
  - Hỏi: Giảng viên cập nhật bài ôn số 2 sang phiên bản mới (phien_ban = 2) thì Học viên đã học xong bài số 2 ở phiên bản 1 có bị mất trạng thái Đã hoàn thành không? → Đáp: Không bị mất! Vì bản đồ lộ trình kiểm tra hoàn thành theo mã bài gốc ma_goc_id chứ không cột chặt vào ID phiên bản lẻ.

### [CN27] Biên soạn Đề thi thử HSK 3.0 thủ công và tự động ghép 1 băng nghe MP3 chung

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/LecturerExamListPage.jsx & ExamEditorPage.jsx`  
  - *Khởi phát dữ liệu*: Giảng viên tạo bộ đề thi thử, thiết lập mã đề, cấp HSK 3.0, thời lượng chuẩn (40/60/85 phút), chọn câu hỏi đưa vào từng phần Nghe – Đọc – Viết, đánh dấu câu mẫu không tính điểm rồi bấm Ghép băng nghe & Xuất bản.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → createExam, setExamItems, createExamDraftVersion, publishExam`  
  - *HTTP Request (F12 & `/docs`)*: `GET / POST / PUT /api/giang-vien/de-thi... | POST /api/giang-vien/de-thi/{id}/xuat-ban`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/exam_authoring/endpoints/lecturer_exams.py`  
  - *Xử lý cổng vào*: Kiểm tra require_lecturer, điều phối lưu cấu trúc phần thi, tạo phiên bản nháp mới từ đề đã đăng và xuất bản chính thức.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/exam_authoring/services/exam_service.py & listening_audio.py`  
  - *Giải thích code*: 1) Kiểm tra toàn bộ câu hỏi phần Nghe đều có tệp âm thanh hợp lệ và thời lượng đề > 0. 2) Khi xuất bản, listening_audio.build_for_exam_db() tự động ghép toàn bộ tệp âm thanh của phần Nghe theo đúng quy tắc phòng thi thật HSK 3.0: chèn lời dẫn mở đầu từng phần, lặp lại băng đúng số lần quy định (2 lần cho HSK 1–3, 1 lần cho HSK 4) kèm khoảng lặng nghỉ trả lời câu hỏi để xuất ra 1 tệp MP3 liền mạch lưu vào cột bo_de.tep_audio_chung. 3) Đổi đề mới sang da_dang và ẩn phiên bản cũ cùng ma_goc_id.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `bo_de, bo_de_cau_hoi, cau_hoi (+ xuất file MP3 vào uploads/)`  
  - *Truy vấn / Ràng buộc*: `UPDATE bo_de SET tep_audio_chung = :mp3_path, trang_thai = 'da_dang' WHERE id = :id; UPDATE bo_de SET trang_thai = 'da_an' WHERE ma_goc_id = :gid AND id <> :id AND trang_thai = 'da_dang'.`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Đề thi xếp thiếu phần Nghe/Đọc/Viết, trùng câu hỏi trong cùng đề (PK kép bo_de_id, cau_hoi_id) hoặc chứa câu Nghe bị hỏng tệp MP3 lẻ → chặn xuất bản báo rõ câu lỗi; ghép băng nghe chung thất bại → giữ nguyên trạng thái nháp không phát hành đề hỏng.  
  • Tính hợp lý: Tự động nối các tệp MP3 câu lẻ kèm khoảng nghỉ chuẩn thành 1 tệp tep_audio_chung duy nhất giúp phòng thi phát liền mạch đúng chuẩn HSK thật, không bị khựng mạng giữa các câu.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN27] Biên soạn Đề thi thử HSK 3.0 thủ công và tự động ghép 1 băng nghe MP3 chung, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/LecturerExamListPage.jsx, gọi API GET / POST / PUT /api/giang-vien/de-thi... qua httpClient.js xuống cổng nhận backend/app/modules/exam_authoring/endpoints/lecturer_exams.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/exam_authoring/services/exam_service.py và lưu xuống các bảng bo_de, bo_de_cau_hoi, cau_hoi (+ xuất file MP3 vào uploads/) trong MySQL 8.4."  
  - Hỏi: Tại sao phần Nghe của Đề thi thử lại phải ghép thành 1 file MP3 chung (tep_audio_chung) thay vì phát lẻ từng câu như lúc Ôn luyện? → Đáp: Để mô phỏng giống 100% kỳ thi HSK trên máy tính (HSK iBT): băng nghe chạy một mạch từ đầu đến cuối kèm khoảng nghỉ chuẩn, thí sinh không thể bấm nghe lại từng câu lẻ hay tua lùi.

### [CN28] Xưởng tạo đề HSK 3.0 bằng AI chạy nền 6 bước và kiểm định Đèn Đỏ / Đèn Vàng / Đèn Xanh

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/AiExamHomePage.jsx, AiExamBuilderPage.jsx, AiExamStudioPage.jsx & AiExamReviewPage.jsx`  
  - *Khởi phát dữ liệu*: Cung cấp 3 chế độ tạo đề AI (tạo cả đề chạy nền, tạo cuốn chiếu từng phần, ghép đề từ ngân hàng). Trên AiExamReviewPage.jsx, Giảng viên theo dõi thanh tiến trình 6 bước và rà soát từng câu gắn nhãn Đèn Đỏ / Đèn Vàng / Đèn Xanh; nút Duyệt đề bị khóa cứng nếu còn bất kỳ câu Đèn Đỏ nào.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → createAiExamJob, getAiExamJob, askFixAiItem, redoAiItem, approveAiExamJob`  
  - *HTTP Request (F12 & `/docs`)*: `POST / GET /api/giang-vien/de-thi/ai-de... | POST .../sua-cau | POST .../duyet`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/exam_authoring/endpoints/lecturer_exam_jobs.py, lecturer_exam_ai.py & lecturer_exams.py`  
  - *Xử lý cổng vào*: Xác thực require_lecturer, khởi chạy tiến trình nền tạo đề và cung cấp các API hiệu đính từng câu trước khi chốt ghi vào CSDL.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/exam_authoring/services/hsk_blueprint.py, exam_job_service.py, ai_media_service.py & exam_checks.py`  
  - *Giải thích code*: 1) hsk_blueprint.py định nghĩa cứng ma trận cấu trúc đề chuẩn HSK 3.0 (HSK 1: 40 câu/40p; HSK 2: 60 câu/60p; HSK 3: 70 câu/85p; HSK 4: 70 câu/85p). 2) Tiến trình 6 bước tự sinh câu hỏi JSON, gọi ai_media_service vẽ hình minh họa & tổng hợp giọng đọc đối thoại Nam/Nữ Edge Neural TTS, sau đó chạy exam_checks.py kiểm định 4 lớp gắn nhãn: ĐÈN ĐỎ (một lượt AI độc lập giải mù không nhìn đáp án gốc ra kết quả lệch đáp án, hoặc thiếu tệp hình/audio → cấm duyệt); ĐÈN VÀNG (tách từ phát hiện từ vựng vượt ngoài kho 2.039 từ của cấp → cảnh báo Giảng viên xem xét); ĐÈN XANH (vượt toàn bộ kiểm định). 3) Khi không còn Đèn Đỏ và Giảng viên bấm Duyệt, approve_job() lưu trọn bộ vào cau_hoi, phuong_an, bo_de, bo_de_cau_hoi và ghép 1 băng MP3 chung.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `tu_vung (đối chiếu từ vựng cấp), cau_hoi, phuong_an, bo_de, bo_de_cau_hoi`  
  - *Truy vấn / Ràng buộc*: `Trong giao dịch approve: INSERT INTO cau_hoi ...; INSERT INTO phuong_an ...; INSERT INTO bo_de (loai='de_thi', nguon='soan_voi_ai', ...) ...; INSERT INTO bo_de_cau_hoi ...`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Tiến trình nền 6 bước tạo đề AI gặp câu mập mờ có 2 đáp án đúng hoặc sai từ vựng cấp HSK → bước AI 'giải mù độc lập' phát hiện lệch đáp án sẽ gắn cờ Đèn Đỏ khóa cứng nút Xuất bản cho tới khi Giảng viên sửa tay; đứt mạng giữa chừng khi chạy nền → ghi trạng thái lỗi tiến trình để bấm chạy lại, không sinh đề rác.  
  • Tính hợp lý: Cơ chế kiểm định chéo 3 màu (Đèn Đỏ chặn cứng / Đèn Vàng cảnh báo / Đèn Xanh đạt chuẩn) giúp Giảng viên làm chủ hoàn toàn chất lượng đề do AI hỗ trợ biên soạn.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN28] Xưởng tạo đề HSK 3.0 bằng AI chạy nền 6 bước và kiểm định Đèn Đỏ / Đèn Vàng / Đèn Xanh, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/AiExamHomePage.jsx, gọi API POST / GET /api/giang-vien/de-thi/ai-de... qua httpClient.js xuống cổng nhận backend/app/modules/exam_authoring/endpoints/lecturer_exam_jobs.py, lecturer_exam_ai.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/exam_authoring/services/hsk_blueprint.py và lưu xuống các bảng tu_vung (đối chiếu từ vựng cấp), cau_hoi, phuong_an, bo_de, bo_de_cau_hoi trong MySQL 8.4."  
  - Hỏi: Cơ chế 'AI giải mù độc lập' gắn Đèn Đỏ hoạt động thế nào và giải quyết bài toán gì? → Đáp: Khi LLM sinh câu trắc nghiệm đôi khi bị lỗi câu hỏi mơ hồ có 2 đáp án đúng hoặc đánh nhầm đáp án. Hệ thống lấy riêng phần đề và 4 lựa chọn (che đáp án gốc) gửi cho một lượt gọi AI độc lập giải thử — nếu AI giải ra đáp án khác đáp án gốc hoặc báo mơ hồ thì gắn Đèn Đỏ bắt buộc Giảng viên sửa lại mới cho xuất bản.

### [CN29] Quản lý Học liệu ôn tập riêng tư (PDF/Ảnh/Audio) có quản lý phiên bản

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/MaterialListPage.jsx & MaterialEditorPage.jsx (+ MaterialViewer.jsx)`  
  - *Khởi phát dữ liệu*: Giảng viên tải lên tệp giáo trình PDF, sơ đồ hình ảnh hoặc tệp nghe (tối đa 20 MB), gắn cấp HSK 3.0 và kỹ năng liên quan, xem trước ngay trên MaterialViewer.jsx và chuyển trạng thái Nháp / Đã đăng / Đã ẩn.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → listLecturerMaterials, createMaterial, updateMaterial, changeMaterialStatus, deleteMaterial`  
  - *HTTP Request (F12 & `/docs`)*: `GET / POST / PUT / PATCH / DELETE /api/giang-vien/tai-lieu...`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/materials/endpoints/lecturer_materials.py`  
  - *Xử lý cổng vào*: Kiểm tra require_lecturer, kiểm tra phần mở rộng tệp (chỉ nhận pdf, png, jpg, mp3, wav) và kích thước tệp <= 20 MB trước khi lưu.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/materials/services/material_service.py`  
  - *Giải thích code*: Lưu tệp vật lý bằng tên UUID ngẫu nhiên vào thư mục bảo mật backend/private_uploads/ (tách khỏi thư mục công khai uploads/). Nếu Giảng viên thay tệp mới cho một học liệu đã đăng hoặc đã được tham chiếu bởi bài ôn (bo_de.tai_lieu_id) / gợi ý lộ trình (goi_y_lo_trinh.tai_lieu_id), hệ thống tự động tạo bản ghi mới phien_ban + 1 cùng ma_goc_id và ẩn bản cũ; đồng thời chặn xóa vật lý học liệu đang được tham chiếu.
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `tai_lieu, bo_de, goi_y_lo_trinh (+ thư mục private_uploads/)`  
  - *Truy vấn / Ràng buộc*: `INSERT INTO tai_lieu (ma_goc_id, phien_ban, ten, cap_do_id, ky_nang, loai_tep, duong_dan, kich_thuoc, trang_thai, nguoi_tao_id) ... (ràng buộc ck_tai_lieu_kich_thuoc <= 20971520).`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Tải lên tệp giả mạo đuôi .pdf (sai chữ ký byte %PDF-) hoặc vượt giới hạn dung lượng → chặn 422/413; cập nhật tệp mới cho học liệu đã gắn trong lộ trình cũ → tự động sinh phien_ban + 1 giữ nguyên ma_goc_id.  
  • Tính hợp lý: Vừa bảo vệ tệp học liệu bản quyền trong thư mục riêng tư private_uploads/, vừa giữ toàn vẹn lịch sử tài liệu đã khuyến nghị cho Học viên.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN29] Quản lý Học liệu ôn tập riêng tư (PDF/Ảnh/Audio) có quản lý phiên bản, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/MaterialListPage.jsx, gọi API GET / POST / PUT / PATCH / DELETE /api/giang-vien/tai-lieu... qua httpClient.js xuống cổng nhận backend/app/modules/materials/endpoints/lecturer_materials.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/materials/services/material_service.py và lưu xuống các bảng tai_lieu, bo_de, goi_y_lo_trinh (+ thư mục private_uploads/) trong MySQL 8.4."  
  - Hỏi: Tại sao khi lưu file học liệu xuống ổ đĩa lại đổi tên thành chuỗi UUID ngẫu nhiên thay vì giữ nguyên tên file gốc người dùng tải lên? → Đáp: Để chống hoàn toàn lỗi trùng tên file ghi đè lên nhau và chống lỗ hổng Path Traversal (tên file chứa ký tự ../ thoát ra ngoài thư mục).

### [CN30] Chấm phúc khảo bài Viết tự luận (hoàn trả năng lượng tự động) và xử lý báo lỗi nội dung

- **1. Dữ liệu bắt đầu từ đâu? (`.jsx`)**: `frontend/src/features/lecturer/pages/WritingReviewListPage.jsx, WritingReviewDetailPage.jsx & ContentReportsPage.jsx`  
  - *Khởi phát dữ liệu*: Trên WritingReviewDetailPage.jsx, Giảng viên xem song song đề bài, tiêu chí chấm, bài viết chữ Hán của Học viên, điểm & lời phê lần 1 của AI và lý do Học viên xin phúc khảo để bấm Giữ nguyên hoặc Sửa điểm mới kèm nhận xét. Trên ContentReportsPage.jsx, Giảng viên nhận xử lý và kết luận các báo lỗi câu hỏi.
- **2. Đi qua API nào? (`.js` & `/docs`)**: `frontend/src/features/lecturer/api/lecturerApi.js → listWritingReviews, claimWritingReport, decideWritingReview, listContentReports, resolveContentReport`  
  - *HTTP Request (F12 & `/docs`)*: `GET / POST /api/giang-vien/cham-viet... | GET / POST /api/giang-vien/bao-loi...`
- **3. Cổng nhận & Phân quyền BE (`Endpoint`)**: `backend/app/modules/writing_review/endpoints/lecturer_writing.py & content_reports/endpoints/lecturer_reports.py`  
  - *Xử lý cổng vào*: Xác thực require_lecturer, kiểm tra khoảng điểm chấm nằm trong [0, cau_hoi.diem_toi_da] rồi gọi dịch vụ thẩm định trong giao dịch nguyên tử.
- **4. Logic nghiệp vụ ở đâu & xử lý thế nào? (`Service`)**: `backend/app/modules/writing_review/services/review_service.py → decide() & _reconcile_practice_benefits()`  
  - *Giải thích code*: 1) Khóa dòng FOR UPDATE trên phiếu bao_loi và cau_tra_loi để hai Giảng viên không chấm đè lên nhau. 2) KHÔNG ghi đè dòng điểm của AI (lan = 1) mà INSERT thêm dòng mới lan = MAX(lan) + 1 với nguon = 'giang_vien', nguoi_cham_id = lecturer_id vào bảng ket_qua_cham (nhờ View v_ket_qua_hien_hanh, toàn hệ thống tự động nhận điểm mới nhất mà vẫn giữ lịch sử AI để đối chứng). 3) Hàm _reconcile_practice_benefits(): nếu câu trả lời thuộc bài Ôn luyện được nâng từ Không đạt lên Đạt và trước đó đã bị trừ 1 năng lượng (nang_luong_tru = 1, nang_luong_hoan = 0), hệ thống TỰ ĐỘNG hoàn lại +1 năng lượng vào nguoi_dung.nang_luong (ghi nang_luong_hoan = 1), gỡ câu đó khỏi so_tay và cộng bù điểm KN nếu cả bài vừa tròn 100% — tất cả gói trọn trong 1 transaction!
- **5. Lưu xuống Database như thế nào? (`Bảng & SQL`)**: `ket_qua_cham, bao_loi, cau_tra_loi, nguoi_dung, so_tay, nhat_ky_thuong, v_ket_qua_hien_hanh`  
  - *Truy vấn / Ràng buộc*: `INSERT INTO ket_qua_cham (cau_tra_loi_id, lan, nguon, trang_thai, diem, nhan_xet, nguoi_cham_id) ...; UPDATE cau_tra_loi SET nang_luong_hoan = 1, hoan_luc = NOW() ...; UPDATE nguoi_dung SET nang_luong = LEAST(:tran, nang_luong + 1) ...; UPDATE bao_loi SET ket_luan = :kl, lan_ket_qua = :new_lan, xu_ly_luc = NOW().`
- **6. Ngoại lệ đã xử lý & Vì sao hợp lý?**  
  • Ngoại lệ đã xử lý: Hai Giảng viên cùng bấm nhận xử lý 1 phiếu báo lỗi/phúc khảo → kiểm tra khóa dòng trả 409; nhập điểm phúc khảo âm hoặc vượt điểm tối đa của câu → chặn 422.  
  • Tính hợp lý: Chấm phúc khảo không bao giờ UPDATE xóa dấu vết dòng ket_qua_cham cũ của AI mà INSERT dòng mới lan = lan + 1, nguon = 'giang_vien' (kèm hoàn trả tự động +1 năng lượng nếu câu ôn luyện ban đầu bị chấm oan), giữ trọn vẹn bằng chứng kiểm toán trước và sau phúc khảo.
- **7. Nên nói thế nào & Câu hỏi xoáy của Thầy**:  
  • Cách nói mở đầu: "Dạ thưa Thầy, ở chức năng [CN30] Chấm phúc khảo bài Viết tự luận (hoàn trả năng lượng tự động) và xử lý báo lỗi nội dung, dữ liệu bắt đầu từ trang frontend/src/features/lecturer/pages/WritingReviewListPage.jsx, gọi API GET / POST /api/giang-vien/cham-viet... qua httpClient.js xuống cổng nhận backend/app/modules/writing_review/endpoints/lecturer_writing.py; sau khi kiểm tra phân quyền, toàn bộ logic nghiệp vụ được xử lý tại backend/app/modules/writing_review/services/review_service.py → decide() và lưu xuống các bảng ket_qua_cham, bao_loi, cau_tra_loi, nguoi_dung, so_tay, nhat_ky_thuong, v_ket_qua_hien_hanh trong MySQL 8.4."  
  - Hỏi: Tại sao khi Giảng viên chấm lại câu Viết lại INSERT thêm dòng lan = 2 vào ket_qua_cham chứ không UPDATE đè lên điểm của AI ở lan = 1? → Đáp: Để bảo toàn lịch sử kiểm toán hai chiều (so sánh độ lệch giữa AI và Giảng viên), đồng thời nhờ View v_ket_qua_hien_hanh luôn lấy MAX(lan) nên mọi màn hình điểm số đều tự cập nhật ngay sang điểm của Giảng viên!
