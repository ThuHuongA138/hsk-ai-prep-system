import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.modules.common.service_errors import RuleError
from app.modules.exam_authoring.services import exam_service
from app.modules.practice_authoring.services import path_service
from app.modules.questions.services.question_rules import QuestionRuleError
from app.modules.writing_review.services import review_service


class LecturerGuardsTest(unittest.TestCase):
    def test_hsk1_writing_topic_is_rejected(self):
        db = MagicMock()
        db.execute.return_value.scalar_one_or_none.return_value = 1
        with self.assertRaisesRegex(RuleError, "HSK 2"):
            path_service.create_land(db, SimpleNamespace(cap_do_id=1, ky_nang="viet"), 2)
        db.commit.assert_not_called()
        db.rollback.assert_called_once()

    def test_cannot_grade_unfinished_work(self):
        for kind, checked in (("de_thi", None), ("de_thi", "checked"), ("bai", None)):
            with self.subTest(kind=kind, checked=checked):
                db = MagicMock()
                answer = {"cau_hoi_id": 1, "loai_bo_de": kind, "xac_nhan_luc": checked,
                          "trang_thai_luot": "dang_lam"}
                with patch.object(review_service, "_answer", return_value=answer), patch.object(
                    review_service, "find_question", return_value={"dang": "viet_mo"}
                ):
                    with self.assertRaisesRegex(RuleError, "đã được kiểm tra|đã được nộp"):
                        review_service.decide(db, 1, SimpleNamespace(ket_luan="sua_diem"), 2)
                db.execute.assert_not_called()
                db.rollback.assert_called_once()

    def test_can_grade_checked_practice_or_submitted_exam(self):
        for kind, state, checked in (("bai", "dang_lam", "checked"), ("de_thi", "da_nop", None)):
            with self.subTest(kind=kind):
                db = MagicMock()
                db.execute.return_value.scalar_one_or_none.return_value = 1
                answer = {"cau_hoi_id": 1, "loai_bo_de": kind, "xac_nhan_luc": checked,
                          "trang_thai_luot": state}
                with patch.object(review_service, "_answer", return_value=answer), patch.object(
                    review_service, "find_question", return_value={"dang": "viet_mo"}
                ), patch.object(review_service, "_open_report", return_value={"id": 1, "nguoi_xu_ly_id": 2}):
                    decision = SimpleNamespace(ket_luan="giu_nguyen", nhan_xet="Giữ nguyên")
                    review_service.decide(db, 1, decision, 2)
                db.commit.assert_called_once()

    def _check_exam(self, sections, source=None):
        db = MagicMock()
        db.execute.return_value.mappings.return_value.one.return_value = {"ma": "HSK2", "ten": "HSK 2"}
        exam = {"cap_do_id": 2, "thoi_luong_phut": 55, "nguon": source}
        items = []
        questions = {}
        for part, skill, count, example in sections:
            for _ in range(count):
                qid = len(items) + 1
                items.append({"cau_hoi_id": qid, "phan": part, "la_cau_vi_du": example})
                questions[qid] = {"trang_thai": "da_dang", "dung_thi_thu": True, "ky_nang": skill, "ma_goc_id": qid}
        with patch.object(exam_service, "_load_draft", return_value=exam), patch.object(
            exam_service, "list_items", return_value=items
        ), patch.object(exam_service, "_question_scope", side_effect=lambda _db, qid: (questions[qid], None)):
            return exam_service._check_exam_for_publication(db, 1)

    def test_valid_exam_handles_examples_and_more_than_one_part_per_skill(self):
        sections = [(p["phan"], p["ky_nang"], p["so_cau"], False) for p in exam_service.BLUEPRINT[2]["phan"]]
        sections.append((1, "nghe", 1, True))
        self.assertTrue(self._check_exam(sections)[1])

    def test_valid_hsk2_synced_audio_structure(self):
        sections = [(1, "nghe", 5, False), (2, "nghe", 10, False), (3, "nghe", 10, False),
                    (4, "doc", 5, False), (5, "doc", 5, False), (6, "doc", 10, False),
                    (7, "doc", 5, False), (8, "viet", 5, False), (9, "viet", 5, False)]
        self.assertTrue(self._check_exam(sections)[1])

    def test_rejects_wrong_skill_distribution_even_if_total_matches(self):
        with self.assertRaisesRegex(QuestionRuleError, "Sai cấu trúc HSK 2"):
            self._check_exam([(1, "nghe", 24, False), (2, "doc", 26, False), (3, "viet", 10, False)])

    def test_rejects_multiple_skills_in_one_part(self):
        with self.assertRaisesRegex(QuestionRuleError, "nhiều kỹ năng"):
            self._check_exam([(1, "nghe", 25, False), (1, "doc", 25, False), (3, "viet", 10, False)])

    def test_rejects_wrong_part_sizes_even_if_skill_totals_match(self):
        with self.assertRaisesRegex(QuestionRuleError, "từng phần"):
            self._check_exam([(1, "nghe", 25, False), (2, "doc", 25, False), (3, "viet", 10, False)])

    def test_preparation_keeps_its_short_structure(self):
        self.assertTrue(self._check_exam([(1, "nghe", 6, False)], exam_service.PREPARATION_SOURCE)[1])
