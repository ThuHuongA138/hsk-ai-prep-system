# 08. Cẩm Nang Vỡ Lòng Cầm Tay Chỉ Việc: Cách Xem, Mẹo Xem Nhanh, Kiến Thức Tối Thiểu & 20 Bẫy Hay Nhầm Nhất Khi Bảo Vệ

> **Cam kết an toàn tuyệt đối**: Toàn bộ bộ tài liệu học tập (`06`, `07`, `08`, `09`, `hoc_nhanh_bao_ve.html`) chỉ nằm riêng trong thư mục `d:\HSK_AI\docs\`, **hoàn toàn không đụng chạm hay làm thay đổi bất kỳ dòng code nào của trang web**. Khi bảo vệ xong bạn xóa các file này đi là sạch bong!

---

## MỤC LỤC BỘ TÀI LIỆU TỰ HỌC TỪ CON SỐ 0 (NÊN MỞ THEO THỨ TỰ NÀY)

Để không bị rối, bạn hãy coi bộ tài liệu trong `d:\HSK_AI\docs\` như **1 bộ sách giáo khoa gồm 4 cuốn** có nhiệm vụ rõ ràng:
1. **Cuốn số 1 (ĐỌC ĐẦU TIÊN — chính là file này)**: [08_cam_tay_chi_viec_cach_xem_meo_xem_va_bay_hay_nham.md](file:///d:/HSK_AI/docs/08_cam_tay_chi_viec_cach_xem_meo_xem_va_bay_hay_nham.md)
   $\rightarrow$ Dạy bạn **cách mở màn hình, cách bấm F12 không bị ẩn dòng, mẹo đọc 1 file code dài 500 dòng chỉ trong 30 giây cho người không biết code, cách xem phpMyAdmin, kiến thức tối thiểu bắt buộc thuộc và 20 cái bẫy sinh viên hay nói nhầm nhất**.
2. **Cuốn số 2 (BÀI GIẢNG GIA SƯ TỪNG NGÀY — NGÀY 1 ĐẾN NGÀY 7)**: [09_giao_trinh_7_ngay_giai_thich_tung_dong_code.md](file:///d:/HSK_AI/docs/09_giao_trinh_7_ngay_giai_thich_tung_dong_code.md)
   $\rightarrow$ Cầm tay dẫn bạn đi từng buổi học từ Ngày 1 $\rightarrow$ Ngày 7: bảo bạn bấm nút gì trên web, mở đúng dòng số mấy trong VS Code, và **dịch sẵn từng khối code tiếng Anh sang tiếng Việt** cho đầy đủ Học viên, Giảng viên và Quản trị viên!
3. **Cuốn số 3 (TỔNG QUAN 6 CÂU HỎI CỦA THẦY CHO MỖI CHỨC NĂNG)**: [06_hoc_cap_toc_tu_so_0_de_bao_ve.md](file:///d:/HSK_AI/docs/06_hoc_cap_toc_tu_so_0_de_bao_ve.md)
   $\rightarrow$ Đóng khung sẵn 6 câu trả lời chuẩn theo đúng 2 tấm ảnh Thầy gửi.
4. **Cuốn số 4 (TRA CỨU F12 & 40 CÂU HỎI XOÁY SÂU + TRANG WEB TÍCH TIẾN ĐỘ)**: [07_tra_cuu_f12_toan_bo_api_va_ngan_hang_cau_hoi_xoay.md](file:///d:/HSK_AI/docs/07_tra_cuu_f12_toan_bo_api_va_ngan_hang_cau_hoi_xoay.md) và trang web [hoc_nhanh_bao_ve.html](file:///d:/HSK_AI/docs/hoc_nhanh_bao_ve.html).

---

## PHẦN 1. CÁCH SẮP XẾP MÀN HÌNH & CÁCH ĐỌC TÀI LIỆU ĐẸP NHẤT

### 1.1. Mẹo mở file `.md` trong VS Code thành trang sách đẹp như Word
Nếu bạn bấm vào file `.md` trong VS Code mà thấy toàn dấu `#`, `**`, `|` khó nhìn:
- Hãy bấm tổ hợp phím **`Ctrl + Shift + V`** (giữ `Ctrl` và `Shift` rồi gõ chữ `V`).
- Ngay lập tức VS Code sẽ biến file đó thành **trang sách chữ in đậm rõ ràng, có bảng biểu, có nút bấm nhảy thẳng sang file code thật**!

### 1.2. Chia màn hình khi ngồi học (Đỡ phải Alt+Tab mỏi tay)
- **Nửa màn hình bên trái**: Mở trình duyệt **Chrome** gồm 3 tab:
  1. Tab 1: Trang web của bạn `http://localhost:5173` (bật sẵn `F12` ở góc phải dưới).
  2. Tab 2: **phpMyAdmin** (`http://localhost/phpmyadmin` $\rightarrow$ bấm vào CSDL `xianglingo`).
  3. Tab 3: Trang ôn tập [hoc_nhanh_bao_ve.html](file:///d:/HSK_AI/docs/hoc_nhanh_bao_ve.html).
- **Nửa màn hình bên phải**: Mở **VS Code** tại thư mục `d:\HSK_AI`.

### 1.3. Đúng 4 phím tắt duy nhất bạn cần nhớ trong VS Code
Bạn không cần biết gõ code, chỉ cần nhớ đúng **4 phím tắt tìm đường** này:
1. **`Ctrl + P`**: Tìm mở nhanh 1 file khi đã biết tên file (ví dụ bấm `Ctrl + P` gõ `login.py` rồi `Enter`).
2. **`Ctrl + Shift + F`**: Tìm 1 cụm chữ trên **toàn bộ dự án** (dùng khi nhìn thấy đường dẫn API trong F12, ví dụ gõ `ho-so-ca-nhan` hoặc `/khoa`).
   - **Mẹo vàng chống rối mắt**: Trong khung `Ctrl + Shift + F`, bấm dấu `...` dưới ô tìm kiếm để hiện ô **`files to exclude`**, gõ chữ **`docs`** vào đó $\rightarrow$ VS Code sẽ ẩn toàn bộ tài liệu chữ đi, **chỉ hiện đúng các file code thật**!
3. **`Ctrl + G`**: Nhảy tới đúng số dòng (ví dụ tài liệu bảo *"Xem dòng 229"*, bạn bấm `Ctrl + G` gõ `229` rồi `Enter` là con trỏ nhảy trúng dòng 229 ngay!).
4. **`Ctrl + Click chuột trái`** vào tên một hàm: Tự động nhảy sang file định nghĩa hàm đó (và bấm **`Alt + Mũi tên trái ←`** để quay lại chỗ vừa nãy!).

---

## PHẦN 2. CÁCH XEM & MẸO XEM `F12` KHÔNG BAO GIỜ BỊ LÚNG TÚNG TRƯỚC THẦY

Hôm nay lúc thực hành bạn đã gặp đúng **2 chỗ dễ vướng nhất của Chrome F12** — dưới đây là bảng tổng hợp toàn bộ thao tác và cách gỡ rối trong 2 giây nếu lỡ bấm nhầm lúc đang đứng trên bục bảo vệ:

### 2.1. Quy trình chuẩn 5 bước mở F12 (Làm theo như phản xạ)
1. Bấm phím **`F12`** $\rightarrow$ chọn tab **`Network`** trên thanh ngang trên cùng.
2. Bấm chọn nút lọc **`Fetch/XHR`** *(để lọc bỏ ảnh, font, CSS, chỉ giữ lại các cuộc gọi API nói chuyện với Backend)*.
3. Tích dấu `✓` vào ô **`Preserve log`** *(để khi đăng nhập hoặc nộp bài chuyển sang trang khác, dòng API cũ không bị xóa mất)*.
4. Trước khi bấm nút mà Thầy yêu cầu demo, bấm nút **🚫 (Clear network log)** ở góc trái trên để danh sách trống trơn $\rightarrow$ lúc bạn bấm nút trên web, dòng API mới hiện ra một mình nên nhìn thấy ngay lập tức!
5. Bấm chuột trái vào tên dòng API vừa hiện ra ở cột `Name`, rồi xem **3 chỗ**:
   - Tab **`Headers`** $\rightarrow$ bấm mở mũi tên **`▼ General`** để chỉ cho Thầy:
     - `Request URL` (Đường dẫn gọi xuống Backend, ví dụ `.../api/on-luyen/luot/56/kiem-tra`).
     - `Request Method` (`GET` = xin đọc dữ liệu; `POST` = gửi hành động xử lý/tạo mới; `PUT/PATCH` = sửa cập nhật; `DELETE` = xóa).
     - `Status Code` (`200` thành công, `401` chưa đăng nhập, `403` sai vai trò/bị khóa, `409` xung đột trạng thái, `422` sai quy tắc nghiệp vụ).
     - Kéo xuống mục `Request Headers` chỉ dòng **`Authorization: Bearer eyJ...`** *(đây là thẻ đăng nhập JWT)*.
   - Tab **`Payload`** *(chỉ hiện khi là `POST/PUT/PATCH`)* $\rightarrow$ Dữ liệu trình duyệt gửi từ màn hình lên máy chủ (ví dụ chọn đáp án số mấy, nhập email gì).
   - Tab **`Preview`** $\rightarrow$ Dữ liệu JSON máy chủ Python xử lý xong trả về cho màn hình (bấm vào các mũi tên `▶` để xổ ra đọc như tiếng Việt: `dung: true`, `nang_luong_con: 7`...).

### 2.2. Ba "tai nạn nhỏ" hay gặp khi mở F12 và cách xử lý trong 1 giây
| Hiện tượng nhìn thấy trên F12 | Nguyên nhân do đâu? | Cách gỡ trong 1 giây |
|---|---|---|
| Bảng trống trơn dù góc dưới ghi `0 / 185 requests` | Lỡ tay quẹt chuột kéo hẹp thanh biểu đồ thời gian màu xanh dương phía trên chữ `Name`. | **Nhấp đúp chuột trái 2 cái** vào thanh biểu đồ thời gian đó, hoặc bấm nút **🚫 Clear** rồi bấm lại nút trên web. |
| Bấm vào tab `Headers` nhưng không thấy dòng `Request URL` đâu | Mục **`▶ General`** trên cùng đang bị gập mũi tên tam giác lại. | Bấm chuột trái vào chữ **`▶ General`** cho nó xổ xuống thành `▼ General`. |
| Không thấy tab `Payload` đâu cả | Vì dòng API đó là lệnh **`GET`** (chỉ xin đọc dữ liệu qua đường dẫn URL, không gửi gói thân bài lên). | Chuyện hoàn toàn bình thường! Chỉ lệnh `POST`, `PUT`, `PATCH` mới có tab `Payload`. |

---

## PHẦN 3. MẸO ĐỌC HIỂU 1 FILE CODE TRONG 30 GIÂY CHO NGƯỜI KHÔNG BIẾT CODE!

> ⚠️ **Sai lầm lớn nhất của người mới**: Mở 1 file code dài 500 dòng ra rồi cố đọc từ dòng số 1 xuống dòng số 500 $\rightarrow$ Đọc được 20 dòng thấy toàn chữ tiếng Anh lạ là hoa mắt bỏ cuộc!

**Sự thật cực dễ thở**: Thầy **KHÔNG BAO GIỜ** bắt bạn dịch từng dấu phẩy hay từng câu lệnh Python nhỏ nhặt! Thầy chỉ kiểm tra xem bạn **có biết hàm đó nằm ở đâu và 4 bước chính bên trong hàm đó làm gì hay không**.

### 3.1. Công thức "Nhìn 4 Mốc Trong 1 Hàm Backend (`services/*.py`)"
Mọi hàm xử lý nghiệp vụ trong dự án này (bắt đầu bằng chữ `def ten_ham(...):`) đều được viết theo đúng **1 khuôn mẫu 4 bước từ trên xuống dưới**:

```python
def ten_ham_xu_ly(db: Session, uid: int, ...):          # <-- TÊN HÀM (Nhận kết nối CSDL `db` và mã người dùng `uid`)
    # [MỐC 1] CHỐT CHẶN KIỂM TRA HỢP LỆ (Tìm các chữ `if ... raise`)
    if dieu_kien_sai:
        raise ConflictError("Thông báo tiếng Việt...")  # <-- Đọc dòng chữ tiếng Việt trong ngoặc kép là biết ngay nó chặn lỗi gì!

    # [MỐC 2] ĐỌC DỮ LIỆU TỪ MYSQL (Tìm chữ `SELECT ... FROM ten_bang`)
    row = db.execute(text("SELECT ... FROM luot_lam WHERE id = :id FOR UPDATE"), ...)
    # <-- Nhìn sau chữ FROM là biết nó đọc bảng nào! Có chữ FOR UPDATE nghĩa là khóa chống bấm đúp 2 lần!

    # [MỐC 3] TÍNH TOÁN LOGIC NGHIỆP VỤ (Chấm đúng/sai, tính điểm, tính năng lượng)
    correct = _is_correct(...)                          # <-- Chấm câu trả lời đúng hay sai

    # [MỐC 4] GHI KẾT QUẢ XUỐNG MYSQL & CHỐT LƯU (Tìm chữ `INSERT INTO` / `UPDATE` và `db.commit()`)
    db.execute(text("INSERT INTO ket_qua_cham ..."))    # <-- Nhìn sau INSERT INTO / UPDATE là biết nó lưu vào bảng nào!
    db.commit()                                         # <-- Đóng dấu lưu thành công! (Bên dưới `except:` có `db.rollback()` là hủy nếu lỗi)
    return {...}                                        # <-- Trả kết quả JSON về cho giao diện hiển thị!
```

> 💡 **MẸO ĐỌC THẦN TỐC**: Khi mở bất kỳ hàm nào ra trước mặt Thầy, mắt bạn chỉ cần liếc tìm đúng **3 thứ có chữ rất quen**:
> 1. Các câu thông báo **tiếng Việt nằm trong dấu ngoặc kép `"..."`** ngay sau chữ `raise` $\rightarrow$ Đọc lên là biết ngay hàm này bắt những ngoại lệ gì!
> 2. Tên bảng viết không dấu gạch dưới sau chữ **`FROM`**, **`INSERT INTO`**, **`UPDATE`** (như `nguoi_dung`, `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `so_tay`, `nhat_ky_thuong`, `nhat_ky_quan_tri`) $\rightarrow$ Biết ngay nó đọc và lưu vào bảng nào!
> 3. Chữ **`return { ... }`** ở cuối hàm $\rightarrow$ Biết ngay nó trả dữ liệu gì về cho màn hình!

---

### 3.2. Công thức "Nhìn 3 Mốc Trong 1 File Giao Diện Frontend (`pages/*.jsx`)"
Nếu Thầy bảo mở 1 file màn hình giao diện (đuôi `.jsx`, ví dụ `LessonPage.jsx` hay `AccountsPage.jsx`), bạn cũng chỉ nhìn đúng **3 chỗ**:
1. **Trên đầu file (`import ... from "../api/..."`)**: Biết màn hình này gọi những hàm API nào (ví dụ `import { checkAnswer, openLessonHint } from "../api/practiceApi.js"`).
2. **Giữa file (`const [tenBien, setTenBien] = useState(...)`)**: Các biến nhớ trạng thái trên màn hình, và các hàm xử lý khi bấm nút (thường đặt tên rất dễ đoán như `handleCheck`, `handleSubmit`, `handleLock`).
3. **Cuối file (`return ( <div> ... </div> )`)**: Chính là các khung nút bấm, tiêu đề tiếng Việt hiển thị ra trình duyệt! Muốn biết một cái nút tiếng Việt trên màn hình gọi hàm gì khi bấm, bạn chỉ cần mở file `.jsx` đó, bấm **`Ctrl + F` gõ đúng chữ tiếng Việt in trên cái nút đó** (ví dụ gõ `Kiểm tra` hoặc `Khóa tài khoản` hoặc `Học ngay bài ưu tiên`), nhìn lên chữ `onClick={...}` ngay cạnh nó là thấy tên hàm liền!

---

### 3.3. Bảng Dịch Nhanh 25 Từ Tiếng Anh Hay Gặp Nhất Trong Tên File & Tên Hàm Của Dự Án
*(Chỉ cần quen mắt 25 từ ghép này là nhìn tên bất kỳ file/hàm nào trong dự án bạn cũng tự dịch được nghĩa tiếng Việt ngay!)*

| Chữ tiếng Anh trong code | Nghĩa tiếng Việt trong dự án này | Ví dụ tên hàm / tên file thật |
|---|---|---|
| `auth` / `authenticate` | Xác thực đăng nhập | `authenticate_user` (xác thực người dùng) |
| `verify` / `token` | Kiểm tra / Thẻ đăng nhập JWT | `verify_access_token` (kiểm tra thẻ JWT) |
| `require_student / lecturer / admin` | Bắt buộc là Học viên / Giảng viên / Quản trị | `Depends(require_lecturer)` |
| `placement` / `adaptive` | Đánh giá đầu vào / Thích ứng rẽ nhánh | `adaptive_rules.py`, `start_placement` |
| `competency` / `recommendation` | Năng lực cá nhân / Gợi ý bài học | `competency_service.py`, `recommendation_rules.py` |
| `practice` / `path` / `land` / `lesson` | Ôn luyện / Lộ trình / Thửa đất / Bài học | `path_view.py`, `create_land`, `start_lesson` |
| `attempt` | Một lượt làm bài / phiên thi | `get_attempt`, `submit_attempt` |
| `hint` / `solution` | Gợi ý / Lời giải đáp án | `open_hint`, `mark_solution_viewed` |
| `skip` / `level_test` | Thi vượt thửa / Thi vượt cấp | `skip_service.py`, `level_test_service.py` |
| `energy` / `sync` | Năng lượng / Đồng bộ | `sync_user_energy`, `max_energy_for_user` |
| `notebook` / `mistake` / `mission` / `claim` | Sổ tay / Lỗi sai / Nhiệm vụ / Bấm nhận thưởng | `notebook_service.py`, `missions.py`, `claim` |
| `mock_test` / `exam` / `lobby` | Thi thử / Đề thi / Phòng chờ trước giờ thi | `MockTestLobbyPage.jsx`, `start_random_exam` |
| `advance_section` | Chuyển khóa sang phần thi kế tiếp | `advance_section` (`Nghe → Đọc → Viết`) |
| `roadmap` / `stats` | Lộ trình gợi ý sau thi / Thống kê điểm | `roadmap_service.py`, `stats_service.py` |
| `objective_grader` | Bộ chấm điểm khách quan (trắc nghiệm/sắp xếp) | `objective_grader.py` → `is_correct()` |
| `draft` / `publish` / `hide` / `approve` | Bản nháp / Đăng xuất bản / Ẩn / Duyệt | `ai_draft_service.py`, `publish_question`, `approve` |
| `version` | Phiên bản (`phien_ban = 1, 2...`) | `_new_version`, `create_draft_version` |
| `blueprint` / `listening_audio` | Khung cấu trúc đề chuẩn HSK / Băng nghe MP3 | `hsk_blueprint.py`, `listening_audio.py` |
| `writing_review` / `decide` / `reconcile` | Phúc khảo bài Viết / Ra quyết định / Đối soát bù quyền lợi | `review_service.py` → `decide()`, `_reconcile_practice_benefits()` |
| `report` / `resolve` | Báo lỗi nội dung / Xử lý xong báo lỗi | `ContentReportsPage.jsx`, `resolve` |
| `invite` / `locked` / `role` | Thư mời Giảng viên / Khóa tài khoản / Vai trò | `lecturer_invite.py`, `set_locked`, `set_role` |

---

## PHẦN 4. CÁCH XEM & MẸO XEM `phpMyAdmin` KHI THẦY HỎI VỀ DATABASE

Mở `http://localhost/phpmyadmin` $\rightarrow$ bấm vào chữ **`xianglingo`** ở cột bên trái:

1. **Cách chứng minh dữ liệu vừa lưu thật xuống CSDL**:
   - Ví dụ bạn vừa bấm *Đăng ký tài khoản mới* hoặc *Khóa tài khoản*: quay sang phpMyAdmin bấm vào bảng **`nguoi_dung`** (hoặc **`nhat_ky_quan_tri`**) $\rightarrow$ ở tab **`Duyệt` (Browse)**, bấm cột `id` cho sắp xếp giảm dần (`▼`), dòng trên cùng chính là dòng dữ liệu vừa được code Python ghi vào cách đây vài giây!
2. **Cách chỉ Khóa chính (Primary Key) và Khóa ngoại (Foreign Key) cho Thầy xem**:
   - Bấm vào 1 bảng bất kỳ (ví dụ `cau_tra_loi` hoặc `bo_de_cau_hoi`) $\rightarrow$ bấm tab **`Cấu trúc` (Structure)** ở thanh trên cùng:
     - Chìa khóa màu vàng 🔑 cạnh cột `id` là **Khóa chính (Primary Key)**.
     - Chìa khóa màu xám/bạc cạnh các cột đuôi `_id` (như `luot_lam_id`, `cau_hoi_id`) là **Chỉ mục & Khóa ngoại (Foreign Key)** nối sang bảng cha! (Hoặc bấm nút **`Xem quan hệ / Relation view`** ngay trong tab Cấu trúc để thấy rõ nó nối tới bảng nào).
3. **Cách mở sơ đồ liên kết 24 bảng (Nếu Thầy muốn nhìn tổng thể)**:
   - Bấm vào tên CSDL `xianglingo` trên cùng $\rightarrow$ nhìn thanh ngang trên cùng bấm tab **`Bộ thiết kế` (Designer)** (nằm trong mục *Thêm / More*). Toàn bộ dây nối Khóa ngoại giữa 24 bảng hiện lên trực quan!
4. **Cách chỉ 4 View và 2 Trigger trong phpMyAdmin**:
   - **4 View**: Cuộn xuống dưới cùng danh sách bảng của `xianglingo` sẽ thấy 4 dòng `v_bai_on`, `v_cau_hoi`, `v_doi_soat_nang_luong`, `v_ket_qua_hien_hanh`. Đặc biệt bấm vào **`v_doi_soat_nang_luong`** sẽ thấy cột `chenh_lech = 0` ở tất cả người dùng!
   - **2 Trigger âm thanh**: Bấm vào bảng **`cau_hoi`** $\rightarrow$ nhìn thanh ngang trên cùng bấm tab **`Triggers` (Bẫy sự kiện)** $\rightarrow$ sẽ thấy ngay 2 Trigger `trg_cau_hoi_bi_audio` và `trg_cau_hoi_bu_audio`!

---

## PHẦN 5. 20 CÁI "THẦY RẤT HAY HỎI" & "BẪY SINH VIÊN HAY NÓI NHẦM NHẤT"

> 🔥 **ĐỌC KỸ BẢNG NÀY!** Rất nhiều sinh viên hiểu mang máng nên lỡ miệng nói sai nguyên tắc thiết kế trước Hội đồng. Hãy thuộc cột **"PHẢI TRẢ LỜI ĐÚNG LÀ"** bên phải:

| # | Chủ đề Thầy hỏi | ❌ Câu trả lời SAI / Hay nhầm (TUYỆT ĐỐI TRÁNH!) | ✅ PHẢI TRẢ LỜI ĐÚNG LÀ (Chuẩn 100% theo code thật) |
|---|---|---|---|
| **1** | Ai chấm điểm trắc nghiệm? | *"Giao diện React chấm luôn trên trình duyệt cho nhanh rồi gửi điểm xuống lưu."* | **"100% việc chấm điểm nằm ở Backend (`services/` và `modules/grading/objective_grader.py`)**. Trước khi nộp câu, Backend còn xóa sạch cờ đáp án đúng (`reveal=False`) không gửi xuống trình duyệt để chống mở F12 xem trộm đáp án!" |
| **2** | Chuẩn hóa CSDL mức mấy? | *"Em làm chuẩn BCNF"* hoặc *"Em không rõ chuẩn mấy, có lưu vài cột trùng cho tiện."* | **"Toàn bộ 24 bảng vật lý của em được thiết kế đạt chuẩn `3NF` (`1NF → 2NF → 3NF`)**, có 0 bảng cô lập, 24/24 bảng có Khóa chính, 72 cột Khóa ngoại; các số liệu tổng hợp đối soát tính qua 4 View chứ không lưu cột dư thừa." |
| **3** | Mật khẩu mã hóa bằng gì? | *"Em lưu mật khẩu thường"* hoặc *"Em mã hóa hai chiều giải mã lại được"* hoặc nói nhầm tên thuật toán. | **"Mật khẩu được băm một chiều (không thể dịch ngược) bằng thuật toán `PBKDF2-HMAC-SHA256` với `600.000` vòng lặp kèm muối ngẫu nhiên 16 byte (`salt`)** tại file `security/password_hasher.py`." |
| **4** | Làm sao khóa tài khoản có tác dụng ngay với JWT? | *"Phải đợi JWT hết hạn người bị khóa mới văng ra."* | **"Mỗi lần gọi API, `get_current_user()` giải mã JWT rồi đối chiếu trực tiếp trạng thái tài khoản trong bảng `nguoi_dung` (và khi khóa tài khoản / đổi mật khẩu còn tăng `phien_ban_phien + 1`)**, nên tài khoản bị khóa là bị chặn `403` ngay ở giây tiếp theo!" |
| **5** | AI có tự chọn bài học và tự mở khóa cấp độ không? | *"Mọi thứ đều do ChatGPT / OpenAI tự quyết định hết ạ."* | **"Không ạ! Backend giữ 100% quyền quyết định tất định** (chấm khách quan, chọn bài ưu tiên hôm nay qua `select_today_lesson()`, trừ/hồi năng lượng, cộng KN, mở khóa cấp). **AI chỉ chấm câu viết/dịch tự luận theo rubric, giải thích lỗi sai sau khi đã nộp câu, và soạn nháp nội dung chờ Giảng viên duyệt.**" |
| **6** | Mở mạng bị rớt hoặc hết tiền OpenAI thì web có sập không? | *"Dạ mất OpenAI là web báo lỗi 500 không nộp bài được."* | **"Không bị sập!** Cổng `integrations/ai/client.py` bắt mọi lỗi kết nối: bài đầu vào & ôn luyện tự chuyển sang bộ chấm từ khóa dự phòng; câu Viết mở trong Thi thử nếu AI lỗi sẽ ghi trạng thái `'loi'` để đưa sang danh sách cho Giảng viên chấm tay!" |
| **7** | Bình năng lượng của mọi học viên đều là 5 đúng không? | *"Dạ ai cũng tối đa 5 năng lượng."* | **"Không cố định ở 5!** Trần năng lượng mở rộng theo trình độ HSK chính thức của học viên: **HSK 1 = `5`, HSK 2 = `6`, HSK 3 = `8`, HSK 4 = `10`** (`ENERGY_BY_ORDER` trong `path_view.py`)." |
| **8** | Hết năng lượng có bị cấm học đến ngày mai không? | *"Hết năng lượng phải ngồi chờ qua 0h đêm mai mới học tiếp được."* | **"Không bị chặn học!** Khi hết năng lượng, học viên vẫn ôn bài đã đạt, Thi thử và vào **ôn Sổ tay câu sai miễn phí**; cứ hoàn thành 1 lượt ôn Sổ tay đạt **từ 80% câu đúng** là hồi ngay **`+1` năng lượng** không giới hạn số lần trong ngày (cộng thêm 3 nhiệm vụ ngày)." |
| **9** | Câu học viên bấm "Bỏ qua" có chui vào Sổ tay câu sai không? | *"Cứ không có điểm là vào Sổ tay hết."* | **"Chỉ câu trả lời SAI mới đưa vào bảng `so_tay`**, còn câu chủ động bấm *Bỏ qua* (`is_skipped` tại `lesson_service.py:496`) thì vẫn tính chưa đạt câu đó và trừ năng lượng nếu đang học bài mới, nhưng không ghi khống vào Sổ tay lỗi sai kiến thức." |
| **10** | Làm sao học viên không học vẹt vị trí A/B/C/D hay nhìn Pinyin đoán bừa khi làm lại? | *"Làm lại thì hiện lại y nguyên đề cũ."* | **"Có 2 chốt chống học vẹt**: (1) Sinh `seed_xao` đảo thứ tự câu và đảo vị trí A/B/C/D ở mỗi lượt mới; (2) Khi trượt phải bấm **Làm lại (`lam_lai`)**, hàm `get_attempt()` tự động **ẩn Pinyin** trên câu hỏi/đáp án chữ Hán và hiện câu ví dụ ngữ cảnh!" |
| **11** | Lật thẻ từ vựng 3D xem lúc nào trong bài học? | *"Hiện thẻ từ vựng trước khi vào làm câu hỏi."* | **"Đã thiết kế chuẩn sư phạm: Trong lúc đang suy nghĩ trả lời câu hỏi thì khóa thẻ từ; ngay sau khi bấm `Kiểm tra` mới hiện thẻ từ vựng 3D (`flipWord`) để lật xem nghĩa và bấm nghe phát âm đối chiếu ngay tại chỗ!"** |
| **12** | Ôn Sổ tay làm đúng 1 lần là thành "Đã củng cố" luôn phải không? | *"Dạ làm đúng 1 cái là xóa khỏi Sổ tay luôn."* | **"Không xóa và không xong ngay trong 1 lần!** Theo lặp lại ngắt quãng: đang `can_on` làm đúng lần 1 mới sang `cho_on_lai` và hẹn `han_on` sang **ngày mai**; qua ngày mai quay lại làm đúng lần nữa mới đạt `da_cung_co` (`+1 KN`). Nếu hôm đó vừa bấm xem lời giải trước thì làm đúng cũng không được nâng bậc!" |
| **13** | Học viên có được tự chọn đề số mấy khi vào Thi thử không? | *"Học viên thích chọn đề HSK mấy hay đề số mấy cũng được."* | **"Tuyệt đối không!** Các API liệt kê/chọn đề theo mã đều bị khóa cứng `403`. Phòng thi thử ẩn mã đề và cấp độ, tự động rút ngẫu nhiên 1 đề đúng trình độ hiện tại của học viên (ưu tiên đề chưa từng làm), F5 vẫn giữ nguyên đề đó." |
| **14** | Đang thi thử phần Đọc có quay lại sửa đáp án phần Nghe được không? | *"Còn giờ là quay lại sửa thoải mái."* | **"Không được!** Hàm `advance_section()` khóa cứng phần thi một chiều `Nghe → Đọc → Viết` ngay ở Backend giống kỳ thi máy tính HSK iBT quốc tế." |
| **15** | Học viên có thể mở "Hỏi Xiang" nhờ AI chỉ đáp án lúc chưa trả lời câu hỏi không? | *"Bấm hỏi lúc nào cũng được."* | **"Bị chặn cứng ở Backend!** Trong Thi thử không mở Hỏi Xiang; trong Ôn luyện/Sổ tay chỉ khi câu đó đã bấm Kiểm tra (`xac_nhan_luc IS NOT NULL`) thì API `/api/hoi-xiang` mới cho phép hỏi, gọi sớm bị từ chối `409 Conflict`." |
| **16** | Giảng viên sửa 1 câu hỏi đã đăng thì cập nhật đè lên dòng cũ trong bảng `cau_hoi` à? | *"Dạ chạy lệnh `UPDATE cau_hoi` sửa thẳng nội dung luôn."* | **"Chỉ sửa thẳng nếu câu đang là bản `'nhap'`!** Còn nếu câu đã `'da_dang'` hoặc đã có người làm, `save_question.py` tự động `INSERT` dòng mới với **`phien_ban + 1`** cùng `ma_goc_id` để giữ nguyên vẹn lịch sử các bài thi cũ của học viên!" |
| **17** | AI tạo xong đề thi cho Giảng viên là tự đăng cho Học viên thi luôn hả? | *"AI tạo xong là vào kho đề thi thật luôn."* | **"Tuyệt đối không tự đăng!** AI chỉ tạo bản nháp và chạy kiểm định tự động gắn **Đèn Đỏ / Đèn Vàng / Đèn Xanh** (`exam_job_service.py`). Còn bất kỳ mục Đèn Đỏ nào hệ thống chặn cứng nút Duyệt; chỉ khi Giảng viên kiểm tra và bấm **Duyệt** thì câu hỏi và đề thi mới ghi vào CSDL!" |
| **18** | Khi Giảng viên chấm phúc khảo nâng điểm bài Viết cho Học viên thì điểm AI cũ có bị xóa mất không? | *"Ghi đè điểm mới lên dòng điểm AI cũ."* | **"Không ghi đè!** Hệ thống `INSERT` thêm dòng mới `lan + 1, nguon = 'giang_vien'` vào `ket_qua_cham` (giữ nguyên `lan = 1` của AI để đối chứng, View `v_ket_qua_hien_hanh` tự lấy lần mới nhất), đồng thời **tự động hoàn năng lượng đã trừ, gỡ Sổ tay và cộng bù KN** cho học viên!" |
| **19** | Quản trị viên (Admin) là quyền cao nhất nên sửa được cả câu hỏi và điểm thi đúng không? | *"Admin làm được tất cả mọi chức năng của Giảng viên."* | **"Không ạ!** Phân quyền tách bạch: Admin (`require_admin`) chỉ quản trị tài khoản, cấp Giảng viên qua SMTP, khóa/mở khóa, đổi vai trò Học viên ↔ Giảng viên và xem nhật ký; Admin gọi sang API `/api/giang-vien/...` sẽ bị chặn `403`!" |
| **20** | Admin có thể tự khóa tài khoản của mình hoặc sửa tài khoản Admin khác không? | *"Có nút khóa là khóa được hết."* | **"Bị chặn ở cả Code lẫn CSDL!** Hàm `_target()` trong `admin_service.py` và ràng buộc `CHECK (nguoi_thao_tac_id <> nguoi_bi_tac_dong_id)` trên bảng `nhat_ky_quan_tri` chặn Admin tự sửa mình, chặn đụng vào Admin khác và chặn nâng người thường lên Admin." |

---

## PHẦN 6. "TỜ PHAO TỐI THIỂU" — 10 ĐIỀU CỐT LÕI BẮT BUỘC THUỘC LÒNG TRƯỚC KHI VÀO PHÒNG HỘI ĐỒNG

Dù bận đến mấy, trước khi bước vào phòng bảo vệ bạn chỉ cần nhắm mắt đọc thuộc lòng được **10 gạch đầu dòng ngắn gọn** này là nắm chắc từ **8.5 điểm trở lên**:

1. **Công nghệ 3 tầng**: Frontend **React 19 + Vite** (`frontend/`) $\leftrightarrow$ Backend **Python FastAPI + SQLAlchemy Core** (`backend/`) $\leftrightarrow$ CSDL **MySQL 8** (`xianglingo`) + Cổng AI tập trung **OpenAI** (`backend/app/integrations/ai/`).
2. **Luồng đi 5 trạm của mọi chức năng**: `pages/*.jsx` $\rightarrow$ `api/*.js` (`httpClient.js` gắn Bearer JWT) $\rightarrow$ `endpoints/*.py` (kiểm tra quyền + Pydantic Schema) $\rightarrow$ **`services/*.py` (nơi chứa 100% logic nghiệp vụ)** $\rightarrow$ **MySQL**.
3. **CSDL chuẩn `3NF`**: **24 bảng vật lý** (chia 5 cụm: *Tài khoản 3 bảng, Nội dung có phiên bản 8 bảng, Làm bài & Đầu vào 7 bảng, Sổ tay & Thưởng 3 bảng, AI & Báo lỗi 3 bảng*), **0 bảng cô lập**, **72 cột khóa ngoại**, **4 View** (`v_cau_hoi`, `v_bai_on`, `v_ket_qua_hien_hanh`, `v_doi_soat_nang_luong`) và **2 Trigger âm thanh** (`trg_cau_hoi_bi_audio`, `trg_cau_hoi_bu_audio`).
4. **Bảo mật & Phân quyền**: Mật khẩu băm `PBKDF2-SHA256` 600.000 vòng (`password_hasher.py`); xác thực JWT (`token_issuer.py`, `token_verifier.py`, `current_user.py`) đối chiếu trạng thái khóa & `phien_ban_phien` mỗi request; 3 chốt quyền `require_student`, `require_lecturer`, `require_admin`; chống bấm đúp bằng `SELECT ... FOR UPDATE` + `UNIQUE INDEX`.
5. **Đầu vào & Trang chủ cá nhân hóa**: Bài đầu vào **8 câu thích ứng** (`adaptive_rules.py` — 3 cặp đầu thử ở HSK 2, đúng lên 3 sai xuống 1; câu 1–4 quyết định cấp câu 7–8; đã test tự động 4.096 tổ hợp); Trang chủ chọn bài ưu tiên hôm nay bằng hàm thuần **`select_today_lesson()`** theo 5 mức ưu tiên từ dữ liệu thật.
6. **Ôn luyện & Năng lượng `5→6→8→10` & Sổ tay**: Gợi ý 2 mức trước khi chấm; bấm Kiểm tra (`lesson_service.check_answer`) mới mở thẻ từ 3D & Hỏi Xiang; làm lại bài trượt (`lam_lai`) tự ẩn Pinyin chống học vẹt. Trần năng lượng theo cấp HSK là **`5, 6, 8, 10`** (`path_view.sync_user_energy`); Sổ tay lặp lại ngắt quãng (`can_on → cho_on_lai +1 ngày → da_cung_co`) và đạt **≥ 80% câu đúng** cuối lượt Sổ tay tự hồi **`+1` năng lượng**.
7. **Phòng Thi thử HSK iBT (`attempt_service.py`)**: Ẩn danh sách đề, tự rút ngẫu nhiên theo trình độ hiện tại; đếm giờ theo MySQL Server; khóa 1 chiều `Nghe → Đọc → Viết`; băng nghe 1.0x chống tua; rời tab đủ 3 lần tự thu bài; đạt chuẩn (`≥120/200` cho HSK 1–2 hoặc `≥180/300` cho HSK 3–4) tự mở khóa cấp HSK kế tiếp.
8. **Công cụ Giảng viên (`/giang-vien/*`)**: Sửa câu hỏi/đề thi/tài liệu đã đăng tự tạo phiên bản mới **`phien_ban + 1`** cùng `ma_goc_id` (`save_question.py`); AI Question Studio & **AI Exam Studio chạy nền có Đèn Đỏ/Vàng/Xanh** (`exam_job_service.py`, `exam_checks.py`) + ghép băng nghe MP3 (`listening_audio.py`); chấm phúc khảo bài Viết (`review_service.decide`) ghi `lan + 1` và tự hoàn năng lượng + bù KN.
9. **Công cụ Quản trị viên (`/quan-tri/*`)**: `admin_service.py` & `lecturer_invite.py` — Tạo Giảng viên gửi mail SMTP, Khóa tài khoản tăng `phien_ban_phien + 1` có hiệu lực tức thì, Đổi vai trò Học viên ↔ Giảng viên, ghi vết chung giao dịch vào bảng nhật ký bất biến `nhat_ky_quan_tri`.
10. **Tuyệt chiêu thực hành mở code 5 giây**: Bật `F12 -> Network -> Fetch/XHR` bấm nút lấy đuôi đường dẫn URL $\rightarrow$ qua VS Code bấm **`Ctrl + Shift + F`** gõ đuôi URL đó $\rightarrow$ mở file `endpoints/*.py` $\rightarrow$ **`Ctrl + Click`** vào tên hàm để nhảy thẳng tới `services/*.py`!

---

👉 **Bây giờ bạn đã có đủ "vũ khí" đọc hiểu rồi! Hãy mở ngay cuốn số 2: [09_giao_trinh_7_ngay_giai_thich_tung_dong_code.md](file:///d:/HSK_AI/docs/09_giao_trinh_7_ngay_giai_thich_tung_dong_code.md) để học lần lượt từ Ngày 1 đến Ngày 7 đã được tôi dịch sẵn từng dòng code sang tiếng Việt nhé!**
