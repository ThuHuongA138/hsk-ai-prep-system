# 07. Bảng Tra Cứu Nóng F12 Toàn Bộ API (3 Vai Trò) & Ngân Hàng 40 Câu Hỏi Phản Biện Hội Đồng

> **Mục đích tài liệu**:
> 1. Khi Thầy bảo *"Em bấm F12 tab Network lên, bấm nút trên màn hình rồi chỉ cho thầy API đó nằm ở file nào, hàm nào, nghĩa là gì?"* → Bạn tra ngay **Phần 1** bên dưới (hoặc gõ ô tìm kiếm trong [hoc_nhanh_bao_ve.html](file:///d:/HSK_AI/docs/hoc_nhanh_bao_ve.html)).
> 2. Để ôn thi vấn đáp đạt điểm tối đa và không bị bất ngờ trước mọi câu hỏi phụ của Hội đồng → Học thuộc ý chính của **40 câu hỏi & trả lời mẫu ở Phần 2**.

---

## PHẦN 1. BẢNG TRA CỨU TOÀN BỘ API KHI BẤM `F12 -> NETWORK -> FETCH/XHR`

> **Cách đọc bảng**:
> - Cột **1 (Method & URL hiện trong F12)**: Chính xác từng ký tự đường dẫn bạn nhìn thấy trong tab `Network`.
> - Cột **2 (Frontend gọi từ đâu)**: Màn hình `.jsx` và hàm trong `api/*.js`.
> - Cột **3 (Cửa nhận Backend `endpoints/`)**: Tệp Python và dòng code `@router...`.
> - Cột **4 (Hàm Nghiệp vụ `services/` + Nghĩa tiếng Việt)**: Tên hàm xử lý chính + dịch nghĩa tiếng Việt dễ nhớ.
> - Cột **5 (Bảng MySQL `3NF`)**: Các bảng đọc/ghi trực tiếp.

---

### 1.1. Khu vực Công khai & Xác thực Tài khoản (`Khách` & Mọi vai trò)

| Method & URL trong F12 | Frontend (`.jsx` → `api/*.js`) | Endpoint Backend (`backend/app/modules/...`) | Hàm Xử Lý Chính & Nghĩa Tiếng Việt | Bảng CSDL |
|---|---|---|---|---|
| `GET /api/hsk-levels` | `PublicHomePage.jsx` → `getHskLevels()` | `hsk_levels/endpoints/list_hsk_levels.py:11` (`get_hsk_levels`) | `list_hsk_levels()` *(Lấy danh sách cấp HSK 1–4 đang mở)* | `cap_do` |
| `GET /api/tim-kiem?q=...` | `DictionaryDialog.jsx` → `searchAll()` | `search/endpoints/public_search.py:13` (`search`) | `search_service.search()` *(Chuẩn hóa bỏ dấu `fold` + khoảng cách `distance` tìm từ & câu mẫu)* | `tu_vung`, `cau_hoi`, `v_bai_on` |
| `GET /api/tim-kiem/phat-am?text=...` | `DictionaryDialog.jsx` → `pronounceUrl()` | `search/endpoints/public_search.py:18` (`pronounce`) | `pronounce_service.get_or_create_mp3()` *(Lấy hoặc tạo file âm thanh đọc chữ Hán cache SHA-1)* | File cache `uploads/tts_dict/` |
| `POST /api/auth/register` | `RegisterPage.jsx` → `register()` | `auth/endpoints/register.py:21` (`register`) | `register_user()` *(Tạo tài khoản Học viên, băm `bcrypt`, cấp 5 năng lượng, gửi mail nền)* | `nguoi_dung`, `nhat_ky_thuong` |
| `POST /api/auth/login` | `LoginPage.jsx` → `login()` | `auth/endpoints/login.py:22` (`login`) | `authenticate_user()` *(Kiểm tra mật khẩu băm + trạng thái khóa, ký JWT Token)* | `nguoi_dung`, `vai_tro` |
| `GET /api/auth/me` | `AuthContext.jsx` | `auth/endpoints/me.py:10` (`me`) | `get_current_user()` *(Giải mã JWT, đối chiếu `phien_ban_phien` và trả thông tin phiên hiện tại)* | `nguoi_dung`, `vai_tro` |
| `POST /api/auth/verify-email` | `VerifyEmailPage.jsx` → `verifyEmail()` | `auth/endpoints/verify_email.py:23` | `verify_email()` *(Đối chiếu mã băm SHA-256 token 15 phút, đánh dấu đã xác minh email)* | `nguoi_dung` |
| `POST /api/auth/resend-verification` | `ProfilePage.jsx` → `resendVerification()` | `auth/endpoints/resend_verification.py:17` | `resend_verification()` *(Gửi lại thư xác minh cho người đang đăng nhập)* | `nguoi_dung` |
| `POST /api/auth/request-password-reset` | `ForgotPasswordPage.jsx` → `requestPasswordReset()` | `auth/endpoints/request_password_reset.py:18` | `request_password_reset()` *(Sinh token khôi phục 15 phút và gửi liên kết qua SMTP)* | `nguoi_dung` |
| `POST /api/auth/reset-password` | `ResetPasswordPage.jsx` → `resetPassword()` | `auth/endpoints/reset_password.py:17` | `reset_password()` *(Đặt mật khẩu mới, xóa token khôi phục, tăng `phien_ban_phien + 1`)* | `nguoi_dung` |
| `POST /api/auth/google` | `LoginPage.jsx` → `googleLogin()` | `auth/endpoints/google_login.py:30` | `login_with_google()` *(Xác thực Google ID Token, tự tạo hoặc đăng nhập tài khoản)* | `nguoi_dung`, `nhat_ky_thuong` |
| `POST /api/auth/google/link` | `LoginPage.jsx` → `linkGoogleAccount()` | `auth/endpoints/google_link.py:39` | `link_google_account()` *(Xác nhận mật khẩu để nối Google vào email đã có sẵn)* | `nguoi_dung` |

---

### 1.2. Khu vực Học viên (`Depends(require_student)`)

#### A. Đánh giá trình độ đầu vào thích ứng 8 câu (`placement`)
| Method & URL trong F12 | Frontend (`.jsx` → `placementApi.js`) | Endpoint (`placement/endpoints/student_placement.py`) | Hàm Nghiệp vụ & Nghĩa Tiếng Việt | Bảng CSDL |
|---|---|---|---|---|
| `GET /api/danh-gia-dau-vao/trang-thai` | `StudentLayout.jsx` → `getPlacementGate()` | Dòng `45` (`status_gate`) | `placement_service.entry_gate()` *(Kiểm tra học viên mới đã làm bài đầu vào chưa để điều hướng)* | `nguoi_dung`, `luot_lam`, `ket_qua_dau_vao` |
| `POST /api/danh-gia-dau-vao/bat-dau` | `PlacementTestPage.jsx` → `startPlacement()` | Dòng `50` (`start`) | `placement_service.start_placement()` *(Tạo lượt 8 câu đầu tiên ở HSK 2 hoặc trả lại câu đang làm dở khi F5)* | `luot_lam`, `cau_tra_loi`, `v_cau_hoi` |
| `GET /api/danh-gia-dau-vao/luot/{id}` | `PlacementTestPage.jsx` → `getPlacementSession()` | Dòng `62` (`get_attempt`) | `placement_service.get_session()` *(Đọc vạch tiến độ câu 1..8 và câu hiện tại)* | `luot_lam`, `cau_tra_loi` |
| `POST /api/danh-gia-dau-vao/luot/{id}/tra-loi` | `PlacementTestPage.jsx` → `submitPlacementStep()` | Dòng `67` (`answer_step`) | `placement_service.submit_step()` + `adaptive_rules.compute_slot_target_order()` *(Chấm ngay, tính cấp độ rẽ nhánh cho câu kế tiếp)* | `cau_tra_loi`, `ket_qua_cham` |
| `POST /api/danh-gia-dau-vao/luot/{id}/doi-cau` | `PlacementTestPage.jsx` → `replaceBrokenQuestion()` | Dòng `77` (`replace_broken`) | `placement_service.replace_broken_question()` *(Đổi câu khác cùng vị trí khi file nghe/ảnh bị lỗi)* | `cau_tra_loi`, `lich_su_thay_cau` |
| `POST /api/danh-gia-dau-vao/luot/{id}/phan-tich` | `PlacementTestPage.jsx` → `analyzePlacement()` | Dòng `90` (`run_analysis`) | `placement_analyzer.analyze_placement()` *(AI chấm câu dịch 7, chốt cấp khởi đầu, đồng bộ bình năng lượng)* | `ket_qua_dau_vao`, `nhan_dinh_dau_vao`, `nhan_dinh_bang_chung`, `goi_y_lo_trinh` |
| `GET /api/danh-gia-dau-vao/luot/{id}/ket-qua` | `PlacementResultPage.jsx` → `getPlacementResult()` | Dòng `95` (`get_result`) | `placement_analyzer.get_placement_result()` *(Đọc báo cáo năng lực 4 phần sau đánh giá)* | `ket_qua_dau_vao`, `nhan_dinh_dau_vao`, `goi_y_lo_trinh` |
| `PUT /api/danh-gia-dau-vao/muc-tieu` | `PlacementResultPage.jsx` → `savePlacementGoal()` | Dòng `100` (`update_goal`) | `placement_service.save_target_level()` *(Lưu cấp HSK mục tiêu của học viên)* | `nguoi_dung` |

#### B. Trang chủ Cá nhân hóa, Lộ trình Ôn luyện, Bài học & Vượt thửa/cấp (`practice`)
| Method & URL trong F12 | Frontend (`.jsx` → `practiceApi.js`) | Endpoint (`practice/endpoints/student_practice.py`) | Hàm Nghiệp vụ & Nghĩa Tiếng Việt | Bảng CSDL |
|---|---|---|---|---|
| `GET /api/on-luyen/ho-so-ca-nhan` | `StudentHomePage.jsx` → `getPersonalDashboard()` | Dòng `20` (`personal_dashboard`) | `competency_service.get_personal_dashboard()` + `select_today_lesson()` *(Ma trận năng lực + chọn 1 bài ưu tiên hôm nay)* | `luot_lam`, `cau_tra_loi`, `v_ket_qua_hien_hanh`, `so_tay`, `bo_de` |
| `GET /api/on-luyen/tong-quan` | `PracticeHomePage.jsx` → `getPracticeOverview()` | Dòng `45` (`overview`) | `path_view.overview()` + `sync_user_energy()` *(Tiến độ 4 kỹ năng, trình độ hiện tại, đồng bộ năng lượng 5-6-8-10)* | `nguoi_dung`, `nhat_ky_thuong`, `bo_de`, `luot_lam` |
| `GET /api/on-luyen/lo-trinh?ky_nang=...` | `PracticeMapPage.jsx` → `getSkillPath()` | Dòng `50` (`path`) | `path_view.skill_path()` *(Vẽ bản đồ thửa đất, trạng thái Khóa / Sẵn sàng / Đã xong của từng ô bài)* | `bo_de`, `luot_lam`, `cap_do` |
| `POST /api/on-luyen/bai/{ma_goc}/bat-dau` | `PracticeMapPage.jsx` → `startLesson()` | Dòng `56` (`start`) | `lesson_service.start_lesson()` *(Kiểm tra mở khóa & năng lượng, tạo lượt làm bài, sinh `seed_xao` đảo đáp án)* | `luot_lam`, `cau_tra_loi`, `bo_de_cau_hoi` |
| `GET /api/on-luyen/luot/{id}` | `LessonPage.jsx` → `getLessonAttempt()` | Dòng `61` (`get_attempt`) | `lesson_service.get_attempt()` *(Trả đề câu hiện tại; nếu `lam_lai` tự ẩn Pinyin chống học vẹt)* | `luot_lam`, `cau_tra_loi`, `cau_hoi`, `phuong_an` |
| `POST /api/on-luyen/luot/{id}/goi-y` | `LessonPage.jsx` → `openLessonHint()` | Dòng `71` (`open_hint`) | `lesson_service.open_hint()` *(Mở tuần tự Gợi ý 1/2 → 2/2 không trừ điểm, ghi `muc_goi_y`)* | `cau_tra_loi` |
| `POST /api/on-luyen/luot/{id}/kiem-tra` | `LessonPage.jsx` → `checkAnswer()` | Dòng `66` (`check`) | `lesson_service.check_answer()` *(Khóa `FOR UPDATE`, chấm câu, sai trừ 1 năng lượng + ghi Sổ tay, trả thẻ từ 3D, cuối bài cộng KN)* | `cau_tra_loi`, `ket_qua_cham`, `nguoi_dung`, `so_tay`, `nhat_ky_thuong` |
| `POST /api/on-luyen/luot/{id}/xem-loi-giai` | `LessonPage.jsx` → `markLessonSolutionViewed()` | Dòng `76` (`mark_solution_viewed`) | `lesson_service.mark_solution_viewed()` *(Ghi thời điểm bấm xem lời giải `xem_loi_giai_luc`)* | `cau_tra_loi` |
| `POST /api/on-luyen/luot/{id}/bo` | `LessonPage.jsx` → `abandonAttempt()` | Dòng `81` (`abandon`) | `lesson_service.abandon()` *(Đổi trạng thái lượt sang `'bo_do'` khi thoát bài)* | `luot_lam` |
| `POST /api/on-luyen/vuot/{thua_ma_goc}/bat-dau` | `PracticeMapPage.jsx` → `startSkip()` | Dòng `90` (`start_skip`) | `skip_service.start_skip()` *(Tạo đề kiểm tra vượt thửa nhảy cóc)* | `luot_lam`, `cau_tra_loi`, `bo_de` |
| `POST /api/on-luyen/cap/{cap}/{kn}/{loai}/bat-dau` | `PracticeMapPage.jsx` → `startLevelTest()` | Dòng `95` (`start_level_test`) | `level_test_service.start()` *(Tạo bài Bắt đầu cấp hoặc Vượt chặng mở khóa cấp độ)* | `luot_lam`, `cau_tra_loi`, `v_cau_hoi` |
| `GET / PUT / POST /api/on-luyen/vuot/luot/{id}...` | `SkipTestPage.jsx` → `getSkip`, `saveSkipAnswer`, `submitSkip` | Dòng `105–130` | `skip_service.get_skip / save_answer / submit_skip` *(Lưu đáp án và nộp chấm cả bài vượt, đạt tặng `+20 KN`)* | `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `so_tay`, `nhat_ky_thuong` |

#### C. Sổ tay câu sai, Nhiệm vụ ngày, Thi thử HSK iBT, Hỏi Xiang, Tài liệu, Hồ sơ & Báo lỗi
| Method & URL trong F12 | Frontend (`.jsx` → `api/*.js`) | Endpoint Backend | Hàm Nghiệp vụ & Nghĩa Tiếng Việt | Bảng CSDL |
|---|---|---|---|---|
| `GET /api/so-tay` | `NotebookPage.jsx` → `getNotebook()` | `student_notebook.py:26` | `notebook_service.list_notebook()` *(Liệt kê câu sai theo 3 trạng thái lặp lại ngắt quãng)* | `so_tay`, `v_cau_hoi` |
| `POST /api/so-tay/on` | `NotebookPage.jsx` → `startNotebookReview()` | `student_notebook.py:32` | `notebook_service.start_review()` *(Rút tối đa 10 câu đến hạn hôm nay để ôn miễn phí năng lượng)* | `so_tay`, `luot_lam`, `cau_tra_loi` |
| `POST /api/so-tay/luot/{id}/kiem-tra` | `NotebookReviewPage.jsx` → `checkNotebookAnswer()` | `student_notebook.py:48` | `notebook_service.check_answer()` *(Chấm câu ôn, nâng trạng thái củng cố, đạt ≥80% cuối lượt hồi `+1` năng lượng)* | `so_tay`, `cau_tra_loi`, `ket_qua_cham`, `nhat_ky_thuong`, `nguoi_dung` |
| `GET /api/nhiem-vu` & `POST /api/nhiem-vu/{ma}/nhan` | `DailyMissions.jsx` → `getMissions`, `claimMission` | `student_notebook.py:81, 86` | `missions.list_missions()` & `missions.claim()` *(Tính tiến độ 3 nhiệm vụ ngày & cộng `+1` năng lượng)* | `luot_lam`, `nhat_ky_thuong`, `nguoi_dung` |
| `GET /api/thi-thu/chon-cap` | `MockTestLobbyPage.jsx` → `getExamLobby()` | `student_mock_tests.py:62` | `attempt_service.get_exam_lobby()` *(Lấy cấu hình phòng chờ bảo mật theo trình độ hiện tại)* | `cap_do`, `bo_de`, `luot_lam` |
| `POST /api/thi-thu/bat-dau` | `MockTestLobbyPage.jsx` → `startRandomExam()` | `student_mock_tests.py:67` | `attempt_service.start_random_exam()` *(Bốc ngẫu nhiên 1 đề chuẩn HSK ưu tiên đề chưa làm)* | `luot_lam`, `cau_tra_loi`, `bo_de` |
| `GET / PUT /api/thi-thu/luot/{id}[/tra-loi]` | `ExamSessionPage.jsx` → `getAttempt`, `saveAnswer` | `student_mock_tests.py:81, 86` | `attempt_service.get_attempt / save_answer()` *(Tải đề ẩn đáp án, lưu tự động từng câu theo giờ Server)* | `luot_lam`, `cau_tra_loi` |
| `POST /api/thi-thu/luot/{id}/chuyen-phan` | `ExamSessionPage.jsx` → `advanceExamSection()` | `student_mock_tests.py:96` | `attempt_service.advance_section()` *(Khóa vĩnh viễn phần thi vừa làm `Nghe → Đọc → Viết`)* | `luot_lam` |
| `POST /api/thi-thu/luot/{id}/nop` | `ExamSessionPage.jsx` → `submitAttempt()` | `student_mock_tests.py:105` | `attempt_service.submit_attempt()` *(Chấm toàn đề + AI chấm Viết mở, quy đổi thang 200/300 điểm)* | `luot_lam`, `ket_qua_cham`, `so_tay` |
| `GET /api/thi-thu/luot/{id}/ket-qua` | `ExamResultPage.jsx` → `getResult()` | `student_mock_tests.py:125` | `attempt_service.get_result()` *(Trả bảng điểm từng phần và giải thích chi tiết từng câu)* | `luot_lam`, `cau_tra_loi`, `v_ket_qua_hien_hanh` |
| `POST /api/thi-thu/luot/{id}/goi-y-lo-trinh` | `ExamResultPage.jsx` → `getRoadmap()` | `student_roadmap.py:14` | `roadmap_service.get_roadmap()` *(Xếp hạng nhóm kỹ năng yếu nhất và gắn bài học/tài liệu bù lỗ hổng)* | `goi_y_lo_trinh`, `bo_de`, `tai_lieu` |
| `GET /api/thi-thu/lich-su` & `/thong-ke` | `ExamHistoryPage.jsx` / `StatisticsPage.jsx` | `student_mock_tests.py:76`, `student_stats.py:13` | `attempt_service.history()` & `stats_service.student_stats()` *(Lịch sử thi và biểu đồ tiến bộ theo thời gian)* | `luot_lam`, `ket_qua_cham` |
| `POST /api/hoi-xiang` | `XiangChat.jsx` → `askXiang()` | `student_ai_tutor.py:23` | `xiang_chat.ask_xiang()` + `build_context()` *(Gửi câu hỏi + ngữ cảnh bài vừa kiểm tra cho AI Xiang giải thích)* | `hoi_thoai`, `tin_nhan` |
| `GET /api/tai-lieu` & `GET /api/tai-lieu/{id}/tep` | `MaterialsPage.jsx` → `listMaterials`, `fetchMaterialUrl` | `student_materials.py:28, 52` | `material_service.published_material_file()` *(Danh sách học liệu và truyền luồng PDF riêng tư)* | `tai_lieu` + `private_uploads/` |
| `GET / PATCH / POST /api/ca-nhan/*` | `ProfilePage.jsx` → `profileApi.js` | `student_profile.py:40–57` | `profile_service.get_profile / update_name / update_reminder / change_password` | `nguoi_dung`, `nhat_ky_thuong` |
| `POST /api/bao-loi` & `GET /api/bao-loi/cua-toi` | `ReportDialog` / `ProfilePage` → `reportsApi.js` | `student_reports.py:51, 80` | `post_report()` & `my_reports()` *(Gửi báo lỗi câu hỏi hoặc xin chấm lại bài Viết)* | `bao_loi` |

---

### 1.3. Khu vực Giảng viên (`Depends(require_lecturer)` — Tất cả qua `lecturerApi.js`)

| Method & URL trong F12 | Màn hình Giảng viên (`features/lecturer/pages/`) | Endpoint Backend (`backend/app/modules/...`) | Hàm Nghiệp vụ & Nghĩa Tiếng Việt | Bảng CSDL |
|---|---|---|---|---|
| `GET /api/giang-vien/tong-quan` | `LecturerOverviewPage.jsx` | `lecturer_dashboard/endpoints/overview.py:17` | `overview()` *(Đếm việc cần xử lý: báo lỗi mới, bài Viết chờ chấm, câu/đề/bài nháp & tổng xuất bản)* | `bao_loi`, `ket_qua_cham`, `cau_hoi`, `bo_de`, `tai_lieu`, `tu_vung` |
| `GET / POST / PUT / DELETE /api/giang-vien/cap-do...` | `LevelsPage.jsx` | `hsk_levels/endpoints/lecturer_levels.py:68–147` | `list_levels / create_level / update_level / change_level_status / delete_level` *(CRUD cấp độ HSK)* | `cap_do` |
| `GET / POST / PUT / DELETE /api/giang-vien/tu-vung...` | `VocabularyPage.jsx` | `vocabulary/endpoints/lecturer_vocabulary.py:63–207` | `list_words / create_word / update_word / import_words / change_word_status / delete_word` *(Quản lý & nhập lô từ vựng)* | `tu_vung` |
| `POST /api/giang-vien/tep` | `QuestionEditorPage.jsx` / `ExamEditorPage.jsx` | `media/endpoints/upload_media.py:32` | `upload_media()` *(Tải lên tệp hình ảnh/âm thanh câu hỏi lưu vào `uploads/`)* | File `uploads/` |
| `GET /api/giang-vien/nhom-kien-thuc` | `QuestionEditorPage.jsx` | `questions/endpoints/lecturer_questions.py:87` | `get_knowledge_groups()` *(Lấy danh mục chủ điểm kiến thức đang hoạt động)* | `nhom_kien_thuc` |
| `GET / POST / PUT / DELETE /api/giang-vien/cau-hoi...` | `QuestionListPage.jsx` & `QuestionEditorPage.jsx` | `questions/endpoints/lecturer_questions.py:49–162` | `create_question`, `update_question_content` *(tự tăng `phien_ban + 1` nếu đã đăng)*, `publish_question`, `hide_question` | `cau_hoi`, `phuong_an` + 2 Trigger Audio |
| `GET /api/giang-vien/chat-luong-cau-hoi` & `POST /cau-hoi-trung` | `QuestionQualityPage.jsx` & `QuestionEditorPage.jsx` | `questions/endpoints/lecturer_quality.py:25, 36` | `quality_service.item_quality()` *(Phát hiện câu tỷ lệ sai bất thường)* & `find_similar()` *(Quét câu trùng)* | `cau_hoi`, `cau_tra_loi`, `ket_qua_cham` |
| `POST /api/giang-vien/tro-ly-ai` | Hộp trợ lý AI Giảng viên | `questions/endpoints/lecturer_assistant.py:14` | `ai_assistant_service.ask_assistant()` *(Trợ lý AI tư vấn chuyên môn HSK cho Giảng viên, chỉ đọc không ghi DB)* | Đọc thống kê `cau_hoi` |
| `POST /api/giang-vien/cau-hoi/ai-goi-y` \| `ai-soan-nhap` \| `ai-trao-doi` \| `ai-kiem-tra` \| `ai-duyet` | `AiQuestionStudioPage.jsx` | `questions/endpoints/lecturer_questions.py:93–117` | `ai_draft_service`: `suggest_plan` → `generate_drafts` → `chat_about_draft` → `review_drafts` → `approve_drafts` *(Soạn & duyệt lô câu hỏi AI)* | Khi duyệt mới ghi `cau_hoi`, `phuong_an` |
| `GET /api/giang-vien/lo-trinh` & `/thua...` & `/bai-on...` | `PracticePathPage.jsx` & `LessonEditorPage.jsx` | `practice_authoring/endpoints/lecturer_practice.py:51–130` | `path_service`: `get_path`, `create_land`, `move_land`, `create_lesson`, `set_lesson_items`, `lesson_status` *(Quản lý thửa đất & bài 5/10 câu)* | `bo_de`, `bo_de_cau_hoi` |
| `GET / POST / PUT / DELETE /api/giang-vien/de-thi...` | `LecturerExamListPage.jsx` & `ExamEditorPage.jsx` | `exam_authoring/endpoints/lecturer_exams.py:34–136` | `exam_service`: `create_exam`, `set_exam_items`, `create_draft_version`, `publish_exam` + `listening_audio.build_for_exam_db` *(Ghép băng MP3)* | `bo_de`, `bo_de_cau_hoi` |
| `POST /api/giang-vien/de-thi/ai-ghep` & `ai-tao` | `AiExamStudioPage.jsx` | `exam_authoring/endpoints/lecturer_exams.py:54, 63` | `ai_exam_service.compose_exam()` & `create_exam_from_ai()` *(AI chọn câu có sẵn trong ngân hàng ghép thành đề nháp)* | `bo_de`, `bo_de_cau_hoi` |
| `GET / POST /api/giang-vien/de-thi/ai-cau-truc` & `ai-phan/*` & `ai-tep/*` | `AiExamBuilderPage.jsx` | `exam_authoring/endpoints/lecturer_exam_ai.py:30–60` | `ai_part_service` (`blueprint_for`, `generate_part`, `approve_part`) & `ai_media_service` (`make_image`, `make_audio`) | `cau_hoi`, `phuong_an` + `uploads/` |
| `GET / POST / DELETE /api/giang-vien/de-thi/ai-de...` | `AiExamHomePage.jsx` & `AiExamReviewPage.jsx` | `exam_authoring/endpoints/lecturer_exam_jobs.py:35–100` | `exam_job_service`: `create_job`, `get_job`, `mark_green`, `ask_fix`, `redo`, `reassemble`, `approve` *(Tạo cả đề chạy nền + đèn Đỏ/Vàng/Xanh)* | Khi `approve`: ghi `cau_hoi`, `phuong_an`, `bo_de`, `bo_de_cau_hoi` |
| `GET / POST / PUT / DELETE /api/giang-vien/tai-lieu...` | `MaterialListPage.jsx` & `MaterialEditorPage.jsx` | `materials/endpoints/lecturer_materials.py:40–125` | `material_service`: `list_materials`, `create_material`, `update_material`, `change_status` + `upload_document` | `tai_lieu` + `private_uploads/` |
| `GET / POST /api/giang-vien/cham-viet...` | `WritingReviewListPage.jsx` & `WritingReviewDetailPage.jsx` | `writing_review/endpoints/lecturer_writing.py:33–53` | `review_service`: `list_writing`, `get_writing_detail`, `claim_report`, `decide` *(Chấm `lan + 1`, hoàn năng lượng, bù KN)* | `ket_qua_cham`, `bao_loi`, `cau_tra_loi`, `nguoi_dung`, `so_tay`, `nhat_ky_thuong` |
| `GET / POST /api/giang-vien/bao-loi...` | `ContentReportsPage.jsx` | `content_reports/endpoints/lecturer_reports.py:37–100` | `list_reports`, `claim`, `resolve` *(Khóa `FOR UPDATE` nhận xử lý & gửi kết luận phản hồi lỗi câu hỏi)* | `bao_loi` |

---

### 1.4. Khu vực Quản trị viên (`Depends(require_admin)` — Tất cả qua `adminApi.js`)

| Method & URL trong F12 | Màn hình Quản trị (`features/admin/pages/`) | Endpoint (`admin/endpoints/admin_accounts.py`) | Hàm Nghiệp vụ & Nghĩa Tiếng Việt | Bảng CSDL |
|---|---|---|---|---|
| `GET /api/quan-tri/tong-quan` | `AdminOverviewPage.jsx` → `getAdminOverview()` | Dòng `74` (`get_overview`) | `admin_service.overview()` *(Thống kê số lượng từng vai trò, khóa/mở, mới 7/30 ngày, 5 nhật ký mới nhất)* | `nguoi_dung`, `nhat_ky_quan_tri` |
| `GET /api/quan-tri/tai-khoan` | `AccountsPage.jsx` → `listAccounts()` | Dòng `79` (`get_accounts`) | `admin_service.list_accounts()` *(Tìm kiếm phân trang 20 dòng theo email/tên, vai trò, trạng thái)* | `nguoi_dung`, `vai_tro` |
| `GET /api/quan-tri/tai-khoan/{user_id}` | `AccountsPage.jsx` → `getAccount()` | Dòng `107` (`get_account`) | `admin_service.account_detail()` *(Chi tiết tài khoản kèm lịch sử nhật ký tác động riêng)* | `nguoi_dung`, `vai_tro`, `nhat_ky_quan_tri` |
| `POST /api/quan-tri/giang-vien` | `AccountsPage.jsx` → `createLecturer()` | Dòng `112` (`create_lecturer`) | `lecturer_invite.create_lecturer()` *(Tạo tài khoản Giảng viên, ghi nhật ký, gửi mật khẩu/link qua SMTP)* | `nguoi_dung`, `nhat_ky_quan_tri` |
| `POST /api/quan-tri/tai-khoan/{user_id}/gui-lai-email` | `AccountsPage.jsx` → `resendInvite()` | Dòng `117` (`resend_invite`) | `lecturer_invite.resend_invite()` *(Sinh lại link đặt mật khẩu gửi qua email cho Giảng viên)* | `nguoi_dung`, `nhat_ky_quan_tri` |
| `POST /api/quan-tri/tai-khoan/{user_id}/khoa` | `AccountsPage.jsx` → `lockAccount()` | Dòng `86` (`lock_account`) | `admin_service.set_locked(lock=True)` *(Đặt `'khoa'`, tăng `phien_ban_phien + 1` vô hiệu hóa JWT tức thì, ghi nhật ký)* | `nguoi_dung`, `nhat_ky_quan_tri` |
| `POST /api/quan-tri/tai-khoan/{user_id}/mo-khoa` | `AccountsPage.jsx` → `unlockAccount()` | Dòng `91` (`unlock_account`) | `admin_service.set_locked(lock=False)` *(Đặt `'hoat_dong'` và ghi nhật ký mở khóa)* | `nguoi_dung`, `nhat_ky_quan_tri` |
| `POST /api/quan-tri/tai-khoan/{user_id}/vai-tro` | `AccountsPage.jsx` → `changeRole()` | Dòng `96` (`change_role`) | `admin_service.set_role()` *(Chuyển đổi Học viên ↔ Giảng viên, lưu vai trò cũ → mới vào nhật ký)* | `nguoi_dung`, `nhat_ky_quan_tri` |
| `GET /api/quan-tri/vai-tro` & `PUT /vai-tro/{role_id}` | `RolesPage.jsx` → `listRoles`, `renameRole` | Dòng `122, 127` (`get_roles`, `put_role`) | `admin_service.list_roles()` & `rename_role()` *(Đếm tài khoản từng vai trò & đổi nhãn tên hiển thị)* | `vai_tro`, `nguoi_dung` |
| `GET /api/quan-tri/nhat-ky` | `AdminLogPage.jsx` → `listAdminLogs()` | Dòng `101` (`get_logs`) | `admin_service.recent_logs()` *(Tra cứu lịch sử quản trị không cho sửa/xóa)* | `nhat_ky_quan_tri`, `nguoi_dung`, `vai_tro` |

---

## PHẦN 2. NGÂN HÀNG 40 CÂU HỎI PHẢN BIỆN HỘI ĐỒNG (TỪ CƠ BẢN ĐẾN XOÁY SÂU — KÈM ĐÁP ÁN HỌC THUỘC)

### Nhóm 1: Kiến trúc, Tổ chức Mã nguồn & Luồng Dữ liệu (Câu 1 – 6)

**Câu 1. Hệ thống của em gồm những thành phần nào và giao tiếp với nhau ra sao?**
> **Trả lời**: Hệ thống theo kiến trúc 3 tầng tách biệt: (1) **Frontend** viết bằng React 19 chạy trên trình duyệt, chỉ phụ trách hiển thị và gửi HTTP JSON kèm JWT Bearer Token; (2) **Backend** viết bằng Python FastAPI nắm 100% logic nghiệp vụ và điều phối gọi OpenAI qua cổng tập trung `app/integrations/ai/`; (3) **Database** dùng MySQL 8 gồm 24 bảng đạt chuẩn `3NF`, 4 View và 2 Trigger, kết hợp thư mục `uploads/` cho media câu hỏi và `private_uploads/` cho tài liệu PDF bảo mật.

**Câu 2. Mã nguồn của dự án được tổ chức theo mô hình gì? Ưu điểm là gì?**
> **Trả lời**: Em tổ chức theo mô hình **Phân hệ theo miền nghiệp vụ (Modular / Feature-based)** đối xứng giữa Frontend (`src/features/<tên_tính_năng>/`) và Backend (`app/modules/<tên_phân_hệ>/`). Bên trong mỗi phân hệ Backend lại tách lớp một chiều `endpoints/ → schemas/ → services/`. Ưu điểm là tính đóng gói rất cao: sửa chức năng Sổ tay không ảnh hưởng tới Thi thử, không bị import vòng, và các bộ chấm dùng chung được gom duy nhất vào `modules/grading/`.

**Câu 3. Tại sao em dùng SQLAlchemy Core (`text(...)`) kết hợp câu lệnh SQL tường minh mà không dùng ORM tự sinh ngầm hết?**
> **Trả lời**: Vì hệ thống luyện thi có nhiều truy vấn đặc thù cần kiểm soát chính xác khóa đồng thời (`SELECT ... FOR UPDATE`), truy vấn trên phiên bản mới nhất (`MAX(phien_ban)`), đối soát sổ cái năng lượng qua View SQL và kiểm tra chặt chuẩn `3NF`. Dùng SQLAlchemy Core với tham số hóa (`:param`) vừa chống triệt để SQL Injection, vừa giúp câu lệnh SQL minh bạch, dễ tối ưu chỉ mục và không gặp lỗi truy vấn lặp `N+1` ngầm của ORM.

**Câu 4. Khi người dùng ở cổng `localhost:5173` gọi `/api/...`, tại sao trình duyệt không bị lỗi chặn khác cổng (CORS) với Backend `8000`?**
> **Trả lời**: Trong môi trường phát triển, file `frontend/vite.config.js` cấu hình `server.proxy` tự động chuyển tiếp mọi yêu cầu bắt đầu bằng `/api` và `/media` từ cổng `5173` sang `http://127.0.0.1:8000` cùng nguồn gốc (same-origin), rất sạch và an toàn.

**Câu 5. Frontend lưu trạng thái đăng nhập như thế nào? Làm sao chặn người dùng gõ thẳng URL của vai trò khác?**
> **Trả lời**: `AuthContext.jsx` quản lý phiên đăng nhập và gọi `GET /api/auth/me` để xác thực lại với máy chủ. Trên Frontend, component `RequireRole.jsx` kiểm tra vai trò để điều hướng giao diện; còn chốt bảo mật thực sự nằm ở Backend qua 3 dependency `require_student`, `require_lecturer` và `require_admin` — dù người dùng dùng Postman gọi thẳng API trái vai trò vẫn bị chặn `403 Forbidden` ngay từ cửa vào.

**Câu 6. Tại sao em dùng `lazy(() => import(...))` trong `App.jsx`?**
> **Trả lời**: Đó là kỹ thuật **Code-Splitting (Tải lười theo trang)**: khi Học viên vào trang chủ, trình duyệt chỉ tải mã giao diện của Học viên mà không phải tải hàng chục màn hình nặng của Giảng viên hay Quản trị viên, giúp trang mở lần đầu nhanh nhẹ hơn rất nhiều.

---

### Nhóm 2: Bảo mật, JWT, Mật khẩu & Phân quyền (Câu 7 – 12)

**Câu 7. Mật khẩu người dùng và Token khôi phục mật khẩu được lưu trong CSDL như thế nào?**
> **Trả lời**: Mật khẩu tuyệt đối không lưu dạng chữ rõ mà được băm một chiều kèm muối ngẫu nhiên 16 byte (`salt`) bằng thuật toán **`PBKDF2-HMAC-SHA256` với 600.000 vòng lặp** (`password_hasher.py`) lưu vào cột `mat_khau_bam`, và so sánh bằng `hmac.compare_digest` chống tấn công đo thời gian. Còn token xác minh email và đặt lại mật khẩu chỉ có hiệu lực 15 phút và trong CSDL chỉ lưu mã băm **`SHA-256`** của token.

**Câu 8. Điểm yếu của JWT thông thường là khi cấp ra rồi thì không thu hồi ngay được trước khi hết hạn. Em giải quyết bài toán này thế nào khi Admin khóa tài khoản hoặc người dùng đổi mật khẩu?**
> **Trả lời**: Em thiết kế cột **`phien_ban_phien`** trên bảng `nguoi_dung` và nhúng giá trị này vào payload của JWT lúc đăng nhập. Mỗi khi người dùng đổi/đặt lại mật khẩu hoặc bị Admin khóa tài khoản, Backend tăng `phien_ban_phien = phien_ban_phien + 1`. Ở mọi request kế tiếp, hàm `get_current_user()` đối chiếu `phien_ban_phien` trong JWT với CSDL — thấy lệch hoặc thấy `trang_thai = 'khoa'` là từ chối `401/403` ngay lập tức ở mọi thiết bị!

**Câu 9. Nếu một email đã đăng ký bằng mật khẩu truyền thống rồi sau đó người dùng bấm "Đăng nhập bằng Google" cùng email đó thì hệ thống xử lý sao để không bị chiếm đoạt tài khoản?**
> **Trả lời**: Hệ thống kiểm tra nếu email đã có `mat_khau_bam` nhưng chưa liên kết `google_sub`, Backend không tự động gộp ngay mà yêu cầu người dùng xác nhận đúng mật khẩu hiện tại một lần qua API `POST /api/auth/google/link` (`link_google_account.py`) rồi mới gắn `google_sub`, đảm bảo an toàn danh tính.

**Câu 10. Làm sao hệ thống chống kẻ xấu viết script dò mật khẩu hoặc bấm gửi email xác minh hàng nghìn lần?**
> **Trả lời**: Phân hệ `auth` có dịch vụ `enforce_request_limit.py` (`check_and_record_request`) giới hạn tần suất yêu cầu theo địa chỉ IP và theo tài khoản/email trong khung thời gian trượt; vượt ngưỡng sẽ trả về mã `429 Too Many Requests` kèm header `Retry-After`.

**Câu 11. Tại sao học liệu PDF không để chung trong thư mục `/media` công khai như hình ảnh câu hỏi?**
> **Trả lời**: Hình minh họa câu hỏi hiển thị trực tiếp trên thẻ `<img>` nên phục vụ qua `/media` (`uploads/`), còn giáo trình/tài liệu PDF chỉ dành riêng cho Học viên đã đăng nhập nên lưu tách biệt ở `backend/private_uploads/` (không gắn static public). Học viên mở xem phải gọi `GET /api/tai-lieu/{id}/tep` có đính kèm JWT Token, Backend kiểm tra quyền và trạng thái `'da_dang'` rồi mới trả luồng dữ liệu file về.

**Câu 12. Tại sao Quản trị viên (Admin) trong hệ thống của em lại không có quyền sửa câu hỏi hay chấm điểm bài thi?**
> **Trả lời**: Em áp dụng nguyên tắc **Phân tách nhiệm vụ (Separation of Duties)**: Quản trị viên chỉ quản lý vận hành tài khoản, phân quyền Học viên ↔ Giảng viên và giám sát nhật ký hệ thống; còn nội dung học thuật HSK và chấm điểm thuộc thẩm quyền chuyên môn riêng của Giảng viên. Ngoài ra, Admin cũng bị chặn tự khóa chính mình hoặc khóa Admin khác.

---

### Nhóm 3: Cơ sở dữ liệu MySQL 24 bảng Chuẩn `3NF`, Khóa ngoại kép, View & Trigger (Câu 13 – 19)

**Câu 13. Em hãy chứng minh cơ sở dữ liệu 24 bảng của em đạt chuẩn `3NF`?**
> **Trả lời**: Toàn bộ 24 bảng vật lý đều thỏa mãn nghiêm ngặt 3 bước chuẩn hóa lên **`3NF`**:
> - **Đạt `1NF`**: 24/24 bảng đều có Khóa chính (`PRIMARY KEY`), mọi cột đều chứa giá trị nguyên tố đơn trị (ví dụ các phương án A/B/C/D tách ra bảng `phuong_an`, các câu bằng chứng đầu vào tách ra bảng `nhan_dinh_bang_chung`, không nhồi mảng danh sách ID phân cách dấu phẩy vào 1 ô).
> - **Đạt `2NF`**: Mọi thuộc tính không khóa đều phụ thuộc hàm đầy đủ vào toàn bộ khóa chính (bảng nối `bo_de_cau_hoi` chỉ lưu thuộc tính của đúng cặp `(bo_de_id, cau_hoi_id)` như `thu_tu`, `diem`, không lưu tên câu hỏi hay tên bộ đề ở bảng nối).
> - **Đạt `3NF`**: Không có phụ thuộc bắc cầu giữa các cột không khóa (ví dụ `nguoi_dung` chỉ lưu `vai_tro_id` chứ không lưu lặp lại `ten_vai_tro`; `cau_tra_loi` không lưu lặp lại cấp độ hay kỹ năng của câu hỏi; các số liệu tổng hợp đối soát tính qua 4 View thay vì lưu cột dư thừa dễ lệch).

**Câu 14. Trong CSDL của em có bao nhiêu bảng cô lập (không liên kết)? Khóa ngoại kép (Composite Foreign Key) được em dùng ở đâu và để làm gì?**
> **Trả lời**: Có **0 bảng cô lập** — toàn bộ 24 bảng nối thành một đồ thị liên thông chặt chẽ qua **72 cột khóa ngoại**. Đặc biệt, ở bảng `nhan_dinh_bang_chung`, em dùng **khóa ngoại kép** tham chiếu đồng thời `(luot_lam_id, cau_tra_loi_id)` sang cặp cột duy nhất của `cau_tra_loi` để đảm bảo ở ngay tầng CSDL rằng: câu trả lời làm bằng chứng bắt buộc phải thuộc về chính lượt làm bài đầu vào đó, không bao giờ trỏ nhầm sang bài làm của học viên khác!

**Câu 15. Hãy kể tên và nêu vai trò của 4 View trong cơ sở dữ liệu của em?**
> **Trả lời**:
> 1. **`v_cau_hoi`**: Tự động lọc phiên bản câu hỏi đang xuất bản mới nhất để phục vụ các luồng học/thi nhanh và sạch.
> 2. **`v_bai_on`**: Lọc các bài ôn luyện đang đăng để nối nhanh khi tra cứu từ điển và gợi ý lộ trình.
> 3. **`v_ket_qua_hien_hanh`**: Tự động lấy lần chấm mới nhất (`MAX(lan)`) của mỗi câu trả lời trong `ket_qua_cham` (giúp khi Giảng viên chấm phúc khảo `lan = 2` thì toàn hệ thống tự nhận điểm mới mà vẫn giữ lịch sử `lan = 1` của AI).
> 4. **`v_doi_soat_nang_luong`**: Cộng toàn bộ năng lượng cấp trong `nhat_ky_thuong` trừ đi tổng `nang_luong_tru` cộng `nang_luong_hoan` trong `cau_tra_loi` để đối soát khớp 100% với cột `nguoi_dung.nang_luong`.

**Câu 16. Hai Trigger `trg_cau_hoi_bi_audio` và `trg_cau_hoi_bu_audio` trong MySQL dùng để giải quyết vấn đề thực tế gì?**
> **Trả lời**: Để ngăn rủi ro câu hỏi Nghe đưa vào phòng thi nhưng tệp âm thanh bị lệch nội dung hoặc chưa được kiểm tra. Hễ một dòng `cau_hoi` mới chèn vào chưa có audio, hoặc khi cập nhật đổi sang đường dẫn tệp audio khác, 2 Trigger `BEFORE INSERT` và `BEFORE UPDATE` tự động đặt lại `da_kiem_tra_audio = 0` ngay ở tầng MySQL, buộc Giảng viên phải nghe kiểm tra và xác nhận lại trước khi hệ thống cho phép xuất bản.

**Câu 17. Tại sao bảng `bo_de` lại chứa cả Thửa đất (`thua`), Bài học (`bai`), Cuối thửa (`cuoi_thua`) và Đề thi thử (`de_thi`) chung một bảng?**
> **Trả lời**: Vì cả 4 thực thể này đều có chung bản chất là "tập hợp câu hỏi có cấp độ HSK, trạng thái xuất bản và quản lý phiên bản (`ma_goc_id`, `phien_ban`)". Gom vào bảng `bo_de` phân biệt bằng cột `loai` và tự tham chiếu cha-con qua `thua_cha_id` giúp dùng chung duy nhất một bảng nối `bo_de_cau_hoi` và một bảng phiên làm bài `luot_lam`, thiết kế CSDL cực kỳ gọn và đồng nhất.

**Câu 18. Tại sao bảng `tu_vung` lại đặt Collation riêng `utf8mb4_0900_as_cs` cho cột `pinyin`?**
> **Trả lời**: Trong tiếng Trung, khác thanh điệu là hai từ hoàn toàn khác nhau (ví dụ `mā` = mẹ, `mǎ` = con ngựa). Nếu dùng collation không phân biệt dấu thông thường (`ai_ci`), MySQL sẽ coi `mā` và `mǎ` là trùng nhau và chặn nhập! Dùng `as_cs` (*accent-sensitive, case-sensitive*) giúp cặp khóa duy nhất `(chu_han, pinyin)` phân biệt chính xác từng thanh điệu Pinyin, còn khi người dùng gõ tìm kiếm không dấu thì hàm `fold()` ở tầng Python sẽ hỗ trợ tìm mềm dẻo.

**Câu 19. Nếu học viên mở 2 tab trình duyệt bấm "Nhận thưởng nhiệm vụ" hoặc bấm đúp "Kiểm tra đáp án" cùng một mili-giây thì sao không bị cộng năng lượng 2 lần hoặc trừ năng lượng 2 lần?**
> **Trả lời**: Em kết hợp 2 chốt bảo vệ đồng thời ở tầng CSDL:
> 1. Khóa dòng bi quan **`SELECT ... FOR UPDATE`** trên dòng `luot_lam` / `nguoi_dung` trong giao dịch để các request đến cùng lúc phải xếp hàng tuần tự, request sau thấy `xac_nhan_luc IS NOT NULL` sẽ trả lại ngay kết quả đã chấm mà không trừ lần 2.
> 2. Ràng buộc khóa duy nhất **`UNIQUE INDEX`** trên bảng `nhat_ky_thuong` (theo người dùng + ngày + nhiệm vụ, hoặc người dùng + mã gốc bộ đề cho KN) chặn cứng ở mức vật lý không thể chèn 2 dòng thưởng trùng nhau.

---

### Nhóm 4: Nghiệp vụ Học viên — Đầu vào, Ôn luyện, Năng lượng, Sổ tay & Thi thử (Câu 20 – 27)

**Câu 20. Giải thích ngắn gọn thuật toán thích ứng của bài Đánh giá đầu vào 8 câu? Tại sao chỉ cần 8 câu mà định vị được từ HSK 1 đến HSK 4?**
> **Trả lời**: Thay vì bắt người mới làm đề dài hàng chục câu dễ nản, em dùng cơ chế **thích ứng theo cặp (Adaptive Testing)** tại `adaptive_rules.py`:
> - 3 cặp đầu (`1-2 Từ vựng`, `3-4 Đọc`, `5-6 Nghe`) luôn thử ở mốc giữa là **HSK 2**: làm đúng câu lẻ thì câu chẵn nhảy lên thử **HSK 3**, làm sai hoặc bấm *Chưa biết* thì hạ xuống kiểm tra nền **HSK 1**.
> - Kết quả 4 câu đầu tiên tiếp tục quyết định cấp độ từ **HSK 1 đến HSK 4** cho câu 7 (`dich_cau` chấm bằng AI) và câu 8 (`sap_xep` ngữ pháp). Cuối bài, hàm `propose_starting_level_order()` chốt cấp khởi đầu thận trọng để học viên không bị ngợp.

**Câu 21. Làm sao em biết thuật toán rẽ nhánh 8 câu đầu vào không có nhánh lỗi nào bị kẹt?**
> **Trả lời**: Vì logic rẽ nhánh được tách thành hàm thuần không phụ thuộc mạng hay DB trong `adaptive_rules.py`, em đã viết kiểm thử tự động tại `backend/tests/unit/test_adaptive_placement.py` quét vét cạn toàn bộ **`4^6 = 4.096` tổ hợp đúng/sai** có thể xảy ra để chứng minh 100% trường hợp đều ra cấp HSK hợp lệ từ 1 đến 4.

**Câu 22. Nút "Học ngay bài ưu tiên" trên Trang chủ Học viên chọn bài bằng AI hay bằng thuật toán Backend?**
> **Trả lời**: Việc **chọn bài nào** được quyết định 100% tất định bởi hàm `select_today_lesson()` của Backend (`recommendation_rules.py`) theo 5 mức ưu tiên dựa trên ma trận số liệu thật: *(1) Hổng nền tảng `<50%` có từ 2 lỗi → (2) Sai lặp lại `<60%` → (3) Đúng nhưng phụ thuộc gợi ý → (4) Ôn bài cũ quá 7 ngày / Sổ tay đến hạn → (5) Bài mới kế tiếp*. Nhờ Backend chọn nên bài được gợi ý luôn tồn tại thật và đang mở khóa, không bao giờ gặp lỗi AI gợi ý nhầm bài đang khóa.

**Câu 23. Cơ chế chống học vẹt trong lúc làm bài Ôn luyện của em hoạt động như thế nào?**
> **Trả lời**: Có 3 lớp chống học vẹt:
> 1. Mỗi lượt làm bài sinh `seed_xao` xáo trộn thứ tự câu và đảo vị trí các phương án A/B/C/D nên không thể nhớ vẹt "câu 1 chọn A".
> 2. Thẻ từ vựng lật 3D và lời giải chỉ mở khóa **sau khi đã bấm Kiểm tra** câu đó.
> 3. Nếu bài chưa đạt phải bấm **Làm lại (`lam_lai`)**, hàm `get_attempt()` trong `lesson_service.py` tự động **ẩn Pinyin** trên câu hỏi và các phương án chữ Hán, đồng thời hiển thị thêm câu ví dụ ngữ cảnh để buộc học viên nhìn mặt chữ Hán thật.

**Câu 24. Cơ chế Bình năng lượng theo trình độ (`5 → 6 → 8 → 10`) và hồi năng lượng hoạt động ra sao?**
> **Trả lời**: Trần năng lượng mở rộng theo trình độ HSK chính thức của học viên: **HSK 1 có 5, HSK 2 có 6, HSK 3 có 8 và HSK 4 có 10** (vì bài cấp cao dài và khó hơn, đồng thời tạo động lực thăng cấp). Khi làm sai trong bài học mới trừ 1 năng lượng; còn ôn lại bài đã đạt, ôn Sổ tay và Thi thử hoàn toàn miễn phí. Khi hết năng lượng, học viên không bị chặn học mà có thể: (1) Ôn một lượt Sổ tay đạt **từ 80% câu đúng** để hồi ngay `+1` năng lượng không giới hạn lần trong ngày, (2) Nhận thưởng từ 3 Nhiệm vụ ngày (`+1`/nhiệm vụ), (3) Hoàn thành 10/10 câu bài Cuối thửa (`+1`), hoặc (4) Sang ngày mới tự hồi đầy bình.

**Câu 25. Thuật toán Lặp lại ngắt quãng (Spaced Repetition) trong Sổ tay câu sai được hiện thực như thế nào?**
> **Trả lời**: Mỗi khi học viên làm sai một câu ở bất kỳ đâu, câu gốc `cau_hoi_goc_id` được đưa vào bảng `so_tay` ở trạng thái **`can_on`** (đến hạn ngay hôm nay). Khi vào ôn Sổ tay và tự làm đúng lần 1 (không bấm xem lời giải trước), câu chuyển sang **`cho_on_lai`** và hẹn `ngay_on_tiep = CURDATE() + INTERVAL 1 DAY`. Sang ngày hôm sau trở đi quay lại làm đúng lần nữa thì câu mới chính thức đạt **`da_cung_co`** và thưởng `+1 KN`; nếu làm sai ở bất kỳ bước nào sẽ quay về `can_on` để ôn lại từ đầu.

**Câu 26. Làm thế nào học viên nâng trình độ chính thức từ HSK 2 lên HSK 3?**
> **Trả lời**: Hàm `current_proficiency()` trong `path_view.py` mở 2 con đường minh bạch:
> - **Cách 1 (Qua Thi thử)**: Đạt chuẩn kỳ thi thử HSK 2 (từ `120/200` điểm trở lên; với HSK 3–4 là từ `180/300` điểm).
> - **Cách 2 (Qua Lộ trình ôn)**: Hoàn thành bài kiểm tra Vượt chặng mở khóa đủ cả **4 kỹ năng** (*Nghe, Đọc, Từ vựng, Viết*) lên HSK 3.
> Ngay khi đạt 1 trong 2 cách, hệ thống tự động mở khóa toàn bộ HSK 3 và nâng bình năng lượng từ `6` lên `8` (`thang_cap_nl`).

**Câu 27. Phòng Thi thử HSK của em chống gian lận và mô phỏng thi máy tính thật (`HSK iBT`) bằng những cơ chế nào?**
> **Trả lời**: (1) Không cho học viên biết trước hay tự chọn mã đề — Backend tự rút ngẫu nhiên đề theo trình độ (`start_random_exam`), F5 vẫn giữ nguyên đề đó; (2) Đồng hồ tính theo giờ gốc MySQL Server chứ không tin đồng hồ máy khách; (3) Khóa phần thi một chiều `Nghe → Đọc → Viết` ở Backend (`advance_section`); (4) Băng nghe chuẩn 1.0x khóa thanh tua; (5) Giám sát toàn màn hình — rời tab hoặc thu nhỏ cửa sổ đủ 3 lần sẽ tự động cưỡng chế nộp bài ngay lập tức.

---

### Nhóm 5: Nghiệp vụ Giảng viên & Quản trị viên (Câu 28 – 34)

**Câu 28. Nếu một câu hỏi đã đăng và đã có 50 học viên làm bài, nay Giảng viên vào sửa lại nội dung hoặc đổi đáp án đúng thì chuyện gì xảy ra với 50 bài làm cũ?**
> **Trả lời**: 50 bài làm cũ **hoàn toàn được giữ nguyên vẹn, không bị sai lệch lịch sử**! Nhờ thiết kế **Quản lý phiên bản (`ma_goc_id`, `phien_ban`)** tại hàm `update_question_content()` (`save_question.py`): khi sửa câu hỏi đã đăng hoặc đã có người làm, hệ thống không `UPDATE` đè dòng cũ mà `INSERT` dòng mới với `phien_ban + 1` cùng `ma_goc_id`. Các lượt làm cũ vẫn khóa ngoại trỏ vào `id` của `phien_ban = 1`, còn các lượt làm mới về sau sẽ tự lấy `phien_ban = 2` qua `v_cau_hoi`.

**Câu 29. Trong công cụ AI tạo đề thi của Giảng viên (`AI Exam Studio`), làm sao đảm bảo AI không tạo ra câu hỏi sai đáp án hoặc dùng từ quá khó vượt cấp HSK?**
> **Trả lời**: Em xây dựng bộ kiểm định tự động `exam_checks.py` kết hợp `exam_job_service.py` gắn **Đèn giao thông (Đỏ / Vàng / Xanh)** trước khi cho Giảng viên duyệt:
> - Hệ thống cho một lượt kiểm tra độc lập giải thử lại câu hỏi không nhìn đáp án (`solve_check`): nếu giải ra khác đáp án đề hoặc thiếu file nghe/hình thì bật **Đèn Đỏ** chặn cứng không cho xuất bản.
> - Hệ thống tách từ chữ Hán đối chiếu với bảng `tu_vung` của cấp đó (`outside_words`): nếu có từ vượt cấp thì bật **Đèn Vàng** cảnh báo vị trí từ vượt cấp cho Giảng viên cân nhắc sửa. Chỉ khi không còn Đèn Đỏ và Giảng viên bấm Duyệt thì đề mới được lưu vào CSDL.

**Câu 30. Hệ thống tự động tạo băng nghe phần Nghe cho cả đề thi HSK như thế nào?**
> **Trả lời**: Trong `exam_authoring/services/ai_media_service.py` và `listening_audio.py`: hội thoại nhiều nhân vật được tách vai Nam/Nữ để tổng hợp giọng đọc tiếng Trung tự nhiên (cấp HSK 1–2 đọc tốc độ chậm hơn, HSK 1–3 tự động lặp 2 lần kèm khoảng nghỉ giây chuẩn giữa các câu), sau đó `build_for_exam_db()` ghép nối lời dẫn đầu đề và toàn bộ các câu Nghe thành 1 tệp âm thanh liên tục duy nhất gắn vào `bo_de.tep_audio_chung`.

**Câu 31. Khi học viên không đồng ý với điểm AI chấm câu Viết mở và gửi phúc khảo, Giảng viên chấm lại thì hệ thống cập nhật những gì?**
> **Trả lời**: Tại hàm `decide()` trong `writing_review/services/review_service.py`, tất cả diễn ra tự động trong một giao dịch:
> 1. Thêm dòng lần chấm mới `lan + 1, nguon = 'giang_vien'` vào `ket_qua_cham` (không xóa điểm AI cũ `lan = 1` để lưu đối chứng).
> 2. Nếu là bài Thi thử: tự tính lại tổng điểm đề thi và cập nhật mở khóa cấp độ nếu đủ điểm đậu.
> 3. Nếu là bài Ôn luyện và điểm mới đạt ngưỡng qua câu: hàm `_reconcile_practice_benefits()` tự động **hoàn lại 1 năng lượng đã trừ** (`nang_luong_hoan`), xóa câu khỏi Sổ tay nếu không còn lần sai nào khác, và tự động cộng bù `+10/+20 KN` nếu cả bài học đó đạt trọn vẹn!

**Câu 32. Nếu có 2 Giảng viên cùng bấm vào xử lý 1 báo lỗi câu hỏi hoặc 1 đơn phúc khảo bài Viết cùng lúc thì sao?**
> **Trả lời**: Cả hai phân hệ `lecturer_reports.py` và `writing_review/services/review_service.py` đều có bước **Nhận xử lý (`claim`)** sử dụng `SELECT ... FOR UPDATE`: Giảng viên bấm trước sẽ ghi `nguoi_xu_ly_id` và `nhan_luc = NOW()`, Giảng viên thứ hai bấm chậm hơn vài mili-giây sẽ nhận thông báo `409 Conflict ("Báo lỗi đang do giảng viên khác xử lý")`, không bao giờ xảy ra tình trạng dẫm chân ghi đè kết quả của nhau.

**Câu 33. Quản trị viên cấp tài khoản cho Giảng viên mới bằng quy trình nào?**
> **Trả lời**: Trang đăng ký công khai chỉ tạo tài khoản `hoc_vien`. Để thêm Giảng viên, Quản trị viên hoặc chuyển vai trò một tài khoản hiện có (`POST /api/quan-tri/tai-khoan/{id}/vai-tro`), hoặc tạo trực tiếp tại `POST /api/quan-tri/giang-vien` (`lecturer_invite.create_lecturer`), hệ thống tự tạo tài khoản vai trò `giang_vien`, ghi vào `nhat_ky_quan_tri` và gửi email mời kèm liên kết đặt mật khẩu qua SMTP.

**Câu 34. Làm sao đảm bảo Nhật ký quản trị (`nhat_ky_quan_tri`) không bị sửa xóa phi tang?**
> **Trả lời**: Ở tầng ứng dụng, bảng `nhat_ky_quan_tri` hoàn toàn **chỉ có thao tác `INSERT` (nằm chung giao dịch với hành động khóa/mở/đổi quyền) và `SELECT`**, tuyệt đối không viết bất kỳ hàm hay API `UPDATE` / `DELETE` nào. Ở tầng CSDL, các khóa ngoại đều để `ON DELETE RESTRICT` nên cũng không thể xóa tài khoản đã từng tham gia thao tác quản trị.

---

### Nhóm 6: Tích hợp AI, Chống Ảo giác, Xử lý Ngoại lệ & Câu Hỏi Thực Hành Sửa Nhanh (Câu 35 – 40)

**Câu 35. Ranh giới giữa Backend và AI trong hệ thống của em được phân định như thế nào? AI có được tự cộng điểm hay mở khóa bài học không?**
> **Trả lời**: Nguyên tắc cốt lõi của em là **Backend giữ 100% quyền quyết định nghiệp vụ**: chấm trắc nghiệm/ghép câu, trừ/hồi năng lượng, cộng KN, kiểm tra điều kiện mở khóa, chọn bài học ưu tiên đều do code Python và CSDL thực thi tất định. AI chỉ tham gia ở các tác vụ ngôn ngữ tự nhiên gồm: (1) Chấm và nhận xét câu dịch/viết tự luận theo khung rubric cố định, (2) Giải thích lỗi sai trong *Hỏi Xiang* **sau khi học viên đã nộp câu**, và (3) Soạn nháp câu hỏi/đề thi chờ Giảng viên duyệt.

**Câu 36. Tại sao trong code của em luôn gọi `db.rollback()` hoặc đóng giao dịch đọc TRƯỚC KHI gọi sang OpenAI API?**
> **Trả lời**: Một lệnh gọi OpenAI qua mạng Internet có thể mất từ 2 đến 10 giây. Nếu vừa mở khóa dòng MySQL vừa ngồi chờ OpenAI trả lời thì kết nối CSDL sẽ bị chiếm giữ lâu, gây nghẽn Connection Pool và làm chậm người dùng khác. Vì vậy em luôn đọc dữ liệu ra biến Python, kết thúc phiên đọc CSDL trước, gọi OpenAI xong xuôi rồi mới mở giao dịch cực ngắn (vài mili-giây) để ghi kết quả xuống MySQL.

**Câu 37. Nếu lúc đang bảo vệ mà mạng Internet chập chờn hoặc OpenAI hết hạn mức / trả về JSON sai định dạng thì hệ thống có bị sập lỗi 500 trắng trang không?**
> **Trả lời**: Hoàn toàn không bị sập! Cổng `app/integrations/ai/client.py` có timeout và bắt mọi ngoại lệ kết nối:
> - Ở bài Đánh giá đầu vào và Ôn luyện câu viết: hệ thống tự động chuyển sang bộ chấm đối khớp từ khóa/cấu trúc dự phòng (fallback) để học viên vẫn nộp bài và nhận lộ trình bình thường.
> - Ở câu `viet_mo` trong Thi thử nếu AI lỗi: hệ thống ghi trạng thái lần chấm là `'loi'` và đưa tự động vào hàng đợi **Chấm bài Viết** trên bảng Tổng quan của Giảng viên để Giảng viên chấm tay bổ sung!
> - Mọi đầu ra JSON của AI đều được lọc sạch và kiểm tra lại (ví dụ loại bỏ số câu bằng chứng ngoài `1..8`).

**Câu 38. Làm sao tránh việc học viên lạm dụng trợ giảng AI "Hỏi Xiang" để hỏi đáp án ngay trong lúc đang làm bài thi hoặc chưa trả lời câu hỏi?**
> **Trả lời**: Thứ nhất, trong phòng Thi thử HSK đang làm bài, giao diện và API hoàn toàn không mở tính năng Hỏi Xiang. Thứ hai, ở bài Ôn luyện và Sổ tay, hàm `ask_xiang()` ở Backend kiểm tra cứng điều kiện `cau_tra_loi.xac_nhan_luc IS NOT NULL` — nếu câu đó chưa bấm Kiểm tra mà cố tình gọi API `/api/hoi-xiang`, Backend từ chối ngay với mã `409 Conflict`!

**Câu 39. Hệ thống của em kiểm thử tự động (Automated Testing) những phần nào?**
> **Trả lời**: Thư mục `backend/tests/` có bộ kiểm thử tự động bằng `pytest` gồm kiểm thử đơn vị (`unit/`) và tích hợp (`integration/`), kiểm tra: 4.096 kịch bản rẽ nhánh đầu vào thích ứng, thuật toán chọn bài học hôm nay, bộ chấm khách quan các dạng câu HSK, quy tắc phiên bản câu hỏi & Trigger âm thanh, và kiểm thử giao dịch Savepoint đối soát cân bằng tuyệt đối của bình năng lượng `5-6-8-10` với View `v_doi_soat_nang_luong`.

**Câu 40. *(Câu thực hành ăn điểm 10)* Nếu bây giờ Hội đồng yêu cầu em mở code đổi trực tiếp 1 tham số nhỏ (ví dụ đổi trần năng lượng HSK 1, hoặc đổi ngưỡng 80% hồi năng lượng Sổ tay, hoặc đổi điểm đậu cấp HSK) thì em mở đúng file nào?**
> **Trả lời nhanh 3 vị trí quan trọng nhất**:
> 1. **Đổi trần năng lượng theo cấp HSK (`5, 6, 8, 10`)**: Bấm `Ctrl + P` mở [path_view.py](file:///d:/HSK_AI/backend/app/modules/practice/services/path_view.py#L20-L30) → sửa dictionary `ENERGY_BY_ORDER = {1: 5, 2: 6, 3: 8, 4: 10}`.
> 2. **Đổi ngưỡng `80%` câu đúng để hồi `+1` năng lượng Sổ tay**: Bấm `Ctrl + P` mở [notebook_service.py](file:///d:/HSK_AI/backend/app/modules/mistake_notebook/services/notebook_service.py#L22-L26) → sửa hằng số `RECOVERY_MIN_RATIO = 0.8`.
> 3. **Đổi thang điểm hoặc điểm đậu của cấp HSK (`120/200`, `180/300`)**: Không cần sửa code cứng vì được lưu chuẩn hóa `3NF` ngay trong bảng `cap_do` (hoặc chỉnh trực tiếp trên giao diện Giảng viên tại màn hình `/giang-vien/cap-do`!).
