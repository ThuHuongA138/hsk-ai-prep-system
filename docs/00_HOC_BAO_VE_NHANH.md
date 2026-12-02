# Xianglingo — Tài liệu học hiểu hệ thống và phản biện trước Hội đồng

> **Mục đích:** giúp người mới chưa biết code hiểu hệ thống đang chạy như thế nào, tự mở đúng mã nguồn và trình bày được dữ liệu đi từ giao diện qua Backend tới CSDL. Đây là tài liệu học hệ thống duy nhất; khi cần xác nhận quy tắc nghiệp vụ chi tiết, đối chiếu `docs/02_quy_tac_nghiep_vu.md`, lược đồ `xianglingo_schema.sql` và code được dẫn tại từng mục.
>
> **Quy tắc đọc:** tài liệu mô tả những gì đã kiểm tra trong repo hiện tại. Nếu tài liệu khác còn ghi khác code, mục “Điểm cần nói trung thực” sẽ nêu rõ; không học thuộc một chi tiết còn mâu thuẫn.

---

## Mục lục

1. [Cách học và cách trả lời khi bị hỏi](#1-cách-học-và-cách-trả-lời-khi-bị-hỏi)
2. [Xianglingo là hệ thống gì?](#2-xianglingo-là-hệ-thống-gì)
3. [Kiến trúc tổng thể: Frontend — Backend — CSDL](#3-kiến-trúc-tổng-thể-frontend--backend--csdl)
4. [Bản đồ mã nguồn thực tế](#4-bản-đồ-mã-nguồn-thực-tế)
5. [CSDL: dữ liệu nào nằm ở đâu?](#5-csdl-dữ-liệu-nào-nằm-ở-đâu)
6. [Luồng 1 — Đăng nhập và quyền truy cập](#6-luồng-1--đăng-nhập-và-quyền-truy-cập)
7. [Luồng 2 — Đánh giá đầu vào 10 câu](#7-luồng-2--đánh-giá-đầu-vào-10-câu)
8. [Luồng 3 — Trang chủ, năng lực và bài học hôm nay](#8-luồng-3--trang-chủ-năng-lực-và-bài-học-hôm-nay)
9. [Luồng 4 — Bản đồ và bài Ôn luyện](#9-luồng-4--bản-đồ-và-bài-ôn-luyện)
10. [Luồng 5 — Bắt đầu cấp, vượt thửa và vượt chặng](#10-luồng-5--bắt-đầu-cấp-vượt-thửa-và-vượt-chặng)
11. [Luồng 6 — Thi thử](#11-luồng-6--thi-thử)
12. [Luồng 7 — Sổ tay câu sai và nhiệm vụ](#12-luồng-7--sổ-tay-câu-sai-và-nhiệm-vụ)
13. [Luồng 8 — Hỏi Xiang](#13-luồng-8--hỏi-xiang)
14. [Luồng 9 — Giảng viên soạn nội dung, Quản trị và phúc khảo](#14-luồng-9--giảng-viên-soạn-nội-dung-quản-trị-và-phúc-khảo)
15. [Bảo mật, lỗi và xử lý tình huống](#15-bảo-mật-lỗi-và-xử-lý-tình-huống)
16. [Đánh giá cách hiện thực: điểm tốt, đánh đổi, giới hạn](#16-đánh-giá-cách-hiện-thực-điểm-tốt-đánh-đổi-giới-hạn)
17. [Câu hỏi phản biện thường gặp và cách trả lời](#17-câu-hỏi-phản-biện-thường-gặp-và-cách-trả-lời)
18. [Bài tập tự kiểm tra trước buổi báo cáo](#18-bài-tập-tự-kiểm-tra-trước-buổi-báo-cáo)
19. [Mở đúng mã nguồn trong một phút](#19-mở-đúng-mã-nguồn-trong-một-phút)
20. [Tóm tắt cần nhớ](#20-tóm-tắt-cần-nhớ)

---

## 1. Cách học và cách trả lời khi bị hỏi

### 1.1 Đừng học thuộc tên file trước khi hiểu ý nghĩa

Khi thầy hỏi một chức năng, hãy trả lời theo thứ tự sau:

1. **Người dùng làm gì?** Ví dụ: học viên nhập đáp án và bấm “Kiểm tra”.
2. **Frontend chịu trách nhiệm gì?** Thu thập câu trả lời, hiển thị trạng thái, gọi API.
3. **API nào nhận dữ liệu?** Nêu phương thức HTTP và đường dẫn.
4. **Backend xử lý ở đâu?** Endpoint nhận yêu cầu; service kiểm tra quy tắc và thực hiện nghiệp vụ.
5. **Dữ liệu nào được đọc/ghi?** Nêu bảng hoặc quan hệ chính.
6. **Nếu lỗi thì sao?** Nêu ít nhất một lỗi đầu vào, lỗi quyền hoặc lỗi dịch vụ ngoài.
7. **Vì sao làm như vậy?** Nêu lợi ích và đánh đổi, không khẳng định “tối ưu tuyệt đối”.

Câu trả lời mẫu ngắn:

> “Khi bấm Kiểm tra, trang `LessonPage.jsx` gửi đáp án qua `practiceApi.js` tới `POST /api/on-luyen/luot/{id}/kiem-tra`. Endpoint `student_practice.py` xác thực học viên rồi gọi `lesson_service.check_answer`. Service kiểm tra lượt và câu, chấm, cập nhật `cau_tra_loi`/`ket_qua_cham`; nếu sai có thể cập nhật năng lượng và Sổ tay trong cùng transaction. Nếu gửi lặp, lượt sai chủ sở hữu, bài đã kết thúc hoặc chấm AI không có kết quả thì Backend xử lý tương ứng thay vì tin giao diện.”

### 1.2 Từ điển thật ngắn

| Từ | Nói đơn giản | Ví dụ trong dự án |
|---|---|---|
| Frontend (FE) | Phần người dùng nhìn và thao tác trong trình duyệt | React, `frontend/src/features/...` |
| Backend (BE) | Máy chủ nhận yêu cầu, kiểm tra quyền và thực hiện luật | FastAPI, `backend/app/...` |
| CSDL | Nơi lưu lâu dài tài khoản, nội dung và tiến độ | MySQL, `xianglingo_schema.sql` |
| API | Hợp đồng/cửa giao tiếp FE–BE | `POST /api/auth/login` |
| Endpoint | Hàm Python nhận một API cụ thể | `auth/endpoints/login.py:login` |
| Service | Hàm xử lý nghiệp vụ phía máy chủ | `practice/services/lesson_service.py:check_answer` |
| Request / Response | Dữ liệu gửi lên / dữ liệu trả về | JSON trong HTTP |
| JWT | Token được ký, dùng chứng minh phiên đăng nhập | `security/token_issuer.py` |
| Transaction | Nhóm thay đổi CSDL: cùng lưu hoặc cùng hủy | `commit()` / `rollback()` |
| Migration/seed | Script thay đổi cấu trúc hoặc nạp dữ liệu ban đầu | `backend/scripts/` |
| Unit test | Kiểm tra một hàm/luật nhỏ, thường không chạy toàn bộ web | `backend/tests/` |

**Phân biệt quan trọng:** Route FE như `/hoc-vien/on-luyen` chỉ là địa chỉ màn hình trong React. API BE như `/api/on-luyen/tong-quan` là địa chỉ HTTP. Hai loại route không phải một.

---

## 2. Xianglingo là hệ thống gì?

Xianglingo là nền tảng luyện thi HSK 1–4. Học viên làm đánh giá đầu vào, học theo bản đồ bốn kỹ năng, thi thử, ôn lại câu sai và hỏi trợ giảng Xiang. Giảng viên quản lý nội dung, còn Quản trị viên quản lý tài khoản và vai trò.

### Ba vai trò

| Vai trò | Trách nhiệm chính | Khu vực giao diện |
|---|---|---|
| Học viên | Đánh giá, ôn luyện, thi thử, xem kết quả, dùng Sổ tay và hỏi Xiang | `/hoc-vien` |
| Giảng viên | Quản lý cấp độ, từ vựng, câu hỏi, bộ đề, bản đồ bài học, tài liệu; xử lý chấm/báo lỗi | `/giang-vien` |
| Quản trị viên | Quản lý tài khoản, khóa/mở, chuyển vai trò, mời Giảng viên và xem nhật ký | `/quan-tri` |

Tự đăng ký tạo vai trò Học viên. Mã vai trò nội bộ được định nghĩa trong `backend/app/security/roles.py`; không nên suy ra quyền chỉ từ tên hiển thị trên giao diện.

### Các nhóm chức năng người dùng nhìn thấy

- **Công khai:** trang giới thiệu, đăng ký/đăng nhập, tra từ.
- **Học viên:** Trang chủ, Lộ trình ôn, Sổ tay câu sai, Thi thử, Kết quả & Thống kê, Tài liệu, Cá nhân.
- **Giảng viên:** nội dung HSK, câu hỏi, AI hỗ trợ soạn nháp, đề thi, lộ trình, học liệu, chấm Viết, báo lỗi.
- **Quản trị:** tài khoản, vai trò và nhật ký quản trị.

---

## 3. Kiến trúc tổng thể: Frontend — Backend — CSDL

```text
Học viên / Giảng viên / Quản trị viên
                 │ thao tác trên trình duyệt
                 ▼
┌───────────────────────────────────────────────┐
│ FRONTEND — React 19 + React Router + Vite     │
│ Page/Component → api/*.js → shared httpClient │
│ Hiển thị, lấy input, điều hướng, trạng thái   │
└──────────────────────┬────────────────────────┘
                       │ HTTP + JSON; token Bearer nếu cần
                       │ Dev: Vite proxy /api, /media
                       ▼
┌───────────────────────────────────────────────┐
│ BACKEND — Python + FastAPI                    │
│ main.py → api/router.py → module router       │
│ endpoint → xác thực/kiểm tra dữ liệu → service│
│ service → luật nghiệp vụ, chấm, transaction   │
└──────────┬───────────────────────┬────────────┘
           │ SQL                   │ HTTPS / dịch vụ ngoài
           ▼                       ▼
┌─────────────────────┐  ┌─────────────────────────────┐
│ MySQL + PyMySQL     │  │ AI tương thích OpenAI API, │
│ 24 bảng, 4 View,    │  │ Google, SMTP, TTS/media   │
│ 2 Trigger           │  │ theo cấu hình             │
└─────────────────────┘  └─────────────────────────────┘
```

### Vai trò và ranh giới

**Frontend** chịu trách nhiệm:
- Vẽ trang, lấy input, hiển thị loading/rỗng/lỗi và điều hướng.
- Gọi API qua `frontend/src/shared/api/httpClient.js`.
- Giữ token trong `sessionStorage`, gắn header `Authorization: Bearer ...`.
- Có thể hỗ trợ UX như đồng hồ, điều hướng câu thi, báo vi phạm rời tab; nhưng trạng thái có thể sửa ở trình duyệt nên không phải hàng rào bảo mật đủ mạnh.

**Backend** chịu trách nhiệm:
- Xác thực token, phân quyền vai trò, kiểm tra người dùng sở hữu lượt làm.
- Kiểm tra dữ liệu và quy tắc nghiệp vụ; chấm bài và tính quyền lợi.
- Đọc/ghi MySQL, thực hiện transaction, khóa dòng khi cần.
- Gọi dịch vụ AI hoặc email thông qua phần tích hợp.

**CSDL** chịu trách nhiệm:
- Lưu tài khoản, câu hỏi/đề, lượt làm/câu trả lời/kết quả chấm, Sổ tay, nhật ký và phản hồi.
- Dùng PK/FK/UNIQUE/CHECK để hạn chế dữ liệu mồ côi hoặc trùng.
- View hỗ trợ truy vấn; Trigger đặt lại cờ xác nhận audio khi audio thay đổi.

### Công nghệ được xác nhận trong repo

- FE: React 19, React Router 7, Vite 8 — xem `frontend/package.json`.
- BE: Python, FastAPI, SQLAlchemy 2, PyMySQL, Uvicorn — xem `backend/requirements.txt`.
- CSDL: MySQL/InnoDB, thiết kế trong `xianglingo_schema.sql`.
- Lớp truy vấn dùng `sqlalchemy.text()` với SQL có tham số ở nhiều service; **không mô tả dự án là ORM model-first**.
- Khi chạy dev, `frontend/vite.config.js` proxy `/api` và `/media` tới `http://127.0.0.1:8000`. Đây là cấu hình phát triển, không chứng minh cấu hình production.
- AI gọi qua `backend/app/integrations/ai/client.py` theo giao thức OpenAI-compatible; cấu hình có thể trỏ Gemini, Groq hoặc endpoint tương thích. Không nên khẳng định hiện chỉ hỗ trợ một hãng AI.

---

## 4. Bản đồ mã nguồn thực tế

### 4.1 Cây thư mục cấp cao

```text
D:/HSK_AI/
├── frontend/
│   └── src/
│       ├── app/App.jsx                # Các route trang
│       ├── features/                  # Tính năng React theo miền
│       ├── layouts/                   # Khung theo vai trò
│       ├── routes/RequireRole.jsx     # Chặn route FE theo vai trò
│       └── shared/                    # httpClient, component, hook, navigation
├── backend/
│   └── app/
│       ├── main.py                    # Khởi tạo FastAPI, mount router/media
│       ├── api/router.py              # Gom 19 router dưới /api
│       ├── core/                      # Cấu hình
│       ├── database/                  # Engine/session và tiện ích MySQL
│       ├── security/                  # JWT, hash, quyền
│       ├── integrations/              # AI, email, Google
│       ├── storage/                   # Media công khai/tệp riêng tư
│       └── modules/                   # 21 miền nghiệp vụ
├── xianglingo_schema.sql              # Lược đồ CSDL hiện tại
└── docs/                              # Tài liệu học và đặc tả nghiệp vụ
```

### 4.2 Một yêu cầu đi qua code như thế nào?

Ví dụ học viên kiểm tra một câu ôn:

```text
LessonPage.jsx
  → features/practice/api/practiceApi.js
  → shared/api/httpClient.js
  → POST /api/on-luyen/luot/{luot_id}/kiem-tra
  → app/api/router.py
  → modules/practice/endpoints/student_practice.py:check
  → modules/practice/services/lesson_service.py:check_answer
  → modules/grading + SQL/MySQL
  → JSON response về Page.jsx
```

Mô hình này giúp biết chỗ cần mở khi hỏi, nhưng **không phải mọi tính năng đều có đủ một file api, một endpoint và một service có tên giống nhau**. Ví dụ một số service nằm trong nhiều file nhỏ; một số endpoint gọi service dùng chung.

### 4.3 Backend chia theo nghiệp vụ

`backend/app/modules/` hiện có **21 thư mục mô-đun**. Một số mô-đun không tự có router vì là thư viện dùng chung.

| Mô-đun | Công việc chính | File nên mở đầu tiên |
|---|---|---|
| `auth` | Đăng nhập, đăng ký, Google, xác minh email, đặt lại mật khẩu | `endpoints/login.py`, `services/authenticate_user.py` |
| `account_profile` | Hồ sơ và thiết lập học viên | `endpoints/student_profile.py`, `services/profile_service.py` |
| `admin` | Tài khoản, vai trò, nhật ký, mời giảng viên | `endpoints/admin_accounts.py`, `services/admin_service.py` |
| `hsk_levels` | Danh mục cấp độ HSK | `endpoints/lecturer_levels.py` |
| `vocabulary` | Từ vựng | `endpoints/lecturer_vocabulary.py` |
| `questions` | Câu hỏi, kiểm tra quy tắc, phiên bản, AI nháp | `endpoints/lecturer_questions.py`, `services/save_question.py`, `services/question_status.py` |
| `exam_authoring` | Soạn đề thi và AI tạo đề/media | `services/exam_service.py`, `services/exam_checks.py`, `services/exam_job_service.py` |
| `practice_authoring` | Soạn thửa và bài ôn | `endpoints/lecturer_practice.py`, `services/path_service.py` |
| `materials` | Tài liệu học | `endpoints/student_materials.py`, `services/material_service.py` |
| `media` | Nhận tệp tải lên | `endpoints/upload_media.py` |
| `writing_review` | Chấm lại/phúc khảo bài tự luận | `endpoints/lecturer_writing.py`, `services/review_service.py` |
| `content_reports` | Báo lỗi nội dung | `endpoints/student_reports.py`, `endpoints/lecturer_reports.py` |
| `lecturer_dashboard` | Tổng quan Giảng viên | `endpoints/overview.py` |
| `placement` | Đánh giá đầu vào và phân tích | `services/placement_service.py`, `adaptive_rules.py`, `placement_analyzer.py` |
| `practice` | Bản đồ, bài ôn, năng lượng, năng lực | `services/lesson_service.py`, `path_view.py`, `competency_service.py` |
| `mistake_notebook` | Sổ tay và nhiệm vụ ngày | `services/notebook_service.py`, `missions.py` |
| `mock_tests` | Thi thử, thống kê, lộ trình | `services/attempt_service.py`, `stats_service.py`, `roadmap_service.py` |
| `ai_tutor` | Hỏi Xiang, dựng ngữ cảnh, lưu hội thoại | `services/question_context.py`, `services/xiang_chat.py` |
| `grading` | Bộ tải câu hỏi/chấm dùng chung | `backend/app/modules/grading/` |
| `search` | Từ điển và phát âm | `services/search_service.py`, `pronounce_service.py` |
| `common` | Schema, lỗi và hàm SQL dùng chung | `service_errors.py`, `schemas/`, `sql_helpers.py` |

Thông thường endpoint là cửa nhận HTTP, còn luật nằm ở service; tuy nhiên không được nói tuyệt đối rằng endpoint “không có logic gì” — endpoint còn kiểm tra schema, dependency quyền, chuyển lỗi HTTP và đôi chỗ điều phối.

### 4.4 Frontend chia theo tính năng

`frontend/src/features/` hiện có **15 thư mục tính năng**. Tìm route trang trong `app/App.jsx`; tìm phần gọi API trong `features/<feature>/api/`; gọi mạng chung tại `shared/api/httpClient.js`.

| Tính năng FE | Phần tương ứng chủ yếu ở BE |
|---|---|
| `auth` | `auth` |
| `home` | `practice` (dashboard/năng lực), và thông tin dùng chung |
| `placement` | `placement` |
| `practice` | `practice` |
| `mock_test`, `exam_catalog` | `mock_tests` |
| `notebook` | `mistake_notebook` |
| `ai_tutor` | `ai_tutor` |
| `lecturer` | nhiều mô-đun nội dung/soạn đề/chấm |
| `admin` | `admin` |
| `statistics` | `mock_tests` |
| `study_materials` | `materials` |
| `profile` | `account_profile` |
| `reports` | `content_reports` |
| `search` | `search` |

Một tính năng FE có thể gọi nhiều mô-đun BE; bảng này mô tả quan hệ chính, không phải ánh xạ 1-1.

---

## 5. CSDL: dữ liệu nào nằm ở đâu?

Lược đồ hiện có **24 bảng vật lý, 4 View và 2 Trigger**. Con số được đếm trong `xianglingo_schema.sql`; khi thuyết trình vẫn nên hiểu quan hệ thay vì chỉ đọc số lượng.

### 5.1 Những bảng quan trọng nhất

| Bảng | Nghĩa dễ hiểu | Dùng khi nào |
|---|---|---|
| `nguoi_dung` | Tài khoản, vai trò, trạng thái, năng lượng và mục tiêu | Đăng nhập, hồ sơ, quyền lợi |
| `vai_tro` | Danh mục vai trò | Kiểm tra quyền |
| `cap_do` | HSK 1–4, điểm tối đa và điểm đạt | Đầu vào, thi thử, mở cấp |
| `cau_hoi` | Câu hỏi, nội dung, cấp/kỹ năng/dạng và phiên bản | Soạn và làm bài |
| `phuong_an` | Lựa chọn hoặc đáp án/biến thể được chấp nhận | Chấm bài |
| `bo_de` | Bài ôn, thửa, cuối thửa hoặc đề thi | Nội dung làm bài |
| `bo_de_cau_hoi` | Câu nào thuộc bộ đề, thứ tự và phần thi | Dựng bài/đề |
| `luot_lam` | Một lần làm một bài/đề/đánh giá | Trạng thái, thời gian và kết quả lượt |
| `cau_tra_loi` | Một câu trong một lượt: đáp án, trạng thái, hỗ trợ | Lưu diễn biến từng câu |
| `ket_qua_cham` | Lịch sử các lần chấm một câu | Code/AI/Giảng viên; không ghi đè kết quả cũ |
| `so_tay` | Trạng thái cần ôn của câu gốc theo học viên | Lặp lại ngắt quãng |
| `nhat_ky_thuong` | Sổ cái thay đổi năng lượng và KN | Đối soát thưởng/trừ |
| `ket_qua_dau_vao` | Trạng thái phân tích và cấp đề xuất | Đánh giá đầu vào |
| `nhan_dinh_dau_vao` | Nhận định năng lực | Kết quả phân tích |
| `nhan_dinh_bang_chung` | Liên kết nhận định tới câu chứng minh | Truy vết kết luận |
| `goi_y_lo_trinh` | Bài/tài liệu được đề xuất | Gợi ý ôn tập |
| `bao_loi` | Báo lỗi hoặc xin phúc khảo | Quy trình học viên–giảng viên |
| `hoi_thoai`, `tin_nhan` | Hội thoại và tin nhắn | Hỏi Xiang |
| `nhom_kien_thuc` | Nhóm nội dung/kiến thức | Cá nhân hóa và thống kê |
| `nhat_ky_quan_tri` | Nhật ký hành động quản trị | Kiểm toán tài khoản |
| `tai_lieu`, `tu_vung` | Học liệu và từ điển | Thư viện và tra cứu |
| `lich_su_thay_cau` | Dấu vết lịch sử thay câu (bảng vẫn có trong schema) | Dữ liệu lưu vết cũ/chức năng liên quan |

### 5.2 Quan hệ “xương sống” của việc học

```text
nguoi_dung (một học viên)
  └── luot_lam (nhiều lần làm)
       └── cau_tra_loi (nhiều câu trong lượt)
            └── ket_qua_cham (0..n lần chấm theo thời gian)
```

`v_ket_qua_hien_hanh` lấy kết quả chấm hoàn tất mới nhất để dùng khi hiển thị/tính năng lực; các lần chấm cũ vẫn giữ để truy vết và phúc khảo. `ma_goc_id`/`phien_ban` giúp sửa nội dung mà giữ được bản cũ cho lịch sử.

### 5.3 Bốn View và hai Trigger

- `v_ket_qua_hien_hanh`: kết quả chấm hiện hành theo câu trả lời.
- `v_cau_hoi`: gom thông tin câu con và ngữ liệu/cấp/kỹ năng liên quan.
- `v_bai_on`: thông tin bài ôn cùng thửa/cấp/kỹ năng.
- `v_doi_soat_nang_luong`: so số dư hiện tại với các phát sinh để phát hiện mất cân bằng.
- `trg_cau_hoi_bi_audio`, `trg_cau_hoi_bu_audio`: khi audio bị xóa/thay, hạ cờ xác nhận nghe kiểm tra để giảng viên xác nhận lại.

Không nói “View là bảng lưu dữ liệu riêng”: View là truy vấn được đặt tên. Trigger chạy ở CSDL khi có thay đổi phù hợp.

---

## 6. Luồng 1 — Đăng nhập và quyền truy cập

### Đường đi trong code

```text
LoginPage.jsx
 → features/auth/api/login.js
 → shared/api/httpClient.js
 → POST /api/auth/login
 → modules/auth/endpoints/login.py:login
 → services/authenticate_user.py:authenticate_user
 → repositories/find_user_by_email.py
 → security/password_hasher.py:verify_password
 → security/token_issuer.py:issue_access_token
 → JSON token + user
 → AuthContext lưu token trong sessionStorage
```

### Backend làm gì?

1. Pydantic `LoginRequest` kiểm tra dữ liệu đầu vào.
2. `login_throttle.py` giới hạn đăng nhập sai: tối đa 5 lần theo email và 20 lần theo IP trong 15 phút.
3. `authenticate_user` chuẩn hóa email, lấy tài khoản và xác minh mật khẩu đã băm PBKDF2-SHA256.
4. Nếu email không tồn tại hoặc mật khẩu sai, vẫn chạy phép băm giả `_DUMMY_HASH` và trả lỗi chung để giảm rò rỉ thông tin qua thời gian phản hồi.
5. Nếu đúng, Backend phát token JWT gồm `sub` (mã người dùng), `pv` (phiên bản phiên), `iat`, `exp`.
6. `AuthContext` lưu token trong `sessionStorage`. Khi tải lại trang, FE hỏi `GET /api/auth/me` để xác nhận token còn hợp lệ.

### Mỗi request đã đăng nhập

`httpClient` gắn Bearer token. Backend `get_current_user` kiểm chữ ký/hạn token, đọc người dùng hiện tại và so `pv` với `nguoi_dung.phien_ban_phien`. Sau đó `require_student`, `require_lecturer` hoặc `require_admin` kiểm tra vai trò. `RequireRole.jsx` ở FE chỉ bảo vệ điều hướng; quyền thật phải được kiểm tra ở Backend.

**Khi sai:** 401 token/đăng nhập, 403 vai trò hoặc tài khoản khóa, 429 vượt giới hạn. Một số thao tác thay vai trò/đổi mật khẩu tăng `phien_ban_phien` khiến token cũ bị thu hồi.

**Đánh đổi:** rate limit đăng nhập hiện lưu trong bộ nhớ tiến trình (`login_throttle.py`), vì vậy restart làm mất bộ đếm và không phù hợp nhiều worker nếu không có kho chia sẻ.

---

## 7. Luồng 2 — Đánh giá đầu vào 10 câu

### Mục đích và nguyên tắc

Bài đánh giá giúp chọn điểm bắt đầu học. Code hiện dùng **10 câu tự luận/điền/sắp xếp**, không phải khảo sát trắc nghiệm 8 câu. AI chấm một số câu diễn đạt tự do và tạo nhận định; **AI không quyết định cấp HSK**. Cấp đầu ra do luật xác định trong `adaptive_rules.py`.

### Đường đi trong code

```text
PlacementTestPage.jsx
 → features/placement/api/placementApi.js
 → /api/danh-gia-dau-vao/...
 → placement/endpoints/student_placement.py
 → placement_service.py: start_placement / submit_step
 → adaptive_rules.py + grading / short_answer_grading.py
 → placement_analyzer.py: analyze_placement
 → ket_qua_dau_vao, nhan_dinh_*, goi_y_lo_trinh
```

### 10 câu gồm những gì?

Theo `adaptive_rules.SLOT_SPEC`: 3 Từ vựng (`dien_chu`), 3 Đọc (`dich_cau`), 2 Nghe (`dich_cau`, cần audio), 2 Viết (dịch câu và sắp xếp). Câu được lấy từ ngân hàng đang đăng, đúng mục đích sử dụng và không lặp trong phiên.

Câu sau có thể khác độ khó theo câu trước. Mở đầu các bậc thang ở HSK 2; câu sau điều chỉnh dựa kết quả câu trước và cấp thực tế của câu được rút. Nếu thiếu câu nghe có audio, code có thứ tự dự phòng sang câu phù hợp; phải ghi nhận rằng câu dự phòng thuộc kỹ năng thực tế của câu, không giả thành câu Nghe.

### Chấm và xếp cấp

- Câu khách quan được chấm bằng code.
- Câu dịch/tự luận có so biến thể được duyệt, sau đó có thể hỏi AI nhị phân, và có lớp từ khóa/dự phòng theo code. Xem `short_answer_grading.py:grade_meaning`.
- Cấp bắt đầu do `adaptive_rules.propose_starting_level_order()` tính từ câu được trả lời và chấm đạt. Kỹ năng yếu cũng có luật xác định, không để mô hình tự đặt.
- `placement_analyzer.analyze_placement()` lưu kết quả chấm, cấp đề xuất, ghi chú giới hạn dữ liệu, nhận định, bằng chứng và gợi ý bài học. Trước khi gọi AI tổng hợp, code chủ động kết thúc giao dịch đọc để không giữ kết nối MySQL trong lúc chờ mạng.

### CSDL liên quan

- `luot_lam`: phiên đánh giá.
- `cau_tra_loi`: vị trí, câu hỏi, câu trả lời, cấp thăm dò, trạng thái bỏ qua/lỗi kỹ thuật.
- `ket_qua_cham`: kết quả khách quan/tự luận.
- `ket_qua_dau_vao`: trạng thái phân tích và cấp được tính.
- `nhan_dinh_dau_vao` + `nhan_dinh_bang_chung`: nhận định cùng câu bằng chứng.
- `goi_y_lo_trinh`: các đề xuất ôn.

### Cổng vào và ngoại lệ

`StudentLayout` gọi API trạng thái đầu vào để điều hướng học viên mới; Backend `require_placed_student` được dùng ở một số endpoint bắt đầu bài Ôn luyện/Vượt và bắt đầu Thi thử. Học viên cũ có tiến độ học hợp lệ không bị ép làm lại. Phiên đang làm có thể tiếp tục; phiên phân tích lỗi có thể thử lại theo UI/API.

Audio thật bị thiếu/rỗng được xử lý như lỗi kỹ thuật, không tính là sai kiến thức; gọi báo lỗi khi tệp vẫn tồn tại sẽ bị từ chối ở service. Bỏ qua là trạng thái riêng, không phải lỗi audio. API kiểm tra lượt thuộc đúng học viên.

### Câu nói mẫu

> “Luật chọn câu nằm ở `placement_service.py` và các hàm thuần trong `adaptive_rules.py`. Mỗi thao tác được lưu vào `cau_tra_loi`; câu tự luận được phân tích ở `placement_analyzer.py`. AI hỗ trợ chấm/viết nhận định nhưng luật `propose_starting_level_order` mới là nơi tính cấp. Như vậy cấp đề xuất có thể kiểm thử và tái lập, còn AI không tự nâng cấp người học.”

---

## 8. Luồng 3 — Trang chủ, năng lực và bài học hôm nay

Trang chủ Học viên là một trang tổng hợp dữ liệu, không phải nơi tự quyết định mọi nghiệp vụ.

### Đường đi

```text
StudentHomePage.jsx
 → practiceApi.getPersonalDashboard()
 → GET /api/on-luyen/ho-so-ca-nhan
 → student_practice.personal_dashboard
 → competency_service.get_personal_dashboard
 → recommendation_rules.select_today_lesson
 → dữ liệu lượt làm, kết quả chấm, đề xuất và hồ sơ
```

`competency_service` đọc các lượt đã nộp và dữ liệu câu trả lời để lập hồ sơ theo kỹ năng/nhóm kiến thức. `recommendation_rules.select_today_lesson()` là hàm thuần: nhận hồ sơ, mục tiêu và danh sách bài ứng viên; chọn bài theo thứ tự ưu tiên và sinh lý do từ số liệu. Hàm này không cần gọi AI.

### Câu trả lời mẫu

> “Trang chủ lấy dashboard từ API `/api/on-luyen/ho-so-ca-nhan`. Backend tổng hợp dữ liệu ở `competency_service.py`, sau đó `recommendation_rules.py` chọn bài phù hợp. Vì hàm chọn bài là thuần, em có thể kiểm tra nó với các hồ sơ giả định mà không cần MySQL hoặc AI.”

Khi số liệu còn ít, hệ thống phải nói rõ hạn chế dữ liệu, không diễn giải một vài câu trả lời thành kết luận chắc chắn.

---

## 9. Luồng 4 — Bản đồ và bài Ôn luyện

### Đường đi

```text
PracticeHomePage / PracticeMapPage
 → practiceApi.js
 → POST /api/on-luyen/bai/{ma_goc_id}/bat-dau
 → student_practice.start
 → lesson_service.start_lesson
 → tạo luot_lam + cau_tra_loi

LessonPage.jsx bấm Kiểm tra
 → POST /api/on-luyen/luot/{id}/kiem-tra
 → student_practice.check
 → lesson_service.check_answer
 → grading hoặc AI chấm tự luận
 → cập nhật câu trả lời/kết quả/năng lượng/Sổ tay/KN
```

### Khi bấm Kiểm tra, Backend kiểm tra gì?

1. Lượt thuộc học viên này, đang làm, câu thuộc lượt và đang là câu được phép xử lý.
2. Đáp án chọn thuộc đúng câu; với câu viết/dịch gọi bộ chấm phù hợp.
3. Nếu AI không chấm được câu mở, câu có thể được ghi trạng thái chờ chấm (`ket_qua_cham.trang_thai = 'loi'`), không tự động coi đó là sai trong một số luồng.
4. Với câu sai thuộc dạng/hoạt động tiêu hao, service khóa dòng người dùng (`SELECT ... FOR UPDATE`) trước khi đồng bộ/trừ năng lượng. Một câu trả lời đã xác nhận gửi lại sẽ trả kết quả cũ, không trừ lần nữa.
5. Cập nhật `cau_tra_loi`, ghi một dòng `ket_qua_cham`, cập nhật tiến độ; chỉ khi các điều kiện hoàn tất mới đóng lượt/cộng thưởng.
6. Nếu gặp lỗi trước commit, `rollback()` để tránh lưu dở một phần thay đổi.

### CSDL và luật mở

- Bản đồ được dựng ở `practice/services/path_view.py`, gồm cấp → kỹ năng → thửa → bài/kiểm tra cuối thửa.
- `bo_de` giữ cấu trúc thửa/bài; `bo_de_cau_hoi` nối bài với câu.
- `luot_lam`, `cau_tra_loi`, `ket_qua_cham` lưu quá trình làm.
- `nguoi_dung.nang_luong` lưu số dư hiện tại; `nhat_ky_thuong` ghi biến động và `v_doi_soat_nang_luong` hỗ trợ đối soát.
- `so_tay` lưu câu sai cần ôn theo câu gốc.

Trần năng lượng hiện theo cấp chính thức: HSK 1 = 5, HSK 2 = 6, HSK 3 = 8, HSK 4 = 10. Cách hồi/trừ phụ thuộc loại bài và luật cụ thể; không gộp mọi bài thành một luật.

### Nói về lựa chọn thiết kế

> “Chấm và quyết định năng lượng ở Backend vì trình duyệt do người dùng kiểm soát. Dùng transaction giúp điểm, lượt làm và quyền lợi không bị lệch. Khóa dòng xử lý cạnh tranh khi hai yêu cầu cùng cập nhật năng lượng. Đánh đổi là khóa/transaction cần được giữ ngắn, nên phần gọi AI được đưa ra ngoài lúc đang giữ transaction.”

---

## 10. Luồng 5 — Bắt đầu cấp, vượt thửa và vượt chặng

Đây là các bài kiểm tra mở khóa, không phải bài ôn thường.

- `practice/services/skip_service.py`: kiểm tra vượt tới thửa, lưu câu và nộp.
- `practice/services/level_test_service.py`: Bắt đầu cấp và Vượt chặng.
- `practice/services/path_view.py`: tính cấp/kỹ năng đã mở và dựng trạng thái bản đồ.
- API nằm trong `practice/endpoints/student_practice.py` dưới `/api/on-luyen/...`.

Bài bắt đầu cấp kiểm tra kỹ năng riêng và mở cấp đó nếu đạt; Vượt chặng kiểm tra một cấp để mở cấp kế. Đề được rút từ ngân hàng hợp lệ; code kiểm tra số lượng câu đủ trước khi bắt đầu. Lượt đang dở có thể được tiếp tục. Mỗi loại bài có giới hạn thử trong ngày theo logic của `level_test_service`.

**Trình độ chính thức không đồng nghĩa với mọi cấp kỹ năng:** một học viên có thể mở cấp khác nhau theo từng kỹ năng. `path_view.current_proficiency()` tính cấp chung; `opened_levels()` tính cấp từng kỹ năng. Cấp chung có thể tăng khi đạt chuẩn thi thử hoặc khi đủ bốn kỹ năng mở cấp tiếp, theo luật trong `_compute_proficiency_state()`.

### Bài học quan trọng khi trả lời thầy

Không nói “đạt một bài là thăng HSK”. Cần phân biệt:
- **Bài thường đạt:** mở ô tiếp theo theo lộ trình.
- **Bắt đầu cấp/Vượt chặng đạt:** mở cấp cho kỹ năng liên quan theo quy tắc riêng.
- **Trình độ HSK chính thức tăng:** do điều kiện tổng hợp, ví dụ thi thử đạt chuẩn hoặc mở đủ bốn kỹ năng, xem code `path_view.py`.

---

## 11. Luồng 6 — Thi thử

### Đường đi

```text
MockTestLobbyPage.jsx → mockTestApi.js
  → GET /api/thi-thu/chon-cap
  → POST /api/thi-thu/bat-dau
  → student_mock_tests.py
  → attempt_service.get_exam_lobby / start_random_exam
  → luot_lam + cau_tra_loi

ExamSessionPage.jsx → lưu câu trả lời từng lần
  → PUT /api/thi-thu/luot/{id}/tra-loi
  → POST .../chuyen-phan
  → POST .../nop
  → attempt_service.save_answer / advance_section / submit_attempt
  → grading + ket_qua_cham
  → GET .../ket-qua → điểm, kỹ năng, điều kiện đạt
```

### Cơ chế cốt lõi

- Hệ thống chọn đề ngẫu nhiên hợp lệ theo trình độ hiện tại; có ưu tiên đề chưa nộp. Endpoint danh sách/chọn đề theo ID cũ bị chặn.
- Khi đã có lượt thi đang làm và còn giờ, bắt đầu lại trả chính lượt đó; thời gian còn lại tính bằng thời điểm máy chủ/CSDL, không tin đồng hồ phía trình duyệt.
- Đáp án được lưu từng câu để giảm mất dữ liệu khi tải lại/mất kết nối.
- Chuyển phần thi theo thứ tự của đề; Backend chặn sửa phần đã khóa hoặc phần chưa mở.
- Nộp tay bị từ chối nếu còn câu tính điểm trống. Hết giờ hoặc thu bài do vi phạm có đường xử lý riêng.
- Chấm câu tự luận được chuẩn bị trước khi giữ khóa lượt, rồi `_submit_locked` khóa lượt và chốt nộp để tránh hai yêu cầu cùng ghi kết quả.
- `score_attempt()` tính điểm theo kỹ năng và quy đổi theo thông tin đề/cấp. Câu chưa chấm được báo riêng; không nên nói lượt đã nộp luôn đồng nghĩa “đã có điểm cuối cùng”.

### Trình bày một điểm tốt và một giới hạn

> “Điểm tốt là thời gian và kết quả chốt ở Backend, câu trả lời được lưu liên tục và nộp bài được khóa để chống xử lý trùng. Giới hạn là số lần rời tab được đếm trong `ExamSessionPage.jsx` ở trình duyệt, nên người có kỹ thuật có thể can thiệp; đây là biện pháp hỗ trợ giám sát chứ không thể khẳng định chống gian lận tuyệt đối.”

Thời lượng và số câu thực tế dựa vào bộ đề/cấp được cấu hình; khi bảo vệ cần mở phòng chờ hoặc `attempt_service` để xác nhận đúng bộ đề đang demo, không đọc con số cứng nếu chưa kiểm tra.

---

## 12. Luồng 7 — Sổ tay câu sai và nhiệm vụ

### Đường đi

```text
NotebookPage.jsx / NotebookReviewPage.jsx
 → features/notebook/api/notebookApi.js
 → /api/so-tay, /api/so-tay/on, /api/so-tay/luot/{id}/kiem-tra
 → mistake_notebook/endpoints/student_notebook.py
 → notebook_service.list_notebook / start_review / check_answer
 → so_tay + luot_lam + cau_tra_loi + ket_qua_cham + nhat_ky_thuong
```

Một câu sai đủ điều kiện được đưa vào `so_tay`. Khi học viên ôn, service xác định câu đúng/sai, có dùng gợi ý/lời giải/Hỏi Xiang hay không, và cập nhật trạng thái củng cố. Ba trạng thái thường gặp: `can_on`, `cho_on_lai`, `da_cung_co`. Điều kiện thưởng và giới hạn ngày nằm trong `notebook_service.py`, không nên chỉ mô tả chung là “làm đúng thì được thưởng”. Nhiệm vụ ngày nằm ở `missions.py`, kiểm tra điều kiện và chống nhận thưởng lặp trong transaction.

### Điểm lệch code cần nói thật

`POST /api/so-tay/on` hiện trong `student_notebook.py` dùng `require_student`, **chưa dùng `require_placed_student`**. Vì vậy dù giao diện `StudentLayout` có cổng và một số API học/thi có gate, không được khẳng định rằng mọi API bắt đầu học đều kiểm tra hoàn thành khảo sát ở Backend. Đây là điểm kỹ thuật cần được chủ dự án quyết định/sửa riêng; tài liệu này không tự sửa code.

---

## 13. Luồng 8 — Hỏi Xiang

### Hỏi theo câu sau khi làm

```text
XiangChat.jsx → askXiang.js
 → POST /api/hoi-xiang
 → ai_tutor/endpoints/student_ai_tutor.py
 → xiang_chat.ask_xiang
 → question_context.build_context (đọc lượt/câu/kết quả từ CSDL)
 → integrations/ai/client.py
 → lưu hoi_thoai/tin_nhan
```

Frontend không được tự gửi “đáp án đúng” làm nguồn tin cậy. Backend tự dựng ngữ cảnh từ dữ liệu đã lưu. `question_context.build_context()` kiểm tra câu đã được chấm hoặc lượt thi đã nộp trước khi đưa đáp án/giải thích vào context. Gọi sớm có thể bị `409`; lượt không thuộc người dùng trả như không tìm thấy.

Trước khi gọi AI, code kết thúc transaction đọc CSDL để tránh giữ kết nối trong lúc chờ mạng. Lịch sử hội thoại được giới hạn độ dài/số lượt trong service. Lỗi AI hoặc chưa cấu hình được chuyển thành thông báo phù hợp; dữ liệu chấm và mở khóa không phụ thuộc Hỏi Xiang.

**Cách nói mẫu:**

> “Xiang không được tin nội dung đáp án do trình duyệt tự khai. Backend lấy câu hỏi và trạng thái từ MySQL, kiểm tra điều kiện được hỏi rồi mới ghép ngữ cảnh gửi AI. Điều này giảm khả năng dùng AI để lấy đáp án trước khi làm.”

Không nói AI luôn đúng hoặc prompt tự nó là hàng rào bảo mật tuyệt đối. Điều kiện quyền phải được thực thi trong code trước khi gọi mô hình.

---

## 14. Luồng 9 — Giảng viên soạn nội dung, Quản trị và phúc khảo

### 14.1 Giảng viên soạn câu hỏi/đề

- Giao diện ở `features/lecturer/pages/`; API tập trung ở `features/lecturer/api/lecturerApi.js` và các API liên quan.
- Câu hỏi nhận tại `questions/endpoints/lecturer_questions.py`; quy tắc ở `question_rules.py`; lưu/phiên bản ở `save_question.py`; đăng/ẩn ở `question_status.py`.
- Khi sửa nội dung đã đăng, code tạo phiên bản mới để lượt cũ vẫn tham chiếu câu đã làm. Bản nháp có thể chỉnh trực tiếp.
- Đăng câu cần validate cấu trúc. Câu Nghe dùng cho Ôn luyện/Đầu vào phải có tệp audio thật và xác nhận nghe kiểm tra; audio đổi làm Trigger hạ cờ xác nhận.
- Soạn bằng AI tạo nội dung nháp; con người kiểm tra/duyệt trước khi xuất bản. Tạo đề AI/media nằm trong `exam_authoring/services/` như `exam_job_service.py`, `exam_checks.py`, `ai_media_service.py`.

### 14.2 Quản trị tài khoản

```text
AccountsPage.jsx → adminApi.js
 → /api/quan-tri/tai-khoan/...
 → admin/endpoints/admin_accounts.py (require_admin)
 → admin/services/admin_service.py
 → nguoi_dung + nhat_ky_quan_tri
```

Quản trị viên có thể khóa/mở tài khoản, đổi giữa vai trò Học viên/Giảng viên và xem nhật ký. `admin_service` kiểm tra không tự sửa tài khoản của mình/Quản trị viên khác, ghi lý do cho thao tác nhạy cảm và tăng `phien_ban_phien` khi khóa/đổi vai trò để phiên cũ bị vô hiệu. Nhật ký giữ người thực hiện, tài khoản bị tác động, loại hành động và lý do.

### 14.3 Báo lỗi và xin phúc khảo

Học viên gửi ở `content_reports/endpoints/student_reports.py`; Backend kiểm tra lượt thuộc học viên, câu đã được kiểm tra hoặc lượt đã nộp. Xin phúc khảo chỉ áp dụng câu `viet_mo`/`dich_cau` có kết quả chấm hoàn tất. Giảng viên nhận và xử lý ở `writing_review/endpoints/lecturer_writing.py` → `review_service.py`.

Khi sửa điểm, hệ thống thêm một dòng `ket_qua_cham` mới, không xóa lịch sử. Với bài ôn, `review_service` có thể đối soát năng lượng/Sổ tay/KN nếu kết quả mới làm thay đổi quyền lợi. Cần phân biệt **báo lỗi nội dung** với **phúc khảo điểm**: chúng có loại và quy trình xử lý khác nhau.

---

## 15. Bảo mật, lỗi và xử lý tình huống

### 15.1 Các lớp bảo vệ

1. **Đầu vào:** Pydantic schema đặt kiểu, giới hạn và cấm trường thừa ở nhiều API.
2. **Xác thực:** JWT có chữ ký/hạn; mỗi request cần danh tính hợp lệ.
3. **Phân quyền:** dependency `require_student`, `require_lecturer`, `require_admin` ở Backend; FE guard chỉ là lớp giao diện.
4. **Chủ sở hữu:** service kiểm tra `nguoi_dung_id`; không được lấy lượt của người khác chỉ bằng cách đổi ID.
5. **Mật khẩu:** PBKDF2-SHA256 với muối ngẫu nhiên; CSDL không lưu mật khẩu nguyên văn.
6. **SQL:** tham số hóa trong các lệnh `text()` giúp tránh ghép input trực tiếp vào SQL. Các tên cột/bảng hoặc đoạn SQL động phải được kiểm soát trong code.
7. **Đáp án:** trước khi chấm, API chỉ trả dữ liệu cần thiết; không nên gửi đáp án đầy đủ xuống FE rồi trông chờ giao diện giấu đi.
8. **Cạnh tranh:** transaction, `FOR UPDATE`, UNIQUE và kiểm tra trạng thái ngăn một số thao tác lặp/cùng lúc.
9. **Bí mật:** API key và thông tin DB cấu hình qua biến môi trường; không ghi khóa ra log.

### 15.2 Mã lỗi thường gặp

| HTTP | Nghĩa thường gặp | Ví dụ trong app |
|---|---|---|
| 400 | Dữ liệu/yêu cầu sai theo endpoint | Token thao tác không hợp lệ |
| 401 | Chưa xác thực hoặc token không còn hợp lệ | Thiếu token, hết hạn/đã thu hồi |
| 403 | Đã xác thực nhưng không được phép | Sai vai trò, endpoint bị chặn |
| 404 | Không tìm thấy hoặc không thuộc người dùng | ID lượt của người khác được che như không tồn tại |
| 409 | Xung đột trạng thái/nghiệp vụ | Bài đã kết thúc, chưa đủ điều kiện hỏi Xiang |
| 422 | Schema hoặc quy tắc dữ liệu không đạt | Thiếu trường, bài chưa đủ điều kiện nộp |
| 429 | Vượt hạn mức/tần suất | Đăng nhập sai quá ngưỡng, hỏi AI quá nhanh |
| 5xx | Lỗi server hoặc dịch vụ phụ thuộc | DB, AI, email hoặc lỗi chưa xử lý |

`run_service()` trong `modules/common/service_errors.py` chuyển một số exception nghiệp vụ thành 404/409/422. Không phải mọi endpoint đều dùng helper này; FastAPI cũng tự trả 422 cho lỗi validate.

### 15.3 Cách trả lời câu “đã xử lý đủ ngoại lệ chưa?”

Không nói “đã xử lý hết mọi trường hợp”. Trả lời có căn cứ:

> “Các trường hợp đã được code xử lý gồm sai schema/quy tắc, token/quyền, lượt không thuộc học viên, gửi lặp, tranh chấp cập nhật ở các luồng có khóa dòng, lỗi AI ở một số chức năng và rollback transaction. Tuy nhiên chưa thể nói bao phủ mọi sự cố production. Ví dụ bộ đếm đăng nhập đang ở RAM; vi phạm rời tab được đếm ở trình duyệt; còn có điểm lệch giữa gate giao diện và API bắt đầu ôn Sổ tay. Các mục đó là giới hạn cần cải thiện.”

---

## 16. Đánh giá cách hiện thực: điểm tốt, đánh đổi, giới hạn

### Điểm tốt có thể bảo vệ bằng code

- Mã được chia theo nghiệp vụ và vai trò; điểm vào API tập trung ở router.
- Quy tắc xếp cấp đầu vào và chọn bài có hàm thuần, có thể kiểm thử không cần gọi AI.
- FE và BE tách rời qua JSON API; Backend là nơi quyết định quyền và nghiệp vụ.
- Kết quả chấm lưu theo lần, hỗ trợ sửa/phúc khảo có lịch sử.
- Một số thao tác tài chính điểm/năng lượng dùng transaction, khóa dòng và sổ cái.
- AI đi qua lớp tích hợp tập trung; có nhánh xử lý khi chưa cấu hình/lỗi ở một số chức năng.
- Repo hiện có 95 test Python chạy được bằng lệnh trong `AGENTS.md`; số test có thể tăng/giảm theo commit, đừng xem đó là cam kết vĩnh viễn.

### Đánh đổi cần giải thích được

- SQL viết rõ bằng `text()` giúp đọc query/transaction và kiểm soát khóa, nhưng tăng trách nhiệm tự viết SQL an toàn và dễ bảo trì.
- JWT stateless tiện cho API, nhưng muốn thu hồi ngay phải đọc `pv`/trạng thái từ DB, tăng lượt đọc.
- Gọi AI tạo khả năng giải thích/cá nhân hóa, nhưng có độ trễ, chi phí, hạn mức và kết quả không hoàn toàn xác định.
- Kiểm tra thủ công giao diện bổ sung cho unit test, nhưng không thay thế kiểm thử tích hợp/tải/triển khai.

### Các điểm phải ghi đúng, không nói quá

1. **README có thể cũ:** README trong repo còn ghi đánh giá đầu vào 8 câu và tài liệu/chi tiết trước đây; code cùng tài liệu nghiệp vụ hiện mô tả bài 10 câu. Khi có mâu thuẫn, xác nhận ở code hiện tại và tài liệu nghiệp vụ mới nhất.
2. **Gate chưa áp dụng mọi API:** `require_placed_student` đang dùng ở một số endpoint bắt đầu bài ôn/vượt và Thi thử; `/api/so-tay/on` hiện chỉ dùng `require_student`. Không được khẳng định backend khóa tất cả API trước khảo sát.
3. **Vi phạm rời tab:** số lần rời tab được lưu/đếm ở FE; không phải bằng chứng chống gian lận tuyệt đối.
4. **Rate limit:** `login_throttle.py` dùng bộ nhớ tiến trình; không chia sẻ giữa nhiều worker và mất khi restart.
5. **Thiếu test tích hợp toàn luồng tự động:** 95 test unit hiện pass tại lần kiểm tra trong tác vụ này, nhưng không chứng minh tất cả luồng FE–API–MySQL–dịch vụ ngoài đã được kiểm thử tự động.
6. **AI:** output cần validate; có thể lỗi, chậm, vượt hạn mức hoặc chấm chưa đúng. Không gọi AI là “đúng tuyệt đối”.
7. **Production:** Vite proxy là cấu hình dev. Không khẳng định website production đã HTTPS, backup, monitoring, HA hay kiểm thử tải nếu chưa có bằng chứng triển khai.
8. **Test:** repo hướng dẫn dùng `unittest discover`; lệnh đã chạy trong tác vụ này cho 95/95. Con số cần chạy lại trước mỗi báo cáo.

---

## 17. Câu hỏi phản biện thường gặp và cách trả lời

### A. Kiến trúc và tổ chức mã

**1. Hệ thống của em gồm những thành phần nào?**

> “Có Frontend React trong trình duyệt, Backend FastAPI xử lý API/nghiệp vụ và MySQL lưu dữ liệu. FE gọi BE bằng HTTP/JSON; Backend có thể gọi thêm AI, SMTP hoặc Google. Em mở `frontend/src/app/App.jsx`, `backend/app/main.py`, `backend/app/api/router.py` và `xianglingo_schema.sql` để chỉ ra.”

**2. Một chức năng đi từ nút bấm đến CSDL thế nào?**

> “Page nhận input, gọi API helper, `httpClient` gửi request; router FastAPI chuyển tới endpoint; endpoint xác thực/schema rồi gọi service; service chạy nghiệp vụ và SQL; response quay lại Page cập nhật trạng thái.”

**3. Endpoint khác service thế nào?**

> “Endpoint là điểm tiếp nhận HTTP, gắn dependency và chuyển request/response. Service tập trung nghiệp vụ và truy cập CSDL. Ranh giới này được dùng phổ biến nhưng không phải mọi file đều tách hoàn hảo; em sẽ chỉ cụ thể luồng được hỏi.”

**4. Muốn tìm route nào gọi trang nào?**

> “Trang xem trong `frontend/src/app/App.jsx`; API xem trong file `features/<tính năng>/api`; router tổng Backend ở `backend/app/api/router.py`; route cụ thể nằm trong `modules/<mô-đun>/endpoints`.”

### B. Frontend, Backend, dữ liệu

**5. Vì sao không xử lý nghiệp vụ ở Frontend?**

> “Mã FE chạy trên máy người dùng, có thể sửa request hoặc JavaScript. Vì vậy chấm điểm, quyền, cấp HSK và quyền lợi phải được kiểm tra ở Backend.”

**6. Dự án có dùng ORM không?**

> “Có SQLAlchemy để quản lý engine/session và chạy câu lệnh; nhiều nghiệp vụ viết SQL rõ bằng `sqlalchemy.text()` thay vì khai báo ORM model cho mọi bảng.”

**7. Vì sao tách `cau_tra_loi` với `ket_qua_cham`?**

> “Một câu trả lời có thể được chấm lại. Lưu kết quả thành nhiều lần giúp giữ lịch sử AI/code/Giảng viên mà không ghi đè dấu vết cũ.”

**8. Transaction/khóa dòng giải quyết gì?**

> “Transaction để các cập nhật liên quan cùng thành công hoặc cùng rollback. `FOR UPDATE` khóa dòng khi nhiều request có thể cùng trừ/cộng năng lượng hoặc chốt một lượt. Không phải mọi SELECT đều cần khóa; chỉ dùng ở luồng có cạnh tranh.”

### C. Đánh giá đầu vào và học tập

**9. AI có tự quyết định học viên ở HSK mấy không?**

> “Không. Kết quả cấp đầu vào do `adaptive_rules.propose_starting_level_order()` tính theo luật cố định; AI hỗ trợ chấm một số câu tự luận và viết nhận định.”

**10. Câu hỏi đầu vào được chọn thích ứng ở đâu?**

> “`placement_service` đọc kết quả trước đó rồi gọi `adaptive_rules.compute_slot_target_order()` để xác định mức mục tiêu. Nếu thiếu câu, service chọn câu dự phòng theo luật và lưu cả cấp thăm dò để ghi nhận giới hạn.”

**11. Vì sao giữ bằng chứng cho nhận định AI?**

> “Để người học/giảng viên truy ngược một nhận định dựa trên câu nào. Bằng chứng được lưu riêng và có khóa ngoại cùng lượt, hạn chế dẫn nhầm sang phiên khác.”

**12. Bài học hôm nay do AI chọn à?**

> “Không nhất thiết. Hồ sơ được tổng hợp từ dữ liệu; `recommendation_rules.select_today_lesson()` là hàm code chọn bài theo các mức ưu tiên. AI không cần tham gia quyết định này.”

**13. Trình độ HSK chung và cấp mở từng kỹ năng có giống nhau không?**

> “Không. `current_proficiency()` tính cấp chính thức; `opened_levels()` tính phạm vi mở theo từng kỹ năng. Học viên có thể đang ở cấp chung HSK 2 nhưng một kỹ năng đã mở riêng cấp cao hơn.”

### D. Thi thử và an toàn

**14. Vì sao nộp bài thi được khóa?**

> “Để nộp đồng thời/hết giờ không chốt hai lần và không tạo thưởng/điểm trùng. `submit_attempt()` kiểm tra trạng thái rồi `_submit_locked()` ghi kết quả trong transaction.”

**15. Nếu mất mạng khi thi?**

> “Frontend gửi lưu câu trả lời từng câu; khi tải lại, trang lấy lại trạng thái lượt. Tuy nhiên không thể hứa mất mạng trong mọi thời điểm đều không mất dữ liệu; cần kiểm tra response lưu thành công và thử demo tình huống thực.”

**16. Rời tab ba lần có chống gian lận tuyệt đối không?**

> “Không. Bộ đếm đặt ở trình duyệt nên là biện pháp UX/giám sát, không phải kiểm soát bảo mật tuyệt đối. Giờ thi và chốt bài do Backend làm; ghi nhận rời tab hoàn toàn phía máy chủ là hướng cải thiện.”

**17. Hỏi Xiang có thể tiết lộ đáp án trước không?**

> “Backend kiểm tra trạng thái câu/lượt trong `question_context.build_context()` trước khi gọi AI. Khi chưa đủ điều kiện, endpoint trả xung đột thay vì gửi ngữ cảnh có đáp án. Em không dựa vào việc chỉ ẩn nút ở giao diện.”

**18. Nếu AI hỏng thì sao?**

> “Tùy chức năng: một số chỗ có fallback bằng code hoặc kết quả xác định; một số trả lỗi/thử lại; câu tự luận có thể chờ Giảng viên chấm. Em cần nói theo luồng cụ thể, không khẳng định cả hệ thống đều chạy như thường khi AI tắt.”

### E. Kiểm thử và hướng phát triển

**19. Em kiểm thử thế nào?**

> “Có unit test ở `backend/tests/`, hiện có 95 test pass theo lệnh `python -m unittest discover -s backend/tests -t backend` ở lần kiểm tra gần nhất. Test tập trung luật thích ứng, bảo mật phiên, năng lượng, gợi ý và một số xử lý. Chưa thể dùng số đó để khẳng định mọi luồng tích hợp đã được test tự động.”

**20. Hệ thống còn hạn chế gì?**

> “Có: rate limit đăng nhập ở RAM; bộ đếm rời tab ở trình duyệt; một API bắt đầu Sổ tay chưa dùng gate khảo sát như một số luồng khác; chưa có bằng chứng trong repo cho monitoring/HA/tải production. Em ưu tiên đồng bộ gate backend, tăng test tích hợp, rồi chuẩn hóa deploy/giám sát.”

**21. Nếu có thêm thời gian em sẽ cải thiện gì?**

> “Trước hết thống nhất cổng khảo sát ở các API, rồi bổ sung integration test cho luồng đăng nhập → đầu vào → ôn/thi và xử lý AI chờ chấm. Khi triển khai nhiều tiến trình, đưa rate limit sang kho dùng chung; bổ sung kiểm thử và giám sát theo môi trường thực tế.”

---

## 18. Bài tập tự kiểm tra trước buổi báo cáo

Không nhìn tài liệu, hãy tự trả lời rồi mở code để xác minh:

1. Vẽ sơ đồ FE → BE → CSDL và đặt đúng `httpClient`, endpoint, service.
2. Mở `App.jsx` và chỉ ra route Trang chủ Học viên, Đánh giá đầu vào, Thi thử.
3. Kể luồng đăng nhập: form → endpoint → hash → JWT → `AuthContext`.
4. Chỉ ra hàm chọn cấp đầu vào và giải thích vì sao AI không chọn cấp.
5. Chỉ ra chỗ ghi một câu trả lời và một lần chấm xuống bảng nào.
6. Giải thích một yêu cầu gửi lặp khi bấm Kiểm tra được xử lý ra sao.
7. Phân biệt HSK chính thức với cấp mở của từng kỹ năng.
8. Kể đường đi Thi thử từ phòng chờ tới chấm điểm.
9. Nói cách `question_context` kiểm tra điều kiện trước khi gọi Xiang.
10. Nêu ba giới hạn hiện có mà không né tránh.

Nếu không trả lời được, đừng cố học thuộc thêm: mở đúng file, lần theo function gọi function, ghi lại bằng lời của mình rồi tự kể lại không nhìn.

---

## 19. Mở đúng mã nguồn trong một phút

### Đường dẫn nhanh

| Hội đồng hỏi | Mở file này trước |
|---|---|
| Trang nào hiển thị? | `frontend/src/app/App.jsx` |
| FE gửi request ra sao? | `frontend/src/shared/api/httpClient.js` |
| Đăng nhập | `frontend/src/features/auth/pages/LoginPage.jsx` → `backend/app/modules/auth/endpoints/login.py` |
| Đánh giá đầu vào | `frontend/src/features/placement/pages/PlacementTestPage.jsx` → `backend/app/modules/placement/services/placement_service.py` → `adaptive_rules.py` |
| Dashboard/bài hôm nay | `backend/app/modules/practice/services/competency_service.py` → `recommendation_rules.py` |
| Bản đồ/mở khóa | `backend/app/modules/practice/services/path_view.py` |
| Kiểm tra bài ôn | `frontend/src/features/practice/pages/LessonPage.jsx` → `backend/app/modules/practice/services/lesson_service.py` |
| Thi thử | `frontend/src/features/mock_test/pages/ExamSessionPage.jsx` → `backend/app/modules/mock_tests/services/attempt_service.py` |
| Sổ tay | `backend/app/modules/mistake_notebook/services/notebook_service.py` |
| Hỏi Xiang | `backend/app/modules/ai_tutor/services/question_context.py` → `xiang_chat.py` |
| Soạn câu hỏi | `backend/app/modules/questions/services/save_question.py` / `question_status.py` |
| Chấm/phúc khảo | `backend/app/modules/writing_review/services/review_service.py` |
| Quản trị | `backend/app/modules/admin/services/admin_service.py` |
| CSDL | `xianglingo_schema.sql` |
| Test nghiệp vụ | `backend/tests/` |

### Trong VS Code

1. `Ctrl+P`: gõ tên file, ví dụ `attempt_service.py`.
2. `Ctrl+Shift+F`: tìm tên route hoặc function trong repo.
3. Đọc endpoint, tìm tên service được gọi, rồi mở định nghĩa bằng F12.
4. Trong service, tìm `SELECT`, `INSERT`, `UPDATE`, `DELETE` để thấy dữ liệu nào đổi.
5. Khi demo, dùng tab Network để thấy URL, request và response; tránh mở/chiếu token, email thật hay secret.

### Lệnh chạy dự án và kiểm tra

```powershell
# Backend, từ thư mục D:\HSK_AI\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

```powershell
# Frontend, từ thư mục D:\HSK_AI\frontend
npm run dev
```

```powershell
# Test backend, từ thư mục D:\HSK_AI
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -t backend
```

MySQL phải chạy và `.env` phải được cấu hình đúng. Không trình chiếu `.env`, token, dữ liệu cá nhân hoặc khóa API trong buổi báo cáo.

---

## 20. Tóm tắt cần nhớ

```text
KIẾN TRÚC: React 19 → HTTP/JSON → FastAPI → MySQL
                       ↘ dịch vụ AI/email/Google theo cấu hình
FE: Page/Component → features/*/api → shared/api/httpClient
BE: main.py → api/router.py (/api) → module endpoint → service → SQL
CSDL: 24 bảng · 4 View · 2 Trigger · luot_lam → cau_tra_loi → ket_qua_cham
MÃ NGUỒN: 21 module BE · 19 router tổng hợp · 15 feature FE
ĐẦU VÀO: 10 câu · adaptive_rules tính mức/cấp · AI hỗ trợ chấm/nhận định, không tự xếp cấp
ÔN: lesson_service + grading + path_view; transaction/khóa dòng ở thao tác cần đồng bộ
THI: attempt_service; lưu đáp án, giờ và chốt kết quả phía Backend; rời tab vẫn là giới hạn FE
SỔ TAY: notebook_service + missions; lưu trạng thái ôn và quyền lợi
XIANG: question_context kiểm tra trạng thái/dựng context → tích hợp AI → lưu hội thoại
QUYỀN: JWT + current_user + require_roles ở Backend; RequireRole chỉ là UX
NÓI TRUNG THỰC: rate limit ở RAM; gate /so-tay/on chưa đồng nhất; cần test tích hợp/production bổ sung
```

**Nguyên tắc khi phản biện:** hiểu luồng của chính chức năng được hỏi, mở được code chứng minh, phân biệt điều đã làm với điều dự định cải thiện, và không khẳng định bảo mật/AI/kiểm thử vượt quá bằng chứng hiện có.
