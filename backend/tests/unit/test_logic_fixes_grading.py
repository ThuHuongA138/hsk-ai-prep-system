"""Kiểm thử đơn vị các sửa lỗi logic chấm điểm:
- Ôn luyện / Thi thử: không chấm được câu Viết một cách tin cậy thì trả None (chờ Giảng viên chấm), không đoán điểm.
- Ngưỡng đạt khi bù quyền lợi: câu trắc nghiệm cần đúng (= 1), câu Viết theo nguong_dat.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.mock_tests.services import attempt_service as exam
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


class ReconcilePassMarkTest(unittest.TestCase):
    def test_objective_questions_pass_at_one_point(self):
        self.assertEqual(review._pass_mark({"dang": "chon_mot", "nguong_dat": None}), 1.0)
        self.assertEqual(review._pass_mark({"dang": "viet_mo", "nguong_dat": None}), 6.0)
        self.assertEqual(review._pass_mark({"dang": "dich_cau", "nguong_dat": 7}), 7.0)


if __name__ == "__main__":
    unittest.main()
