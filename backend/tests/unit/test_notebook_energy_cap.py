"""Kiểm thử đơn vị: hồi năng lượng từ Sổ tay bị giới hạn 3 lần mỗi ngày (chống ôn lặp để cày năng lượng)."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.mistake_notebook.services import notebook_service as nb


class _FakeResult:
    def __init__(self, value):
        self.value = value

    def scalar_one(self):
        return self.value


class _FakeDb:
    """Giả lập CSDL: ghi lại câu SQL và tham số, trả về số lần hồi đã dùng."""

    def __init__(self, used):
        self.used = used
        self.calls = []

    def execute(self, stmt, params=None):
        self.calls.append((str(stmt), params))
        return _FakeResult(self.used)


class NotebookEnergyCapTest(unittest.TestCase):
    def test_daily_limit_is_three(self):
        self.assertEqual(nb.RECOVERY_DAILY_LIMIT, 3)

    def test_recoveries_today_reads_ledger_of_today_for_that_user(self):
        db = _FakeDb(used=2)
        self.assertEqual(nb.recoveries_today(db, 42), 2)
        sql, params = db.calls[0]
        self.assertIn("nhat_ky_thuong", sql)
        self.assertIn("'hoi_so_tay'", sql)
        self.assertIn("CURDATE()", sql)
        self.assertEqual(params, {"u": 42})


class NotebookFeedbackAndMissionTest(unittest.TestCase):
    def test_feedback_reports_kn_only_when_granted(self):
        q = {"id": 1, "dang": "dien_chu", "cau_cha_id": None, "giai_thich": None, "dich_nghia": None, "loi_nghe": None}
        opts = {1: {"lua_chon": [], "chap_nhan": [{"noi_dung": "tôi"}]}}
        a = {"phuong_an_chon_id": None, "van_ban": "tôi", "diem": 1, "trang_thai_thao_tac": "da_tra_loi"}
        self.assertFalse(nb._feedback(q, opts, a, "da_cung_co")["kn_cung_co"])  # củng cố lại lần 2: không +KN
        self.assertTrue(nb._feedback(q, opts, a, "da_cung_co", True)["kn_cung_co"])
        skipped = {**a, "van_ban": None, "trang_thai_thao_tac": "bo_qua"}
        self.assertFalse(nb._feedback(q, opts, skipped, "can_on", True)["kn_cung_co"])

    def test_mock_exam_mission_ignores_violation_submits(self):
        from app.modules.mistake_notebook.services import missions

        db = _FakeDb(used=0)
        missions._progress(db, 7)
        exam_sql = next(sql for sql, _ in db.calls if "de_thi" in sql)
        self.assertIn("ly_do_nop IN ('nop_tay', 'het_gio')", exam_sql)


class NotebookAssistedTodayTest(unittest.TestCase):
    def test_review_skips_questions_assisted_today(self):
        # Câu đã xem lời giải / hỏi Xiang hôm nay không được đưa vào lượt ôn trong ngày (đúng cũng không tính)
        self.assertIn("xem_loi_giai_luc", nb.REVIEWABLE_FROM)
        self.assertRegex(nb.REVIEWABLE_FROM, r"AND NOT\s+EXISTS")

    def test_feedback_explains_why_correct_is_not_counted(self):
        q = {"id": 1, "dang": "dien_chu", "cau_cha_id": None, "giai_thich": None, "dich_nghia": None, "loi_nghe": None}
        opts = {1: {"lua_chon": [], "chap_nhan": [{"noi_dung": "tôi"}]}}
        a = {"phuong_an_chon_id": None, "van_ban": "tôi", "diem": 1, "trang_thai_thao_tac": "da_tra_loi"}
        self.assertEqual(nb._feedback(q, opts, a, "can_on", False, "tro_giup")["chua_tinh"], "tro_giup")
        self.assertIsNone(nb._feedback(q, opts, a, "cho_on_lai")["chua_tinh"])


if __name__ == "__main__":
    unittest.main()
