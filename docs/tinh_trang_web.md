# Tình trạng web — luồng Học viên

Ngày kiểm tra: 29/11/2026 · Nhánh `develop` (1f6c021) · Chỉ kiểm tra, không sửa mã.
Tài khoản: `hv.thu@xianglingo.test` (trong `backend/.env.test-accounts`), HSK 3, đã làm đánh giá đầu vào.
Cách kiểm tra: chạy backend (8000) + frontend (5173), thao tác trên trình duyệt; lỗi không tái hiện được bằng tài khoản này thì đối chiếu mã.

Trạng thái: **Đạt** / **Lỗi** / **Chưa thử**. Mức: **Nặng** (chặn học viên hoặc sai dữ liệu) / **Vừa** (sai nghiệp vụ, gây hiểu nhầm) / **Nhẹ** (nội dung, giao diện).

## 1. Các luồng

| # | Luồng | Trạng thái | Mức | Bằng chứng |
|---|---|---|---|---|
| 1 | Đăng nhập học viên | Đạt | – | `/dang-nhap` → vào `/hoc-vien`. |
| 2 | Trang chủ học viên | Lỗi | Vừa | Xem lỗi K3, M1. |
| 3 | Lộ trình ôn (4 kỹ năng) | Đạt | – | `/hoc-vien/on-luyen` hiện Nghe HSK 1, Đọc/Viết/Từ vựng HSK 3, đúng với mức mở khóa từng kỹ năng. |
| 4 | Bản đồ kỹ năng → mở bài dở | Đạt | – | `/hoc-vien/on-luyen/nghe` → Bài 1 "Đang làm dở" → Tiếp tục → `/on-luyen/bai/87`. |
| 5 | Làm bài ôn (Kiểm tra, Gợi ý, Bỏ qua, kết quả) | Lỗi | Nhẹ | Chạy hết được; còn K6a, K6c, M2. |
| 6 | Sổ tay câu sai (danh sách) | Đạt | – | Đếm Đến hạn 2 / Cần ôn 2 / Chờ ôn lại 2, ẩn đáp án câu chưa củng cố. |
| 7 | Ôn Sổ tay (lượt ôn) | Chưa thử | – | Chưa làm lượt ôn. Chỉ đối chiếu mã (K5). |
| 8 | Phòng chờ Thi thử | Đạt | – | `/hoc-vien/thi-thu` hiện quy chế, 70 câu · 85 phút, mốc 180/300. |
| 9 | Làm bài Thi thử | Chưa thử | – | Chưa làm lượt mới (85 phút). |
| 10 | Kết quả Thi thử | Đạt (sau khi sửa K4) | – | `/thi-thu/ket-qua/88` tải được, có chẩn đoán AI. K4 đã sửa. |
| 11 | Lịch sử thi | Đạt | – | `/hoc-vien/lich-su-thi` liệt kê 2 lượt, có nút Xem lại. |
| 12 | Kết quả & Thống kê | Đạt | – | `/hoc-vien/thong-ke`: số lượt, điểm, biểu đồ, dạng câu dưới 60%. |
| 13 | Tài liệu | Lỗi | Nhẹ | Lọc và danh sách 20/20 chạy được. Còn K6e. |
| 14 | Cá nhân (KN, mục tiêu, báo lỗi đã gửi) | Đạt | – | `/hoc-vien/ca-nhan` hiện đủ các mục. Chưa thử bấm Lưu và Đổi mật khẩu. |
| 15 | Cổng Đánh giá đầu vào | Đạt (sau khi sửa K1) | – | Tài khoản này đã xong nên vào `/danh-gia-dau-vao` bị đưa về `/hoc-vien` (đúng). Lỗi K1 thấy qua mã. |
| 16 | Biên bản đánh giá đầu vào | Đạt | – | `/danh-gia-dau-vao/ket-qua/83` hiện từng câu, tiêu chí, nhận xét. |
| 17 | Nhiệm vụ hồi năng lượng | Lỗi | Vừa | Xem K5 (tên nhiệm vụ). |
| 18 | Giao diện điện thoại / thanh thu gọn | Lỗi | Nhẹ | Xem K6f. |
| 19 | Đăng ký, xác minh email, quên mật khẩu | Chưa thử | – | – |
| 20 | Kiểm tra vượt / Bắt đầu cấp | Chưa thử | – | – |
| 21 | Hỏi Xiang, Tra từ, Báo lỗi câu | Chưa thử | – | Chỉ thấy nút. Chưa gửi. |

## 2. Các lỗi đã biết (kiểm tra lại)

| # | Lỗi | Trạng thái | Mức | Bằng chứng |
|---|---|---|---|---|
| K1 | Học viên đã có tiến độ vẫn có thể bị chuyển vào bài đánh giá đầu vào; AI phân tích lỗi thì bị kẹt | **Đã sửa** (29/11/2026, chưa commit) | Nặng | **Cách sửa:** `entry_gate()` không chuyển hướng khi `has_learning_progress()` đúng hoặc khi phân tích ở trạng thái `loi`. Chưa có kết quả đầu vào thì hệ thống mặc định HSK 1 (`path_view.py:61`). Màn hình lỗi phân tích có thêm nút "Vào học trước, phân tích sau". Vào lại `/danh-gia-dau-vao` sẽ chạy lại phân tích. **Kiểm tra:** script gọi `entry_gate` trên CSDL thật, mọi thay đổi giả lập đều hoàn tác (rollback). Kết quả: xong / lỗi + có tiến độ / lỗi không tiến độ / chưa phân tích + có tiến độ → không chuyển hướng; chưa phân tích và chưa có tiến độ → vẫn chuyển về `/danh-gia-dau-vao/lam-bai/83`. 59 test backend đạt. Trên web, tài khoản thử vẫn vào `/hoc-vien` bình thường. **Lỗi gốc:** `entry_gate()` (`backend/app/modules/placement/services/placement_service.py:74`) chỉ dựa vào lượt `danh_gia_dau_vao`. Hàm `has_learning_progress()` (dòng 48) có sẵn nhưng không được gọi ở đâu, nên học viên đã học mà chưa có kết quả `xong` vẫn bị `StudentLayout` chuyển hướng (`frontend/src/layouts/StudentLayout.jsx:43`). Khi AI lỗi, `analyze_placement` ghi `trang_thai_phan_tich='loi'` rồi `raise` (`placement_analyzer.py:983-990`). Cổng tiếp tục chuyển về `/danh-gia-dau-vao/lam-bai/{id}`, trang này lại gọi phân tích. Học viên chỉ có nút Thử lại, không có kết quả dự phòng, nên không vào được hệ thống. |
| K2 | Bài ôn: câu bỏ qua vẫn báo "đã lưu vào Sổ tay" | **Đạt** (đã sửa) | – | Trên web: Bài 1 Nghe, bỏ qua Câu 4. Kết quả "3/5 câu đúng", mục "Câu cần ôn (đã lưu vào Sổ tay)" chỉ có Câu 2. Sổ tay không thêm câu 4 (vẫn Cần ôn 2). Mã: `lesson_service.py:323` loại câu `bo_qua`, `:542` không ghi Sổ tay. Phần còn lại xem K6c. |
| K3 | Trang chủ: thanh cấp HSK ghi "Đã mở khóa" không khớp với mở khóa theo từng kỹ năng | **Đã sửa** (30/11/2026, chưa commit) | Vừa | **Cách sửa:** bỏ `placement_skill_orders`; trình độ đầu vào HSK L mở HSK 1..L cho cả 4 kỹ năng (`path_view.py`), khớp thanh cấp trang chủ. Test `test_logic_fixes_web_roles.py` (K3); toàn bộ `backend/tests` 62 đạt. Chưa kiểm lại trên web. **Lỗi cũ:** Trang chủ cùng lúc ghi "Nghe: HSK 1" và hiện thẻ "HSK 2 ✓ Đã mở khóa". Thực tế Nghe HSK 2 vẫn "Chưa mở" ở `/hoc-vien/on-luyen/nghe`. |
| K4 | Kết quả thi thử: lọc "Câu sai" gồm cả câu chờ chấm | **Đã sửa** (29/11/2026, chưa commit) | Vừa | **Lỗi cũ:** `ExamResultPage.jsx` lọc "Câu sai" bằng `dung !== true` và tính `wrongCount = tổng − câu đúng`, nên gộp cả câu `dung = null` (backend trả `null` khi chưa có điểm, `attempt_service.py:804`). **Cách sửa:** thêm `frontend/src/features/mock_test/utils/review.js` chia 3 trạng thái đúng / sai / chờ chấm (`dung === true / false / null`); bộ lọc "Câu sai", số "Chưa đạt / Câu sai (n)", chú thích "Chưa đạt (n)" và việc bấm số câu trên phiếu đối chiếu (tự chuyển về "Tất cả" khi câu bị ẩn) đều dùng chung quy tắc này. Chú thích thêm "Chờ chấm (n)" (màu vàng, khớp ô `is-pending` của `QuestionNav`) khi có câu chờ chấm. `QuestionNav` và thẻ Chẩn đoán AI (`roadmap_service.py` bỏ qua câu chưa có điểm) đã đúng sẵn. Backend không đổi. **Bằng chứng:** (1) `node --test frontend/src/features/mock_test/utils/review.test.js`: 4/4 đạt, có ca câu `dung = null` không vào "Câu sai". (2) Trên web (`/thi-thu/ket-qua/88`, chặn phản hồi API ngay trong trình duyệt để đặt câu 61–65 thành chờ chấm, không ghi vào DB): tab hiện "Tất cả (70) · Chưa đạt / Câu sai (65) · Câu đạt (0)"; lọc "Câu sai" hiện 65 câu, không có câu 61–65; chú thích "Chưa đạt (65) · Chờ chấm (5)"; bấm ô 61 khi đang lọc "Câu sai" thì chuyển về "Tất cả" và cuộn tới câu 61. Không có lỗi console. |
| K5a | Cần chốt: Hỏi Xiang rồi làm đúng có được hồi năng lượng không | **Cần chốt** | Vừa | Ôn Sổ tay: hỏi Xiang trong ngày thì câu đúng **không** được nâng củng cố (`notebook_service.py:274-298`). Nhưng phép tính hồi năng lượng ≥80% (`:325-328`) chỉ loại câu đã xem lời giải, **không** loại câu có hỏi Xiang, nên câu đó vẫn được tính cho +1 🌱. Hai quy tắc đang khác nhau. |
| K5b | Cần chốt: tên nhiệm vụ "Hoàn thành 1 bài Ôn luyện" trong khi phải đúng hết | **Lỗi** (tên gây hiểu nhầm) | Vừa | Trên web: vừa làm xong Bài 1 Nghe (3/5, Chưa đạt), nhiệm vụ vẫn "0/1". Mã: `missions.py:26-41` chỉ đếm bài mà mọi câu đều đạt. Cần đổi tên (ví dụ "Đạt 1 bài Ôn luyện") hoặc đổi điều kiện. |
| K6a | Gợi ý không khớp câu hỏi | **Lỗi** | Nhẹ | Câu "Người nam có biết nói tiếng Trung không?", Gợi ý 1 lại là "nghe lại từ khóa chỉ thời gian, địa điểm hoặc động từ chính…". Gợi ý chung chung, không bám nội dung câu. |
| K6b | Đề đánh giá đầu vào lẫn tiếng Việt | **Lỗi** | Nhẹ | Lượt 83: 7/8 câu dùng đề tiếng Trung, riêng câu 6 (Nghe) là "Gia đình người nữ có bao nhiêu người?". |
| K6c | Bỏ qua không hỏi lại | **Lỗi** | Nhẹ | Bấm "Bỏ qua" là sang ngay câu sau, không hỏi xác nhận, không báo gì. Năng lượng vẫn bị trừ (5/8 → 4/8) đúng quy tắc tại `docs/02_quy_tac_nghiep_vu.md:134`, nhưng học viên không được báo. Màn kết quả cũng không nhắc câu đã bỏ qua (3/5 nhưng chỉ liệt kê 1 câu). |
| K6d | Đổi câu ở Đánh giá đầu vào → thay bằng "Báo lỗi âm thanh" | **Đã sửa** (29/11/2026, chưa commit) | Nhẹ | **Lỗi cũ:** nút "Không nghe được âm thanh? Đổi câu khác" luôn hiện ở câu Nghe, đổi tối đa 2 lần mỗi vị trí, hết lượt thì nút biến mất không báo; dễ bị dùng để né câu khó. **Hướng mới:** bỏ hẳn đổi câu (`MAX_REPLACE_PER_SLOT`, `cho_phep_doi_cau`, `so_lan_doi_con_lai`, `replace_broken_question`, API `doi-cau`). Nút "Báo lỗi âm thanh" chỉ hiện khi thẻ `<audio>` báo lỗi (`onError`, `PlacementTestPage.jsx`). API mới `POST /danh-gia-dau-vao/luot/{id}/bao-loi-am-thanh` (`placement_service.report_broken_audio`): chỉ nhận cho đúng câu đang mở và khi tệp âm thanh không có hoặc rỗng trên máy chủ; câu ghi `loi_ky_thuat` (không chấm điểm, không tính là kiến thức yếu), ghi một `bao_loi` cho Giảng viên, rồi sang câu kế. Audio bình thường thì từ chối, kể cả gọi API trực tiếp. **Giới hạn:** máy chủ không biết mạng của học viên; nếu tệp vẫn có trên máy chủ mà trình duyệt không tải được thì nút hiện nhưng báo lỗi bị từ chối, học viên trả lời hoặc bấm Bỏ qua. **Bằng chứng:** `tests/unit/test_placement_audio_report.py` 4/4 đạt (chạy trên CSDL thật trong giao dịch rồi rollback): báo lỗi khi audio bình thường bị từ chối; tệp không có thì câu thành `loi_ky_thuat`, không có `ket_qua_cham`, không đổi câu, sang câu 2, có 1 `bao_loi`; không còn đường đổi câu. Toàn bộ `backend/tests`: 62 đạt. Trên web (backend 8000 chạy mã mới, frontend 5173, tài khoản `hv.thu`; phản hồi API phiên đánh giá được giả lập ngay trong trình duyệt bằng câu Nghe thật id 438, không ghi CSDL): (1) audio `H1_N001.mp3` tải xong (4 giây) thì **không** có nút báo lỗi, không còn chữ "Đổi câu khác"; (2) trỏ audio sang tệp không có (máy chủ trả 404), thẻ audio báo lỗi thì nút "Báo lỗi âm thanh" hiện; bấm thì gửi `POST .../bao-loi-am-thanh` với `{"cau_hoi_id": 438}`, chuyển sang Câu 6/8 và hiện "Đã ghi nhận lỗi âm thanh…"; (3) gọi `POST .../doi-cau` trên backend thật trả 404 (không còn đường). Phản hồi của API báo lỗi trong bước (2) là giả lập; việc backend thật nhận/từ chối đã kiểm bằng test ở trên. |
| K6e | Tài liệu lẫn HSK 2.0 / 3.0 | **Lỗi** | Nhẹ | `/hoc-vien/tai-lieu`, HSK 1: tài liệu "chuẩn HSK 3.0" ghi 300 từ, 40 câu, thang 200 điểm. Các tài liệu khác lại "bám sát HSK 2.0" (140 từ, 4 phần). Đề thi thử trên web theo cấu trúc HSK 2.0 (thang 300 cho HSK 3). |
| K6f | Menu thu gọn thiếu nhãn | **Lỗi** | Nhẹ | Màn hình 375px: thanh trên chỉ còn biểu tượng (kính lúp = Tra từ, 🔥 1, 🌱 4/8), không có chữ. Ô KN bị đẩy ra ngoài màn hình. Thanh tab dưới có đủ nhãn. |

## 3. Quan sát thêm

| # | Vấn đề | Trạng thái | Mức | Bằng chứng |
|---|---|---|---|---|
| M1 | Trang chủ: số liệu năng lực thay đổi giữa hai lần tải, nội dung tự mâu thuẫn | Lỗi | Vừa | Lần tải đầu: Nghe 50%, Đọc/Viết 100% "Nắm vững". Lần tải sau (không thao tác gì): Nghe 12%, Đọc 6%, Viết 17%, Ưu tiên 1 cũng đổi. Cùng trang có nhận xét "Xiang thấy bạn có khả năng viết rất tốt ở cấp độ cao (HSK 4)" trong khi Viết 17%. Có vẻ 2 lượt thi thử 0/300 (hết giờ, bỏ trống) được tính vào "sai/bỏ qua". |
| M2 | Nhiệm vụ "Ôn hết 4 câu trong Sổ tay" ghi 3/4 trong khi chỉ có 2 câu đến hạn | Cần xem | Nhẹ | Trang Sổ tay: Đến hạn 2, nhiệm vụ 3/4. Học viên có thể không làm đủ được 4 câu trong hôm nay. |
| M3 | Không có lỗi máy chủ trong lúc kiểm tra | Đạt | – | Nhật ký backend không có lỗi. Trang Kết quả thi thử không có lỗi console. |
