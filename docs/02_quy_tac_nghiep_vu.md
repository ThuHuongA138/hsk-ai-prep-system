# 02. Quy tắc Nghiệp vụ đã chốt — Xianglingo

*(Tài liệu chuẩn cho code Backend & Frontend; ánh xạ sang **Chương 2: 2.4** và **Chương 3: 3.2** của quyển LVTN. Không tự suy diễn ngoài các quy tắc dưới đây).*

---

## 1. Đánh giá trình độ đầu vào 10 câu dạng hiểu (Thay thế khảo sát tự chọn)

### 1.1. Phân luồng vào đánh giá (Chỉ áp dụng vai trò `hoc_vien`, xét từ trên xuống)
1. **Ưu tiên 1 — Đã có tiến độ học hợp lệ** *(đã từng nộp ít nhất 1 bài Ôn luyện `bai`/`cuoi_thua`, kiểm tra vượt `ap_dung_luc IS NOT NULL`, lượt Sổ tay hoặc bài Thi thử có ít nhất 1 câu `da_tra_loi`)*:
   - Không tự động chuyển vào bài đánh giá đầu vào (kể cả khi đang có phiên đánh giá tự nguyện làm dở).
   - Ở trang Ôn luyện có nút chủ động làm/tiếp tục bài đánh giá.
2. **Ưu tiên 2 — Đã nộp đánh giá đầu vào**:
   - Nếu phiên đánh giá gần nhất đang ở trạng thái phân tích (`chua` / `dang` / `loi`) và học viên chưa vào học bài nào: đưa tới màn hình kết quả đánh giá để xem hoặc bấm Thử lại.
   - Nếu đã phân tích `xong` (hoặc học viên chuyển trang): vào bình thường, xem lại được kết quả đánh giá từ trang Ôn luyện.
3. **Ưu tiên 3 — Đang có phiên đánh giá làm dở (`dang_lam`), chưa có tiến độ học**:
   - Tiếp tục đúng phiên đang làm dở (F5 không đổi câu, không mất đáp án đã lưu).
4. **Ưu tiên 4 — Chưa có phiên đánh giá và chưa có tiến độ học**:
   - Đưa thẳng vào bài đánh giá đầu vào 10 câu (không qua trang khảo sát `/khao-sat` cũ).
- *Giảng viên và Quản trị viên đăng nhập không bao giờ bị đưa vào đánh giá đầu vào (`AT32`).*
- **Backend cũng chặn** (không chỉ giao diện): khi cổng còn bắt buộc (ưu tiên 2–4 có chuyển hướng), các API bắt đầu bài Ôn luyện, Vượt thửa, Bắt đầu cấp/Vượt chặng và Thi thử trả `409` (`require_placed_student`), nên gọi thẳng API hay mở URL trang làm bài cũng không bỏ qua được khảo sát.

### 1.2. Cấu trúc 10 câu & Quy tắc rẽ nhánh tất định

**Nguyên tắc đo (chốt với chủ dự án):**
- **Không dùng câu trắc nghiệm.** Chọn 1 trong 4 tạo sàn đoán mò 25% nên không đo được "hiểu", chỉ đo "nhận ra"; học viên yếu vẫn có thể đạt 3–4 câu ngẫu nhiên.
- Mọi câu đều **bắt học viên tự tạo câu trả lời**: gõ nghĩa tiếng Việt của từ/câu (không cần gõ chữ Hán, nhờ vậy kỹ năng Nghe/Đọc không bị nhiễu bởi khả năng viết chữ Hán), hoặc sắp xếp từ thành câu.
- Học viên gõ nghĩa bằng tiếng Việt nên mỗi câu đo **mức độ hiểu**, đúng với yêu cầu "người dùng biết đó là gì, mức độ hiểu, không phải mức độ chọn đúng sai".

| Vị trí câu | Kỹ năng (`ky_nang`) | Dạng câu (`dang`) | Cách chấm | Cấp thăm dò mục tiêu (`cap_tham_do_id`) |
|---|---|---|---|---|
| **Câu 1** | `tu_vung` | `dien_chu` — gõ nghĩa tiếng Việt của từ | Máy (biến thể `chap_nhan`) | **HSK 2** |
| **Câu 2** | `tu_vung` | `dien_chu` | Máy | Theo câu 1 |
| **Câu 3** | `tu_vung` | `dien_chu` | Máy | Theo câu 2 |
| **Câu 4** | `doc` | `dich_cau` — gõ nghĩa câu | 3 lớp | **HSK 2** |
| **Câu 5** | `doc` | `dich_cau` | 3 lớp | Theo câu 4 |
| **Câu 6** | `doc` | `dich_cau` | 3 lớp | Theo câu 5 |
| **Câu 7** | `nghe` | `dich_cau` + `tep_audio` — nghe rồi gõ nghĩa | 3 lớp | **HSK 2** |
| **Câu 8** | `nghe` | `dich_cau` + `tep_audio` | 3 lớp | Theo câu 7 |
| **Câu 9** | `viet` | `dich_cau` — dịch câu Trung → Việt | 3 lớp | Tính từ 3 câu Từ vựng (đã chấm máy) |
| **Câu 10** | `viet` | `sap_xep` — bấm mảnh ghép thành câu | Máy (nhiều trật tự đúng) | Cùng cấp với câu 9 |

- **Quy tắc rẽ nhánh — câu sau bám cấp THỰC TẾ của câu liền trước** (áp dụng cho câu 2, 3, 5, 6, 8):
  - Câu mở bậc thang (câu 1, 4, 7) thăm dò **HSK 2**.
  - **Đúng** → câu kế lên **+1 cấp**; **Sai** hoặc **Chủ động bỏ qua (`bo_qua`)** → **−1 cấp**; luôn trong miền HSK 1..4.
  - Gặp **Lỗi kỹ thuật (`loi_ky_thuat`)**: không rẽ sang nhánh sai, câu kế **giữ nguyên cấp** đang thăm dò.
  - Câu Đọc/Nghe (`dich_cau`) chưa có điểm AI lúc chọn câu kế được **chấm sơ bộ tất định** (biến thể + từ khoá, không gọi AI). Khớp thì tính đúng; **không khớp thì coi là chưa kết luận và giữ nguyên cấp** (học viên có thể diễn đạt đúng nghĩa bằng từ khác), không hạ cấp như câu sai. Điểm chính thức vẫn do bước phân tích chấm đủ 3 lớp.
  - Nếu câu trước phải dùng **cấp dự phòng** (`AT47`), nhánh rẽ bám theo **cấp thực tế** của câu đó, không bám cấp dự định. Ví dụ câu dự phòng HSK 1 làm đúng thì câu kế ở HSK 2, không nhảy thẳng HSK 3.
  - Vì sao 3 bậc thang liên tiếp: câu 1→2→3 và 4→5→6 cho phép leo tới HSK 4 chỉ trong 3 câu mỗi kỹ năng, đồng thời vẫn có 2 lần kiểm tra lại cùng một kỹ năng trước khi kết luận.
- **Quy tắc tính cấp thăm dò mục tiêu cho Câu 9–10 (dựa trên 3 câu Từ vựng đã chấm máy xong)**:
  - Chỉ xét 3 câu Từ vựng (câu 1–3) vì đây là các câu duy nhất đã có kết quả chấm tại thời điểm chọn câu 9; câu Đọc/Nghe còn chờ chấm 3 lớp. Xét các câu `da_tra_loi` và **Đúng** (theo **cấp thực tế** của câu đã làm):
    1. Có **≥ 2 câu** ở cấp `≥ HSK 3` làm đúng → **HSK 4**.
    2. Có **1 câu** ở cấp `≥ HSK 3` làm đúng → **HSK 3**.
    3. Không có câu `≥ HSK 3` đúng, nhưng có **≥ 1 câu HSK 2** làm đúng → **HSK 2**.
    4. Các trường hợp còn lại → **HSK 1**.
  - Câu 10 luôn **cùng cấp** với câu 9 để so sánh trực tiếp hai dạng Viết trên cùng độ khó.
- **Ba lớp chấm câu tự luận `dich_cau` (câu 4–9), theo thứ tự rẻ → đắt:**
  1. **Lớp 1 — biến thể đã duyệt**: so khớp với `cau_hoi_lua_chon.vai_tro = 'chap_nhan'` của câu (bỏ dấu câu, không phân biệt hoa thường, chấp nhận gõ thiếu dấu, phủ ≥ 80% token). Khớp thì **kết luận ngay**, không gọi AI → tốn 0 đồng, tất định.
  2. **Lớp 2 — AI chấm nhị phân 2 lần độc lập**: mỗi lần AI chỉ trả `{"hieu": true|false}` sau khi so câu trả lời với **nghĩa chuẩn**, không chấm thang điểm, không biết cấp HSK của câu. `cau_hoi.tu_bat_buoc` chỉ được đưa vào làm **gợi ý tham khảo** (AI được phép diễn đạt bằng từ khác), tuyệt đối không bắt buộc đủ từng chữ — nếu không, câu diễn đạt lại đúng nghĩa sẽ bị chấm oan. Prompt có 4 ví dụ mẫu (2 đạt, 2 không đạt) để chặn cả hai kiểu sai: đòi đúng từng từ và chấm lỏng. Hai lần bất đồng thì gọi **lần 3** lấy đa số. Nhờ vậy AI không thể "chấm lỏng dần" hay tự quyết định trình độ.
  3. **Lớp 3 — lưới từ khoá**: chỉ áp dụng với câu **có `tu_bat_buoc` do người soạn đề đặt**. AI nói "hiểu" nhưng câu trả lời **không trúng từ khoá cốt lõi nào** → hạ xuống "chưa hiểu". Câu chưa có từ khoá thì **không hạ điểm**, vì danh sách suy từ nghĩa chuẩn không đủ tin cậy. AI hỏng/không có mạng → dùng luôn lưới từ khoá (đạt ≥ một nửa số từ khoá) để bài khảo sát vẫn chạy được.
  - Câu 1–3 và câu 10 **chấm hoàn toàn bằng máy** — đây là 4 điểm neo tất định: nếu AI chấm lệch, so 4 câu neo này là phát hiện được ngay.
- **Quy tắc xếp cấp đề xuất từ 10 câu (luật cố định, AI không tham gia):**
  - **HSK 4** nếu hiểu **≥ 2 câu cấp HSK 4** và hiểu **≥ 3 câu từ HSK 3 trở lên**.
  - **HSK 3** nếu hiểu **≥ 3 câu từ HSK 3 trở lên**.
  - **HSK 2** nếu hiểu **≥ 3 câu từ HSK 2 trở lên**.
  - Còn lại → **HSK 1**.
  - "Hiểu" = `da_tra_loi` và chấm đúng; `bo_qua` không tính là hiểu; `loi_ky_thuat` bị loại hoàn toàn (lỗi hệ thống không phạt học viên).
- **Kỹ năng yếu (luật cố định, AI không tham gia)** — `adaptive_rules.weak_skills_by_level()`:
  - Kỹ năng yếu = kỹ năng có **cấp cao nhất làm đúng thấp hơn cấp được xếp** (vd xếp HSK 3, Nghe chỉ đúng tới HSK 2 → Nghe yếu). Bỏ qua hết hoặc sai hết một kỹ năng = đạt 0.
  - Không dùng "có câu sai" làm tiêu chí: bậc thang cố ý đẩy học viên tới cấp bắt đầu sai nên kỹ năng nào cũng có câu sai.
  - Kỹ năng chỉ có câu `loi_ky_thuat` không có dữ liệu, không bị coi là yếu.
  - Kỹ năng yếu luôn có nhận định loại `diem_yeu` (đổi nhãn nhận định AI đã viết, hoặc thêm câu máy viết) và được ưu tiên khi chọn bài nên học.
  - Bài ôn cho kỹ năng yếu lấy ở **cấp kỹ năng đó làm đúng được** (`skill_reached_levels`, tối thiểu HSK 1), không lấy cấp chung — vd xếp HSK 4 nhưng sai cả câu Nghe HSK 2 và HSK 1 thì bài Nghe ưu tiên là HSK 1. Áp dụng cho cả `goi_y_lo_trinh` và bài ưu tiên trên Trang chủ.
  - Trang chủ dùng **cùng luật** này: câu khảo sát làm sai chỉ thành "Tín hiệu cần bù" khi thuộc kỹ năng yếu (câu sai ở cấp trên trần là thiết kế của bậc thang). Ô kỹ năng yếu hiện *"Cần ưu tiên bù"* ngay cả khi chưa đủ câu luyện tập; luyện đủ thì nhãn tính theo tỷ lệ đúng thật.
  - Nếu AI đã viết lời **khen** cho kỹ năng mà luật xếp là yếu, lời đó được thay bằng câu máy viết (không để lời khen dưới nhãn điểm yếu).
- **Không hiển thị nhãn độ chắc chắn.** `ket_qua_dau_vao.ghi_chu_gioi_han` chỉ ghi giới hạn dữ liệu thật (bỏ qua ≥ 3 câu, lỗi kỹ thuật, câu dự phòng).
- **Quy tắc chọn cấp dự phòng khi thiếu học liệu (`AT47`)**:
  - Chỉ rút các câu `trang_thai = 'da_dang'`, `dung_dau_vao = 1`, `cau_cha_id IS NULL`, đúng `ky_nang` và đúng `dang` của vị trí câu, không trùng câu đã dùng trong phiên (`cau_tra_loi`).
  - Nếu thiếu câu ở cấp mục tiêu $L \in \{1,2,3,4\}$, thử lần lượt theo khoảng cách: $L-1$, $L+1$, $L-2$, $L+2$, $L-3$, $L+3$ (chỉ lấy trong miền `1..4`, ưu tiên cấp thấp hơn trước khi cùng khoảng cách).
  - Lưu `cap_tham_do_id = L` trên `cau_tra_loi`; cấp thực tế đọc từ `v_cau_hoi.cap_do_id`. Khi hai giá trị khác nhau, kết quả ghi rõ *"Chưa thăm dò được mức HSK L ở kỹ năng …"*.
  - **Riêng câu 7–8 (Nghe)**: nếu chưa có câu `nghe/dich_cau` kèm tệp audio, hạ xuống câu `doc/dich_cau` cùng dạng (rồi tới `viet/dich_cau`) để **không chặn học viên giữa bài**. Câu dự phòng được tính đúng kỹ năng Đọc của nó; đề hiện hướng dẫn "gõ nghĩa câu" và không có thanh phát audio.
  - Chỉ khi hết cả dạng dự phòng mới dừng bài, báo *"Ngân hàng chưa đủ học liệu đánh giá đầu vào"* và cho phép học viên vào thẳng lộ trình nền tảng mở sẵn (không tự đổi dạng câu, không xuất kết quả đánh giá đầy đủ).

### 1.3. Trải nghiệm làm bài, Xử lý lỗi audio & Nộp bài đầu vào
- Mỗi màn 1 câu (`Câu x/10`), đã qua câu sau thì không quay lại sửa câu trước; không đếm ngược giờ, không có gợi ý, không có Hỏi Xiang.
- **Câu Nghe (7–8) chỉ phát audio**: backend không gửi chữ Hán và Pinyin của câu `nghe` có `tep_audio` (nếu gửi thì thành bài Đọc). Học liệu: 4 câu/cấp HSK 1–4 do `scripts/seed_khao_sat_10_cau.py --apply` tạo, audio đọc bằng giọng tiếng Trung của dự án (edge-tts) lưu ở `uploads/audio/khao_sat/`.
- **Lỗi phát âm thanh ở câu 7–8 (`AT06, AT33, AT44`)**:
  - **Không có đổi câu.** Nút *"Báo lỗi âm thanh"* chỉ hiện khi thẻ audio báo lỗi tải/phát (sự kiện `onError`); audio phát bình thường thì không có nút.
  - Bấm nút (`POST /danh-gia-dau-vao/luot/{id}/bao-loi-am-thanh`, gửi `cau_hoi_id` của câu đang mở): câu đó ghi `trang_thai_thao_tac = 'loi_ky_thuat'`, **không chấm điểm, không tính là kiến thức yếu**, rồi sang câu tiếp theo. Không thay sang câu khác.
  - Chống lạm dụng để né câu khó: backend tự kiểm tra tệp âm thanh. Chỉ nhận khi tệp không có trên máy chủ hoặc rỗng; tệp vẫn bình thường thì từ chối, kể cả khi gọi API trực tiếp. Khi đó học viên trả lời hoặc bấm Bỏ qua.
  - Mỗi báo lỗi được nhận cũng ghi một `bao_loi` (`loai = 'noi_dung'`, "Âm thanh lỗi") để Giảng viên sửa tệp.
  - Bảng `lich_su_thay_cau` vẫn giữ trong CSDL (dữ liệu cũ) nhưng không còn được ghi.
- **Điều kiện nộp bài đầu vào (`AT03, AT04, AT44`)**:
  - Chỉ được nộp khi cả 10 vị trí đều có `trang_thai_thao_tac IN ('da_tra_loi', 'bo_qua', 'loi_ky_thuat')` (không còn câu `chua_thao_tac`).
- **Chấm điểm & Phân tích AI**:
  - Câu 1–3 (`dien_chu`) và Câu 10 (`sap_xep`, chấp nhận nhiều trật tự trong `phuong_an.vai_tro = 'dap_an_chap_nhan'`) do **backend chấm ngay**, tất định, là 4 điểm neo kiểm tra AI.
  - Câu 4–9 (`dich_cau`) chấm **3 lớp** như Mục 1.2. Kết quả lưu vào `ket_qua_cham`: `diem` chỉ nhận **0 hoặc `diem_toi_da`** (phép đo nhị phân "hiểu / chưa hiểu"), còn `nhan_xet` giải thích vì sao; `nguon` = `code` (khớp biến thể / lưới từ khoá) hoặc `ai`. Cờ `can_xem_lai` chỉ dùng nội bộ lúc chấm, **chưa được lưu vào CSDL** (bảng `ket_qua_cham` không có cột này), nên chưa có màn hình cho Giảng viên rà lại.
  - Câu được tính là **Đúng** khi `diem >= nguong_dat`.
  - Trạng thái phân tích lưu tại `ket_qua_dau_vao.trang_thai_phan_tich` (`chua → dang → xong | loi`), có thời hạn xử lý (`60 giây` kể từ `bat_dau_phan_tich_luc`; quá hạn tự coi là `loi` để cho bấm **Thử lại** – `AT35`).
  - Không giữ giao dịch CSDL mở trong lúc gọi OpenAI; khóa chống gọi trùng theo `luot_lam_id`. Khi bấm **Thử lại**, câu 7 nếu đã có `ket_qua_cham.trang_thai = 'hoan_tat'` khớp `phien_ban_luu` thì dùng lại điểm, chỉ chạy lại bước còn thiếu (`AT36`).
  - Backend kiểm tra JSON nhận định của AI: loại bỏ mọi nhận định sai định dạng, dẫn `thu_tu_cau` không nằm trong `1..10`, dẫn câu `loi_ky_thuat` làm lỗi kiến thức (`AT38, AT52`), hoặc **mâu thuẫn với kết quả thật** của chính câu được viện dẫn (*điểm mạnh* nhưng không câu bằng chứng nào đúng; *điểm yếu* nhưng mọi câu bằng chứng đều đúng).
  - **AI không được biết cấp đề xuất:** prompt phân tích tổng hợp không chứa cấp HSK, không chứa từ "đề xuất cấp"; cấm AI nhắc tới cấp. Cấp do `adaptive_rules.propose_starting_level_order()` tính hoàn toàn bằng luật cố định, nên AI không thể xác nhận lại định kiến của hệ thống.
- **Hiển thị kết quả đầu vào (4 phần rõ ràng)**:
  1. Nhận định năng lực theo từng kỹ năng kèm liên kết tới câu bằng chứng (`AT37`).
  2. Điểm bắt đầu đề xuất (`cap_de_xuat_id`) — ghi rõ là *"bằng chứng ban đầu"*, không khẳng định đạt cấp. **Mở khóa theo trình độ đầu vào** (`path_view.py`): trình độ đầu vào HSK L mở HSK 1..L cho cả 4 kỹ năng, khớp thanh cấp trên Trang chủ (K3). Cấp kỹ năng nào học viên đã từng làm bài thì luôn giữ mở. Kỹ năng còn yếu mở tiếp bằng bài Bắt đầu cấp; thăng trình độ chung (Thi thử đạt chuẩn hoặc vượt cấp đủ 4 kỹ năng) mở trọn HSK 1..cấp mới cho cả 4 kỹ năng.
  3. Bài ôn cụ thể nên học (lưu trong `goi_y_lo_trinh`) và nút mở thẳng; nếu cấp đề xuất của kỹ năng tương ứng đang khóa thì hiện nút *"Làm bài Bắt đầu cấp HSK X (kỹ năng …)"* dẫn đúng vào kiểm tra mở cấp của kỹ năng đó.
  4. Danh sách các cấp hiện đã mở sẵn theo từng kỹ năng.
  - Phân tích xong, hệ thống **vào thẳng Trang chủ** (`/hoc-vien`): ở đó đã có trình độ, cấp mở theo kỹ năng, bài hôm nay và 3 nhận định AI. Màn hình kết quả đầy đủ (`/danh-gia-dau-vao/ket-qua/:luotId`) mở từ link *"Biên bản đánh giá gốc"* trên Trang chủ hoặc từ trang Ôn luyện.
  - Cuối màn kết quả đầy đủ có mục tùy chọn (bỏ qua được): *"Bạn muốn ôn để thi HSK mấy?"* → lưu vào `nguoi_dung.ks_cap_muc_tieu_id`.

---

## 2. Hồ sơ năng lực & "Bài phù hợp với bạn hôm nay"

### 2.1. Dữ liệu đầu vào của Hồ sơ năng lực
- Tính từ câu trả lời của chính học viên trên các lượt đã nộp (`luot_lam.trang_thai = 'da_nop'`): Ôn luyện, Ôn Sổ tay, Kiểm tra vượt / Bắt đầu cấp và Thi thử. Gom theo ma trận **`ky_nang × nhom_kien_thuc_id`**:
  - **Bằng chứng năng lực** chỉ gồm câu đã trả lời và có kết quả chấm hoàn tất, hoặc câu học viên chủ động bấm Bỏ qua. **Loại trừ hoàn toàn**: câu `loi_ky_thuat`, câu chưa chấm xong (`AT38`), câu không thao tác (`chua_thao_tac`, ví dụ câu trống khi Thi thử hết giờ: vẫn 0 điểm trong bài thi nhưng không phải bằng chứng kỹ năng yếu) và câu của bài Đánh giá đầu vào (bài này chỉ là điểm xuất phát, hiện riêng ở mục "Tín hiệu cần bù ban đầu").
  - Trước khi tính, các lượt Thi thử đã hết giờ được chốt nộp, để hai lần tải trang liên tiếp luôn ra cùng kết quả.
  - Một câu trả lời được phân loại là:
    - **Tự làm đúng** (theo cách Khan Academy: được hỗ trợ trước khi trả lời thì không tính, xem lời giải sau khi trả lời thì vẫn tính): `diem >= nguong_dung` VÀ `muc_goi_y = 0` VÀ trong ngày, **trước** `xac_nhan_luc`, câu gốc đó chưa được xem lời giải (`xem_loi_giai_luc`) hay được Xiang trả lời. Ôn Sổ tay dùng cùng quy tắc cho cả nâng củng cố lẫn hồi năng lượng (`notebook_service._assisted_sql`).
    - **Làm đúng nhờ hỗ trợ**: `diem >= nguong_dung` nhưng có `muc_goi_y IN (1, 2)` hoặc có Hỏi Xiang trước `xac_nhan_luc`.
    - **Làm sai**: `trang_thai_thao_tac = 'da_tra_loi'` và `diem < nguong_dung`, hoặc câu chủ động Bỏ qua *(trong đó `nguong_dung = cau_hoi.nguong_dat` với `viet_mo`/`dich_cau`, mặc định **6** trên thang 10 khi câu chưa đặt ngưỡng, giống Đánh giá đầu vào và Thi thử; `= 1` với các dạng còn lại)*.
- **Thanh 4 kỹ năng trên Trang chủ**: tỷ lệ = số câu **Tự làm đúng** / số câu bằng chứng của kỹ năng (cùng thước đo với Điểm mạnh / Điểm yếu; câu đúng nhờ hỗ trợ hiện riêng, không tính là đúng). Kỹ năng có **dưới 5 câu** bằng chứng hiện "Chưa đủ dữ liệu", không hiện % và nhãn. Tổng số câu đã phân tích bằng đúng tổng các thanh.
- **Nhận định AI từ bài đầu vào** luôn ghi nguồn và ngày phân tích. Kỹ năng nào đã đủ 5 câu bằng chứng thì ẩn nhận định đầu vào của kỹ năng đó; nhận định chung (không gắn kỹ năng) ẩn khi có ít nhất một kỹ năng đủ dữ liệu.

### 2.2. Ngưỡng định lượng & Thứ tự 5 mức ưu tiên chọn bài (Hàm thuần)
Hàm `select_today_lesson(profile, target_level, candidate_lessons)` là **hàm thuần (pure function)** không truy cập CSDL, không gọi AI, chỉ xét trên danh sách bài ôn (`bo_de.loai = 'bai'`) **đã xuất bản (`da_dang`) và đang mở (không khóa)** với học viên (`AT53`):

1. **Ưu tiên 1 — Kiến thức nền còn thiếu**: Nhóm kiến thức ở cấp thấp hơn hoặc bằng mục tiêu (`ks_cap_muc_tieu_id`), nằm trong bài chưa đạt (`chua_dat`) hoặc có từ **≥ 2 câu sai / bỏ qua** trở lên và tỷ lệ tự làm đúng `< 50%`. *(Một câu sai đơn lẻ không bao giờ kết luận yếu nhóm kiến thức – `AT39`).*
   - **Cấp của nhóm** = cấp thấp nhất trong các câu học viên **làm sai / bỏ qua** của nhóm (chỗ hổng nền thật), không phải cấp thấp nhất của mọi câu trong nhóm.
   - **Mục tiêu dùng để lọc có sàn là cấp đã đánh giá**: mục tiêu hiệu lực = `max(ks_cap_muc_tieu_id, cấp đề xuất khảo sát)`; chưa đặt mục tiêu thì dùng cấp đề xuất.
2. **Ưu tiên 2 — Lỗi sai lặp lại**: Nhóm kiến thức có **≥ 2 lần làm sai** trong lịch sử gần đây và tỷ lệ tự làm đúng trên tối thiểu 3 câu gần nhất của nhóm đó `< 60%` (chưa được khắc phục – `AT50`).
3. **Ưu tiên 3 — Làm đúng nhưng cần nhiều gợi ý**: Nhóm kiến thức có tỷ lệ đúng `≥ 60%` nhưng có **≥ 2 câu** (hoặc `≥ 50%` số câu làm đúng trong nhóm) thuộc diện *Làm đúng nhờ hỗ trợ*.
4. **Ưu tiên 4 — Nội dung cần ôn lại**: Bài đã đạt (`da_xong`) có câu đến hạn trong Sổ tay hoặc lần hoàn thành gần nhất cách hiện tại **≥ 7 ngày**.
5. **Ưu tiên 5 — Nội dung mới trong phạm vi đã mở**: Bài `chua_hoc` hoặc `dang_lam` gần mục tiêu HSK của học viên nhất theo thứ tự lộ trình chuẩn.

- **Quy tắc khớp bài & phá hòa (Tie-break)**:
  - Trong một mức ưu tiên, chấm điểm khớp bài theo số lượng câu trong bài thuộc `nhom_kien_thuc_id` + `ky_nang` cần ưu tiên; nếu bằng nhau thì ưu tiên: (a) bài đang làm dở (`dang_lam`) → (b) bài chưa đạt (`chua_dat`) → (c) cấp độ gần `ks_cap_muc_tieu_id` nhất (nhưng không vượt quá cấp đã mở) → (d) thứ tự thửa và vị trí bài nhỏ hơn.
  - Nếu học viên chưa chọn mục tiêu hoặc chưa có dữ liệu làm bài: rơi vào Ưu tiên 5 và kèm ghi chú rõ *"Chưa có nhiều dữ liệu làm bài / mục tiêu HSK, hệ thống đề xuất bài mở đầu phù hợp"* (`AT40`).
  - Mẫu câu lý do chỉ hiển thị những con số đếm thật từ dữ liệu của học viên; trường dữ liệu nào trống thì ẩn vế câu đó (`AT49`).

---

## 3. Gợi ý 2 mức, Hỏi Xiang và Chấm chữa câu Viết/Dịch

### 3.1. Phạm vi cho phép hỗ trợ & Lật thẻ từ sau khi chấm
- **Trước khi bấm `Kiểm tra` câu**: Chỉ mở **Gợi ý 2 mức** (`Gợi ý 1/2`, `Gợi ý 2/2`) trên bài Ôn luyện thường (`bo_de.loai = 'bai'`); khóa lật thẻ từ và chưa mở Hỏi Xiang để tránh lộ đáp án.
- **Sau khi bấm `Kiểm tra` câu (đã có kết quả chấm)**: Mở khóa **Hỏi Xiang** theo ngữ cảnh câu vừa làm và mở hiệu ứng **lật thẻ từ 3D** ngay trên câu đó để xem Chữ Hán, Pinyin, Nghĩa và Câu ví dụ song ngữ (không còn màn hình Thẻ từ rời ở đầu bài). Khi học viên bấm **Làm lại bài chưa đạt (`lam_lai`)**, hệ thống tự động ẩn Pinyin hỗ trợ và hiển thị câu ngữ cảnh chữ Hán thực tế để chống học vẹt đáp án.
- **Tắt hoàn toàn Gợi ý & Hỏi Xiang khi đang làm bài**: Đánh giá đầu vào (`danh_gia_dau_vao`), Thi thử (`de_thi`), Kiểm tra cuối thửa (`cuoi_thua`) và các bài Kiểm tra vượt (`vuot_thua`, `bat_dau_cap`, `vuot_chang`). Ở các bài này chỉ được xem giải thích và Hỏi Xiang **sau khi đã nộp bài** (`AT23`).

### 3.2. Bảo mật đáp án & Ghi nhận hỗ trợ
- Trước khi câu được xác nhận (hoặc nộp lượt): API **tuyệt đối không gửi** `dap_an_id`, `dap_an_chap_nhan`, `giai_thich`, `dich_nghia`, `loi_nghe`, cũng không gửi trước nội dung gợi ý xuống trình duyệt.
- Học viên bấm mở gợi ý lần 1 → gọi API mở mức 1 (tăng `cau_tra_loi.muc_goi_y = GREATEST(muc_goi_y, 1)` và trả `goi_y`); sau khi đã mở mức 1 mới được bấm mở mức 2 (`muc_goi_y = 2`, trả `goi_y_2`). Nếu câu chưa có gợi ý do Giảng viên soạn thì trả gợi ý chiến lược an toàn theo dạng câu/kỹ năng (hoặc AI sinh có hậu kiểm không chứa chuỗi đáp án đúng).
- **Hỏi Xiang chỉ mở SAU khi chấm (`AT15`, `AT23`)**:
  - Bài ôn thường và lượt ôn Sổ tay: chỉ hỏi được câu **đã bấm Kiểm tra**; câu chủ động bỏ qua không mở Hỏi Xiang. Thi thử, Kiểm tra cuối thửa, Kiểm tra vượt: chỉ hỏi được **sau khi nộp cả bài**. Gọi API sớm hơn bị từ chối mã `409`, Backend không gọi AI nên không thể lộ đáp án (`question_context.build_context()`).
  - Prompt sư phạm buộc Xiang giải thích nguyên nhân đúng/sai, không chỉ đọc đáp án. Ngữ cảnh gửi AI gọi phương án theo **đúng thứ tự và nhãn học viên thấy** (đã xáo trộn theo `seed_xao`: số 1, 2, 3… ở Ôn luyện/Sổ tay/Kiểm tra vượt; chữ A, B, C… ở Thi thử – `grading.displayed_choice_labels`). Giới hạn: 20 câu hỏi/phút/học viên, cách nhau ≥ 2 giây; Sổ tay và Kiểm tra vượt tối đa 60 lượt/ngày.
  - Lượt ôn Sổ tay: backend cũng chặn Hỏi Xiang ở câu đã bỏ qua (`review_context`). Câu gốc đã được Xiang trả lời trong ngày thì làm đúng lại trong ngày đó **không** được nâng củng cố (giống quy tắc vừa xem lời giải).
  - Lưu cuộc hỏi đáp vào `hoi_thoai (cau_tra_loi_id)` và `tin_nhan` (`conversation_store.save_exchange()`); đóng giao dịch đọc CSDL trước khi gọi mạng tới AI.
  - **Quy tắc 1 cuộc trò chuyện duy nhất mỗi câu**: Mỗi `cau_tra_loi_id` chỉ có tối đa một dòng `hoi_thoai` (`uq_hoi_thoai_ctl`) xuyên suốt cả trước và sau khi bấm Kiểm tra; mọi tin nhắn mới đều nối tiếp vào cuộc hội thoại hiện có, không bao giờ xóa để tạo cuộc hội thoại mới.
- Mở gợi ý hoặc Hỏi Xiang **không trừ điểm câu đó và không đổi công thức cộng KN** (`AT16`).
- Sau khi chấm câu: khi học viên xem lời giải chi tiết, ghi nhận `xem_loi_giai_luc = NOW()` mà **không sửa đổi `muc_goi_y`** đã chốt trước lúc xác nhận (`AT45`).

### 3.3. Chấm & chữa câu Dịch / Viết theo mô hình hướng dẫn (Tham khảo WriteMate AI)
- Với câu `dich_cau` và `viet_mo`: AI chấm dựa trên đề bài, `tu_bat_buoc` (nếu có) và `tieu_chi_mo_ta`, lưu vào `ket_qua_cham` đủ 4 trường: `diem`, `nhan_xet` (đánh giá mức đạt ý), `cau_sua` (câu viết lại tự nhiên bám ý của học viên) và `ly_do_sua` (chỉ rõ điểm ngữ pháp/từ vựng cần sửa).
- **AI tắt hoặc lỗi**: backend chỉ tự kết luận khi chắc chắn (khớp nguyên văn đáp án mẫu → điểm tối đa; câu `viet_mo` thiếu `tu_bat_buoc` → dưới ngưỡng đạt). Các trường hợp còn lại ghi `ket_qua_cham.trang_thai = 'loi'` (chờ chấm), **không đoán điểm**:
  - Ôn luyện: câu chờ chấm không tính sai, không trừ năng lượng, không vào Sổ tay; bài chưa Đạt cho tới khi Giảng viên chấm ở trang *Chấm bài Viết* (tab "AI chấm lỗi"), khi đó quyền lợi được đối soát như phúc khảo.
  - Thi thử: câu chờ chấm tạm tính 0 điểm và kết quả hiện "Đang chờ chấm"; điểm và trình độ tự tính lại sau khi Giảng viên chấm.

---

## 4. Sổ tay câu sai, Mở khóa nội dung, Thi thử, Chuỗi ngày & KN, Soạn đề AI

1. **Sổ tay câu sai (Mục 5)**:
   - Câu làm sai ở bài Ôn luyện / Kiểm tra cuối thửa tự động vào `so_tay` (`trang_thai = 'can_on'`). Ở bài ôn, câu `bo_qua` không vào Sổ tay (không tính là sai kiến thức) nhưng **vẫn trừ 1 năng lượng** như câu sai; câu `loi_ky_thuat` không tính. Ở Kiểm tra vượt, câu sai **hoặc bỏ trống** đều vào Sổ tay. Câu sai Thi thử không vào Sổ tay (xem lại trong Lịch sử thi).
   - Danh sách Sổ tay **không hiện đáp án/dịch nghĩa** của câu chưa củng cố (chỉ hiện khi `da_cung_co`), để học viên không chép đáp án rồi ôn "đạt" giả lấy năng lượng và trạng thái củng cố; đáp án xem được sau khi Kiểm tra từng câu trong lượt ôn.
   - Sắp xếp lượt ôn Sổ tay (tối đa 10 câu): ưu tiên câu đến hạn (`han_on <= CURDATE()`), câu thuộc **nhóm kiến thức có lỗi lặp lại**, rồi đến câu sai nhiều lần.
   - Quy tắc củng cố: `can_on` → (**tự làm đúng**, mục 2.1) → `cho_on_lai` (`han_on = CURDATE() + 1 DAY`) → (tự làm đúng khi đến hạn) → `da_cung_co` (`+1 KN` lần đầu). Nếu làm đúng nhờ hỗ trợ (lời giải hoặc Xiang trong ngày trước khi trả lời, hoặc gợi ý) thì giữ trạng thái để ôn tiếp lần sau. Sau khi làm đúng câu cũ, gợi ý thêm 1 câu tương tự cùng `nhom_kien_thuc_id` + `cap_do_id` nếu ngân hàng có sẵn.
2. **Mở khóa 3 tầng (Mục 6)**:
   - **Ô kế trong thửa**: mở khi đạt ô trước (đúng hết các câu của bài).
   - **Thửa kế trong cấp**: mở khi đạt `Kiểm tra cuối thửa` (đúng hết các câu trong 1 lượt) hoặc đạt bài `Vượt thửa` tới thửa đó (`Vượt thửa` đánh dấu các thửa trước trong cùng cấp là `"Đã vượt"`).
   - **Cấp kế theo từng kỹ năng**: mở khi xong các thửa của cấp và đạt `Vượt chặng` (15/15), hoặc đạt `Bắt đầu cấp` (10/10 câu cấp liền dưới). **Mỗi bài Kiểm tra vượt thửa / Bắt đầu cấp / Vượt chặng chỉ làm 1 lượt/ngày** (cho mỗi thửa, hoặc mỗi cấp × kỹ năng), tính cả lượt đã thoát giữa chừng, giống Course Challenge của Khan Academy không cho làm lại ngay; lượt đang dở vẫn làm tiếp được (`level_test_service.ONE_TRY_MSG`). **Đạt `Bắt đầu cấp` chỉ mở cấp đó của kỹ năng tương ứng; vẫn cho ôn cấp dưới nhưng không đánh dấu các bài/thửa cấp dưới là `"Đã vượt"`.**
   - Mọi luồng Ôn luyện và Thi thử đều bắt buộc đăng nhập tài khoản Học viên (để xác định trình độ đầu vào trước); các đường dẫn công khai cũ `/api/cong-khai/on-luyen/...` đều bị từ chối `401 Unauthorized` (`AT13`).
3. **Thi thử (Mục 7)**:
   - Học viên **không chọn đề và không chọn cấp**: hệ thống rút đề theo **trình độ HSK hiện tại** của học viên; ẩn danh sách đề và chặn các đường API chọn đề theo ID cũ (`AT17, AT42`). Cấu trúc đề chuẩn HSK 3.0: HSK 1 = 40 câu/40 phút/200 điểm (đạt 120); HSK 2 = 60 câu/60 phút/300 điểm; HSK 3, HSK 4 = 70 câu/85 phút/300 điểm (HSK 2–4 đạt 180).
   - Khóa phần một chiều Nghe → Đọc → Viết (cả giao diện lẫn `attempt_service.save_answer/advance_section`); băng Nghe 1.0x không tua; rời màn hình/chuyển tab đủ 3 lần thì tự thu bài (đếm ở trình duyệt). Tải lại trang (F5) hoặc đóng tab **không** tính là vi phạm (bỏ qua lần ẩn trang ngay sau `beforeunload`/`pagehide`); đồng hồ máy chủ vẫn chạy. Bài bị thu do vi phạm ghi `luot_lam.ly_do_nop = 'vi_pham'` (script `backend/scripts/2026_11_29_ly_do_nop_vi_pham.sql`), trang kết quả hiện rõ lý do.
   - **Thăng trình độ**: đạt điểm chuẩn Thi thử của cấp hiện tại, hoặc mở khóa đủ 4/4 kỹ năng lên cấp kế, thì trình độ chung tăng 1 cấp (`path_view._compute_proficiency_state()`).
   - Nếu học viên đang có phiên `de_thi` trạng thái `dang_lam` còn thời gian ở cấp đó: trả lại đúng phiên đang làm (F5 hoặc bấm bắt đầu lại không đổi đề, không đặt lại giờ – `AT18`).
   - Nếu chưa có phiên đang làm: chọn ngẫu nhiên 1 đề hợp lệ (`da_dang`, có `thoi_luong_phut > 0`, đủ câu tính điểm và đủ audio), ưu tiên đề chưa từng nộp (`da_nop`); nếu đã làm hết các đề của cấp thì chọn ngẫu nhiên trong toàn bộ đề hợp lệ của cấp đó; không có đề thì báo *"Chưa có đề phù hợp"*.
   - **Nộp tay**: chặn khi còn câu tính điểm chưa trả lời và trả danh sách số thứ tự câu còn trống (`AT19`); đủ câu thì hiện hộp thoại xác nhận trước khi nộp.
   - **Hết giờ**: tự động nộp ngay phần đã làm, không hiện hộp xác nhận (`AT20, AT41`). Nếu phiên quá hạn từ trước được chốt muộn thì `nop_luc = LEAST(NOW(), bat_dau_luc + INTERVAL thoi_luong_phut MINUTE)`. Khóa dòng `FOR UPDATE` để bấm nộp tay trùng lúc hết giờ chỉ ghi nhận duy nhất 1 kết quả (`AT21`).
   - **Phím tắt**: Mũi tên `Trái / Phải` chuyển câu trong phạm vi phần thi cho phép (theo cấu trúc HSK máy tính: trong khi đang phát phần Nghe hoặc đã qua phần Nghe sang Đọc/Viết thì không dùng phím mũi tên quay ngược về phần đã khóa điều hướng – `AT43`); phím `1–6` hoặc `A–F` chọn phương án; không bắt phím khi con trỏ đang ở `INPUT` / `TEXTAREA` (`AT22`); không có phím tắt nộp bài.
4. **Chuỗi ngày học & Điểm KN (Mục 8)**:
   - Múi giờ chuẩn của toàn bộ kết nối CSDL: `Asia/Ho_Chi_Minh` (`+07:00`).
   - Tăng chuỗi tối đa 1 lần/ngày khi hoàn thành (`da_nop`) ít nhất một hoạt động có **ít nhất 1 câu `da_tra_loi`**: bài Ôn luyện (`bai`, `cuoi_thua`), bài Kiểm tra vượt / Đánh giá đầu vào, lượt Sổ tay, hoặc bài Thi thử (`AT26, AT27`).
   - **Giữ nguyên công thức KN hiện hành** và trả kèm `(kn_nhan, ly_do_kn, tong_kn)` từ backend sau mỗi lượt (`AT28`):
     - Đạt bài ôn thường (`kn_bai`): **+10 KN** (lần đầu mỗi `bo_de_goc_id`).
     - Đạt kiểm tra cuối thửa (`kn_cuoi_thua`): **+20 KN** (lần đầu mỗi `bo_de_goc_id`).
     - Đạt vượt thửa (`kn_vuot_thua`): **+20 KN** (lần đầu mỗi thửa đích `bo_de_goc_id`).
     - Đạt bắt đầu cấp (`kn_bat_dau_cap`): **+20 KN** (lần đầu mỗi `cap_do_id × ky_nang`).
     - Đạt vượt chặng (`kn_vuot_chang`): **+20 KN** (lần đầu mỗi `cap_do_id × ky_nang`).
     - Củng cố câu Sổ tay (`kn_cung_co`): **+1 KN** (lần đầu mỗi `cau_hoi_goc_id`).
   - **Bình năng lượng mở rộng theo Trình độ HSK (`5 → 6 → 8 → 10`)**:
     - Trần năng lượng tối đa theo cấp HSK chính thức: **HSK 1 = 5**, **HSK 2 = 6**, **HSK 3 = 8**, **HSK 4 = 10**; tự động mở rộng khi thăng cấp (`thang_cap_nl`) và hồi đầy bình **một lần mỗi ngày**, ở lần đầu mở ứng dụng trong ngày khi chưa bị trừ năng lượng (`hoi_ngay`). Mọi phần thưởng năng lượng chỉ cộng khi bình chưa đầy.
     - Hồi năng lượng trong ngày (đối soát cân bằng qua `v_doi_soat_nang_luong`): Nhiệm vụ ngày (`+1/nhiệm vụ`; nhiệm vụ "Hoàn thành 1 lượt Thi thử" chỉ tính lượt nộp tay hoặc hết giờ, **không tính lượt bị thu vì rời màn hình 3 lần** `vi_pham`), hoàn thành 1 lượt Ôn Sổ tay đạt **≥ 80% câu tự làm đúng** (cùng quy tắc mục 2.1 – `notebook_service.self_correct_count`; `hoi_so_tay`: `+1/lượt` khi bình chưa đầy, **tối đa 3 lần mỗi ngày** — `RECOVERY_DAILY_LIMIT` trong `notebook_service.py`, chống ôn lặp lại cùng câu để cày năng lượng), và vượt Kiểm tra cuối thửa 10/10 (`thuong_cuoi_thua`: `+1`).
5. **Giảng viên soạn câu hỏi với AI (Mục 9)**:
   - Giảng viên nhập cấp, kỹ năng, chủ đề/nhóm kiến thức, dạng câu, số lượng → AI sinh bản nháp gắn `nguon_noi_dung = 'soan_voi_ai'`, `trang_thai = 'nhap'` (cho phép lưu nháp để sửa dần, không bao giờ tự xuất bản – `AT24`).
   - Khi bấm **Duyệt & Xuất bản (`publish_question`)**: kiểm tra đầy đủ thành phần bắt buộc theo dạng câu, ghi `nguoi_duyet_id` và `duyet_luc = NOW()`.
   - Với câu Nghe dùng độc lập (bật `dung_on_luyen = 1` hoặc `dung_dau_vao = 1`): bắt buộc có `tep_audio` tồn tại thật trên máy chủ và `da_kiem_tra_audio = 1`. Khi bấm Đăng, giao diện hỏi Giảng viên **xác nhận đã nghe kiểm tra tệp âm thanh**; có xác nhận thì backend bật cờ rồi mới đăng, không xác nhận hoặc thiếu tệp thì từ chối (422). Duyệt câu/phần do AI soạn được tính là đã nghe kiểm tra. **Mỗi khi `tep_audio` bị thay đổi hoặc xóa trắng, backend tự động đặt lại `da_kiem_tra_audio = 0`.**
   - Câu hỏi đã đăng/đã có người làm khi chỉnh sửa luôn tạo phiên bản mới (`phien_ban + 1`), giữ nguyên lịch sử các lượt làm cũ (`AT25`).
   - **Bài ôn, đề thi đã đăng tự dùng phiên bản mới** (`grading.load_set_items(..., resolve=True)`): lượt **mới** lấy bản đang đăng mới nhất của từng câu gốc (sửa câu sai là có hiệu lực ngay, không phải đăng lại bài/đề); câu bị **ẩn hẳn** (không còn bản đang đăng) thì không xuất hiện ở lượt mới. Lượt **đã bắt đầu** giữ đúng phiên bản đã gắn vào câu trả lời lúc bắt đầu, nên lượt đang làm dở và lịch sử, điểm cũ không đổi. Kiểm tra vượt cũng rút từ bản đang đăng.

## 5. Phúc khảo câu Viết & Báo lỗi nội dung
- Sau khi câu đã chấm (bài ôn) hoặc bài đã nộp (thi thử), Học viên bấm **"Báo lỗi / Xin phúc khảo"**:
  - **Xin phúc khảo điểm bài Viết** (chỉ câu `viet_mo` / `dich_cau` đã có kết quả chấm): ghi `bao_loi.loai = 'cham_sai'` kèm `lan_bi_bao` (lần chấm bị phản ánh). Đổ về trang *Chấm bài Viết* của Giảng viên.
  - **Báo lỗi nội dung** (đề sai, đáp án sai, âm thanh, hình…): ghi `bao_loi.loai = 'noi_dung'`. Đổ về trang *Báo lỗi nội dung*.
  - Mỗi câu trả lời chỉ có 1 phản ánh đang mở (`uq_bao_loi_dang_mo`).
- Giảng viên **Nhận xử lý** (khóa dòng, tránh 2 người cùng xử lý) rồi **Kết luận**: phúc khảo `giu_nguyen` / `sua_diem` (thêm dòng `ket_qua_cham` lần mới, giữ bản AI cũ); báo lỗi `da_sua` / `khong_phai_loi`.
- Báo lỗi kết luận `da_sua` mà lỗi đó làm học viên bị chấm sai (đề/đáp án/âm thanh), Giảng viên tick **"Tính đúng cho học viên"** (`tinh_dung = true`): thêm lần chấm mới của Giảng viên với điểm tối đa và đối soát quyền lợi như phúc khảo (hoàn năng lượng, gỡ Sổ tay, cộng KN nếu cả bài đạt). Chỉ áp dụng cho câu trả lời của người báo lỗi.
- Câu thuộc bài ôn được nâng lên Đạt: tự hoàn lại năng lượng đã trừ (không vượt trần), gỡ khỏi Sổ tay, cộng bù KN nếu cả bài đạt.
- Học viên xem kết luận và phản hồi tại trang **Cá nhân** (mục *Báo lỗi và phúc khảo đã gửi*).

## 6. Bảo mật tài khoản & phiên đăng nhập
- Mật khẩu băm PBKDF2-SHA256 600.000 vòng, muối 16 byte; đăng nhập sai quá 5 lần/15 phút theo email (20 lần theo IP) bị chặn `429`.
- JWT chứa `sub` (mã người dùng) và `pv` (`phien_ban_phien`). Khóa tài khoản, đổi vai trò, đổi hoặc đặt lại mật khẩu đều tăng `phien_ban_phien` nên token cũ bị từ chối `401` ngay ở yêu cầu kế tiếp; đổi mật khẩu cấp token mới cho thiết bị đang dùng.
- Phiên bị thu hồi vẫn trả `401` nhưng kèm lý do cụ thể ("Tài khoản của bạn đã bị khóa…" hoặc "Phiên đăng nhập đã kết thúc vì tài khoản vừa được thay đổi…"); giao diện đăng xuất và hiện lý do này một lần ở trang Đăng nhập.

## 7. Quản trị tài khoản
- **Khóa tài khoản** và **đổi vai trò** bắt buộc nhập lý do (ít nhất 3 ký tự) để ghi `nhat_ky_quan_tri`; mở khóa thì lý do tùy chọn.
- Khi khóa một Giảng viên hoặc đổi Giảng viên sang Học viên, mọi báo lỗi / phúc khảo người đó đã "Nhận xử lý" nhưng chưa kết luận được **trả lại** (xóa người nhận) để Giảng viên khác nhận tiếp; thông báo thao tác ghi rõ số việc đã trả lại.
