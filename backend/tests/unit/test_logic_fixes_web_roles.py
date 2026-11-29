"""Kiểm thử đơn vị các lỗi phát hiện khi đóng vai Học viên trên web:
- Hỏi Xiang gọi phương án theo đúng thứ tự/nhãn học viên thấy (đã xáo trộn theo seed).
- Đánh giá đầu vào mở khóa cấp theo bằng chứng của từng kỹ năng, không mở đồng loạt cả 4 kỹ năng.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.grading import displayed_choice_labels, shuffle_choice_options
from app.modules.practice.services import path_view

LEVELS = [{"id": 11, "thu_tu": 1}, {"id": 12, "thu_tu": 2}, {"id": 13, "thu_tu": 3}, {"id": 14, "thu_tu": 4}]


def _choice_q():
    q = {"id": 5, "dang": "chon_mot", "cau_cha_id": None}
    opts = {5: {"lua_chon": [{"id": i, "noi_dung": t, "tep_hinh": None, "la_dap_an_dung": i == 2}
                             for i, t in ((1, "小王"), (2, "李明"), (3, "王老师"))], "chap_nhan": []}}
    return q, opts


class DisplayedLabelsTest(unittest.TestCase):
    def test_labels_follow_shuffled_screen_order(self):
        q, opts = _choice_q()
        seed = 123457
        screen = [o["id"] for o in shuffle_choice_options(q, opts, seed)]
        shown = displayed_choice_labels(q, opts, seed, numbered=True)
        self.assertEqual([o["id"] for _, o in shown], screen)
        self.assertEqual([lab for lab, _ in shown], ["1", "2", "3"])

    def test_mock_exam_keeps_letters_and_original_order(self):
        q, opts = _choice_q()
        shown = displayed_choice_labels(q, opts, None, numbered=False)
        self.assertEqual([(lab, o["id"]) for lab, o in shown], [("A", 1), ("B", 2), ("C", 3)])


class _Rows:
    def __init__(self, rows):
        self.rows = rows

    def mappings(self):
        return self

    def all(self):
        return self.rows


class _Db:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, *_a, **_k):
        return _Rows(self.rows)


def _ans(skill, cap, diem, dang="chon_mot", tt="da_tra_loi"):
    return {"ky_nang": skill, "cap_do_id": cap, "dang": dang, "nguong_dat": None, "trang_thai_thao_tac": tt, "diem": diem}


class PlacementSkillUnlockTest(unittest.TestCase):
    def test_weak_listening_only_opens_hsk1(self):
        rows = [_ans("tu_vung", 12, 1), _ans("tu_vung", 13, 1), _ans("doc", 12, 1), _ans("doc", 13, 1),
                _ans("nghe", 12, 0), _ans("nghe", 11, 0, tt="bo_qua"),
                _ans("viet", 14, 10, dang="dich_cau"), _ans("viet", 14, 1, dang="sap_xep")]
        caps = path_view.placement_skill_orders(_Db(rows), 54, 3, LEVELS)
        self.assertEqual(caps, {"tu_vung": 3, "doc": 3, "nghe": 1, "viet": 3})

    def test_partial_evidence_caps_at_highest_correct_level(self):
        rows = [_ans("nghe", 12, 1), _ans("nghe", 13, 0)]
        self.assertEqual(path_view.placement_skill_orders(_Db(rows), 1, 3, LEVELS)["nghe"], 2)

    def test_technical_errors_only_do_not_penalise(self):
        rows = [_ans("nghe", 12, None, tt="loi_ky_thuat"), _ans("nghe", 11, None, tt="loi_ky_thuat")]
        self.assertEqual(path_view.placement_skill_orders(_Db(rows), 1, 3, LEVELS)["nghe"], 3)



class RegisterNameTest(unittest.TestCase):
    def test_extra_spaces_are_collapsed(self):
        from app.modules.auth.schemas.register_request import RegisterRequest
        body = RegisterRequest(ho_ten="  HV   Thu   Nghiem  ", email="a@b.test", password="Abcdefg123")
        self.assertEqual(body.ho_ten, "HV Thu Nghiem")

    def test_control_characters_rejected(self):
        from pydantic import ValidationError
        from app.modules.auth.schemas.register_request import RegisterRequest
        with self.assertRaises(ValidationError):
            RegisterRequest(ho_ten="A\x00B", email="a@b.test", password="Abcdefg123")


class NotebookXiangSkippedTest(unittest.TestCase):
    def test_skipped_question_cannot_ask_xiang(self):
        from app.modules.common.service_errors import ConflictError
        from app.modules.mistake_notebook.services import notebook_service as nb
        orig = (nb._attempt, nb._answers)
        nb._attempt = lambda *a, **k: {"id": 1, "nguoi_dung_id": 1, "trang_thai": "dang_lam"}
        nb._answers = lambda *a, **k: [{"cau_hoi_id": 7, "xac_nhan_luc": "x", "trang_thai_thao_tac": "bo_qua"}]
        try:
            with self.assertRaises(ConflictError):
                nb.review_context(None, 1, 1, 7)
        finally:
            nb._attempt, nb._answers = orig



class _VerDb:
    """CSDL giả cho _resolve_versions: câu 10 (gốc 10) có bản mới 11; câu 20 (gốc 20) đã ẩn hẳn."""

    def __init__(self, pinned=None):
        self.pinned = pinned or []

    def execute(self, stmt, params=None):
        sql = str(stmt)
        if "SELECT id, ma_goc_id FROM cau_hoi" in sql:
            rows = [(10, 10), (20, 20), (30, 30)]
        elif "trang_thai = 'da_dang'" in sql:
            rows = [(10, 11), (30, 30)]
        else:
            rows = self.pinned
        return _Rows(rows)


class ResolveVersionsTest(unittest.TestCase):
    ITEMS = [{"cau_hoi_id": 10, "la_cau_vi_du": 0}, {"cau_hoi_id": 20, "la_cau_vi_du": 0}, {"cau_hoi_id": 30, "la_cau_vi_du": 1}]

    def test_new_attempt_uses_latest_published_and_drops_hidden(self):
        from app.modules.grading.question_loader import _resolve_versions
        out = _resolve_versions(_VerDb(), [dict(i) for i in self.ITEMS], None)
        self.assertEqual([i["cau_hoi_id"] for i in out], [11, 30])

    def test_started_attempt_keeps_pinned_versions(self):
        from app.modules.grading.question_loader import _resolve_versions
        out = _resolve_versions(_VerDb(pinned=[(10, 10), (20, 20)]), [dict(i) for i in self.ITEMS], 99)
        self.assertEqual([i["cau_hoi_id"] for i in out], [10, 20, 30])


if __name__ == "__main__":
    unittest.main()
