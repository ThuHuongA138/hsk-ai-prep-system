# 07. Dữ liệu và đối chiếu mã nguồn

[← Mục lục nghiệp vụ](NGHIEP_VU.md)

Lược đồ hiện hành có **20 bảng, 1 view và 0 trigger**. `v_ket_qua_hien_hanh` trả kết quả chấm hoàn tất hiện hành. Hệ thống giữ bản ghi lượt làm và từng lần chấm để đối soát lịch sử.

| Nhóm | Bảng |
| --- | --- |
| Tài khoản và quản trị | `vai_tro`, `nguoi_dung`, `cap_do`, `nhat_ky_quan_tri` |
| Nội dung và đề | Chủ điểm kiến thức (`chu_diem_kien_thuc`), `tai_lieu`, `tu_vung`, `cau_hoi`, Lựa chọn và đáp án chấp nhận (`lua_chon_va_dap_an`), [Nội dung luyện thi (`noi_dung_luyen_thi`)](#nội-dung-luyện-thi), Câu hỏi trong bài và đề (`noi_dung_luyen_thi_cau_hoi`) |
| Bài làm, điểm và tiến độ | `luot_lam`, `cau_tra_loi`, Kết quả từng lần chấm câu trả lời (`ket_qua_cham_cau_tra_loi`), Kết quả xếp cấp đầu vào (`ket_qua_xep_cap_dau_vao`), Sổ tay câu sai (`so_tay_cau_sai`), Nhật ký năng lượng và kinh nghiệm (`nhat_ky_nang_luong_kinh_nghiem`), `goi_y_lo_trinh` |
| Tương tác và phản ánh | Tin nhắn hỏi Xiang (`tin_nhan_hoi_xiang`), Báo lỗi và phúc khảo (`bao_loi_va_phuc_khao`) |

## Nội dung luyện thi

**Nội dung luyện thi (`noi_dung_luyen_thi`)** lưu bốn loại nội dung, phân biệt bằng cột `loai`.

| Giá trị `loai` | Nội dung |
| --- | --- |
| `chu_de` | Chủ đề ôn luyện theo cấp HSK và kỹ năng |
| `bai` | Bài luyện trong chủ đề |
| `cuoi_chu_de` | Bài kiểm tra cuối chủ đề |
| `de_thi` | Đề thi thử HSK |

Bài luyện và bài kiểm tra cuối chủ đề dùng `chu_de_id` để trỏ về chủ đề cha trong cùng bảng. Bảng `noi_dung_luyen_thi_cau_hoi` lưu các câu hỏi được gắn với một bài hoặc đề.

**Chủ điểm kiến thức (`chu_diem_kien_thuc`)** phân loại câu hỏi để phân tích lỗi sai và gợi ý ôn tập. Ví dụ, chủ điểm trợ từ 了 / 过 / 着 có thể xuất hiện trong nhiều chủ đề ôn luyện.

### ERD của nội dung luyện thi và bài làm

```mermaid
erDiagram
    noi_dung_luyen_thi["Nội dung luyện thi (noi_dung_luyen_thi)"] {
        bigint id PK
        enum loai "chu_de, bai, cuoi_chu_de, de_thi"
        bigint chu_de_id FK "Chủ đề cha"
    }
    noi_dung_luyen_thi_cau_hoi["Câu hỏi trong bài và đề (noi_dung_luyen_thi_cau_hoi)"]
    lua_chon_va_dap_an["Lựa chọn và đáp án chấp nhận (lua_chon_va_dap_an)"]
    chu_diem_kien_thuc["Chủ điểm kiến thức (chu_diem_kien_thuc)"]
    ket_qua_cham_cau_tra_loi["Kết quả từng lần chấm câu trả lời (ket_qua_cham_cau_tra_loi)"]
    ket_qua_xep_cap_dau_vao["Kết quả xếp cấp đầu vào (ket_qua_xep_cap_dau_vao)"]
    nhat_ky_nang_luong_kinh_nghiem["Nhật ký năng lượng và kinh nghiệm (nhat_ky_nang_luong_kinh_nghiem)"]
    so_tay_cau_sai["Sổ tay câu sai (so_tay_cau_sai)"]
    tin_nhan_hoi_xiang["Tin nhắn hỏi Xiang (tin_nhan_hoi_xiang)"]
    bao_loi_va_phuc_khao["Báo lỗi và phúc khảo (bao_loi_va_phuc_khao)"]
    noi_dung_luyen_thi o|--o{ noi_dung_luyen_thi : "chủ đề chứa bài"
    cap_do o|--o{ noi_dung_luyen_thi : "xác định cấp HSK"
    tai_lieu o|--o{ noi_dung_luyen_thi : "tham chiếu tài liệu"
    noi_dung_luyen_thi ||--o{ noi_dung_luyen_thi_cau_hoi : "gắn câu hỏi"
    cau_hoi ||--o{ noi_dung_luyen_thi_cau_hoi : "được sử dụng"
    noi_dung_luyen_thi o|--o{ luot_lam : "có lượt làm"
    cau_hoi ||--o{ lua_chon_va_dap_an : "có lựa chọn hoặc đáp án"
    chu_diem_kien_thuc o|--o{ cau_hoi : "phân loại câu hỏi"
    cau_hoi ||--o{ so_tay_cau_sai : "được lưu theo câu hỏi gốc"
    luot_lam ||--o| ket_qua_xep_cap_dau_vao : "có kết quả khảo sát"
    luot_lam ||--o{ cau_tra_loi : "gồm các câu trả lời"
    luot_lam o|--o{ nhat_ky_nang_luong_kinh_nghiem : "có thể phát sinh ghi nhận"
    cau_tra_loi ||--o{ ket_qua_cham_cau_tra_loi : "có các lần chấm"
    cau_tra_loi ||--o{ bao_loi_va_phuc_khao : "được báo lỗi hoặc phúc khảo"
    cau_tra_loi ||--o{ tin_nhan_hoi_xiang : "có trao đổi với Xiang"
```

## Lý do chọn kiểu dữ liệu

| Dữ liệu | Kiểu MySQL | Lý do chọn |
| --- | --- | --- |
| Khóa chính của `cap_do`, `chu_diem_kien_thuc` | `INT UNSIGNED` | Đây là các danh mục có quy mô nhỏ. ID là số nguyên dương do MySQL cấp. |
| Khóa chính của `nguoi_dung`, `cau_hoi`, `luot_lam`, `cau_tra_loi` | `BIGINT UNSIGNED` | Dành dung lượng cho các bảng có thể tích lũy nhiều bản ghi qua thời gian. Khóa ngoại dùng cùng kiểu và cùng dấu `UNSIGNED` với khóa được tham chiếu. |
| Điểm tối đa, mốc đạt Thi thử và thời lượng | `SMALLINT UNSIGNED` | Các giá trị là số nguyên không âm, chẳng hạn mốc 180 điểm và thời lượng 55 phút của HSK 2. Tên cột thời lượng ghi rõ đơn vị phút hoặc giây. |
| Điểm chấm từng câu | `DECIMAL(5,2)` | Lưu chính xác điểm có hai chữ số thập phân, chẳng hạn `7.50`. |
| Năng lượng và cờ đánh dấu | `TINYINT UNSIGNED` và `BOOLEAN` | Năng lượng nằm trong khoảng 0–10, có `CHECK` giới hạn. Cờ như `la_dap_an_dung` có ý nghĩa đúng hoặc sai. MySQL biểu diễn `BOOLEAN` bằng `TINYINT(1)`. |
| Hạn ôn và thời điểm nộp bài | `DATE` và `DATETIME` | Hạn ôn chỉ cần ngày. Thời điểm nộp cần cả ngày và giờ. |
| Mã cấp, mã đề và nội dung câu hỏi | `VARCHAR` và `TEXT` | Mã như `HSK2` và `H1M10` là chuỗi định danh có độ dài giới hạn. Nội dung câu hỏi, ngữ liệu và lời giải thích có thể dài hơn. |
| Trạng thái và loại nội dung luyện thi | `ENUM` | Các cột có tập giá trị nghiệp vụ xác định. Ví dụ, `noi_dung_luyen_thi.loai` có bốn giá trị ứng với chủ đề, bài luyện, kiểm tra cuối chủ đề và đề thi thử. |

**Khi được hỏi vì sao dùng cả `INT` và `BIGINT`**

> Em chọn kiểu ID theo số bản ghi dự kiến. Danh mục như cấp độ dùng `INT`, còn các bảng tích lũy dữ liệu như câu hỏi và lượt làm dùng `BIGINT`. Mỗi khóa ngoại dùng đúng kiểu của khóa mà nó tham chiếu.

## Đối chiếu mã nguồn

| Phân hệ | Mã nguồn đối chiếu |
| --- | --- |
| Điều hướng và vai trò | [Định tuyến giao diện](../frontend/src/app/App.jsx), [Bảo vệ API theo vai trò](../backend/app/security/require_roles.py) |
| Khảo sát, Retest và chốt cấp | [Quy tắc khảo sát](../backend/app/modules/placement/services/adaptive_rules.py), [Phân tích và đọc kết quả](../backend/app/modules/placement/services/placement_analyzer.py) |
| Ôn luyện, Thi vượt và gợi ý | [Bản đồ và tiến độ](../backend/app/modules/practice/services/path_view.py), [Xử lý bài ôn](../backend/app/modules/practice/services/lesson_service.py), [Thi vượt](../backend/app/modules/practice/services/skip_service.py), [Hồ sơ năng lực](../backend/app/modules/practice/services/competency_service.py) |
| Sổ tay và nhiệm vụ | [Ôn Sổ tay và hồi năng lượng](../backend/app/modules/mistake_notebook/services/notebook_service.py), [Nhiệm vụ ngày](../backend/app/modules/mistake_notebook/services/missions.py) |
| Thi thử và thống kê | [Phòng thi, đồng hồ, chấm điểm](../backend/app/modules/mock_tests/services/attempt_service.py), [Thống kê kết quả](../backend/app/modules/mock_tests/services/stats_service.py) |
| Giảng viên | [Soạn câu bằng AI](../backend/app/modules/questions/services/ai_draft_service.py), [Soạn đề bằng AI](../backend/app/modules/exam_authoring/services/exam_job_service.py), [Chấm và xử lý phản ánh](../backend/app/modules/writing_review/services/review_service.py) |
| Quản trị và CSDL | [Quản lý tài khoản](../backend/app/modules/admin/endpoints/admin_accounts.py), [Lược đồ MySQL](../xianglingo_schema.sql) |

Các thời lượng ở mục 2.5 đã được đối chiếu với đề đang đăng trên CSDL bàn giao. Thời lượng hiển thị trong khung soạn đề AI còn khác ở HSK 2–4. Mốc đạt HSK 2 là **180/300** trong danh mục khởi tạo và CSDL bàn giao. Số lượng bài và đề đang mở cho từng cấp phụ thuộc vào nội dung đã xuất bản.
