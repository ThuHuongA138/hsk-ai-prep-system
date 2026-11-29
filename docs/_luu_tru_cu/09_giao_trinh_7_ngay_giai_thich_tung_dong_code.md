# 09. Giáo Trình Gia Sư 7 Ngày Tự Học Trọn Bộ — Hướng Dẫn Từng Bước & Dịch Từng Dòng Code Sang Tiếng Việt (Cả 3 Vai Trò)

> **Cách dùng cuốn sách này**:
> - Mỗi ngày bạn chỉ cần học đúng **1 chương** tương ứng bên dưới (8 tiếng/ngày: Sáng 4 tiếng đọc hiểu + mở code đối chiếu, Chiều 4 tiếng tự bấm trên web mở F12 + nói to thành tiếng như đang trả lời Thầy).
> - Bấm **`Ctrl + Shift + V`** trong VS Code để đọc file này dưới dạng trang sách đẹp mắt, bấm thẳng vào các link màu xanh để nhảy sang đúng dòng code thật!
> - **Hoàn toàn không sửa 1 ký tự nào vào code dự án** — bạn đọc thoải mái 100% an toàn!

---

# 📘 NGÀY 1: KIẾN TRÚC 3 TẦNG, CSDL 24 BẢNG `3NF`, ĐĂNG NHẬP JWT & TỪ ĐIỂN TRA TỪ

## Buổi Sáng Ngày 1 (4 tiếng): Cây Thư Mục & 24 Bảng MySQL Chuẩn `3NF`

### 1. Mở VS Code xem cây thư mục (30 phút)
Nhìn cột cây thư mục bên trái VS Code, bấm mở thử theo đúng thứ tự này để quen mắt:
1. Mở [App.jsx](file:///d:/HSK_AI/frontend/src/app/App.jsx#L168-L288): Kéo từ dòng 168 xuống dòng 288 $\rightarrow$ Bạn sẽ thấy toàn bộ các địa chỉ trang web được chia thành **4 khu vực rành mạch**:
   - Khu công khai `/` (`PublicLayout`): Trang giới thiệu, Đăng nhập, Đăng ký, Quên mật khẩu.
   - Khu Học viên `/hoc-vien/*` (`RequireRole allowed={[ROLE.HOC_VIEN]}`): Trang chủ, Lộ trình ôn, Sổ tay, Thi thử, Thống kê, Tài liệu, Cá nhân.
   - Khu Giảng viên `/giang-vien/*` (`RequireRole allowed={[ROLE.GIANG_VIEN]}`): Tổng quan, Cấp độ, Từ vựng, Câu hỏi, AI Studio, Bộ đề, Bài luyện, Học liệu, Chấm Viết, Báo lỗi.
   - Khu Quản trị viên `/quan-tri/*` (`RequireRole allowed={[ROLE.QUAN_TRI_VIEN]}`): Tổng quan, Tài khoản, Vai trò, Nhật ký.
2. Mở [httpClient.js](file:///d:/HSK_AI/frontend/src/shared/api/httpClient.js#L66-L78): Nhìn dòng 66–78:
   ```javascript
   export async function request(path, { method = "GET", body, token, signal } = {}) {
     const headers = { Accept: "application/json" };
     if (body !== undefined) headers["Content-Type"] = "application/json";
     if (token) headers.Authorization = `Bearer ${token}`;
     response = await fetch(path, { method, headers, body: ... });
   ```
   - **Dịch nghĩa**: Đây chính là dòng `httpClient.js:73` bạn nhìn thấy ở cột `Initiator` trong F12! Mọi chức năng trên toàn web đều đi qua hàm này: nếu người dùng đã đăng nhập (`if (token)`), nó tự động kẹp thẻ `Authorization: Bearer ...` vào bức thư gửi xuống Backend.
3. Mở [router.py](file:///d:/HSK_AI/backend/app/api/router.py#L24-L43): Nhìn dòng 24: `api_router = APIRouter(prefix="/api")` $\rightarrow$ Đây là trạm tổng đài ở Backend gom tất cả 19 phân hệ lại dưới chữ `/api`.
hide 
---

### 2. Mở phpMyAdmin xem 24 bảng chuẩn `3NF`, 4 View & 2 Trigger (3 tiếng 30 phút)
1. Mở trình duyệt vào `http://localhost/phpmyadmin` $\rightarrow$ bấm vào CSDL **`xianglingo`**.
2. Bấm xem cấu trúc của **5 bảng đại diện quan trọng nhất**:
   - **`nguoi_dung`**: Có `email`, `mat_khau_bam` (mật khẩu đã băm), `vai_tro_id` (nối sang bảng `vai_tro`), `trang_thai` (`hoat_dong` / `khoa`), `phien_ban_phien`, `nang_luong` (từ `0..10`), `tong_kn`.
   - **`cau_hoi`** và **`phuong_an`**: 1 câu hỏi ở bảng `cau_hoi` có nhiều đáp án A/B/C/D nằm ở bảng `phuong_an` (chuẩn `1NF` không nhồi mảng). Bấm tab **Triggers** của bảng `cau_hoi` để tận mắt thấy 2 Trigger `trg_cau_hoi_bi_audio` và `trg_cau_hoi_bu_audio`.
   - **`bo_de`** và **`bo_de_cau_hoi`**: Bảng `bo_de` chứa cả Thửa đất (`thua`), Bài học (`bai`), Cuối thửa (`cuoi_thua`) và Đề thi thử (`de_thi`); bảng nối `bo_de_cau_hoi` gán câu hỏi số mấy (`thu_tu`) và bao nhiêu điểm (`diem`) vào đề (chuẩn `2NF`).
   - **`luot_lam`**, **`cau_tra_loi`**, **`ket_qua_cham`**: Mỗi lần bấm làm bài sinh 1 dòng `luot_lam`, mỗi câu trong lượt đó sinh 1 dòng `cau_tra_loi`, mỗi lần chấm câu đó sinh 1 dòng `ket_qua_cham` (`lan = 1` máy/AI chấm, `lan = 2` Giảng viên chấm lại).
   - Cuộn xuống cuối danh sách bấm vào View **`v_doi_soat_nang_luong`**: Thấy mọi tài khoản đều có `so_du_luu = so_du_tinh` (`chenh_lech = 0`)!

> **Cái hay hỏi & hay nhầm ở phần này**:
> - *Thầy hỏi*: "Sao em không lưu thẳng chữ `'Học viên'` vào bảng `nguoi_dung` mà phải lưu số `vai_tro_id` nối sang bảng `vai_tro`?"
> - *Trả lời*: "Dạ để đạt **chuẩn `3NF`** (khử phụ thuộc bắc cầu): nếu lưu lặp chữ `'Học viên'` ở hàng nghìn dòng `nguoi_dung`, khi đổi nhãn tên vai trò sẽ phải sửa hàng nghìn dòng dễ gây dị thường cập nhật; tách ra `vai_tro` thì chỉ sửa đúng 1 dòng duy nhất!"

---

## Buổi Chiều Ngày 1 (4 tiếng): Đăng Nhập JWT & Từ Điển Tra Từ

### 1. Thực hành & Dịch từng dòng Code "Đăng nhập & Bảo mật" (2 tiếng)
- **Cách bấm trên Web**: Vào `/dang-nhap`, bật `F12 -> Network -> Fetch/XHR`, đăng nhập $\rightarrow$ thấy dòng `login` (`POST /api/auth/login`) và dòng `me` (`GET /api/auth/me`).
- **Mở 4 file code theo thứ tự và đọc lời dịch**:
  1. **[login.py](file:///d:/HSK_AI/backend/app/modules/auth/endpoints/login.py#L21-L39)**: Cửa nhận email/mật khẩu $\rightarrow$ gọi `authenticate_user` $\rightarrow$ nếu sai trả lỗi `401`, bị khóa trả lỗi `403`, đúng hết thì gọi `create_access_token` cấp vé JWT.
  2. **[authenticate_user.py](file:///d:/HSK_AI/backend/app/modules/auth/services/authenticate_user.py#L23-L41)**:
     - Dòng 24: `normalize_email(email)` chuẩn hóa chữ thường rồi tìm người dùng trong `nguoi_dung`.
     - Dòng 25–26: Lấy mật khẩu băm (nếu không tìm thấy email thì lấy `_DUMMY_HASH` băm giả mất đúng ngần ấy thời gian để chống tin tặc đo thời gian dò email!), rồi gọi `verify_password`.
     - Dòng 32: `if user["trang_thai"] != ACTIVE: raise AccountLockedError()` $\rightarrow$ Chặn tài khoản đang bị khóa.
  3. **[password_hasher.py](file:///d:/HSK_AI/backend/app/security/password_hasher.py#L7-L38)**:
     - Dòng 7–8: `ALGORITHM = "pbkdf2_sha256"`, `ITERATIONS = 600_000` $\rightarrow$ Băm một chiều 600.000 vòng kèm muối 16 byte ngẫu nhiên, so khớp bằng `hmac.compare_digest` an toàn tuyệt đối.
  4. **[current_user.py](file:///d:/HSK_AI/backend/app/security/current_user.py#L22-L41)**:
     - Đứng gác ở mọi API: giải mã thẻ JWT lấy `ma_nguoi_dung` (`verify_access_token`), sau đó tra ngược vào bảng `nguoi_dung` (`find_user_by_id`) kiểm tra `user["trang_thai"] != ACTIVE` $\rightarrow$ Nhờ dòng 36 này mà Admin bấm Khóa là người đó bị chặn `403` ngay lập tức!

### 2. Thực hành & Dịch từng dòng Code "Từ điển Tra từ & Phát âm Loa" (2 tiếng)
- **Cách bấm trên Web**: Bấm nút **`Tra từ`** trên đầu trang, gõ `xiexie` (không dấu) $\rightarrow$ thấy F12 gọi `GET /api/tim-kiem?q=xiexie` $\rightarrow$ bấm Loa 🔊 cạnh từ `谢谢` $\rightarrow$ gọi `GET /api/tim-kiem/phat-am?text=谢谢`.
- **Mở 2 file code**:
  1. **[search_service.py](file:///d:/HSK_AI/backend/app/modules/search/services/search_service.py#L27-L71)**:
     - Dòng 27 (`def fold`): Bỏ sạch dấu tiếng Việt và dấu thanh điệu Pinyin (`xièxie -> xiexie`) để gõ không dấu vẫn tìm ra.
     - Dòng 39 (`def distance`): Thuật toán khoảng cách Levenshtein đếm số chữ gõ nhầm $\rightarrow$ gõ sai 1–2 ký tự vẫn gợi ý đúng từ.
     - Dòng 54 (`def _load`): Giữ bộ nhớ đệm hơn 2.000 từ chuẩn HSK 3.0 trong RAM suốt `60 giây` (`CACHE_SECONDS = 60`) giúp gõ tới đâu hiện tức thì tới đó mà không bắt MySQL chạy đi chạy lại; và dòng 68 ghi rõ **tuyệt đối không trả đề thi trong ô tìm kiếm** để bảo mật phòng thi!
  2. **[pronounce_service.py](file:///d:/HSK_AI/backend/app/modules/search/services/pronounce_service.py#L20-L55)**:
     - Dòng 20 (`clean_pronounce_text`): Chỉ nhận văn bản có chữ Hán và dài tối đa 80 ký tự.
     - Dòng 31–35: Băm `SHA-1` nội dung chữ Hán làm tên file `.mp3` trong `uploads/tts_dict/`. Đã có sẵn file trên ổ cứng thì trả về ngay lập tức (`return dest`), chưa có mới gọi giọng đọc chuẩn Bắc Kinh `zh-CN-XiaoxiaoNeural` tạo file mới!

---

# 📘 NGÀY 2: HỌC VIÊN (PHẦN 1) — ĐẦU VÀO THÍCH ỨNG 8 CÂU, TRANG CHỦ CHỌN BÀI & LÀM BÀI ÔN LUYỆN

## Buổi Sáng Ngày 2 (4 tiếng): Bài Đánh Giá Đầu Vào 8 Câu & Chọn Bài Hôm Nay

### 1. Bài Đánh giá trình độ đầu vào thích ứng 8 câu (`placement`) — 2.5 tiếng
- **Cách xem trên Web**: Đăng ký 1 tài khoản học viên mới (ví dụ `hv_thu_nghiem@gmail.com`) $\rightarrow$ Hệ thống tự đưa thẳng vào màn hình Đánh giá đầu vào 8 câu (`PlacementTestPage.jsx`). Bật F12 xem `/api/danh-gia-dau-vao/bat-dau`, `/tra-loi`, `/phan-tich`.
- **Mở file [adaptive_rules.py](file:///d:/HSK_AI/backend/app/modules/placement/services/adaptive_rules.py#L14-L86) (CHỈ 70 DÒNG CỰC DỄ HIỂU — Thầy rất thích hỏi file này!)**:
  ```python
  def next_pair_target_order(first_action, first_correct, current_target_order=2) -> int:
      if first_action == "loi_ky_thuat":
          return max(1, min(4, current_target_order))
      if first_action == "da_tra_loi" and first_correct is True:
          return 3
      return 1
  ```
  - **Dịch từng dòng (Dòng 14–86)**:
    - `SLOT_SPEC` (dòng 14–23): Định nghĩa cấu trúc 8 câu cố định: **Cặp 1–2 Từ vựng**, **Cặp 3–4 Đọc**, **Cặp 5–6 Nghe**, **Câu 7 Dịch câu**, **Câu 8 Sắp xếp từ**.
    - `compute_slot_target_order` (dòng 71–85):
      - Câu lẻ `1, 3, 5` luôn khởi đầu ở mức giữa là **HSK 2** (`return 2`).
      - Câu chẵn `2, 4, 6` nhìn vào kết quả câu lẻ ngay trước nó qua `next_pair_target_order`: nếu câu lẻ trả lời **Đúng** $\rightarrow$ tăng lên thử **HSK 3** (`return 3`); nếu **Sai** hoặc bấm **Chưa biết (`bo_qua`)** $\rightarrow$ lùi xuống kiểm tra **HSK 1** (`return 1`); nếu bị lỗi file nghe (`loi_ky_thuat`) $\rightarrow$ giữ nguyên HSK 2 công bằng cho học viên!
      - Câu `7, 8` gọi hàm `writing_target_order` (dòng 44–68): Đếm kết quả câu 1–4 — nếu làm đúng từ 2 câu cấp cao (HSK 3) trở lên thì thử thách **HSK 4** (`return 4`), đúng 1 câu HSK 3 thì ra **HSK 3**, đúng ở HSK 2 thì ra **HSK 2**, còn lại ra **HSK 1**!
  - Mở tiếp [placement_analyzer.py](file:///d:/HSK_AI/backend/app/modules/placement/services/placement_analyzer.py#L803-L860): Hàm `analyze_placement` đóng kết nối đọc DB trước rồi mới gọi OpenAI chấm câu dịch số 7, sau đó chốt cấp khởi đầu và lưu vào `ket_qua_dau_vao`, `nhan_dinh_dau_vao`, `nhan_dinh_bang_chung` (khóa ngoại kép) và `goi_y_lo_trinh`.

---

### 2. Trang chủ cá nhân hóa & Thuật toán chọn "Bài phù hợp hôm nay" — 1.5 tiếng
- **Cách xem trên Web**: Vào `/hoc-vien` (`StudentHomePage.jsx`), nhìn nút cam **"Học ngay bài ưu tiên"** và dòng chữ giải thích lý do ngay bên dưới nó (trong F12 là `GET /api/on-luyen/ho-so-ca-nhan`).
- **Mở file [recommendation_rules.py](file:///d:/HSK_AI/backend/app/modules/practice/services/recommendation_rules.py#L62-L160) — đọc hàm `select_today_lesson`**:
  - **Dòng 69**: `_open_valid_lessons` lọc chỉ giữ lại các bài **đã xuất bản và đang mở khóa** (chặn tuyệt đối gợi ý nhầm bài đang khóa!).
  - **Dòng 89–95 (Ưu tiên 1 — Bù lỗ hổng kiến thức nền)**:
    ```python
    and int(g.get("tong", 0)) >= 2
    and (int(g.get("lam_sai", 0)) + int(g.get("bo_qua", 0))) >= 2
    and (int(g.get("tu_lam_dung", 0)) / int(g["tong"])) < 0.50
    ```
    *Dịch nghĩa*: Nhóm kiến thức nào đã làm từ 2 câu trở lên, sai/bỏ qua từ 2 câu và tỷ lệ tự làm đúng **dưới 50%** thì được chọn làm Ưu tiên số 1! *(Lưu ý khoe với Thầy: Nếu mới lỡ tay sai 1 câu lẻ duy nhất thì điều kiện `>= 2` không vội kết luận học viên yếu cả nhóm kiến thức đó!).*
  - Tiếp dưới đó lần lượt xét **Ưu tiên 2** (sai lặp lại `< 60%`) $\rightarrow$ **Ưu tiên 3** (đúng nhưng phải bấm gợi ý nhiều) $\rightarrow$ **Ưu tiên 4** (bài học cũ quá 7 ngày chưa ôn) $\rightarrow$ **Ưu tiên 5** (bài mới tiếp theo trên lộ trình).

---

## Buổi Chiều Ngày 2 (4 tiếng): Làm Bài Ôn Luyện, Gợi Ý 2 Mức, Lật Thẻ 3D & Chống Học Vẹt

### 1. Thực hành trên Web kèm nhìn F12 (1 tiếng)
Vào `/hoc-vien/on-luyen` $\rightarrow$ chọn kỹ năng *Đọc* hoặc *Từ vựng* $\rightarrow$ bấm vào 1 bài học:
1. Thấy F12 gọi `POST /api/on-luyen/bai/.../bat-dau` rồi chuyển sang màn hình `LessonPage.jsx`.
2. Khi **chưa bấm Kiểm tra**: thử bấm nút **`Gợi ý (1/2)`** rồi **`Gợi ý (2/2)`** $\rightarrow$ F12 gọi `POST .../goi-y`. Chú ý lúc này **chưa có thẻ từ 3D** để không lộ nghĩa từ!
3. Chọn 1 đáp án rồi bấm **`Kiểm tra`** $\rightarrow$ F12 gọi `POST .../kiem-tra`. Ngay lập tức khung **Thẻ từ vựng 3D** hiện ra cho bạn bấm lật mặt trước/mặt sau và bấm nút **Hỏi Xiang**!

### 2. Mở [lesson_service.py](file:///d:/HSK_AI/backend/app/modules/practice/services/lesson_service.py#L406-L520) đọc 2 hàm quan trọng nhất (3 tiếng)
- **Hàm 1 — `open_hint` (dòng 406–430)**:
  - Dòng 412: `if attempt["loai"] != "bai": raise ConflictError(...)` $\rightarrow$ Chỉ bài học thường (5 câu) mới cho mở gợi ý; bài Kiểm tra cuối thửa (10 câu) không cho mở gợi ý!
  - Dòng 425: `nxt = min(2, cur + 1)` $\rightarrow$ Bấm lần 1 mở gợi ý mức 1, bấm lần 2 mở gợi ý mức 2, lưu vào cột `muc_goi_y` của `cau_tra_loi` (không bị trừ điểm, nhưng hệ thống ghi nhận câu này "đúng nhờ gợi ý" để Trang chủ biết!).
- **Hàm 2 — `check_answer` (dòng 436–520)**:
  - **Dòng 438 (`attempt = _lock(db, luot_id, uid)`)**: Chạy `SELECT ... FOR UPDATE` khóa lượt làm lại ngay từ đầu hàm.
  - **Dòng 447 (`if answer["xac_nhan_luc"] is not None`)**: Nếu mạng lag người dùng bấm đúp nút *Kiểm tra* 2 lần $\rightarrow$ lần thứ 2 thấy câu này đã có giờ xác nhận rồi nên trả lại luôn kết quả cũ, **không trừ năng lượng lần 2**!
  - **Dòng 470 (`db.rollback()` trước `_grade_open_writing`)**: Nếu gặp câu tự luận cần gọi OpenAI chấm, hệ thống nhả khóa CSDL ra trước rồi mới gọi AI để không làm nghẽn MySQL!
  - **Dòng 489–502 (Xử lý khi làm SAI `if not correct`)**:
    - Nếu là lượt học mới (`CONSUMING`) và bình còn năng lượng (`energy > 0`) $\rightarrow$ trừ `1` năng lượng (`nang_luong = nang_luong - 1`) và ghi `nang_luong_tru = 1` vào `cau_tra_loi`.
    - Nếu học viên chọn đáp án sai (`if not is_skipped`) $\rightarrow$ ghi mã gốc câu hỏi vào bảng **`so_tay`** với `trang_thai = 'can_on', han_on = CURDATE()`.
  - **Chống học vẹt khi bấm Làm lại (`get_attempt`, dòng 330–365)**: Nếu `muc_dich == "lam_lai"`, hệ thống xóa trắng trường `pinyin` của câu hỏi và các phương án để học viên bắt buộc phải đọc mặt chữ Hán thật chứ không nhìn Pinyin nhớ mang máng!

---

# 📘 NGÀY 3: HỌC VIÊN (PHẦN 2) — NĂNG LƯỢNG `5-6-8-10`, SỔ TAY, THI THỬ HSK iBT, HỎI XIANG & TÀI LIỆU

## Buổi Sáng Ngày 3 (4 tiếng): Bình Năng Lượng `5-6-8-10` & Sổ Tay Lặp Lại Ngắt Quãng

### 1. Dịch từng dòng hàm Đồng bộ Năng lượng — [path_view.py](file:///d:/HSK_AI/backend/app/modules/practice/services/path_view.py#L20-L31) & [dòng 443–526](file:///d:/HSK_AI/backend/app/modules/practice/services/path_view.py#L443-L526) (2 tiếng)
- Mở dòng 20–30 của `path_view.py`:
  - `ENERGY_BY_ORDER = {1: 5, 2: 6, 3: 8, 4: 10}` $\rightarrow$ Quy định trần bình năng lượng: **HSK 1 có 5, HSK 2 có 6, HSK 3 có 8, HSK 4 có 10**.
- Kéo xuống dòng 443 xem hàm **`sync_user_energy`**:
  1. **Khi học viên vừa thăng cấp HSK (`target_max > prev_ceiling`, dòng 489–501)**: Ví dụ từ HSK 2 (trần 6) lên HSK 3 (trần 8) $\rightarrow$ Tự động ghi dòng `ly_do = 'thang_cap_nl', so_luong = 2` vào `nhat_ky_thuong` và cộng ngay `+2` vào `nguoi_dung.nang_luong`!
  2. **Khi bước sang ngày mới (`not has_daily and spent_today is None`, dòng 503–525)**: Nếu hôm nay chưa được hồi đầu ngày và chưa tiêu năng lượng nào mà bình đang vơi $\rightarrow$ Tự động ghi `ly_do = 'hoi_ngay'` bù đầy tới `target_max`! *(Nhờ mọi khoản cộng đều ghi vào `nhat_ky_thuong`, nên View `v_doi_soat_nang_luong` luôn cân bằng tuyệt đối 100%!).*

### 2. Dịch từng dòng hàm Chấm Sổ tay & Hồi `+1` năng lượng — [notebook_service.py](file:///d:/HSK_AI/backend/app/modules/mistake_notebook/services/notebook_service.py#L229-L320) (2 tiếng)
Mở `notebook_service.py` bấm `Ctrl + G` nhảy tới dòng `256–318` (siêu rõ ràng!):
- **Dòng 267–274 (Chuyển trạng thái Lặp lại ngắt quãng)**:
  - Làm **Sai** (`elif not correct`): Quay về `state = "can_on"`, hẹn ôn lại ngay hôm nay `CURDATE()`.
  - Vừa bấm xem lời giải trong hôm nay (`elif viewed_today`): **Giữ nguyên trạng thái, không cho nâng bậc** (chống vừa nhìn đáp án xong vào bấm ăn gian!).
  - Đang `can_on` mà tự làm **Đúng lần 1**: Chuyển sang `state = "cho_on_lai"`, hẹn `CURDATE() + INTERVAL 1 DAY` (ngày mai mới đến hạn!).
  - Qua ngày mai (`note["den_han"]`) tự làm **Đúng lần 2**: Chính thức lên `state = "da_cung_co"`, xóa hạn ôn (`NULL`) và thưởng **`+1 KN`** (`ly_do = 'kn_cung_co'`).
- **Dòng 298–318 (Hồi `+1` năng lượng khi hoàn thành lượt ôn Sổ tay)**:
  ```python
  if total_q > 0 and (clean_right / total_q) >= RECOVERY_MIN_RATIO:
  ```
  - `RECOVERY_MIN_RATIO` đặt ở đầu file bằng **`0.8` (tức 80%)**.
  - Khi trả lời xong câu cuối cùng của lượt Sổ tay (`if finished`), hệ thống đếm số câu tự làm đúng không mở lời giải (`clean_right`): nếu đạt **từ 80% trở lên** (ví dụ đúng 4/5 câu hoặc 8/10 câu) và bình năng lượng chưa đầy (`cur_e < max_e`) $\rightarrow$ Ghi `ly_do = 'hoi_so_tay', so_luong = 1` vào `nhat_ky_thuong` và cộng ngay **`+1` năng lượng**!

---

## Buổi Chiều Ngày 3 (4 tiếng): Phòng Thi Thử HSK iBT, Hỏi Xiang & Tài Liệu PDF

### 1. Phòng Thi thử HSK iBT bảo mật & chống gian lận — [attempt_service.py](file:///d:/HSK_AI/backend/app/modules/mock_tests/services/attempt_service.py#L284-L366) (2.5 tiếng)
- **Cách bấm trên Web**: Vào `/hoc-vien/thi-thu` (`MockTestLobbyPage.jsx`) $\rightarrow$ tích cam kết quy chế $\rightarrow$ bấm **Bắt đầu thi thử** (`POST /api/thi-thu/bat-dau`) $\rightarrow$ vào phòng thi toàn màn hình `ExamSessionPage.jsx`.
- **Đọc 4 đoạn code đắt giá nhất trong `attempt_service.py`**:
  1. **Dòng 291–302 (Chống F5 đổi đề khác)**: Kiểm tra nếu học viên đang có 1 lượt thi thử `dang_lam` còn thời gian (`con_lai_giay > 0`) $\rightarrow$ trả lại đúng `luot_id` đó (`"tiep_tuc": True`), không bốc đề mới và không tua lại đồng hồ!
  2. **Dòng 318–330 (Rút đề ngẫu nhiên thông minh)**: Tìm tất cả mã đề gốc học viên đã từng làm (`done_roots`), lọc ra danh sách đề chưa làm (`unseen`), rồi dùng `random.SystemRandom().choice(...)` rút ngẫu nhiên 1 đề đúng cấp HSK hiện tại của học viên!
  3. **Dòng 359–365 (`_mask_exam_during_session`)**: Trong suốt lúc đang làm bài, máy chủ cố tình ẩn tên đề thật thành `"Đề ngẫu nhiên bảo mật"` và xóa `cap_do_id` để thí sinh không biết mình đang làm đề mã số mấy!
  4. **Dòng 546 (`def advance_section`) & Dòng 651 (`def submit_attempt`)**:
     - `advance_section`: Chốt khóa vĩnh viễn phần thi trước theo chiều `Nghe → Đọc → Viết` (sang phần Đọc mà cố gửi API sửa câu phần Nghe là bị chặn ngay!).
     - `submit_attempt`: Nếu thí sinh tự bấm nút Nộp khi vẫn còn câu bỏ trống $\rightarrow$ chặn `RuleError` nhắc quay lại làm nốt; nhưng nếu **hết giờ** hoặc **thoát toàn màn hình / chuyển tab đủ 3 lần** (`ly_do_nop = 'vi_pham'`) $\rightarrow$ cưỡng chế thu bài chấm điểm ngay!

### 2. Hỏi trợ giảng AI Xiang & Mở Tài liệu PDF riêng tư (1.5 tiếng)
1. **Hỏi Xiang** — Mở [xiang_chat.py](file:///d:/HSK_AI/backend/app/modules/ai_tutor/services/xiang_chat.py#L76-L130):
   - Kiểm tra câu trả lời đã có `xac_nhan_luc` chưa (chưa bấm Kiểm tra thì chặn `ConflictError` không cho hỏi đáp án!).
   - Gọi `build_context()` gom đề câu hỏi + phương án học viên chọn + đáp án đúng + lời giải $\rightarrow$ đóng phiên đọc DB $\rightarrow$ gửi qua `integrations/ai/client.py` lấy lời giải thích dễ hiểu của Xiang rồi lưu vào bảng `hoi_thoai` và `tin_nhan`.
2. **Tài liệu PDF riêng tư** — Mở [student_materials.py](file:///d:/HSK_AI/backend/app/modules/materials/endpoints/student_materials.py#L52-L65):
   - Tệp PDF nằm trong `backend/private_uploads/` (ngoài vùng public `/media`). Khi học viên bấm *Mở xem*, hàm `material_file` kiểm tra thẻ JWT `require_student` và tài liệu đang `'da_dang'` rồi trả `FileResponse` về cho trình duyệt mở xem trực tiếp.

---

# 📘 NGÀY 4: GIẢNG VIÊN (PHẦN 1) — TỔNG QUAN, TỪ VỰNG, CÂU HỎI PHIÊN BẢN, AI STUDIO & BÀI LUYỆN

> **Chuẩn bị**: Đăng xuất tài khoản Học viên, đăng nhập bằng tài khoản **Giảng viên** (ví dụ `gv.test@gmail.com`) $\rightarrow$ Giao diện tự chuyển vào `/giang-vien`. Bật sẵn `F12 -> Network -> Fetch/XHR`!

## Buổi Sáng Ngày 4 (4 tiếng): Tổng Quan, Từ Vựng & Ngân Hàng Câu Hỏi Có Phiên Bản

### 1. Bảng Tổng quan Giảng viên & Từ vựng (1.5 tiếng)
- Mở [overview.py](file:///d:/HSK_AI/backend/app/modules/lecturer_dashboard/endpoints/overview.py#L16-L48) (chỉ dài đúng 48 dòng!):
  - Thấy ngay 2 biến `todo` (`viec_can_lam`: đếm báo lỗi mới, bài Viết chờ chấm phúc khảo, bài Viết AI chấm lỗi, số câu/đề/bài nháp) và `totals` (`tong_so`: tổng nội dung đã xuất bản).
  - Chú ý dòng 11–13 (`_LATEST_Q`, `_LATEST_B`, `_LATEST_T`): Luôn lọc `MAX(phien_ban)` để chỉ đếm phiên bản mới nhất của mỗi câu/đề/tài liệu!
- Mở [lecturer_vocabulary.py](file:///d:/HSK_AI/backend/app/modules/vocabulary/endpoints/lecturer_vocabulary.py#L155-L185):
  - Xem hàm `import_words` (`POST /api/giang-vien/tu-vung/nhap-hang-loat`): Giảng viên dán cả danh sách từ vựng vào nhập 1 lần; từ nào trùng cả `(chu_han, pinyin)` thì tự bỏ qua và báo lại số lượng bỏ qua, từ mới thì lưu vào bảng `tu_vung` ở trạng thái `'nhap'`.

### 2. Cơ chế Phiên bản Câu hỏi (`phien_ban + 1`) & Trigger Audio (2.5 tiếng — **CỰC KỲ QUAN TRỌNG!**)
- **Thực hành trên Web**: Vào `/giang-vien/cau-hoi` $\rightarrow$ bấm vào 1 câu hỏi đang có nhãn xanh **Đã đăng** $\rightarrow$ sửa thử 1 chữ trong lời giải rồi bấm **Lưu**. Nhìn thanh địa chỉ trình duyệt bạn sẽ thấy mã số `id` trên URL nhảy sang một con số mới!
- **Mở [save_question.py](file:///d:/HSK_AI/backend/app/modules/questions/services/save_question.py#L79-L105) đọc hàm `update_question_content`**:
  ```python
  if row["trang_thai"] == "nhap":
      result_id = _edit_draft(db, row, q, old_children, nguoi_tao_id)
  else:
      result_id = _new_version(db, row, q, old_children, nguoi_tao_id)
  ```
  - **Chỉ đúng 4 dòng vàng này cho Thầy xem**:
    - Nếu câu đang là bản nháp (`row["trang_thai"] == "nhap"`) $\rightarrow$ Gọi `_edit_draft` sửa trực tiếp trên dòng đó.
    - Ngược lại (câu đã `'da_dang'` hoặc `'da_an'`) $\rightarrow$ Gọi **`_new_version` tạo ra một dòng mới tinh có `phien_ban = row["phien_ban"] + 1` và giữ nguyên `ma_goc_id` cũ**!
    - *Ý nghĩa sống còn*: Giả sử câu hỏi cũ `id = 100 (phien_ban = 1)` đã có 50 học viên làm bài trong bảng `cau_tra_loi`. Nhờ không sửa đè lên `id = 100` mà sinh ra `id = 5287 (phien_ban = 2)`, cả 50 bài thi cũ của học viên vẫn hiển thị đúng đề bài lúc họ thi, còn học viên mới vào sau sẽ nhận câu mới `5287`!
- Mở thêm [question_rules.py](file:///d:/HSK_AI/backend/app/modules/questions/services/question_rules.py#L22-L40): Hàm `resolve_audio_verified_flag` kết hợp 2 Trigger MySQL tự hạ `da_kiem_tra_audio = False` mỗi khi đổi tệp âm thanh — bắt buộc Giảng viên nghe kiểm tra lại mới cho bấm **Đăng** (`publish_question` trong `question_status.py`).

---

## Buổi Chiều Ngày 4 (4 tiếng): AI Question Studio 5 Bước & Thiết Kế Lộ Trình Bài Học

### 1. AI Question Studio (`/giang-vien/cau-hoi/ai`) — 2.5 tiếng
- Mở giao diện `/giang-vien/cau-hoi/ai` (`AiQuestionStudioPage.jsx`) và mở song song file [ai_draft_service.py](file:///d:/HSK_AI/backend/app/modules/questions/services/ai_draft_service.py#L311-L510):
  - **Bước 1 (`suggest_plan`, dòng 366)**: Đọc số câu thật đang có trong bảng `cau_hoi` của từng nhóm kiến thức để AI khuyên Giảng viên nên bổ sung mảng nào đang thiếu câu.
  - **Bước 2 (`generate_drafts`, dòng 311)**: AI soạn lô câu hỏi nháp + đáp án + giải thích — **lúc này dữ liệu mới chỉ nằm trên màn hình trình duyệt, chưa lưu gì vào MySQL**.
  - **Bước 3 & 4 (`chat_about_draft` & `review_drafts`, dòng 420 & 454)**: Giảng viên chat yêu cầu AI chỉnh câu chưa ưng ý hoặc bấm nhờ AI rà soát lỗi sau khi sửa tay.
  - **Bước 5 (`approve_drafts`, dòng 478)**: Chỉ khi Giảng viên bấm nút **Duyệt**, vòng lặp mới chạy qua từng câu gọi `create_question` + `publish_question` lưu vào `cau_hoi` và `phuong_an` trong **giao dịch riêng cho từng câu** (nếu câu số 3 bị thiếu dữ liệu thì các câu 1, 2, 4, 5 vẫn lưu thành công bình thường!).

### 2. Thiết kế Thửa đất & Bài ôn luyện (`/giang-vien/bai-luyen`) — 1.5 tiếng
- Mở `/giang-vien/bai-luyen` (`PracticePathPage.jsx`) và mở [practice_authoring/services/path_service.py](file:///d:/HSK_AI/backend/app/modules/practice_authoring/services/path_service.py#L119-L355):
  - `create_land` / `move_land`: Tạo Thửa đất mới hoặc đổi thứ tự 2 thửa liền kề trên bản đồ kỹ năng.
  - `create_lesson` / `set_lesson_items` / `lesson_status`: Tạo Bài học thường (gắn 5 câu cùng cấp) hoặc Bài cuối thửa (gắn 10 câu tổng hợp cả thửa). Khi bấm **Đăng** (`lesson_status`), hệ thống kiểm tra đủ số lượng câu hợp lệ mới cho phép xuất bản lên bản đồ của Học viên!

---

# 📘 NGÀY 5: GIẢNG VIÊN (PHẦN 2) + LÀM CHỦ 100% QUẢN TRỊ VIÊN (ADMIN)

## Buổi Sáng Ngày 5 (4 tiếng): AI Exam Studio Đèn Đỏ/Vàng/Xanh, Ghép Băng Nghe & Phúc Khảo Bài Viết

### 1. Ghép băng Nghe MP3 & AI Exam Studio tạo đề chạy nền (`/giang-vien/bo-de/ai`) — 2 tiếng
1. **Ghép băng nghe phòng thi** — Mở [listening_audio.py](file:///d:/HSK_AI/backend/app/modules/exam_authoring/services/listening_audio.py#L181-L215):
   - Hàm `build_for_exam_db`: Lấy toàn bộ các câu phần Nghe của một đề thi trong bảng `bo_de_cau_hoi`, chèn lời dẫn đầu phần + khoảng nghỉ giây chuẩn HSK giữa các câu rồi nối liền mạch thành **1 file `.mp3` duy nhất** lưu vào `bo_de.tep_audio_chung`.
2. **AI Exam Studio & Đèn giao thông Đỏ/Vàng/Xanh** — Mở [exam_job_service.py](file:///d:/HSK_AI/backend/app/modules/exam_authoring/services/exam_job_service.py#L172-L235) và [exam_checks.py](file:///d:/HSK_AI/backend/app/modules/exam_authoring/services/exam_checks.py#L70-L150):
   - Khi Giảng viên tạo 1 tác vụ soạn cả đề HSK (`POST /api/giang-vien/de-thi/ai-de`), máy chủ chạy nền tự soạn đủ các phần theo khung chuẩn `hsk_blueprint.py`, tự vẽ hình minh họa (`make_image`) và tự đọc hội thoại Nam/Nữ (`make_audio`).
   - Nhìn hàm **`def light(...)`** tại dòng 172 của `exam_job_service.py` — nó chấm màu đèn cho từng câu:
     - **`"do"` (Đèn Đỏ — Chặn cứng nút Duyệt)**: Thiếu file hình/âm thanh, sai cấu trúc đáp án, hoặc hàm `solve_check()` cho AI làm thử đề mù (không nhìn đáp án) mà ra kết quả khác với đáp án gốc!
     - **`"vang"` (Đèn Vàng — Nhắc Giảng viên nhìn kỹ)**: Hàm `outside_words()` phát hiện có từ chữ Hán không nằm trong từ vựng chuẩn của cấp HSK đó.
     - **`"xanh"` (Đèn Xanh)**: Sạch lỗi hoàn toàn! Giảng viên bấm `approve()` mới lưu toàn bộ câu và bộ đề vào CSDL.

---

### 2. Giảng viên Chấm Phúc khảo Bài Viết & Xử lý Báo lỗi — 2 tiếng (**Điểm ăn điểm cực lớn!**)
- Mở trang `/giang-vien/cham-viet` (`WritingReviewListPage.jsx`) và mở file [review_service.py](file:///d:/HSK_AI/backend/app/modules/writing_review/services/review_service.py#L277-L337) đọc hàm **`decide`**:
  ```python
  next_lan = int(db.execute(text("SELECT COALESCE(MAX(lan), 0) + 1 FROM ket_qua_cham WHERE cau_tra_loi_id = :id"), ...).scalar_one())
  db.execute(text("""INSERT INTO ket_qua_cham (cau_tra_loi_id, lan, nguon, trang_thai, ..., diem, nhan_xet, ly_do_sua, nguoi_cham_id)
                     VALUES (:id, :lan, 'giang_vien', 'hoan_tat', ..., :diem, :nx, :ld, :uid)"""), ...)
  _reconcile_practice_benefits(db, answer, question, float(body.diem))
  ```
  - **Giải thích rành mạch 3 ý của đoạn code trên**:
    1. **Không xóa lịch sử AI**: Tính `next_lan = MAX(lan) + 1` rồi `INSERT` dòng mới với `nguon = 'giang_vien'` vào `ket_qua_cham` (giữ nguyên dòng `lan = 1` của AI, còn View `v_ket_qua_hien_hanh` tự lấy lần chấm mới nhất!).
    2. **Tự động trả lại quyền lợi cho Học viên (`_reconcile_practice_benefits`, dòng 175–275)**: Nếu trước đó AI chấm thấp làm học viên bị trừ 1 năng lượng và bị đưa câu vào Sổ tay, nay Giảng viên chấm lại đạt điểm qua câu $\rightarrow$ Hàm này **tự động hoàn lại `+1` năng lượng** (`nang_luong_hoan = nang_luong_tru`, khớp hoàn toàn với `v_doi_soat_nang_luong`), gỡ câu khỏi `so_tay` và cộng bù `+10/+20 KN` nếu cả bài học đó đạt!
    3. **Khóa chống dẫm chân**: Cả Chấm Viết lẫn Báo lỗi câu hỏi ([lecturer_reports.py](file:///d:/HSK_AI/backend/app/modules/content_reports/endpoints/lecturer_reports.py#L80-L120)) đều dùng `SELECT ... FOR UPDATE` ở bước bấm **Nhận xử lý (`claim`)** — nếu Giảng viên A đã nhận thì Giảng viên B bấm vào sẽ báo lỗi `409 Conflict` ngay!

---

## Buổi Chiều Ngày 5 (4 tiếng): Làm Chủ 100% Phân Hệ Quản Trị Viên (`/quan-tri`)

> **Thực hành**: Đăng nhập bằng tài khoản **Quản trị viên (Admin)** $\rightarrow$ Vào `/quan-tri`, bật F12 bấm qua cả 4 menu bên trái (*Tổng quan, Tài khoản, Vai trò, Nhật ký*).

Toàn bộ phân hệ Admin ở Backend chỉ nằm gọn trong **2 file rất ngắn và cực sạch** — bạn đọc hết 100% trong 2 tiếng là thuộc lòng luôn:

### 1. File [admin_service.py](file:///d:/HSK_AI/backend/app/modules/admin/services/admin_service.py#L19-L165) (Chỉ 178 dòng!)
Mở file lên và nhìn lần lượt 6 hàm từ trên xuống dưới:
- **`overview` (dòng 19–32)**: Đếm số lượng Học viên, Giảng viên, Quản trị viên, số tài khoản đang hoạt động/bị khóa, tài khoản mới trong 7 ngày & 30 ngày và 5 nhật ký gần nhất.
- **`list_accounts` (dòng 35–57)**: Tìm kiếm theo `email` hoặc `ho_ten`, lọc theo vai trò & trạng thái, phân trang `PAGE_SIZE = 20` dòng mỗi trang.
- **`_target` (dòng 60–68 — Chốt bảo vệ 2 điều cấm)**:
  ```python
  if user_id == admin_id:
      raise RuleError("Không tự sửa tài khoản của mình")
  ...
  if row["vai_tro_id"] == int(Role.QUAN_TRI_VIEN):
      raise RuleError("Không sửa tài khoản Quản trị viên khác")
  ```
- **`set_locked` (dòng 77–90 — Khóa / Mở khóa tài khoản)**:
  ```python
  db.execute(text(f"""UPDATE nguoi_dung SET trang_thai = :t{', phien_ban_phien = phien_ban_phien + 1' if lock else ''}
                      WHERE id = :id"""), {"t": wanted, "id": user_id})
  _log(db, admin_id, user_id, "khoa" if lock else "mo_khoa", None, None, reason)
  db.commit()
  ```
  *Dịch nghĩa*: Khi khóa tài khoản (`lock = True`), vừa đổi `trang_thai` vừa tăng `phien_ban_phien + 1`, đồng thời gọi `_log(...)` ghi vào bảng `nhat_ky_quan_tri` **trong cùng một `db.commit()`** (đảm bảo không bao giờ khóa tài khoản mà thiếu dòng nhật ký!).
- **`set_role` (dòng 93–106)**: Chỉ cho phép đổi qua lại trong tập `ASSIGNABLE = {HOC_VIEN, GIANG_VIEN}` (chặn nâng quyền lên Quản trị viên!), lưu rõ cả vai trò cũ và vai trò mới vào `nhat_ky_quan_tri`.
- **`rename_role` & `recent_logs` (dòng 109–156)**: Đổi tên hiển thị vai trò (giữ nguyên mã `ma`) và đọc lịch sử nhật ký quản trị (hoàn toàn không có hàm sửa hay xóa nhật ký!).

### 2. File [lecturer_invite.py](file:///d:/HSK_AI/backend/app/modules/admin/services/lecturer_invite.py#L59-L115) — Cấp tài khoản Giảng viên qua Email SMTP
- **`create_lecturer`**: Kiểm tra SMTP đã cấu hình chưa $\rightarrow$ tạo tài khoản vai trò `GIANG_VIEN` với mật khẩu ngẫu nhiên đã băm + token đặt lại mật khẩu $\rightarrow$ ghi nhật ký `'tao_giang_vien'` $\rightarrow$ gửi email thông báo tài khoản cho Giảng viên.
- **`resend_invite`**: Gửi lại email đặt mật khẩu mới nếu thư mời cũ hết hạn.

---

# 📘 NGÀY 6: THỰC HÀNH PHẢN XẠ 5 GIÂY & 6 BÀI TẬP "NẾU THẦY BẢO MỞ CODE CHỈ CHỖ SỬA"

## Buổi Sáng Ngày 6 (4 tiếng): Bài Luyện Phản Xạ 10 Nút Bấm Thực Chiến
Bạn mở web + F12 + VS Code, tự làm tay 10 lượt dưới đây **không nhìn tài liệu** (mục tiêu: dưới 10 giây tìm tới đúng hàm `services/*.py` và nói to 3 câu giải thích):
1. Học viên bấm nút **Đăng nhập** $\rightarrow$ F12 `/api/auth/login` $\rightarrow$ mở tới `authenticate_user`.
2. Khách bấm nút **Tra từ** gõ `nihao` $\rightarrow$ F12 `/api/tim-kiem` $\rightarrow$ mở tới `search_service.search`.
3. Học viên mở **Trang chủ** $\rightarrow$ F12 `/api/on-luyen/ho-so-ca-nhan` $\rightarrow$ mở tới `select_today_lesson`.
4. Học viên bấm **Kiểm tra** trong bài học $\rightarrow$ F12 `/api/on-luyen/luot/.../kiem-tra` $\rightarrow$ mở tới `lesson_service.check_answer`.
5. Học viên hoàn thành lượt **Sổ tay** $\rightarrow$ F12 `/api/so-tay/luot/.../kiem-tra` $\rightarrow$ mở tới `notebook_service.check_answer`.
6. Học viên bấm **Bắt đầu thi thử** $\rightarrow$ F12 `/api/thi-thu/bat-dau` $\rightarrow$ mở tới `attempt_service.start_random_exam`.
7. Học viên bấm **Hỏi Xiang** $\rightarrow$ F12 `/api/hoi-xiang` $\rightarrow$ mở tới `xiang_chat.ask_xiang`.
8. Giảng viên bấm **Lưu sửa câu hỏi đã đăng** $\rightarrow$ F12 `PUT /api/giang-vien/cau-hoi/...` $\rightarrow$ mở tới `save_question.update_question_content`.
9. Giảng viên bấm **Quyết định chấm lại bài Viết** $\rightarrow$ F12 `/api/giang-vien/cham-viet/.../quyet-dinh` $\rightarrow$ mở tới `review_service.decide`.
10. Quản trị viên bấm **Khóa tài khoản** $\rightarrow$ F12 `/api/quan-tri/tai-khoan/.../khoa` $\rightarrow$ mở tới `admin_service.set_locked`.

*(Làm trơn tru 10 nút này là bạn đã nắm trọn xương sống của cả 3 vai trò!)*

---

## Buổi Chiều Ngày 6 (4 tiếng): 6 Tình Huống "Thầy Hỏi Mở Code Chỉ Đúng Dòng Chứa Con Số Quy Tắc"
*(Tuyệt đối **KHÔNG CẦN LƯU SỬA**, chỉ tập bấm `Ctrl + P` mở đúng file chỉ vào dòng đó cho Thầy thấy bạn thuộc từng ngóc ngách code!)*

1. **"Em mở code chỉ cho thầy chỗ quy định bình năng lượng HSK 1=5, HSK 2=6, HSK 3=8, HSK 4=10?"**
   $\rightarrow$ Bấm `Ctrl + P` gõ `path_view.py` $\rightarrow$ nhìn ngay đầu file dòng 20–25: `ENERGY_BY_ORDER = {1: 5, 2: 6, 3: 8, 4: 10}`.
2. **"Chỉ cho thầy chỗ quy định ôn Sổ tay đạt từ 80% câu đúng thì được hồi +1 năng lượng?"**
   $\rightarrow$ Bấm `Ctrl + P` gõ `notebook_service.py` $\rightarrow$ nhìn ngay đầu file dòng 24: `RECOVERY_MIN_RATIO = 0.8` (và nơi áp dụng ở dòng 306).
3. **"Chỉ cho thầy chỗ quy định làm bài đầu vào đúng câu lẻ HSK 2 thì nhảy lên HSK 3, sai xuống HSK 1?"**
   $\rightarrow$ Bấm `Ctrl + P` gõ `adaptive_rules.py` $\rightarrow$ dòng 26–42: hàm `next_pair_target_order`.
4. **"Chỉ cho thầy chỗ băm mật khẩu 600.000 vòng?"**
   $\rightarrow$ Bấm `Ctrl + P` gõ `password_hasher.py` $\rightarrow$ dòng 7–8: `ALGORITHM = "pbkdf2_sha256"`, `ITERATIONS = 600_000`.
5. **"Chỉ cho thầy chỗ bộ nhớ đệm 60 giây của Từ điển tra từ?"**
   $\rightarrow$ Bấm `Ctrl + P` gõ `search_service.py` $\rightarrow$ dòng 20: `CACHE_SECONDS = 60`.
6. **"Chỉ cho thầy chỗ giới hạn 20 tài khoản mỗi trang của Quản trị viên?"**
   $\rightarrow$ Bấm `Ctrl + P` gõ `admin_service.py` $\rightarrow$ dòng 15: `PAGE_SIZE = 20`.

---

# 📘 NGÀY 7: TỔNG DUYỆT VẤN ĐÁP 40 CÂU & KỊCH BẢN VÀO PHÒNG BẢO VỆ TỰ TIN 100%

## Buổi Sáng Ngày 7 (4 tiếng): Luyện Nói To 40 Thẻ Câu Hỏi Hội Đồng
1. Mở trang web **[hoc_nhanh_bao_ve.html](file:///d:/HSK_AI/docs/hoc_nhanh_bao_ve.html)** trên Chrome $\rightarrow$ bấm sang **Tab 5 (40 Thẻ Flashcard Câu Hỏi Hội Đồng)**.
2. Đọc từng câu hỏi, **tự nói thành tiếng câu trả lời trước** (giống như đang đứng trước mặt Thầy), rồi mới bấm lật thẻ kiểm tra.
3. Câu nào nói trôi chảy thì bấm **"Đánh dấu Đã thuộc"**. Sau lượt 1, bấm nút lọc **"Chưa thuộc"** để ôn dứt điểm những câu còn ngập ngừng cho đến khi đạt `40/40`.

---

## Buổi Chiều Ngày 7 (4 tiếng): Kịch Bản Vàng Khi Đứng Trước Hội Đồng & Cách Xử Lý Mọi Tình Huống

### 1. Bố cục trình bày Demo 7–10 phút gọn gàng, cuốn hút nhất:
1. **Phút 1–2 (Giới thiệu kiến trúc)**: Nêu ngắn gọn mô hình 3 tầng (*React 19 – Python FastAPI – MySQL 8 chuẩn 3NF 24 bảng + Cổng OpenAI tập trung*) và nguyên tắc *Backend giữ 100% quyền quyết định tất định*.
2. **Phút 3–6 (Demo Học viên)**:
   - Cho xem bài **Đánh giá đầu vào 8 câu thích ứng** + báo cáo năng lực AI.
   - Mở **Trang chủ cá nhân hóa** chỉ vào bài ưu tiên hôm nay và **Bình năng lượng theo cấp HSK (`5-6-8-10`)**.
   - Vào **Làm 1 bài học**: mở Gợi ý 1/2 $\rightarrow$ bấm Kiểm tra mở **Thẻ từ vựng lật 3D** & **Hỏi Xiang** $\rightarrow$ cho xem **Sổ tay câu sai** và **Phòng Thi thử HSK iBT** ngẫu nhiên khóa phần thi 1 chiều.
3. **Phút 7–8 (Demo Giảng viên)**:
   - Mở bảng **Tổng quan việc cần làm**, cho xem **Câu hỏi có phiên bản**, **AI Exam Studio đèn Đỏ/Vàng/Xanh** và màn hình **Chấm phúc khảo bài Viết tự động hoàn năng lượng**.
4. **Phút 9–10 (Demo Quản trị viên)**:
   - Mở `/quan-tri` cho xem **Tạo Giảng viên qua SMTP**, **Khóa tài khoản tức thời** và **Nhật ký quản trị bất biến**.

### 2. Mẹo ứng xử bình tĩnh nếu gặp 1 câu hỏi cực lạ chưa nghe bao giờ:
- **Tuyệt đối không luống cuống đoán bừa!**
- Bạn dùng ngay đúng chiêu thực chiến đã tập ở Ngày 6:
  > *"Dạ để em mở trực tiếp luồng xử lý của chức năng này trên F12 và trong tầng `services` của mã nguồn để trình bày chính xác cho Thầy ạ."*
- Bấm F12 lấy URL $\rightarrow$ `Ctrl + Shift + F` mở đúng hàm `services/*.py` $\rightarrow$ nhìn **4 mốc trong hàm** (*Chốt chặn `if...raise` $\rightarrow$ Đọc bảng `SELECT` $\rightarrow$ Xử lý $\rightarrow$ Lưu `INSERT/UPDATE` + `commit`*) rồi đọc bình tĩnh cho Thầy nghe! Thầy cô trong Hội đồng đánh giá **cực kỳ cao** sinh viên biết tự tra mã nguồn thật trên máy của mình thay vì chỉ học vẹt lý thuyết!

### 3. Dọn dẹp file ghi chú học tập trước khi nộp đĩa/bản cuối (Nếu bạn muốn xóa sau khi học xong):
Khi đã học thuộc xong xuôi và không cần bộ sách tự học này nữa, bạn chỉ cần xóa 4 file trong thư mục `d:\HSK_AI\docs\`:
- `06_hoc_cap_toc_tu_so_0_de_bao_ve.md`
- `07_tra_cuu_f12_toan_bo_api_va_ngan_hang_cau_hoi_xoay.md`
- `08_cam_tay_chi_viec_cach_xem_meo_xem_va_bay_hay_nham.md`
- `09_giao_trinh_7_ngay_giai_thich_tung_dong_code.md`
- `hoc_nhanh_bao_ve.html`
*(Toàn bộ mã nguồn `frontend/`, `backend/` và `xianglingo_schema.sql` vẫn nguyên vẹn 100% khớp bản trên GitHub!)*
