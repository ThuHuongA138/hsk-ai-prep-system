"""Kiểm thử đơn vị các sửa lỗi logic chấm điểm:
- Ôn luyện / Thi thử: không chấm được câu Viết một cách tin cậy thì trả None (chờ Giảng viên chấm), không đoán điểm.
- Ngưỡng đạt khi bù quyền lợi: câu trắc nghiệm cần đúng (= 1), câu Viết theo nguong_dat.
"""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.common.service_errors import ConflictError
from app.modules.mock_tests.services import attempt_service as exam
from app.modules.mock_tests.services import readiness
from app.modules.practice.services import lesson_service as lesson
from app.modules.writing_review.services import review_service as review


def _q(**kw):
    base = {"id": 1, "dang": "viet_mo", "noi_dung": "用“学习”造句", "diem_toi_da": 10, "nguong_dat": 6,
            "dich_nghia": "", "tu_bat_buoc": "", "tieu_chi_mo_ta": "", "mo_ta_hinh": ""}
    base.update(kw)
    return base


def _opts(*accepted):
    return {1: {"chap_nhan": [{"noi_dung": a} for a in accepted], "lua_chon": []}}


class _AiOff(unittest.TestCase):
    def setUp(self):
        self._orig = (lesson.ai_ready, exam.ai_ready)
        lesson.ai_ready = lambda: False
        exam.ai_ready = lambda: False

    def tearDown(self):
        lesson.ai_ready, exam.ai_ready = self._orig


class PracticeWritingFallbackTest(_AiOff):
    def test_exact_match_gets_full_score(self):
        graded = lesson._grade_open_writing(_q(), _opts("我每天学习汉语。"), "我每天学习汉语。")
        self.assertEqual(graded[0], 10.0)

    def test_unsure_answer_is_pending_not_wrong(self):
        self.assertIsNone(lesson._grade_open_writing(_q(), _opts("我每天学习汉语。"), "我喜欢在图书馆学习。"))

    def test_missing_required_word_fails_only_for_open_writing(self):
        graded = lesson._grade_open_writing(_q(tu_bat_buoc="学习"), _opts("我每天学习汉语。"), "我喜欢看书。")
        self.assertLess(graded[0], 6)
        # Dịch Trung → Việt: bài làm tiếng Việt không chứa từ Hán bắt buộc là bình thường, không đánh trượt
        translate = _q(dang="dich_cau", tu_bat_buoc="学习", dich_nghia="Tôi học tiếng Trung mỗi ngày")
        self.assertIsNone(lesson._grade_open_writing(translate, _opts(), "Mỗi ngày tôi đều học tiếng Hoa"))

    def test_pending_feedback_hides_answer(self):
        answer = {"trang_thai_thao_tac": "da_tra_loi", "phuong_an_chon_id": None, "van_ban": "我喜欢学习。", "diem": None}
        fb = lesson._feedback(_q(), _opts("我每天学习汉语。"), answer, 0)
        self.assertTrue(fb["cho_cham"])
        self.assertFalse(fb["dung"])
        self.assertEqual(fb["dap_an_chap_nhan"], [])


class ExamWritingFallbackTest(_AiOff):
    def test_any_chinese_text_no_longer_gets_high_score(self):
        self.assertIsNone(exam._grade_single_exam_writing(_q(), _opts("我每天学习汉语。"), "天天天天天天"))

    def test_exact_match_and_missing_word_are_still_decided(self):
        self.assertEqual(exam._grade_single_exam_writing(_q(), _opts("我每天学习汉语。"), "我每天学习汉语。")[0], 10.0)
        self.assertEqual(exam._grade_single_exam_writing(_q(tu_bat_buoc="学习"), _opts("我每天学习汉语。"), "我喜欢看书。")[0], 2.0)


class PracticeAndExamAccessTest(unittest.TestCase):
    def test_exam_requires_all_review_lessons_of_the_current_level(self):
        level = {"id": 12, "ten": "HSK 2"}
        cases = ((0, 0, 0, "chưa có bài"), (12, 8, 2, "Còn 2 bài"), (12, 8, 4, None), (12, 12, 0, None))
        for total, passed, skipped, expected in cases:
            with self.subTest(total=total, passed=passed, skipped=skipped), patch.object(
                exam.path_view, "review_progress", return_value={"tong_bai": total, "da_dat": passed, "da_vuot": skipped},
            ) as progress:
                reason = exam._exam_lock_reason(None, 1, level)
                if expected is None:
                    self.assertIsNone(reason)
                else:
                    self.assertIn(expected, reason)
                progress.assert_called_once_with(None, 1, 12)

    def test_open_lesson_requires_energy_at_every_level_for_consuming_attempts(self):
        db = Mock()
        db.execute.return_value.lastrowid = 42
        scope = {"id": 21, "cap_thu_tu": 1}
        slot = {"trang_thai": "chua_hoc"}
        with (
            patch.object(lesson, "_lesson_scope", return_value=scope),
            patch.object(lesson, "_slot_state", return_value=slot),
            patch.object(lesson.path_view, "sync_user_energy", return_value=(0, 5)),
            patch.object(lesson, "out_of_energy_message", return_value="Hết năng lượng"),
            patch.object(lesson, "load_items", return_value=([{"cau_hoi_id": 1}], {}, {})) as items,
        ):
            for level in (1, 2):
                scope["cap_thu_tu"] = level
                with self.subTest(level=level), self.assertRaisesRegex(ConflictError, "Hết năng lượng"):
                    lesson.start_lesson(db, 21, 1)
            slot["trang_thai"] = "da_xong"
            self.assertEqual(lesson.start_lesson(db, 21, 1), 42)
        items.assert_called_once_with(db, 21, resolve=True)

    def test_hsk1_deducts_energy_only_for_wrong_or_skipped_consuming_answers(self):
        cases = (
            ("hoc_moi", "sai", 2, 1),
            ("lam_lai", None, 2, 1),
            ("hoc_moi", "đúng", 2, 0),
            ("hoc_moi", "sai", 0, 0),
            ("on_lai", "sai", 2, 0),
        )
        for purpose, answer_text, energy, expected_cut in cases:
            with self.subTest(purpose=purpose, answer=answer_text, energy=energy):
                db = Mock()
                attempt = {"trang_thai": "dang_lam", "bo_de_id": 21, "muc_dich": purpose, "cap_thu_tu": 1}
                answers = [
                    {"id": 1, "cau_hoi_id": 1, "thu_tu": 1, "xac_nhan_luc": None},
                    {"id": 2, "cau_hoi_id": 2, "thu_tu": 2, "xac_nhan_luc": None},
                ]
                question = _q(dang="dien_chu", ma_goc_id=1)
                body = Mock(cau_hoi_id=1, van_ban=answer_text)
                with (
                    patch.object(lesson, "_lock", return_value=attempt),
                    patch.object(lesson, "_answers", return_value=answers),
                    patch.object(lesson, "load_items", return_value=([], {1: question}, _opts("đúng"))),
                    patch.object(lesson.path_view, "sync_user_energy", return_value=(energy, 5)),
                    patch.object(lesson.path_view, "energy_and_kn", return_value={}),
                    patch.object(lesson, "_word_for_question", return_value=None),
                    patch.object(lesson, "_feedback") as feedback,
                ):
                    lesson.check_answer(db, 42, 1, body)
                self.assertEqual(feedback.call_args.args[3], expected_cut)
                updates = [call for call in db.execute.call_args_list if "nang_luong = nang_luong - 1" in str(call.args[0])]
                self.assertEqual(len(updates), expected_cut)


class ExamSectionClockTest(unittest.TestCase):
    def test_boundaries_and_return_after_missing_a_section(self):
        schedules = {
            1: (("nghe", 15), ("doc", 20)),
            2: (("nghe", 20), ("doc", 25), ("viet", 10)),
            3: (("nghe", 28), ("doc", 30), ("viet", 20)),
            4: (("nghe", 25), ("doc", 30), ("viet", 25)),
        }
        for level, sections in schedules.items():
            total = sum(minutes for _, minutes in sections)
            paper = {"nguon": exam._TIMED_EXAM_SOURCE, "thu_tu_cap": level, "thoi_luong_phut": total}
            remaining = total * 60
            for skill, minutes in sections:
                with self.subTest(level=level, skill=skill):
                    duration = minutes * 60
                    self.assertEqual(exam._section_clock(paper, remaining), (skill, duration, duration))
                    self.assertEqual(exam._section_clock(paper, remaining - duration + 1), (skill, duration, 1))
                    remaining -= duration
            last_skill, last_minutes = sections[-1]
            self.assertEqual(exam._section_clock(paper, -1), (last_skill, last_minutes * 60, 0))

    def test_old_paper_keeps_its_total_clock(self):
        paper = {"nguon": "Đề cũ", "thu_tu_cap": 1, "thoi_luong_phut": 35}
        self.assertIsNone(exam._section_clock(paper, 1200))

    def test_readiness_uses_its_own_writing_clock(self):
        paper = {"nguon": readiness.SOURCE, "thu_tu_cap": 4, "thoi_luong_phut": 25}
        self.assertEqual(exam._section_clock(paper, 12 * 60), ("viet", 12 * 60, 12 * 60))

    def test_readiness_requires_a_pass_in_each_skill_of_one_attempt(self):
        db = Mock()
        result = db.execute.return_value.mappings.return_value.all
        rows = [
            {"id": 2, "skill": "nghe", "total": 5, "marked": 5, "points": 100},
            {"id": 2, "skill": "doc", "total": 5, "marked": 5, "points": 59},
            {"id": 1, "skill": "nghe", "total": 5, "marked": 5, "points": 59},
            {"id": 1, "skill": "doc", "total": 5, "marked": 5, "points": 100},
        ]
        result.return_value = rows
        level = {"id": 1, "thu_tu": 1}
        self.assertFalse(readiness.status(db, 1, level)["dat"])
        rows[1]["points"] = 60
        self.assertTrue(readiness.status(db, 1, level)["dat"])
        rows[1]["marked"] = 4
        self.assertTrue(readiness.status(db, 1, level)["cho_cham"])
        self.assertFalse(readiness.status(db, 1, level)["dat"])


class ReconcilePassMarkTest(unittest.TestCase):
    def test_objective_questions_pass_at_one_point(self):
        self.assertEqual(review._pass_mark({"dang": "chon_mot", "nguong_dat": None}), 1.0)
        self.assertEqual(review._pass_mark({"dang": "viet_mo", "nguong_dat": None}), 6.0)
        self.assertEqual(review._pass_mark({"dang": "dich_cau", "nguong_dat": 7}), 7.0)


if __name__ == "__main__":
    unittest.main()
