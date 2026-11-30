# HỌC BẢO VỆ NHANH: Xianglingo, hệ thống luyện thi HSK tích hợp AI

> **Đây là file DUY NHẤT để ôn bảo vệ.** Các file mẹo cũ đã được gộp vào đây (bản cũ cất ở `docs/_luu_tru_cu/`).
> Tài liệu nghiệp vụ chính thức vẫn là `01` → `05` trong thư mục `docs/`.
>
> File này trả lời đủ các ý thầy yêu cầu:
> 1. Kiến trúc hệ thống
> 2. Cách tổ chức mã nguồn
> 3. Vai trò của Frontend, Backend và CSDL
> 4. Luồng xử lý các chức năng chính
> 5. Lớp, mô-đun, API và hàm của từng chức năng
> 6. Với mỗi chức năng: dữ liệu bắt đầu từ đâu, đi qua đâu, được xử lý ở đâu, lưu thế nào, cách làm có hợp lý không, đã xử lý ngoại lệ chưa

---

## MỤC LỤC

- [PHẦN 0. Cách học file này trong 2–3 ngày (mẹo học nhanh)](#phần-0-cách-học-file-này-trong-23-ngày)
- [PHẦN 1. Từ điển thuật ngữ (đọc trước, cực kỳ quan trọng)](#phần-1-từ-điển-thuật-ngữ)
- [PHẦN 2. Kiến trúc hệ thống](#phần-2-kiến-trúc-hệ-thống)
- [PHẦN 3. Tổ chức mã nguồn (cây thư mục giải thích từng nhánh)](#phần-3-tổ-chức-mã-nguồn)
- [PHẦN 4. Vai trò Frontend, Backend và CSDL](#phần-4-vai-trò-frontend--backend--csdl)
- [PHẦN 5. Một yêu cầu đi từ đầu đến cuối: ví dụ Đăng nhập](#phần-5-một-yêu-cầu-đi-từ-đầu-đến-cuối-đăng-nhập)
- [PHẦN 6. Bảng tra 30 chức năng: Giao diện → API → Hàm → Bảng](#phần-6-bảng-tra-30-chức-năng)
- [PHẦN 7. Phân tích 6 câu hỏi của thầy cho các chức năng chính](#phần-7-phân-tích-6-câu-hỏi-cho-chức-năng-chính)
- [PHẦN 8. Bảo mật và xử lý ngoại lệ (gom chung)](#phần-8-bảo-mật-và-xử-lý-ngoại-lệ)
- [PHẦN 9. Câu hỏi Hội đồng hay hỏi và cách trả lời](#phần-9-câu-hỏi-hội-đồng-hay-hỏi)
- [PHẦN 10. Mở code ra chỉ trong 30 giây (thao tác thực tế)](#phần-10-mở-code-ra-chỉ-trong-30-giây)
- [PHẦN 11. Thẻ nhớ 1 trang (ôn 10 phút trước khi vào phòng)](#phần-11-thẻ-nhớ-1-trang)

---

## PHẦN 0. Cách học file này trong 2–3 ngày

### Mẹo học nhanh (quan trọng hơn học thuộc)

1. **Chỉ cần nhớ 1 "câu thần chú" cho MỌI chức năng:**
   > **Trang (Page) → hàm gọi API (api/*.js) → đường dẫn API (/api/...) → endpoint (endpoints/*.py) → service (services/*.py) → bảng CSDL**

   Ai hỏi chức năng nào, bạn cứ đi đúng 6 bước này. Tên file gần như luôn theo quy luật, nên đoán được:
   - Frontend nằm ở `frontend/src/features/<tên tính năng>/pages/...Page.jsx`
   - Hàm gọi API nằm ở `frontend/src/features/<tên tính năng>/api/...Api.js`
   - Backend nằm ở `backend/app/modules/<tên mô-đun>/endpoints/...py` và gọi sang `.../services/..._service.py`
2. **Học theo "lớp", không học theo file.** Hệ thống có 3 tầng (giao diện, xử lý, dữ liệu). Mỗi câu hỏi của thầy thực chất là hỏi "chuyện này xảy ra ở tầng nào".
3. **Thuộc 5 con số:** 24 bảng, 4 View, 2 Trigger, 19 router (khoảng 166 API), 3 vai trò.
4. **Thuộc 4 điểm "ăn tiền" về kỹ thuật** (nói ra là hội đồng thấy bạn hiểu):
   - Không gửi đáp án xuống trình duyệt trước khi chấm (chống gian lận bằng F12).
   - Trừ/cộng năng lượng trong **giao dịch** có khóa dòng `FOR UPDATE` (chống bấm 2 lần cùng lúc).
   - Mật khẩu băm **PBKDF2-SHA256, 600.000 vòng, có muối**. Token JWT có `pv` (phiên bản phiên) nên khóa tài khoản hoặc đổi mật khẩu thì token cũ chết ngay.
   - AI hỏng thì hệ thống **vẫn chạy** (chấm Viết quay về chấm bằng code, Hỏi Xiang báo lỗi thân thiện).
5. **Khi bị hỏi câu không biết:** nói tầng nào xử lý và mở đúng thư mục ra (xem PHẦN 10). Hội đồng đánh giá cao việc bạn **tìm được** code hơn là đọc thuộc.
6. **Mở web lên thao tác song song khi học.** Bấm F12 → tab **Network** → làm 1 thao tác → bạn sẽ thấy đúng dòng `/api/...` trong bảng PHẦN 6. Đây là cách nhớ nhanh nhất.

### Lịch học gợi ý

| Buổi | Học gì | Kiểm tra mình đã thuộc chưa |
|---|---|---|
| Ngày 1, sáng | PHẦN 1 (thuật ngữ) + PHẦN 2 (kiến trúc) | Vẽ lại được sơ đồ 3 tầng ra giấy |
| Ngày 1, chiều | PHẦN 3 + PHẦN 4 + PHẦN 5 (đăng nhập) | Kể được đường đi của nút "Đăng nhập" mà không nhìn |
| Ngày 2, sáng | PHẦN 6 (bảng 30 chức năng): mở từng file trong VS Code | Ai nói tên chức năng, mở được đúng file endpoint |
| Ngày 2, chiều | PHẦN 7 (6 câu hỏi): Đánh giá đầu vào, Ôn luyện, Thi thử, Sổ tay, Hỏi Xiang | Trả lời trôi chảy 6 câu cho 5 chức năng này |
| Ngày 3 | PHẦN 8 + PHẦN 9 + demo thử trên web | Nhờ bạn đọc câu hỏi PHẦN 9, bạn trả lời |
| Trước giờ vào | PHẦN 11 | |

---

## PHẦN 1. Từ điển thuật ngữ

> Đọc kỹ phần này trước. Mỗi từ có: **nghĩa đơn giản** và **trong dự án nằm ở đâu**.

### 1.1. Khái niệm chung về web

| Thuật ngữ | Nghĩa đơn giản | Trong dự án |
|---|---|---|
| **Frontend (FE)** | Phần người dùng **nhìn thấy và bấm** trong trình duyệt: nút, form, màu sắc. | Thư mục `frontend/`, viết bằng React. |
| **Backend (BE)** | Phần chạy **trên máy chủ**, người dùng không thấy: kiểm tra quyền, chấm điểm, tính năng lượng, đọc/ghi CSDL. | Thư mục `backend/`, viết bằng Python (FastAPI). |
| **Database / CSDL** | Nơi **lưu dữ liệu lâu dài** dưới dạng bảng (giống Excel nhưng chặt chẽ hơn). | MySQL, file tạo bảng là `xianglingo_schema.sql`. |
| **Client / Server** | Client là máy người dùng (trình duyệt). Server là máy chủ trả lời yêu cầu. | Trình duyệt = client, FastAPI = server. |
| **API** | "Cửa giao tiếp" giữa FE và BE. FE gửi yêu cầu tới một địa chỉ, BE trả lại dữ liệu. | Mọi địa chỉ bắt đầu bằng `/api/...`. |
| **Endpoint** | Một "cửa" cụ thể của API, ví dụ `POST /api/auth/login`. Trong code là 1 hàm Python có `@router.post(...)` ở trên. | File trong `modules/*/endpoints/`. |
| **HTTP** | "Ngôn ngữ" trình duyệt và máy chủ dùng để nói chuyện. | |
| **Phương thức HTTP** | Loại yêu cầu. **GET** = lấy dữ liệu; **POST** = gửi lên / tạo mới; **PUT/PATCH** = sửa; **DELETE** = xóa. | `GET /api/thi-thu/lich-su`, `POST /api/bao-loi`… |
| **Request / Response** | Request là yêu cầu FE gửi đi; Response là câu trả lời BE gửi về. | |
| **JSON** | Định dạng chữ để gửi dữ liệu, dạng `{"email": "a@b.c", "password": "..."}`. | Mọi API đều gửi/nhận JSON. |
| **Mã trạng thái (status code)** | Con số BE trả kèm để báo kết quả: | Xem bảng 1.2 |
| **URL / đường dẫn (route)** | Địa chỉ trang hoặc API. Đường dẫn **trang** (ví dụ `/hoc-vien/thi-thu`) do React xử lý; đường dẫn **API** (ví dụ `/api/thi-thu/...`) do FastAPI xử lý. | |
| **Proxy** | "Người chuyển tiếp". Khi chạy thử, Vite nhận yêu cầu `/api` và `/media` rồi chuyển sang backend ở cổng 8000. | `frontend/vite.config.js` |
| **Port (cổng)** | Số "cửa" của một chương trình trên máy. | Frontend 5173, Backend 8000, MySQL 3306. |
| **localhost / 127.0.0.1** | Chính máy tính của mình. | |
| **CORS** | Luật của trình duyệt về việc trang ở địa chỉ này gọi API ở địa chỉ khác. | Dự án **không cần bật CORS** vì Vite proxy làm cho FE và API "chung một địa chỉ" (cùng gốc). Khi chạy thật cũng đặt chung sau một máy chủ chuyển tiếp (ví dụ Nginx). |
| **HTTPS** | HTTP có mã hóa đường truyền. | Khi chạy thật cần bật (hiện chạy trên máy nên chưa có). |

### 1.2. Mã trạng thái HTTP hay gặp trong dự án

| Mã | Nghĩa | Khi nào hệ thống trả |
|---|---|---|
| **200 / 201** | Thành công / đã tạo | Bình thường |
| **400** | Yêu cầu sai | Ví dụ token xác minh email không hợp lệ |
| **401** | Chưa đăng nhập, hoặc token sai/hết hạn | Sai mật khẩu; token cũ sau khi bị khóa hoặc đổi mật khẩu. FE nhận 401 thì tự đăng xuất. |
| **403** | Đã đăng nhập nhưng **không có quyền** | Học viên gọi API của Giảng viên; tài khoản bị khóa |
| **404** | Không tìm thấy | Học viên mở lượt làm bài của **người khác** (giả vờ như không tồn tại để không lộ thông tin) |
| **409** | Xung đột trạng thái | Hỏi Xiang khi chưa bấm Kiểm tra; nộp bài đã nộp |
| **422** | Dữ liệu không hợp lệ / vi phạm quy tắc | Thiếu trường, nộp thi khi còn câu trống, mật khẩu yếu |
| **429** | Gửi quá nhiều lần | Sai mật khẩu quá 5 lần / 15 phút; hỏi AI quá nhanh |
| **500 / 502 / 503** | Lỗi máy chủ / dịch vụ ngoài | AI hoặc email bị lỗi |

### 1.3. Frontend (React)

| Thuật ngữ | Nghĩa đơn giản | Trong dự án |
|---|---|---|
| **React** | Thư viện JavaScript để làm giao diện bằng các "mảnh ghép" (component). | Phiên bản 19 |
| **Component** | Một mảnh giao diện tái sử dụng được, viết thành 1 hàm trả về HTML. Ví dụ nút "Báo lỗi". | `ReportQuestionButton.jsx`, `XiangChat.jsx` |
| **Page (trang)** | Component lớn chiếm cả màn hình, gắn với 1 đường dẫn. Tên file kết thúc bằng `Page.jsx`. | `LoginPage.jsx`, `ExamSessionPage.jsx` |
| **JSX / .jsx** | Cách viết HTML ngay trong JavaScript. | Mọi file `.jsx` |
| **State** | "Trí nhớ tạm" của component, đổi thì giao diện tự vẽ lại. Ví dụ `const [email, setEmail] = useState("")`. | |
| **Hook** | Hàm đặc biệt của React, bắt đầu bằng `use…`: `useState` (nhớ giá trị), `useEffect` (chạy khi mở trang), `useRef` (nhớ mà không vẽ lại), `useContext` (lấy dữ liệu dùng chung). | Thư mục `hooks/` |
| **Context** | Kho dữ liệu dùng chung cho cả ứng dụng, khỏi truyền qua từng tầng. | `AuthContext.jsx` giữ thông tin người đăng nhập |
| **Props** | Tham số truyền từ component cha xuống con. | `<ReportQuestionButton writing />` |
| **React Router** | Thư viện điều hướng: đường dẫn nào hiện trang nào. | `app/App.jsx` khai báo toàn bộ đường dẫn |
| **Route guard (RequireRole)** | "Bảo vệ cổng" ở FE: chưa đăng nhập thì đưa về trang đăng nhập; sai vai trò thì báo không có quyền. | `routes/RequireRole.jsx`. **Lưu ý:** chỉ để giao diện gọn, bảo mật thật nằm ở BE. |
| **Layout** | Khung chung (thanh menu, đầu trang) bọc quanh nhiều trang. | `layouts/StudentLayout`, khung Giảng viên, khung Quản trị |
| **fetch / httpClient** | Hàm gửi request tới API. Dự án gói lại thành `httpClient.js` để tự gắn token và xử lý lỗi chung. | `shared/api/httpClient.js` |
| **sessionStorage / localStorage** | Chỗ trình duyệt lưu dữ liệu nhỏ. `sessionStorage` mất khi đóng tab; `localStorage` còn mãi. | Token lưu ở `sessionStorage` (khóa `xianglingo-token`); bộ đếm rời tab khi thi lưu ở `localStorage`. |
| **Vite** | Công cụ chạy thử FE (`npm run dev`) và đóng gói (`npm run build`). | Phiên bản 8 |
| **npm / package.json** | Trình quản lý thư viện JavaScript / danh sách thư viện. | `frontend/package.json` |
| **CSS** | Ngôn ngữ trang trí giao diện: màu, cỡ chữ, bố cục. | `styles/*.css` trong từng tính năng |
| **Responsive / @media** | Giao diện tự co giãn theo kích thước màn hình (máy tính hoặc điện thoại). | `@media (max-width:560px)` trong `studentShell.css` |

### 1.4. Backend (Python / FastAPI)

| Thuật ngữ | Nghĩa đơn giản | Trong dự án |
|---|---|---|
| **Python** | Ngôn ngữ lập trình của backend. | |
| **FastAPI** | Thư viện Python để làm API nhanh. Viết `@router.post("/auth/login")` trên một hàm là có ngay 1 endpoint. | `backend/app/main.py` tạo ứng dụng |
| **Router** | Nhóm các endpoint của 1 mô-đun. `api/router.py` gom 19 router lại và thêm tiền tố `/api`. | `modules/*/router.py` |
| **Module (mô-đun)** | Một thư mục chứa trọn 1 nghiệp vụ (ví dụ `mock_tests` = Thi thử). | 21 thư mục trong `backend/app/modules/` |
| **Endpoint layer** | Tầng nhận HTTP: đọc dữ liệu gửi lên, kiểm tra quyền, gọi service, đổi lỗi thành mã HTTP. **Không** chứa nghiệp vụ. | `endpoints/*.py` |
| **Service layer** | Tầng chứa **toàn bộ nghiệp vụ**: quy tắc, chấm điểm, năng lượng, giao dịch. | `services/*.py` |
| **Repository** | Hàm chuyên đọc/ghi 1 loại dữ liệu trong CSDL. | `auth/repositories/` |
| **Schema / Pydantic** | "Khuôn" mô tả dữ liệu vào/ra. Gửi thiếu trường hoặc sai kiểu thì FastAPI tự trả **422**. | `schemas/*.py`, ví dụ `LoginRequest` |
| **Dependency (`Depends`)** | Cách FastAPI tự chạy một hàm trước endpoint, ví dụ lấy kết nối CSDL (`get_db`) hoặc kiểm tra người dùng (`require_student`). | `security/require_*.py` |
| **Exception (ngoại lệ)** | Lỗi được "ném" ra khi có chuyện bất thường (`raise`), và được "bắt" để xử lý (`try / except`). | `NotFoundError`, `ConflictError`, `RuleError` |
| **run_service** | Hàm dùng chung đổi lỗi nghiệp vụ thành mã HTTP: NotFound → 404, Rule → 422, Conflict → 409. | `modules/common/service_errors.py` |
| **SQLAlchemy / `text()`** | Thư viện Python để nói chuyện với CSDL. Dự án viết câu SQL thẳng trong `text("SELECT ...")` và truyền tham số `:id` để **chống SQL Injection**. | Khắp `services/` |
| **Session (`db`)** | Một "phiên làm việc" với CSDL trong 1 request. | `database/session.py` → `get_db` |
| **uvicorn** | Chương trình chạy máy chủ FastAPI. | `uvicorn app.main:app --reload` |
| **.env** | File cấu hình bí mật (mật khẩu CSDL, khóa API AI). **Không** đưa lên Git. | `backend/.env` |
| **requirements.txt** | Danh sách thư viện Python cần cài. | `backend/requirements.txt` |
| **Pure function (hàm thuần)** | Hàm chỉ tính toán từ đầu vào, không đụng CSDL, nên dễ kiểm thử. | `placement/services/adaptive_rules.py`, `recommendation_rules.py` |
| **Unit test / pytest** | Đoạn code tự kiểm tra code. `pytest` là công cụ chạy test. | `backend/tests/` (59 test đều đạt) |

### 1.5. Cơ sở dữ liệu (MySQL)

| Thuật ngữ | Nghĩa đơn giản | Trong dự án |
|---|---|---|
| **MySQL** | Hệ quản trị CSDL quan hệ (dữ liệu dạng bảng). | Phiên bản 8.4 |
| **SQL** | Ngôn ngữ truy vấn: `SELECT` (đọc), `INSERT` (thêm), `UPDATE` (sửa), `DELETE` (xóa). | |
| **Bảng (table) / dòng / cột** | Bảng = 1 loại dữ liệu; dòng = 1 bản ghi; cột = 1 thuộc tính. | `nguoi_dung`, `cau_hoi`… |
| **Khóa chính (PK)** | Cột định danh duy nhất mỗi dòng (thường là `id`). | |
| **Khóa ngoại (FK)** | Cột trỏ tới khóa chính của bảng khác, giữ liên kết hợp lệ. Ví dụ `luot_lam.nguoi_dung_id → nguoi_dung.id`. | |
| **UNIQUE (UQ)** | Không cho 2 dòng trùng giá trị. | `nguoi_dung.email` |
| **CHECK** | Ràng buộc giá trị hợp lệ. | `ck_cau_hoi_diem` |
| **Index (chỉ mục)** | "Mục lục" giúp tìm nhanh. | |
| **ENUM** | Cột chỉ nhận một số giá trị cố định. | `bo_de.loai`: `thua`, `bai`, `cuoi_thua`, `de_thi` |
| **Chuẩn hóa / 3NF** | Cách thiết kế bảng để **không lặp dữ liệu**: mỗi thông tin chỉ lưu 1 chỗ, mọi cột phụ thuộc trực tiếp vào khóa chính. | Cả 24 bảng đạt 3NF |
| **View** | "Bảng ảo" là một câu SELECT được đặt tên, giúp truy vấn gọn mà không lưu trùng. | 4 View, xem PHẦN 4 |
| **Trigger** | Đoạn lệnh CSDL **tự chạy** khi thêm hoặc sửa dòng. | 2 Trigger tự tắt cờ "đã kiểm tra audio" khi file audio bị đổi |
| **Transaction (giao dịch)** | Nhóm nhiều lệnh thành "tất cả hoặc không có gì". **commit** = chốt lưu; **rollback** = hủy hết nếu có lỗi. | Chấm câu và trừ năng lượng nằm chung 1 giao dịch |
| **`SELECT ... FOR UPDATE`** | **Khóa dòng** đang đọc cho tới khi commit, người khác phải chờ. | Khóa dòng `nguoi_dung` trước khi trừ hoặc cộng năng lượng |
| **Race condition** | Lỗi khi 2 yêu cầu chạy **cùng lúc** cùng sửa 1 dữ liệu (ví dụ bấm Nộp 2 lần, được cộng thưởng 2 lần). | Chống bằng `FOR UPDATE` và kiểm tra trạng thái |
| **Phiên bản (`ma_goc_id`, `phien_ban`)** | Sửa câu hỏi hoặc đề đã đăng thì tạo **bản mới**, giữ bản cũ để bài làm cũ không bị sai. | `cau_hoi`, `bo_de`, `tai_lieu` |
| **Sổ cái (ledger)** | Bảng ghi **mọi** lần cộng/trừ, để đối soát số dư. | `nhat_ky_thuong` (năng lượng và điểm KN) |

### 1.6. Bảo mật

| Thuật ngữ | Nghĩa đơn giản | Trong dự án |
|---|---|---|
| **Xác thực (Authentication)** | Kiểm tra "bạn là ai" (đăng nhập). | `auth/` |
| **Phân quyền (Authorization)** | Kiểm tra "bạn được làm gì" (vai trò). | `require_student`, `require_lecturer`, `require_admin` |
| **Hash (băm)** | Biến mật khẩu thành chuỗi không đảo ngược được. CSDL chỉ lưu chuỗi băm, không lưu mật khẩu thật. | `security/password_hasher.py` |
| **PBKDF2-SHA256** | Thuật toán băm chậm có chủ đích (600.000 vòng) để kẻ gian khó đoán thử hàng loạt. | |
| **Salt (muối)** | Chuỗi ngẫu nhiên (16 byte) trộn vào trước khi băm, để 2 người cùng mật khẩu vẫn ra chuỗi băm khác nhau. | |
| **Timing attack** | Đoán xem email có tồn tại không dựa vào **thời gian** phản hồi. Chống bằng cách luôn băm (dùng `_DUMMY_HASH`) kể cả khi email không có. | `authenticate_user.py` |
| **Token / JWT** | "Vé vào cửa" BE cấp sau khi đăng nhập. FE gửi kèm mỗi request trong header `Authorization: Bearer <token>`. JWT gồm dữ liệu và **chữ ký**, sửa là bị phát hiện. | `token_issuer.py`, `token_verifier.py` |
| **`sub`, `pv`, `exp` trong JWT** | `sub` = mã người dùng; `pv` = phiên bản phiên (khớp cột `phien_ban_phien`); `exp` = hạn dùng. | Khóa tài khoản, đổi vai trò, đổi hoặc quên mật khẩu đều tăng `phien_ban_phien`, nên mọi token cũ bị từ chối. |
| **OAuth / Google Sign-In** | Đăng nhập bằng tài khoản Google: Google cấp `id_token`, BE kiểm tra chữ ký với Google. | `integrations/google/id_token_verifier.py` |
| **One-time token** | Mã dùng 1 lần (xác minh email, đặt lại mật khẩu). | `security/one_time_token.py` |
| **Rate limit / throttle** | Giới hạn số lần gọi trong một khoảng thời gian. | Đăng nhập: `login_throttle.py`. Hỏi AI: `enforce_request_limit`. |
| **SQL Injection** | Kẻ gian chèn lệnh SQL vào ô nhập. Chống bằng tham số `:ten` thay vì cộng chuỗi. | |
| **IDOR / kiểm tra chủ sở hữu** | Đổi số `id` trên đường dẫn để xem dữ liệu của người khác. Chống bằng `WHERE nguoi_dung_id = uid`, nếu không khớp thì trả 404. | Mọi service học viên |

### 1.7. AI và học tập

| Thuật ngữ | Nghĩa đơn giản | Trong dự án |
|---|---|---|
| **LLM** | Mô hình ngôn ngữ lớn (AI trò chuyện). | Gemini, gọi qua thư viện OpenAI SDK (`integrations/ai/client.py`) |
| **Prompt / System prompt** | Câu lệnh gửi cho AI. System prompt là "luật" cố định (ví dụ: Xiang chỉ giảng về câu này, trả lời tiếng Việt). | `integrations/ai/prompts.py` |
| **Context (ngữ cảnh)** | Thông tin kèm theo để AI trả lời đúng câu hỏi: đề, đáp án, học viên chọn gì. | `ai_tutor/services/question_context.py` → `build_context` |
| **TTS (Text-to-Speech)** | Đọc chữ thành giọng nói. | Edge TTS: tạo audio bài Nghe và phát âm từ điển |
| **Adaptive test (thích ứng)** | Bài kiểm tra mà câu sau khó hay dễ tùy câu trước đúng hay sai. | Đánh giá đầu vào 10 câu, `adaptive_rules.py` |
| **SRS (lặp lại ngắt quãng)** | Ôn lại câu sai theo lịch để nhớ lâu. | Sổ tay câu sai: `can_on` → `cho_on_lai` → `da_cung_co` |
| **Gamification / dopamine** | Yếu tố trò chơi tạo động lực: năng lượng, điểm KN, nhiệm vụ ngày, mở khóa bài. | `nhat_ky_thuong`, `missions` |
| **Năng lượng (NL)** | Trả lời **sai** trong Ôn luyện thì bị trừ 1. Trần bình tăng theo cấp: 5 → 6 → 8 → 10. Hồi đầy mỗi ngày một lần. | `path_view.sync_user_energy` |
| **KN (kinh nghiệm)** | Điểm thưởng: xong bài ôn +10, xong kiểm tra cuối thửa +20, củng cố Sổ tay +1. | `nhat_ky_thuong.ly_do = kn_*` |
| **Thửa / Bài / Cuối thửa** | Thửa = một chặng trên bản đồ học; mỗi thửa có nhiều Bài ôn và 1 bài Kiểm tra cuối thửa. | `bo_de.loai` |

---

## PHẦN 2. Kiến trúc hệ thống

### 2.1. Kiến trúc 3 tầng và cổng AI

```
┌──────────────────────────────────────────────────────────────────────┐
│ TẦNG 1: GIAO DIỆN (Frontend), chạy trong trình duyệt                 │
│ React 19 + React Router 7 + Vite 8                                   │
│ 3 khu vực: Học viên (/hoc-vien), Giảng viên (/giang-vien),           │
│            Quản trị (/quan-tri)                                      │
└───────────────┬──────────────────────────────────────────────────────┘
                │ HTTP + JSON, header "Authorization: Bearer <JWT>"
                │ (Vite proxy chuyển /api và /media sang cổng 8000)
┌───────────────▼──────────────────────────────────────────────────────┐
│ TẦNG 2: XỬ LÝ (Backend), FastAPI (Python)                            │
│ main.py → api/router.py (tiền tố /api, gom 19 router)                │
│   endpoints/  : nhận HTTP, kiểm tra dữ liệu (Pydantic), kiểm tra     │
│                 vai trò, đổi lỗi thành mã HTTP                       │
│   services/   : nghiệp vụ, chấm điểm, năng lượng, giao dịch          │
│   grading/    : bộ chấm dùng chung (objective_grader, question_loader)│
│   security/   : băm mật khẩu, JWT, phân quyền                        │
└───────┬────────────────────────────────────────┬─────────────────────┘
        │ SQL (SQLAlchemy + PyMySQL)             │ HTTPS
┌───────▼──────────────────────┐   ┌─────────────▼─────────────────────┐
│ TẦNG 3: DỮ LIỆU (MySQL 8.4)  │   │ DỊCH VỤ NGOÀI (integrations/)     │
│ 24 bảng 3NF, 4 View,         │   │ • AI Gemini (qua OpenAI SDK)      │
│ 2 Trigger                    │   │ • Edge TTS (giọng đọc)            │
│ + thư mục tệp uploads/       │   │ • Google Sign-In                  │
│   và private_uploads/        │   │ • SMTP gửi email                  │
└──────────────────────────────┘   └───────────────────────────────────┘
```

**Cách nói khi bảo vệ (thuộc lòng):**
> "Hệ thống theo kiến trúc **client–server 3 tầng**. Frontend React chỉ lo hiển thị và gọi API. Backend FastAPI chia **theo mô-đun nghiệp vụ**, trong mỗi mô-đun tách tầng **endpoint** (nhận HTTP) và tầng **service** (nghiệp vụ). CSDL MySQL chuẩn 3NF lưu toàn bộ dữ liệu. AI được gọi qua **một cổng duy nhất** `integrations/ai/client.py`, nên đổi nhà cung cấp AI chỉ cần sửa một chỗ, và khi AI lỗi thì hệ thống vẫn chạy."

### 2.2. Vì sao chọn kiến trúc này (hội đồng hay hỏi)

- **Tách FE và BE:** mỗi bên phát triển và thay thế độc lập. Sau này làm app điện thoại vẫn dùng lại được API.
- **Chia theo mô-đun nghiệp vụ** (`auth`, `mock_tests`, `placement`…) thay vì chia theo loại file: muốn sửa Thi thử thì chỉ mở 1 thư mục.
- **Tách endpoint và service:** quy tắc nghiệp vụ không dính vào HTTP, dễ kiểm thử và dùng lại (ví dụ bộ chấm `grading/` dùng chung cho Ôn luyện, Thi thử, Sổ tay, Đánh giá đầu vào).
- **Viết SQL thẳng bằng `text()`** thay vì ORM phức tạp: thấy rõ câu truy vấn, kiểm soát được `FOR UPDATE` và giao dịch. Tham số `:x` vẫn chống SQL Injection.
- **Cổng AI riêng:** gom khóa API, thời gian chờ, thử lại và thông báo lỗi vào 1 chỗ.

### 2.3. Ba vai trò người dùng

| Vai trò | Mã trong `vai_tro` | Khu vực | Làm gì |
|---|---|---|---|
| Học viên | 1 `hoc_vien` | `/hoc-vien` | Đánh giá đầu vào, ôn luyện theo bản đồ, sổ tay câu sai, thi thử, hỏi Xiang, tài liệu, thống kê |
| Quản trị viên | 2 `quan_tri` | `/quan-tri` | Quản lý tài khoản (khóa/mở, đổi vai trò), mời Giảng viên, đổi tên vai trò, xem nhật ký |
| Giảng viên | 3 `giang_vien` | `/giang-vien` | Soạn cấp độ, từ vựng, câu hỏi (có AI hỗ trợ), bộ đề, lộ trình ôn, tài liệu; chấm Viết; xử lý báo lỗi và phúc khảo |

Người tự đăng ký (email hoặc Google) **luôn là Học viên** (`SELF_SIGNUP_ROLE`). Giảng viên chỉ được Quản trị viên **mời** tạo.

---

## PHẦN 3. Tổ chức mã nguồn

### 3.1. Thư mục gốc `D:\HSK_AI`

```
HSK_AI/
├── backend/                 ← Máy chủ Python
├── frontend/                ← Giao diện React
├── docs/                    ← Tài liệu (01–05 nghiệp vụ + file này)
└── xianglingo_schema.sql    ← Lệnh tạo 24 bảng, 4 View, 2 Trigger
```

### 3.2. Backend `backend/`

```
backend/
├── app/
│   ├── main.py            ← Điểm khởi động: tạo FastAPI, gắn /api, phục vụ /media (không bật CORS vì dùng proxy cùng gốc)
│   ├── api/router.py      ← Gom 19 router của các mô-đun, thêm tiền tố /api
│   ├── core/              ← Đọc cấu hình từ .env (config, auth_config, google_config, mail_config)
│   ├── database/          ← Kết nối CSDL
│   │   ├── session.py     ← engine + get_db (mở/đóng phiên CSDL cho mỗi request)
│   │   ├── named_lock.py  ← Khóa theo tên (chống 2 tiến trình làm cùng một việc)
│   │   ├── root_id.py     ← Tìm "mã gốc" của bản ghi có phiên bản
│   │   └── integrity.py   ← Đổi lỗi ràng buộc CSDL thành thông báo dễ hiểu
│   ├── security/          ← Bảo mật dùng chung
│   │   ├── password_hasher.py   ← Băm và kiểm tra mật khẩu PBKDF2
│   │   ├── password_policy.py   ← Luật mật khẩu mạnh
│   │   ├── token_issuer.py      ← Tạo JWT (sub, pv, exp)
│   │   ├── token_verifier.py    ← Kiểm tra chữ ký và hạn JWT
│   │   ├── current_user.py      ← Lấy người dùng từ token, so khớp pv, chặn tài khoản khóa
│   │   ├── require_roles.py     ← Kiểm tra vai trò
│   │   ├── require_student.py / require_lecturer.py / require_admin.py
│   │   ├── roles.py             ← HOC_VIEN=1, QUAN_TRI_VIEN=2, GIANG_VIEN=3
│   │   ├── one_time_token.py    ← Mã dùng 1 lần (xác minh email, quên mật khẩu)
│   │   ├── email_identity.py    ← Chuẩn hóa email (chữ thường, bỏ khoảng trắng)
│   │   └── client_ip.py         ← Lấy IP người gọi (để giới hạn đăng nhập)
│   ├── integrations/      ← Nói chuyện với dịch vụ bên ngoài
│   │   ├── ai/client.py   ← CỔNG AI DUY NHẤT: chat_completion, json_completion, thử lại khi lỗi
│   │   ├── ai/prompts.py  ← Các system prompt (luật cho AI)
│   │   ├── ai/media.py    ← Tạo ảnh và giọng đọc bằng AI/TTS
│   │   ├── email/smtp_sender.py      ← Gửi email
│   │   └── google/id_token_verifier.py ← Kiểm tra token Google
│   ├── storage/           ← Lưu tệp: static_media (công khai /media), private_files (riêng tư)
│   └── modules/           ← 21 MÔ-ĐUN NGHIỆP VỤ (xem 3.3)
├── uploads/               ← Ảnh, audio công khai (phục vụ qua /media)
├── private_uploads/       ← Tệp riêng tư (tài liệu chưa đăng), không truy cập trực tiếp được
├── scripts/               ← Công cụ phụ (nạp dữ liệu, tạo audio…)
├── tests/                 ← Kiểm thử tự động (pytest)
└── requirements.txt
```

**Bên trong một mô-đun luôn có dạng:**

```
modules/mock_tests/
├── router.py        ← Gom các endpoint của mô-đun
├── endpoints/       ← Hàm nhận HTTP (student_mock_tests.py)
├── services/        ← Nghiệp vụ (attempt_service.py, content.py…)
├── schemas/         ← Khuôn dữ liệu Pydantic (nếu có)
└── repositories/    ← Hàm đọc/ghi CSDL riêng (chỉ một số mô-đun có)
```

Quy ước tên file endpoint: `student_*.py` dành cho Học viên, `lecturer_*.py` cho Giảng viên, `admin_*.py` cho Quản trị.

### 3.3. 21 mô-đun Backend: mỗi mô-đun làm gì

| Mô-đun | Làm gì | Vai trò dùng |
|---|---|---|
| `auth` | Đăng ký, đăng nhập, Google, xác minh email, quên/đặt lại mật khẩu, `/auth/me` | Tất cả |
| `account_profile` | Hồ sơ cá nhân: đổi tên, nhắc học, đổi mật khẩu | Học viên |
| `admin` | Tài khoản, vai trò, nhật ký, mời Giảng viên | Quản trị |
| `hsk_levels` | Cấp độ HSK 1–4 (điểm tối đa, điểm đạt) | Giảng viên |
| `vocabulary` | Từ vựng HSK, nhập hàng loạt | Giảng viên |
| `questions` | Ngân hàng câu hỏi: soạn, đăng, ẩn, xóa nháp, AI sinh câu nháp, chất lượng câu | Giảng viên |
| `exam_authoring` | Soạn bộ đề thi thử (thủ công, AI theo phần, AI tạo cả đề chạy nền 6 bước) | Giảng viên |
| `practice_authoring` | Dựng bản đồ ôn luyện: thửa, bài, kiểm tra cuối thửa | Giảng viên |
| `materials` | Tài liệu học (PDF/ảnh/audio) và liên kết ngoài | GV soạn, HV xem |
| `media` | Tải lên ảnh/audio (kiểm tra chữ ký tệp) | Giảng viên |
| `writing_review` | Giảng viên chấm và phúc khảo câu Viết | Giảng viên |
| `content_reports` | Học viên báo lỗi nội dung hoặc xin phúc khảo; Giảng viên xử lý | Cả hai |
| `lecturer_dashboard` | Trang tổng quan Giảng viên | Giảng viên |
| `placement` | Đánh giá đầu vào thích ứng 10 câu, AI phân tích, đặt mục tiêu | Học viên |
| `practice` | Ôn luyện theo bản đồ: bài, kiểm tra vượt chặng, năng lượng, KN, hồ sơ năng lực | Học viên |
| `mistake_notebook` | Sổ tay câu sai (ôn lại), nhiệm vụ hằng ngày | Học viên |
| `mock_tests` | Thi thử: vào thi, làm bài, chuyển phần, nộp, chấm, kết quả, lịch sử, lộ trình, thống kê | Học viên |
| `ai_tutor` | Hỏi Xiang (gia sư AI), lưu hội thoại | Học viên |
| `grading` | **Bộ chấm dùng chung**: nạp câu hỏi, chấm trắc nghiệm/sắp xếp/điền, xáo phương án, ẩn đáp án | (nội bộ) |
| `search` | Từ điển tra cứu, phát âm | Học viên |
| `common` | Lỗi dùng chung (`run_service`), hàm SQL phụ (`in_params`) | (nội bộ) |

### 3.4. Frontend `frontend/src/`

```
frontend/src/
├── main.jsx              ← Điểm khởi động React (gắn App vào trang)
├── app/App.jsx           ← KHAI BÁO TOÀN BỘ ĐƯỜNG DẪN TRANG (bản đồ của FE)
├── routes/RequireRole.jsx ← Bảo vệ trang theo vai trò
├── layouts/              ← Khung chung: StudentLayout (menu Học viên, kiểm tra đã làm đầu vào chưa), khung GV, khung QT
├── shared/               ← Dùng chung
│   └── api/httpClient.js ← Gửi request: gắn token, đọc JSON, gặp 401 thì phát sự kiện "hết phiên"
├── styles/               ← CSS toàn cục
├── assets/               ← Hình ảnh tĩnh
└── features/             ← 15 TÍNH NĂNG, mỗi tính năng có cùng cấu trúc:
    └── <tính năng>/
        ├── api/          ← Hàm gọi API (ví dụ mockTestApi.js)
        ├── pages/        ← Các trang (…Page.jsx)
        ├── components/   ← Mảnh giao diện nhỏ
        ├── hooks/        ← Hook riêng
        ├── context/      ← (chỉ auth) AuthContext
        ├── styles/       ← CSS riêng
        └── utils/        ← Hàm phụ
```

| Tính năng FE | Tương ứng mô-đun BE |
|---|---|
| `auth` | `auth` |
| `admin` | `admin` |
| `lecturer` | `hsk_levels`, `vocabulary`, `questions`, `exam_authoring`, `practice_authoring`, `materials`, `writing_review`, `content_reports`, `lecturer_dashboard`, `media` |
| `placement` | `placement` |
| `home` | `practice` (hồ sơ năng lực) |
| `practice` | `practice` |
| `notebook` | `mistake_notebook` |
| `exam_catalog`, `mock_test` | `mock_tests` |
| `statistics` | `mock_tests` (`stats_service`) |
| `ai_tutor` | `ai_tutor` |
| `study_materials` | `materials` |
| `reports` | `content_reports` |
| `profile` | `account_profile` |
| `search` | `search` |

---

## PHẦN 4. Vai trò Frontend / Backend / CSDL

### 4.1. Frontend làm gì, và KHÔNG làm gì

**Làm:**
- Hiển thị giao diện cho 3 vai trò; điều hướng trang (`App.jsx`).
- Thu thập thao tác (chọn đáp án, gõ câu Viết) rồi gọi API qua `httpClient.js`.
- Giữ token trong `sessionStorage`, gửi kèm mỗi request; nhận 401 thì tự đăng xuất (`AuthContext`).
- Trải nghiệm thi: đồng hồ, khóa chiều Nghe → Đọc → Viết, toàn màn hình, đếm số lần rời tab (3 lần thì tự nộp), trình phát audio thi chỉ cho nghe theo quy định (`ProctoredAudioPlayer.jsx`).

**Không làm (cố ý):**
- **Không chấm điểm, không biết đáp án** trước khi chấm. Backend không gửi đáp án xuống.
- Không quyết định quyền. `RequireRole` chỉ để giao diện gọn; người gõ thẳng URL API vẫn bị BE chặn.

### 4.2. Backend làm gì

- **Xác thực và phân quyền** mọi request (`current_user`, `require_*`), kiểm tra **chủ sở hữu** dữ liệu.
- **Toàn bộ nghiệp vụ:** mở khóa bài, trừ/cộng năng lượng, KN, chọn câu thích ứng, chấm điểm, thăng cấp, nhiệm vụ ngày, phúc khảo.
- **Giao dịch và khóa dòng** để dữ liệu luôn đúng khi bấm nhanh hoặc bấm nhiều lần.
- **Gọi AI** (chấm Viết, Hỏi Xiang, phân tích đầu vào, soạn câu và đề) có dự phòng khi AI lỗi.
- Ẩn đáp án: xáo phương án, ẩn thứ tự mảnh câu sắp xếp (`question_loader.student_stem`, `_scramble_pieces`), ẩn pinyin câu Dịch ở HSK 3–4.

### 4.3. CSDL làm gì

- Lưu lâu dài **24 bảng** (4 nhóm):

| Nhóm | Bảng |
|---|---|
| Tài khoản & Quản trị (4) | `vai_tro`, `cap_do`, `nguoi_dung`, `nhat_ky_quan_tri` |
| Nội dung & Học liệu (7) | `nhom_kien_thuc`, `tai_lieu`, `tu_vung`, `cau_hoi`, `phuong_an`, `bo_de`, `bo_de_cau_hoi` |
| Học tập & Đánh giá (10) | `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `ket_qua_dau_vao`, `nhan_dinh_dau_vao`, `nhan_dinh_bang_chung`, `lich_su_thay_cau`, `so_tay`, `nhat_ky_thuong`, `goi_y_lo_trinh` |
| Tương tác & Phản hồi (3) | `hoi_thoai`, `tin_nhan`, `bao_loi` |

- **"Xương sống" cần nhớ:** `luot_lam` (1 lần làm bài/thi) → nhiều `cau_tra_loi` (từng câu trong lượt) → nhiều `ket_qua_cham` (các **lần** chấm: `code`, `ai`, `giang_vien`). Nhờ vậy phúc khảo chỉ cần **thêm một lần chấm mới**, không ghi đè lịch sử.
- **4 View:**
  - `v_ket_qua_hien_hanh`: lần chấm hoàn tất mới nhất của mỗi câu trả lời.
  - `v_cau_hoi`: câu con kế thừa cấp độ, kỹ năng, audio từ câu ngữ liệu cha.
  - `v_bai_on`: bài ôn kèm thông tin thửa.
  - `v_doi_soat_nang_luong`: số dư năng lượng đang lưu phải bằng số dư tính lại từ sổ cái.
- **2 Trigger:** `trg_cau_hoi_bi_audio` và `trg_cau_hoi_bu_audio` tự đặt `da_kiem_tra_audio = 0` khi file audio trống hoặc bị đổi, để bắt Giảng viên nghe kiểm tra lại.
- **Ràng buộc** UNIQUE, CHECK, khóa ngoại kép (`nhan_dinh_bang_chung`) giữ dữ liệu đúng **ngay cả khi code có lỗi**.

---

## PHẦN 5. Một yêu cầu đi từ đầu đến cuối: Đăng nhập

> Học kỹ luồng này. **Mọi chức năng khác đều đi giống hệt**, chỉ khác tên file.

```
[1] LoginPage.jsx               (features/auth/pages)
     Người dùng gõ email + mật khẩu, bấm "Đăng nhập"
        │ gọi
[2] login(email, password)      (features/auth/api/login.js)
        │ dùng httpClient gửi:  POST /api/auth/login   body JSON {email, password}
        │ (Vite proxy chuyển sang http://127.0.0.1:8000)
[3] main.py → api/router.py → auth/router.py
        │ FastAPI tìm hàm khớp "POST /auth/login"
[4] login()                     (backend/app/modules/auth/endpoints/login.py)
     a. Pydantic LoginRequest kiểm tra body (thiếu hoặc sai kiểu → 422)
     b. login_throttle.retry_after_seconds(): sai quá 5 lần/15 phút
        theo email hoặc 20 lần theo IP → 429 + Retry-After
     c. authenticate_user(db, email, password)
        (auth/services/authenticate_user.py)
          → find_user_by_email()  : SELECT bảng nguoi_dung
          → verify_password()     : PBKDF2 so chuỗi băm
            (email không tồn tại vẫn băm với _DUMMY_HASH, chống đoán theo thời gian)
          sai          → InvalidCredentialsError → ghi nhận lần sai → 401
          đúng nhưng bị khóa (trang_thai ≠ 1) → AccountLockedError → 403
     d. Đúng → login_throttle.reset(); issue_access_token():
        đọc phien_ban_phien, ký JWT {sub, pv, exp}
[5] Trả về JSON {access_token, user:{ma_nguoi_dung, ho_ten, email, vai_tro, ...}}
        │
[6] AuthContext lưu token vào sessionStorage, lưu user;
     điều hướng theo vai trò:
     1 → /hoc-vien, 3 → /giang-vien, 2 → /quan-tri
```

**Từ đó về sau, mỗi request:**
1. `httpClient` gắn `Authorization: Bearer <token>`.
2. Ở BE, `current_user` giải mã token, đọc `nguoi_dung`, kiểm tra tài khoản còn hoạt động và `pv` có bằng `phien_ban_phien` không. Sai thì trả 401.
3. `require_student`, `require_lecturer` hoặc `require_admin` kiểm tra vai trò. Sai thì trả 403.

**Trả lời 6 câu cho Đăng nhập:**
1. **Dữ liệu bắt đầu từ đâu?** Ô email và mật khẩu trên `LoginPage.jsx`.
2. **Đi qua thành phần nào?** `login.js` → `httpClient` → Vite proxy → `main.py` → `api/router.py` → `auth/endpoints/login.py` → `login_throttle`, `authenticate_user` → `find_user_by_email`, `password_hasher` → `token_issuer`.
3. **Xử lý ở đâu?** `authenticate_user.py` (so mật khẩu) và `token_issuer.py` (tạo vé).
4. **Lưu CSDL thế nào?** Đăng nhập **chỉ đọc** bảng `nguoi_dung`. Đếm số lần sai giữ trong bộ nhớ máy chủ (không ghi CSDL). Token không lưu CSDL; nó tự chứa `pv` để so với cột `phien_ban_phien`.
5. **Hợp lý chưa?** Hợp lý: mật khẩu chỉ lưu dạng băm; thông báo lỗi chung "email hoặc mật khẩu không đúng" để không lộ email nào tồn tại; trạng thái khóa chỉ được báo **sau khi** mật khẩu đúng. Hạn chế: bộ đếm sai nằm trong RAM nên khởi động lại máy chủ là mất (chạy nhiều máy chủ thì nên dùng Redis).
6. **Ngoại lệ đủ chưa?** Đủ: 422 (sai dữ liệu), 401 (sai thông tin), 403 (bị khóa), 429 (dò mật khẩu), 401 tự đăng xuất khi token cũ.

---

## PHẦN 6. Bảng tra 30 chức năng

> Cách đọc: **Trang FE → hàm API FE → HTTP API → Endpoint BE → Service → Bảng chính**.
> Đường dẫn BE rút gọn: `auth/...` nghĩa là `backend/app/modules/auth/...`.
> Đường dẫn FE rút gọn: `features/...` nghĩa là `frontend/src/features/...`.
> Ghi chú: phần lớn đường dẫn API là tiếng Việt không dấu (ví dụ `/api/thi-thu/...`). Muốn xem chính xác, mở file endpoint hoặc F12 → Network.

### A. Tài khoản và xác thực (mọi vai trò)

| # | Chức năng | Trang / Component FE | Hàm API FE | Endpoint BE (file:hàm) | Service xử lý | Bảng |
|---|---|---|---|---|---|---|
| 1 | Đăng ký | `auth/pages/RegisterPage.jsx` | `register()` (`auth/api/register.js`) → `POST /api/auth/register` | `auth/endpoints/register.py` | `register_user.register_user` (băm mật khẩu, gửi mail xác minh) | `nguoi_dung` |
| 2 | Xác minh email / gửi lại | Trang xác minh | `verifyEmail`, `resendVerification` | `auth/endpoints/...` | `verify_email`, `resend_verification` (mã dùng 1 lần) | `nguoi_dung` |
| 3 | Đăng nhập | `LoginPage.jsx` | `login()` → `POST /api/auth/login` | `auth/endpoints/login.py:login` | `login_throttle`, `authenticate_user`, `issue_access_token` | `nguoi_dung` (đọc) |
| 4 | Đăng nhập / liên kết Google | `LoginPage`, `ProfilePage` | `googleLogin` → `POST /api/auth/google`, `/api/auth/google/link` | `auth/endpoints/google_login.py`, `google_link.py` | `login_with_google`, `link_google_account` (kiểm tra `id_token` với Google) | `nguoi_dung` |
| 5 | Quên / đặt lại mật khẩu | `ForgotPasswordPage`, trang đặt lại | `requestPasswordReset`, `resetPassword` | `auth/endpoints/...` | `request_password_reset`, `reset_password` (tăng `phien_ban_phien`) | `nguoi_dung` |
| 6 | Hồ sơ cá nhân, đổi mật khẩu | `profile/pages/ProfilePage.jsx` | `getProfile`, `saveName`, `saveReminder`, `changePassword` (`profileApi`) | `account_profile/endpoints/student_profile.py` | `profile_service.*` (đổi mật khẩu thì tăng `pv` và trả token mới) | `nguoi_dung` |

### B. Quản trị viên

| # | Chức năng | Trang FE | Hàm API (`adminApi.js`) | Endpoint BE | Service | Bảng |
|---|---|---|---|---|---|---|
| 7 | Tổng quan quản trị | `AdminOverviewPage.jsx` | overview | `admin/endpoints/admin_accounts.py` | `admin_service.overview` | `nguoi_dung`, `nhat_ky_quan_tri` |
| 8 | Danh sách / chi tiết tài khoản | `AccountsPage`, `AccountDetail` | `get_accounts`, `get_account` | như trên | `list_accounts`, `account_detail` | `nguoi_dung` |
| 9 | Khóa / mở khóa, đổi vai trò | `AccountsPage`, `AccountDetail` | `lock`/`unlock`, `change_role` | như trên | `set_locked`, `set_role` (tăng `phien_ban_phien`, ghi nhật ký) | `nguoi_dung`, `nhat_ky_quan_tri` |
| 10 | Mời Giảng viên | `AccountsPage` | `create_lecturer`, `resend_invite` | như trên | `lecturer_invite.*` (gửi email đặt mật khẩu) | `nguoi_dung`, `nhat_ky_quan_tri` |
| 11 | Vai trò, nhật ký | `RolesPage`, `AdminLogPage` | `get_roles`, `put_role`, `get_logs` | như trên | `list_roles`, `rename_role`, `recent_logs` | `vai_tro`, `nhat_ky_quan_tri` |

### C. Giảng viên (soạn nội dung)

| # | Chức năng | Hàm API FE (`lecturerApi.js`) → Endpoint BE | Service | Bảng |
|---|---|---|---|---|
| 12 | Cấp độ HSK | `hsk_levels/endpoints/lecturer_levels.py` | thêm, sửa, ẩn cấp độ | `cap_do` |
| 13 | Từ vựng (có nhập hàng loạt) | `vocabulary/endpoints/lecturer_vocabulary.py` (gồm `import_words`) | thêm, sửa, nhập từ | `tu_vung` |
| 14 | Ngân hàng câu hỏi | `questions/endpoints/lecturer_questions.py` | `save_question.create_question` / `update_question_content` (đã đăng mà sửa thì tạo **phiên bản mới**); `question_status.publish` / `hide` / `show` / `delete_draft` | `cau_hoi`, `phuong_an` |
| 15 | AI sinh câu hỏi nháp | như trên | `ai_draft_service.suggest_plan` → `generate_drafts` → `chat_about_draft` → `review_drafts` → `approve_drafts` (Giảng viên **duyệt** mới vào ngân hàng) | `cau_hoi` (`nguon_noi_dung='soan_voi_ai'`, `nguoi_duyet_id`) |
| 16 | Chất lượng câu, tìm câu trùng; trợ lý AI | `QuestionQualityPage` → `quality_service.item_quality`, `find_similar`; `ai_assistant_service.ask_assistant` | thống kê tỉ lệ đúng/sai của từng câu | `cau_tra_loi`, `ket_qua_cham` |
| 17 | Bộ đề thi thử (thủ công) | `exam_authoring/endpoints/lecturer_exams.py` | `exam_service.*`, `listening_audio.build_for_exam_db` (ghép audio phần Nghe) | `bo_de`, `bo_de_cau_hoi` |
| 18 | AI tạo đề (theo phần, cả đề chạy nền) | `lecturer_exam_ai.py` → `ai_part_service.*`, `ai_media_service.make_image` / `make_audio`; `lecturer_exam_jobs.py` → `exam_job_service.*` | 6 bước: Soạn nội dung → Kiểm định → Tự sửa lỗi → Tạo hình → Tạo giọng đọc → Ghép bài Nghe (luật kiểm định ở `exam_checks.py`) | `bo_de`, `cau_hoi`, tệp `uploads/` |
| 19 | Bản đồ ôn luyện | `practice_authoring/endpoints/lecturer_practice.py` | `path_service.*` (thửa, bài, cuối thửa) | `bo_de` (`thua`, `bai`, `cuoi_thua`), `bo_de_cau_hoi` |
| 20 | Tài liệu học | `materials/endpoints/lecturer_materials.py`; tải tệp: `media/endpoints/upload_media.py` | `material_service.*` (có phiên bản; tệp chưa đăng lưu ở `private_uploads`) | `tai_lieu` |
| 21 | Chấm / phúc khảo câu Viết | `writing_review/endpoints/lecturer_writing.py` | `review_service.list_writing`, `get_writing_detail`, `claim_report`, `decide` (`giu_nguyen` hoặc `sua_diem`) | `ket_qua_cham` (thêm lần chấm `giang_vien`), `bao_loi`, `nhat_ky_thuong` |
| 22 | Xử lý báo lỗi nội dung | `content_reports/endpoints/lecturer_reports.py` | `list_reports`, `claim`, `resolve` | `bao_loi` |

### D. Học viên (học và thi)

| # | Chức năng | Trang FE | Hàm API FE → HTTP API | Endpoint BE | Service | Bảng |
|---|---|---|---|---|---|---|
| 23 | **Đánh giá đầu vào** | `placement/pages/PlacementTestPage.jsx`, `PlacementResultPage.jsx` | `placementApi.js`: `trang-thai`, `bat-dau`, `luot/{id}`, `tra-loi`, `bao-loi-am-thanh`, `phan-tich`, `ket-qua`, `muc-tieu` | `placement/endpoints/student_placement.py` | `placement_service.entry_gate` / `start_placement` / `get_session` / `submit_step` / `report_broken_audio` / `get_placement_result` / `save_target_level`; `adaptive_rules.*`; `placement_analyzer.analyze_placement` (AI) | `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `bao_loi`, `ket_qua_dau_vao`, `nhan_dinh_dau_vao`, `nhan_dinh_bang_chung`, `goi_y_lo_trinh`, `nguoi_dung` |
| 24 | Trang chủ, hồ sơ năng lực | `home/pages/StudentHomePage.jsx` | `getPersonalDashboard` → `GET /api/on-luyen/ho-so-ca-nhan` | `practice/endpoints/...` | `competency_service.get_personal_dashboard`, `recommendation_rules.select_today_lesson` | `luot_lam`, `cau_tra_loi`, `ket_qua_cham` |
| 25 | Bản đồ ôn luyện | `PracticeHomePage`, `PracticeMapPage` | `getPracticeOverview`, `getSkillPath` | `practice/endpoints/...` | `path_view.overview`, `path_view.skill_path` (mở khóa 3 tầng, năng lượng) | `bo_de`, `luot_lam`, `nguoi_dung` |
| 26 | **Làm bài ôn** | `practice/pages/LessonPage.jsx` | `startLesson`, `getLessonAttempt`, `checkAnswer`, `openLessonHint`, `markLessonSolutionViewed`, `abandonAttempt` | `practice/endpoints/...` | `lesson_service.start_lesson` / `get_attempt` / `check_answer` / `open_hint` / `mark_solution_viewed` / `abandon` | `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `so_tay`, `nhat_ky_thuong`, `nguoi_dung` |
| 27 | Kiểm tra vượt chặng / vượt cấp | `SkipTestPage` | `startSkip`, `saveAnswer`, `submitSkip`… | `practice/endpoints/...` | `skip_service.*`, `level_test_service.start` | `luot_lam`, `cau_tra_loi`, `nhat_ky_thuong` |
| 28 | **Sổ tay câu sai** và nhiệm vụ ngày | `NotebookPage`, `NotebookReviewPage`, `DailyMissions.jsx` | `notebookApi.js` | `mistake_notebook/endpoints/student_notebook.py` | `notebook_service.list_notebook` / `start_review` / `check_answer` / ...; `missions.list_missions` / `claim` | `so_tay`, `luot_lam`, `cau_tra_loi`, `nhat_ky_thuong` |
| 29 | **Thi thử** (vào thi, làm, nộp, kết quả, lịch sử, lộ trình, thống kê) | `MockTestLobbyPage`, `ExamSessionPage`, `ExamResultPage`, `ExamHistoryPage`, `StatisticsPage`, `RoadmapCard` | `mockTestApi.js`: `chon-cap`, `bat-dau`, `luot`, `tra-loi`, `chuyen-phan`, `nop`, `ket-qua`, `lich-su`; `getRoadmap`, `getMyStats` | `mock_tests/endpoints/student_mock_tests.py` | `attempt_service.get_exam_lobby` / `start_random_exam` / `get_attempt` / `save_answer` / `advance_section` / `submit_attempt` / `get_result` / `history`; `roadmap_service.get_roadmap`; `stats_service.student_stats` | `bo_de`, `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `goi_y_lo_trinh`, `nguoi_dung` (thăng cấp) |
| 30 | **Hỏi Xiang** (gia sư AI) | `ai_tutor/components/XiangChat.jsx` | `askXiang.js` → `POST /api/hoi-xiang` | `ai_tutor/endpoints/student_ai_tutor.py:ask` | `xiang_chat.ask_xiang` → `question_context.build_context` → `integrations/ai/client.chat_completion`; lưu bằng `conversation_store.save_exchange` | `hoi_thoai`, `tin_nhan` |

**Chức năng phụ của Học viên:**

| Chức năng | Đường đi | Bảng |
|---|---|---|
| Từ điển và phát âm | `DictionaryDialog.jsx` → `searchAll` (`searchApi.js`) → `GET /api/tim-kiem` → `search_service.search`; phát âm: `/api/tim-kiem/phat-am` → `pronounce_service.get_or_create_mp3` (Edge TTS, lưu tệp dùng lại) | `tu_vung` |
| Tài liệu học | `MaterialsPage` → `listMaterials`, `listExternal` → `materials/endpoints/student_materials.py` → `material_service.published_material_file` | `tai_lieu` |
| Báo lỗi / Xin phúc khảo | `ReportQuestionButton.jsx` → `sendReport` → `POST /api/bao-loi` → `content_reports/endpoints/student_reports.py:post_report`; xem lại: `MyReports` → `listMyReports` | `bao_loi` |

---

## PHẦN 7. Phân tích 6 câu hỏi cho chức năng chính

> Mẫu trả lời: **(1) Bắt đầu từ đâu → (2) Đi qua đâu → (3) Xử lý ở đâu → (4) Lưu thế nào → (5) Hợp lý chưa → (6) Ngoại lệ**

### 7.1. Đánh giá đầu vào thích ứng (10 câu)

**Nghiệp vụ:**
- Học viên mới phải làm 10 câu trước khi vào học. `StudentLayout` gọi `getPlacementGate` để kiểm tra.
- Câu sau khó hay dễ phụ thuộc câu trước đúng hay sai. Có 4 nhánh mỗi bước qua 6 bước chọn, nên có 4⁶ = 4.096 tổ hợp đường đi.
- Hết bài thì AI phân tích điểm mạnh, điểm yếu, đề xuất cấp và lộ trình.

1. **Bắt đầu:** nút "Bắt đầu" và đáp án học viên chọn trên `PlacementTestPage.jsx`.
2. **Đi qua:** `placementApi.js` → `POST .../bat-dau`, `.../tra-loi` → `placement/endpoints/student_placement.py` → `placement_service` → `adaptive_rules` (hàm thuần chọn cấp câu tiếp theo: `next_pair_target_order`, `writing_target_order`, `compute_slot_target_order`) → `grading` (chấm) → cuối cùng `placement_analyzer.analyze_placement` gọi AI.
3. **Xử lý:**
   - Chọn câu: `adaptive_rules.py`.
   - Chấm câu: `grading/objective_grader.py`.
   - Ẩn đáp án (xáo phương án; ẩn pinyin câu Dịch khi cấp ≥ 3; ẩn thứ tự mảnh câu sắp xếp): `placement_service._shape_current_step` và `question_loader.student_stem`.
   - Phân tích: `placement_analyzer`.
4. **Lưu:**
   - `luot_lam` (`loai_boc_cau='danh_gia_dau_vao'`, không gắn cấp hay kỹ năng).
   - Mỗi câu là 1 `cau_tra_loi` (có `cap_tham_do_id` = cấp đang thăm dò) và một `ket_qua_cham`.
   - Báo lỗi âm thanh: câu ghi `loi_ky_thuat` (không có `ket_qua_cham`) và một `bao_loi` cho Giảng viên. Không đổi câu.
   - Kết quả: `ket_qua_dau_vao` (trạng thái phân tích, cấp đề xuất), `nhan_dinh_dau_vao` (nhận định), `nhan_dinh_bang_chung` (câu nào chứng minh nhận định, khóa ngoại kép bắt buộc câu thuộc đúng lượt), `goi_y_lo_trinh`.
   - Mục tiêu học: `nguoi_dung.ks_cap_muc_tieu_id`, `ks_phut_moi_ngay`.
5. **Hợp lý:** 10 câu là đủ ngắn để không gây nản. Luật chọn câu là hàm thuần nên có unit test. AI chỉ **diễn giải** kết quả, không quyết định điểm. Bằng chứng ràng buộc ở mức CSDL.
6. **Ngoại lệ:**
   - Audio lỗi thật: nút "Báo lỗi âm thanh" chỉ hiện khi thẻ audio lỗi; backend kiểm tra tệp không có hoặc rỗng mới nhận, ghi `loi_ky_thuat` (không tính điểm, không tính là kiến thức yếu) rồi sang câu kế. Audio bình thường thì từ chối.
   - AI lỗi hoặc chưa cấu hình: `ket_qua_dau_vao.trang_thai_phan_tich = 'loi'`, vẫn có kết quả theo điểm; cột `ghi_chu_gioi_han` ghi hạn chế.
   - Mở lượt của người khác: 404.
   - Gửi lại cùng một câu: kiểm tra vị trí hiện tại.

### 7.2. Làm bài ôn luyện (bản đồ, năng lượng, KN)

**Nghiệp vụ:**
- Bản đồ gồm các thửa, mỗi thửa có nhiều Bài và 1 Kiểm tra cuối thửa. Mở khóa theo 3 tầng.
- Mỗi câu: bấm **Kiểm tra** thì chấm ngay. **Sai thì trừ 1 năng lượng** và câu vào **Sổ tay**.
- Có gợi ý 2 mức (`muc_goi_y`) và xem lời giải.
- Xong bài: +10 KN; xong cuối thửa: +20 KN.

1. **Bắt đầu:** học viên bấm bài trên `PracticeMapPage`, chọn hoặc gõ đáp án trên `LessonPage.jsx`, bấm "Kiểm tra".
2. **Đi qua:** `practiceApi` (`startLesson`, `checkAnswer`, `openLessonHint`…) → `practice/endpoints` → `lesson_service.check_answer` → `grading` (câu khách quan) hoặc `_grade_open_writing` (câu Viết, gọi AI) → `path_view.sync_user_energy`.
3. **Xử lý:** `lesson_service.check_answer`, theo thứ tự:
   - Kiểm tra lượt thuộc học viên và đang làm.
   - Chấm câu Viết bằng AI **trước, ngoài giao dịch**.
   - Chấm câu khách quan bằng code.
   - Nếu sai: khóa dòng người dùng `SELECT ... FOR UPDATE`, đồng bộ năng lượng, trừ 1 năng lượng, đưa câu vào `so_tay` (`ON DUPLICATE KEY UPDATE trang_thai='can_on'`).
   - Cập nhật `cau_tra_loi`, thêm `ket_qua_cham`, tiến vị trí câu.
   - Nếu là câu cuối: đánh dấu lượt `da_nop`, cộng KN; bài đạt thì có thể thưởng năng lượng.
   - Cuối cùng `db.commit()`.
4. **Lưu:**
   - `cau_tra_loi`: `xac_nhan_luc`, `nang_luong_tru`, `muc_goi_y`, `xem_loi_giai_luc`, `thoi_gian_lam_giay`.
   - `ket_qua_cham`: `nguon` = `code` hoặc `ai`.
   - `nguoi_dung.nang_luong`, `so_tay`, `nhat_ky_thuong` (`kn_bai`, `kn_cuoi_thua`…), `luot_lam.trang_thai`.
5. **Hợp lý:** Đáp án **không** xuống FE trước khi bấm Kiểm tra. Năng lượng có **sổ cái** và View đối soát `v_doi_soat_nang_luong`. Gọi AI ngoài giao dịch để không giữ kết nối CSDL lâu.
6. **Ngoại lệ:**
   - Bấm Kiểm tra 2 lần: câu đã xác nhận thì trả kết quả cũ, không trừ thêm.
   - Bấm song song: `FOR UPDATE` xếp hàng.
   - Hết năng lượng: không vào bài được.
   - AI lỗi: chấm Viết **dự phòng bằng code** (so với đáp án chấp nhận, kiểm tra từ bắt buộc, độ trùng từ), `nguon='code'`.
   - Bỏ bài giữa chừng: `abandon` đặt `da_bo`.
   - Câu bỏ qua: không mở Hỏi Xiang (tránh lộ đáp án).

### 7.3. Thi thử

**Nghiệp vụ:**
- Hệ thống **tự chọn ngẫu nhiên** một đề đã đăng theo **cấp hiện tại** của học viên (không cho chọn đề hay cấp).
- Cấu trúc:

| Cấp | Số câu | Thời gian | Điểm tối đa | Điểm đạt |
|---|---|---|---|---|
| HSK 1 | 40 câu | 40 phút | 200 | 120 |
| HSK 2 | 60 câu | 60 phút | 300 | 180 |
| HSK 3–4 | 70 câu | 85 phút | 300 | 180 |

- Làm **một chiều** Nghe → Đọc → Viết (không quay lại phần trước).
- Rời tab 3 lần thì tự nộp. Hết giờ thì tự nộp.
- Đạt thì **thăng cấp** và mở rộng bình năng lượng.

1. **Bắt đầu:** `MockTestLobbyPage` (bấm Bắt đầu) và các đáp án trên `ExamSessionPage.jsx` (từ component `ExamPaper.jsx`).
2. **Đi qua:** `mockTestApi.js` → `mock_tests/endpoints/student_mock_tests.py` → `attempt_service`: `start_random_exam` → `save_answer` (lưu từng câu khi chọn) → `advance_section` (chuyển phần) → `submit_attempt` → `get_result`. Bộ chấm `grading` và AI chấm Viết.
3. **Xử lý:**
   - Giờ làm bài tính **ở máy chủ** (`_remaining_seconds_sql`) nên sửa đồng hồ trên máy không gian lận được.
   - `submit_attempt`:
     - Nộp tay mà còn câu trống thì báo lỗi kèm số câu.
     - Chấm câu Viết bằng AI **trước, ngoài giao dịch** (`_prepare_writing_grades`).
     - Khóa lượt (`_lock_attempt`), kiểm tra lại trạng thái, rồi `_submit_locked` chấm toàn bài và `commit`.
   - `score_attempt` tính điểm từng kỹ năng rồi quy về thang điểm của cấp (200 hoặc 300).
4. **Lưu:**
   - `luot_lam`: `bat_dau_luc`, `nop_luc`, `trang_thai='da_nop'`, `ly_do_nop` = `nop_tay`, `het_gio` hoặc vi phạm.
   - `cau_tra_loi` và `ket_qua_cham` cho từng câu.
   - `goi_y_lo_trinh` (bài ôn đề xuất theo điểm yếu).
   - Thăng cấp: cập nhật `nguoi_dung` và `nhat_ky_thuong` (`thang_cap_nl`).
5. **Hợp lý:** Mô phỏng sát thi thật. Chống gian lận: đáp án không gửi xuống, giờ tính ở máy chủ, khóa chiều chuyển phần. Câu Viết chưa chấm xong thì **chưa tính đạt** (`so_cau_cho_cham`).
6. **Ngoại lệ:**
   - Nộp 2 lần hoặc 2 tab nộp cùng lúc: lần sau thấy `trang_thai ≠ dang_lam` thì trả trạng thái cũ.
   - Hết giờ: cho nộp dù còn câu trống.
   - Còn câu trống khi nộp tay: 422.
   - AI lỗi khi chấm Viết: dự phòng bằng code; học viên có thể **Xin phúc khảo**.
   - Mất mạng khi làm: đáp án đã lưu từng câu.
   - **Hạn chế đã biết:** đếm rời tab nằm ở trình duyệt (`localStorage`), người rành kỹ thuật có thể né. Bù lại, giờ thi và đáp án được kiểm soát ở máy chủ.

### 7.4. Sổ tay câu sai (ôn lặp lại) và nhiệm vụ ngày

**Nghiệp vụ:**
- Câu làm sai thì vào sổ tay với trạng thái `can_on`.
- Ôn đúng thì chuyển sang `cho_on_lai` (hẹn ngày ôn tiếp, `han_on`). Đúng tiếp thì thành `da_cung_co` (+1 KN).
- Ôn một phiên đạt từ 80% trở lên được +1 năng lượng, **tối đa 3 lần mỗi ngày** (`RECOVERY_DAILY_LIMIT`).
- Có 3 nhiệm vụ mỗi ngày, hoàn thành thì nhận thưởng.

1. **Bắt đầu:** `NotebookPage` (danh sách) và `NotebookReviewPage` (làm lại câu).
2. **Đi qua:** `notebookApi.js` → `mistake_notebook/endpoints/student_notebook.py` → `notebook_service` (`start_review`, `check_answer`…) → `grading`. Nhiệm vụ: `DailyMissions.jsx` → `missions.list_missions` / `claim`.
3. **Xử lý:** `notebook_service` chuyển trạng thái và tính `han_on`. `missions.claim` kiểm tra đã đủ điều kiện và chưa nhận trong ngày.
4. **Lưu:** `so_tay` (khóa duy nhất `nguoi_dung_id + cau_hoi_goc_id`, theo **câu gốc** nên sửa câu thành phiên bản mới vẫn giữ lịch sử), `luot_lam`, `cau_tra_loi`, `nhat_ky_thuong` (`nv_so_tay`, `hoi_so_tay`, `kn_cung_co`).
5. **Hợp lý:** Lặp lại ngắt quãng giúp nhớ lâu. Thưởng qua sổ cái nên đối soát được. Giới hạn 3 lần hồi năng lượng mỗi ngày chặn việc ôn đi ôn lại cùng một câu để "cày" năng lượng (đếm các dòng `hoi_so_tay` hôm nay trong `nhat_ky_thuong`, trong lúc đang khóa dòng người dùng `FOR UPDATE`).
6. **Ngoại lệ:** Nhận thưởng nhiệm vụ 2 lần: chặn theo ngày và lý do. Câu gốc bị ẩn: bỏ khỏi phiên ôn. Lượt của người khác: 404.

### 7.5. Hỏi Xiang (gia sư AI)

**Nghiệp vụ:**
- Chỉ mở **SAU khi chấm** (Ôn luyện: sau khi bấm Kiểm tra; Thi thử và Kiểm tra cuối thửa: sau khi nộp bài).
- Xiang chỉ giảng **về đúng câu đó**.
- Có giới hạn số lần hỏi.

1. **Bắt đầu:** học viên gõ câu hỏi trong `XiangChat.jsx`.
2. **Đi qua:** `askXiang.js` → `POST /api/hoi-xiang` → `ai_tutor/endpoints/student_ai_tutor.py:ask` → `xiang_chat.ask_xiang` → `question_context.build_context` (dựng ngữ cảnh: đề, phương án, học viên chọn gì, đáp án đúng, giải thích của Giảng viên) → `integrations/ai/client.chat_completion` → `conversation_store.save_exchange`.
3. **Xử lý:** `build_context` kiểm tra quyền và thời điểm. `xiang_chat` ghép system prompt (`prompts.py`) với lịch sử hội thoại rồi gọi AI.
4. **Lưu:** `hoi_thoai` (gắn 1–1 với `cau_tra_loi`) và `tin_nhan` (một dòng của học viên, một dòng của `xiang`; có `khoa_chong_lap` chống gửi trùng).
5. **Hợp lý:** Đáp án chỉ đưa cho AI **sau khi** học viên đã thấy kết quả, nên không thành công cụ gian lận. Ngữ cảnh lấy từ CSDL, không tin dữ liệu FE gửi lên.
6. **Ngoại lệ:**

| Tình huống | Phản hồi |
|---|---|
| Chưa Kiểm tra | 409 "Hãy bấm Kiểm tra trước…" |
| Câu đã bỏ qua | 409 |
| Cuối thửa hoặc Thi thử chưa nộp | 409 |
| Lượt của người khác | 404 |
| Hỏi quá nhanh hoặc quá nhiều | 429 |
| AI chưa cấu hình hoặc lỗi | Thông báo thân thiện (`AiNotConfiguredError`, `AiProviderError`). Client có thời gian chờ và thử lại khi bị giới hạn tốc độ. |

### 7.6. Phúc khảo câu Viết và báo lỗi nội dung

1. **Bắt đầu:** nút "Báo lỗi / Xin phúc khảo" (`ReportQuestionButton.jsx`, prop `writing` chỉ có ở câu Viết hoặc Dịch) trên `ExamPaper.jsx` hoặc `LessonPage.jsx`.
2. **Đi qua:** `sendReport` → `POST /api/bao-loi` → `student_reports.post_report`. Phía Giảng viên: `WritingReviewListPage` → `lecturer_writing.py` → `review_service.claim_report` → `decide`.
3. **Xử lý:**
   - `post_report` cho phép loại `cham_sai_viet` **chỉ** với câu `viet_mo` hoặc `dich_cau`; ghi `lan_bi_bao` = lần chấm hiện hành.
   - `decide`:
     - `giu_nguyen`: giữ điểm.
     - `sua_diem`: thêm một `ket_qua_cham` mới, `nguon='giang_vien'`. Nếu điểm mới **đạt** thì hoàn năng lượng và KN đã mất.
4. **Lưu:** `bao_loi` (`loai` = `cham_sai` hoặc `noi_dung`, trạng thái, người xử lý), `ket_qua_cham` (thêm lần mới, **không ghi đè**), `nhat_ky_thuong`.
5. **Hợp lý:** Có lịch sử chấm đầy đủ, minh bạch. View `v_ket_qua_hien_hanh` luôn lấy lần mới nhất.
6. **Ngoại lệ:** Phúc khảo câu trắc nghiệm: bị từ chối. Hai Giảng viên cùng nhận một báo cáo: `claim` chỉ cho một người. Báo trùng: chặn.

### 7.7. Giảng viên soạn câu hỏi và đề (có AI)

1. **Bắt đầu:** form trên `QuestionEditorPage` hoặc trang AI (`/giang-vien/cau-hoi/ai`, `/giang-vien/bo-de/ai…`).
2. **Đi qua:** `lecturerApi.js` → `questions/endpoints/lecturer_questions.py` hoặc `exam_authoring/endpoints/*` → `save_question`, `question_status`, `ai_draft_service`, `exam_job_service`.
3. **Xử lý:**
   - Luật câu hỏi ở `question_rules.py` (sai thì `RuleError` → 422).
   - Sửa câu đã đăng thì tạo **phiên bản mới** (`ma_goc_id`, `phien_ban`).
   - AI soạn đề chạy **nền** 6 bước và tự kiểm định (`exam_checks.py`).
4. **Lưu:** `cau_hoi`, `phuong_an`, `bo_de`, `bo_de_cau_hoi`; tệp ảnh và audio vào `uploads/`. Đổi audio thì Trigger tự tắt cờ `da_kiem_tra_audio`.
5. **Hợp lý:** AI chỉ tạo **nháp**, Giảng viên **duyệt** (`nguoi_duyet_id`, `duyet_luc`) mới vào ngân hàng, nên con người chịu trách nhiệm nội dung. Có phiên bản nên bài làm cũ không bị ảnh hưởng.
6. **Ngoại lệ:** Thiếu đáp án hoặc sai cấu trúc: 422. Đăng câu Nghe dùng Ôn luyện/Đầu vào mà thiếu tệp âm thanh, tệp không có trên máy chủ, hoặc Giảng viên chưa xác nhận đã nghe: 422 (`_check_listening_audio` trong `question_status.py`). Xóa câu đã đăng: chỉ cho **ẩn**, xóa được bản nháp. Tải tệp giả đuôi: bị kiểm tra chữ ký tệp. AI lỗi giữa chừng: công việc báo lỗi ở bước đó, có thể chạy lại.

### 7.8. Quản trị: khóa tài khoản, đổi vai trò

1. **Bắt đầu:** nút trên `AccountsPage` hoặc `AccountDetail`.
2. **Đi qua:** `adminApi.js` → `admin/endpoints/admin_accounts.py` (có `require_admin`) → `admin_service.set_locked` / `set_role`.
3. **Xử lý:** Cập nhật trạng thái hoặc vai trò, **tăng `phien_ban_phien`**, ghi nhật ký.
4. **Lưu:** `nguoi_dung` (`trang_thai`, `vai_tro_id`, `phien_ban_phien`), `nhat_ky_quan_tri`.
5. **Hợp lý:** Người bị khóa bị **đá ra ngay**: request kế tiếp có `pv` cũ nên trả 401 và FE tự đăng xuất.
6. **Ngoại lệ:** Không có quyền: 403. Tài khoản không tồn tại: 404. Mọi thao tác có nhật ký để truy vết.

---

## PHẦN 8. Bảo mật và xử lý ngoại lệ

### 8.1. Bảo mật đã làm (đếm trên đầu ngón tay)

1. **Mật khẩu:** PBKDF2-SHA256, 600.000 vòng, muối 16 byte; chống đoán theo thời gian bằng `_DUMMY_HASH`; có luật mật khẩu mạnh.
2. **Phiên đăng nhập:** JWT có chữ ký, có hạn, có `pv`. Khóa tài khoản, đổi vai trò, đổi mật khẩu hoặc đặt lại mật khẩu đều **vô hiệu hóa mọi token cũ**.
3. **Chống dò mật khẩu:** tối đa 5 lần sai / 15 phút / email và 20 lần / IP, sau đó trả 429.
4. **Phân quyền 2 lớp:**
   - FE `RequireRole` (giao diện).
   - BE `require_student`, `require_lecturer`, `require_admin` (bảo mật thật), cộng với kiểm tra **chủ sở hữu** từng lượt bài (sai thì trả 404).
5. **Chống gian lận:**
   - Không gửi đáp án trước khi chấm.
   - Xáo phương án và mảnh câu sắp xếp; ẩn pinyin câu Dịch ở HSK 3–4.
   - Giờ thi tính ở máy chủ.
   - Hỏi Xiang chỉ mở sau khi chấm.
6. **Dữ liệu:**
   - Truy vấn có tham số (chống SQL Injection).
   - Giao dịch và `FOR UPDATE` (chống cộng trừ trùng).
   - Ràng buộc CSDL.
7. **Tệp:** kiểm tra chữ ký tệp khi tải lên; tài liệu chưa đăng nằm ở `private_uploads`, không mở thẳng được.
8. **Bí mật:** khóa API và mật khẩu CSDL nằm trong `backend/.env`, không đưa lên Git.

### 8.2. Cơ chế xử lý ngoại lệ chung

```
service ném lỗi nghiệp vụ           endpoint đổi thành HTTP            FE hiển thị
──────────────────────              ───────────────────────            ───────────
NotFoundError        ───run_service──►  404                ──httpClient──► thông báo lỗi
RuleError(message)   ───────────────►  422 + message                     (đọc "detail")
ConflictError(msg)   ───────────────►  409 + message
Pydantic sai kiểu    ───(FastAPI)───►  422
Token sai / pv cũ    ───current_user─►  401  ─────────────────────────────► tự đăng xuất
Sai vai trò          ───require_*───►  403
AI lỗi / chưa cấu hình ─────────────►  thông báo thân thiện hoặc dự phòng chấm bằng code
Lỗi giữa giao dịch   ─── try/except: db.rollback(); raise ───► dữ liệu không bị ghi dở
```

### 8.3. Hạn chế đã biết (nói thật thì được điểm)

- Đếm rời tab khi thi nằm ở trình duyệt. Hướng phát triển: ghi sự kiện về máy chủ.
- Giới hạn đăng nhập và giới hạn hỏi AI lưu trong RAM. Hướng phát triển: Redis khi chạy nhiều máy chủ.
- Cổng "phải làm đánh giá đầu vào" chặn ở giao diện (`StudentLayout`).
- Chưa cấu hình HTTPS và CORS cho môi trường chạy thật (hiện chạy trên máy cá nhân).
- Phụ thuộc chất lượng AI khi chấm Viết. Bù lại có phúc khảo và Giảng viên chấm lại.

---

## PHẦN 9. Câu hỏi Hội đồng hay hỏi

**1. Hệ thống em có kiến trúc như thế nào?**
→ Đọc thuộc khung ở PHẦN 2.1: client–server 3 tầng, BE chia theo mô-đun và tách endpoint/service, AI qua một cổng duy nhất.

**2. Em tổ chức code ra sao? Muốn sửa chức năng Thi thử thì mở đâu?**
→ BE: `backend/app/modules/mock_tests/` (endpoint `student_mock_tests.py`, nghiệp vụ `services/attempt_service.py`). FE: `frontend/src/features/mock_test/` (`pages/ExamSessionPage.jsx`, `api/mockTestApi.js`).

**3. Frontend và Backend giao tiếp thế nào?**
→ Qua REST API bằng HTTP và JSON, có token JWT ở header `Authorization`. Khi chạy thử, Vite proxy chuyển `/api` sang FastAPI.

**4. Vì sao không chấm điểm ở Frontend cho nhanh?**
→ Vì FE nằm trên máy người dùng, ai cũng sửa được bằng F12. Chấm ở FE nghĩa là phải gửi đáp án xuống, mà như vậy là lộ đáp án. Nên mọi việc chấm và quyết định đều ở BE.

**5. Mật khẩu lưu thế nào? Nếu lộ CSDL thì sao?**
→ Chỉ lưu chuỗi băm PBKDF2-SHA256 600.000 vòng có muối riêng. Lộ CSDL cũng không đảo ngược được, và đoán thử hàng loạt thì rất chậm.

**6. Admin khóa một học viên đang đăng nhập thì sao?**
→ `set_locked` tăng `phien_ban_phien`. Request kế tiếp của học viên mang `pv` cũ nên `current_user` trả 401, và FE tự đăng xuất. Bị khóa có hiệu lực **ngay lập tức**.

**Học viên ôn Sổ tay đi ôn lại để lấy năng lượng được không?**
→ Không. Mỗi lượt ôn đạt từ 80% được +1 năng lượng nhưng **tối đa 3 lần mỗi ngày**. Hệ thống đếm số dòng `hoi_so_tay` hôm nay trong sổ cái `nhat_ky_thuong`, việc đếm diễn ra khi đã khóa dòng người dùng nên bấm song song cũng không vượt được. Trang Sổ tay hiện "Hồi năng lượng hôm nay: x/3".

**Làm sao đảm bảo audio câu Nghe không bị lỗi khi đến tay học viên?**
→ Khi đăng câu Nghe dùng cho Ôn luyện hoặc Đánh giá đầu vào, backend kiểm tra tệp âm thanh có thật trên máy chủ và bắt Giảng viên bấm xác nhận đã nghe; khi đó mới bật cờ `da_kiem_tra_audio = 1`. Sau này đổi tệp thì 2 Trigger tự hạ cờ về 0. Học viên gặp audio lỗi thật khi làm Đánh giá đầu vào thì bấm "Báo lỗi âm thanh": câu đó không tính điểm, không đổi sang câu khác.

**7. Học viên bấm "Kiểm tra" 2 lần thật nhanh có bị trừ 2 năng lượng không?**
→ Không. Câu đã xác nhận (`xac_nhan_luc`) thì trả kết quả cũ. Việc trừ năng lượng nằm trong giao dịch có `SELECT ... FOR UPDATE` trên dòng người dùng, nên 2 request chạy tuần tự. Thêm nữa, View `v_doi_soat_nang_luong` đối soát số dư với sổ cái.

**8. Vì sao 24 bảng? Có nhiều quá không?**
→ Thiết kế chuẩn 3NF, mỗi bảng một khái niệm, không lặp dữ liệu. Ví dụ tách `ket_qua_cham` khỏi `cau_tra_loi` để lưu được nhiều lần chấm (máy, AI, Giảng viên phúc khảo). 4 View giúp truy vấn gọn mà không phá chuẩn.

**9. View và Trigger dùng để làm gì?**
→ View: `v_ket_qua_hien_hanh` (lần chấm mới nhất), `v_cau_hoi` (câu con kế thừa từ ngữ liệu cha), `v_bai_on`, `v_doi_soat_nang_luong`. Trigger: đổi file audio thì tự bỏ cờ "đã kiểm tra audio", buộc Giảng viên nghe lại.

**10. Sửa một câu hỏi đã có học viên làm thì bài làm cũ có bị sai không?**
→ Không. Câu đã đăng khi sửa sẽ tạo **phiên bản mới** (`ma_goc_id`, `phien_ban`). Bài cũ vẫn trỏ phiên bản cũ. Sổ tay theo **câu gốc** nên vẫn liền mạch.

**11. AI bị lỗi hoặc hết hạn mức thì hệ thống ra sao?**
→ Mọi lời gọi AI đi qua `integrations/ai/client.py`, có thời gian chờ và thử lại khi bị giới hạn. Lỗi thì ném `AiProviderError`, hiện thông báo thân thiện. Chấm Viết **dự phòng bằng code**. Phân tích đầu vào vẫn có kết quả theo điểm. Học viên có thể xin phúc khảo.

**12. Làm sao để AI không giúp học viên gian lận?**
→ Hỏi Xiang chỉ mở sau khi chấm hoặc nộp bài (`question_context.build_context` trả 409 nếu chưa). Ngữ cảnh lấy từ CSDL. System prompt buộc Xiang chỉ giảng về câu đó.

**13. Đánh giá đầu vào "thích ứng" là gì?**
→ Câu sau chọn theo kết quả câu trước (đúng thì lên cấp khó hơn, sai thì xuống), do các hàm thuần trong `adaptive_rules.py`. 10 câu nhưng có 4.096 đường đi, xác định nhanh trình độ.

**14. Chống gian lận khi thi thử thế nào?**
→ Không gửi đáp án; giờ tính ở máy chủ; khóa chiều Nghe → Đọc → Viết; toàn màn hình; rời tab 3 lần tự nộp; audio thi giới hạn. Hạn chế: đếm rời tab ở trình duyệt.

**15. Hệ thống có mở rộng được không?**
→ Có:
- Thêm cấp HSK 5–6 chỉ là thêm dữ liệu `cap_do` và câu hỏi.
- Thêm chức năng thì thêm một mô-đun và đăng ký router.
- Đổi nhà cung cấp AI chỉ sửa `integrations/ai`.
- API tách riêng nên làm được app di động.
- Khi đông người dùng: chuyển giới hạn tần suất sang Redis, chạy nhiều máy chủ.

**16. Em kiểm thử thế nào?**
→ 59 unit test bằng pytest trong `backend/tests/` (năng lượng, bảo mật phiên, chống lộ đáp án câu sắp xếp…). Kiểm thử thủ công theo kịch bản `docs/04_kich_ban_kiem_thu.md`. Kiểm tra giao diện trên máy tính và điện thoại.

**17. Sao dùng SQL thuần (`text()`) mà không dùng ORM?**
→ Thấy rõ câu truy vấn, tối ưu được, kiểm soát `FOR UPDATE` và giao dịch. Vẫn an toàn nhờ tham số `:ten`. Đánh đổi: viết dài hơn.

**18. Tạo động lực (dopamine) cho học viên bằng gì?**
→ Bản đồ mở khóa dần, năng lượng, KN, 3 nhiệm vụ mỗi ngày, Sổ tay đổi trạng thái "đã củng cố", thăng cấp khi thi đạt, lộ trình gợi ý sau mỗi bài thi.

---

## PHẦN 10. Mở code ra chỉ trong 30 giây

Khi hội đồng nói "em mở code chức năng X":

1. **Biết đường dẫn API?** Trong VS Code, bấm `Ctrl+Shift+F` và tìm phần cuối đường dẫn, ví dụ `"/nop"` hoặc `hoi-xiang`, giới hạn thư mục `backend/app/modules`. Kết quả là file endpoint.
2. **Biết tên trang?** Bấm `Ctrl+P` và gõ `ExamSession` để mở `ExamSessionPage.jsx`. Tìm chữ `Api.` hoặc `await` để thấy hàm gọi API.
3. **Từ endpoint sang service:** đặt con trỏ vào tên hàm service (ví dụ `submit_attempt`) và bấm `F12` (Go to Definition).
4. **Muốn chỉ ra bảng:** trong service tìm `INSERT INTO`, `UPDATE`, `FROM`.
5. **Muốn chứng minh trên web:** mở trang, bấm F12, vào tab **Network**, thao tác, rồi bấm vào dòng `/api/...` để xem **Payload** (dữ liệu gửi đi) và **Response** (dữ liệu trả về). Chỉ cho hội đồng thấy đáp án **không** có trong Response trước khi chấm.

**Chạy hệ thống (nếu phải demo):**

```powershell
cd D:\HSK_AI\backend; .\.venv\Scripts\activate; uvicorn app.main:app --reload --port 8000
```

```powershell
cd D:\HSK_AI\frontend; npm run dev
```

Sau đó mở `http://localhost:5173` (MySQL phải đang chạy).

---

## PHẦN 11. Thẻ nhớ 1 trang

```
KIẾN TRÚC  : React 19 (FE) ⇄ REST/JSON + JWT ⇄ FastAPI (BE) ⇄ MySQL 8.4 (24 bảng 3NF, 4 View, 2 Trigger)
             + cổng AI duy nhất integrations/ai/client.py (Gemini), Edge TTS, Google Sign-In, SMTP
CODE       : BE modules/<mô-đun>/{endpoints, services, schemas} – 21 mô-đun, 19 router, ~166 API
             FE features/<tính năng>/{pages, api, components, hooks, styles} – App.jsx khai báo đường dẫn
CÂU THẦN CHÚ: Page.jsx → api/*.js → /api/... → endpoints/*.py → services/*.py → bảng
VAI TRÒ    : 1 Học viên · 2 Quản trị · 3 Giảng viên; tự đăng ký = Học viên; GV do QT mời
BẢO MẬT    : PBKDF2 600k + muối · JWT {sub, pv, exp} · pv tăng khi khóa/đổi quyền/đổi MK
             · 5 sai/15 phút → 429 · require_* + kiểm tra chủ sở hữu (404)
CHỐNG GIAN : không gửi đáp án trước khi chấm · xáo phương án/mảnh câu · giờ thi ở máy chủ
             · Xiang chỉ sau khi chấm/nộp (409)
DỮ LIỆU ĐÚNG: giao dịch + SELECT…FOR UPDATE · sổ cái nhat_ky_thuong + v_doi_soat_nang_luong
             · phiên bản ma_goc_id/phien_ban
XƯƠNG SỐNG : luot_lam → cau_tra_loi → ket_qua_cham (nhiều lần: code/ai/giang_vien) → v_ket_qua_hien_hanh
ĐẦU VÀO    : 10 câu thích ứng (adaptive_rules) · 4^6 = 4.096 đường · AI phân tích, có bằng chứng
ÔN LUYỆN   : Kiểm tra → sai: −1 năng lượng + vào Sổ tay · bài +10 KN · cuối thửa +20 KN
             · trần năng lượng 5→6→8→10
SỔ TAY     : can_on → cho_on_lai → da_cung_co (+1 KN) · 3 nhiệm vụ/ngày
             · ôn đạt ≥ 80% → +1 năng lượng, tối đa 3 lần/ngày
THI THỬ    : đề ngẫu nhiên theo cấp · HSK1 40c/40'/200 (đạt 120) · HSK2 60c/60'/300 (180)
             · HSK3-4 70c/85'/300 (180) · Nghe→Đọc→Viết một chiều · rời tab 3 lần nộp · đạt = thăng cấp
PHÚC KHẢO  : bao_loi cham_sai (chỉ Viết/Dịch) → GV giu_nguyen / sua_diem (thêm lần chấm mới, đạt thì hoàn NL + KN)
NGOẠI LỆ   : NotFound 404 · Rule 422 · Conflict 409 · token 401 (FE tự đăng xuất) · quyền 403
             · AI lỗi → dự phòng · lỗi giữa chừng → rollback
HẠN CHẾ    : đếm rời tab ở trình duyệt · giới hạn tần suất trong RAM · chưa HTTPS/CORS thật
```

**Chúc bạn bảo vệ thành công! 加油 (jiā yóu)!**
