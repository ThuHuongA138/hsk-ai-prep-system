"""Kiểm thử đơn vị: hồi năng lượng từ Sổ tay bị giới hạn 3 lần mỗi ngày (chống ôn lặp để cày năng lượng)."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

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
        self.assertIn("nhat_ky_nang_luong_kinh_nghiem", sql)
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

    def test_lesson_review_mission_requires_review_of_previously_passed_lesson(self):
        from sqlalchemy import create_engine

        from app.modules.mistake_notebook.services import missions

        engine = create_engine("sqlite://")
        with engine.begin() as db:
            db.connection.driver_connection.create_function("CURDATE", 0, lambda: "2026-12-10")
            db.exec_driver_sql("CREATE TABLE noi_dung_luyen_thi (id, ma_goc_id, loai)")
            db.exec_driver_sql("""CREATE TABLE luot_lam (id, nguoi_dung_id, bo_de_id, loai_boc_cau, ap_dung_luc,
                               muc_dich, trang_thai, bat_dau_luc, nop_luc)""")
            db.exec_driver_sql("CREATE TABLE cau_hoi (id, ma_goc_id)")
            db.exec_driver_sql("CREATE TABLE cau_tra_loi (luot_lam_id, cau_hoi_id, xac_nhan_luc, trang_thai_thao_tac)")
            db.exec_driver_sql("CREATE TABLE nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, bo_de_goc_id, ly_do, luot_lam_id, tao_luc)")
            db.exec_driver_sql("INSERT INTO noi_dung_luyen_thi VALUES (11, 10, 'bai'), (12, 10, 'bai'), (21, 20, 'bai'), (30, 30, 'de_thi')")
            db.exec_driver_sql("""INSERT INTO luot_lam VALUES
                (1, 7, 11, NULL, NULL, 'hoc_moi', 'da_nop', '2026-12-10 10:00', '2026-12-10 10:05'),
                (2, 7, 21, NULL, NULL, 'on_lai', 'da_nop', '2026-12-10 10:00', '2026-12-10 10:05'),
                (3, 7, 30, NULL, NULL, NULL, 'da_nop', '2026-12-10 10:00', '2026-12-10 10:05'),
                (4, 7, 12, NULL, NULL, 'on_lai', 'da_nop', '2026-12-10 11:00', '2026-12-10 11:05')""")
            db.exec_driver_sql("INSERT INTO cau_tra_loi VALUES (1, 1, NULL, 'da_tra_loi'), (2, 1, NULL, 'da_tra_loi'), (3, 1, NULL, 'da_tra_loi'), (4, 1, NULL, 'bo_qua')")
            db.exec_driver_sql("INSERT INTO nhat_ky_nang_luong_kinh_nghiem VALUES (7, 10, 'kn_bai', 1, '2026-12-10 10:05'), (7, 20, 'kn_bai', 2, '2026-12-10 10:05')")
            self.assertEqual(missions._progress(db, 7)["nv_thi_thu"], 0)
            db.exec_driver_sql("UPDATE cau_tra_loi SET trang_thai_thao_tac = 'da_tra_loi' WHERE luot_lam_id = 4")
            self.assertEqual(missions._progress(db, 7)["nv_thi_thu"], 1)

    def test_lesson_review_mission_only_shows_when_available_or_completed(self):
        from app.modules.mistake_notebook.services import missions

        db = Mock()
        db.execute.return_value.all.return_value = []
        db.execute.return_value.scalar_one.return_value = 0
        progress = {"nv_so_tay": 0, "nv_on_luyen": 0, "nv_thi_thu": 0}
        with (
            patch.object(missions.path_view, "sync_user_energy", return_value=(0, 5)),
            patch.object(missions, "_progress", return_value=progress),
            patch.object(missions, "_reviewable", return_value=0),
            patch.object(missions, "_review_lesson", return_value=None) as review_lesson,
        ):
            self.assertEqual(len(missions.list_missions(db, 7)["nhiem_vu"]), 1)
            review_lesson.return_value = 10
            item = missions.list_missions(db, 7)["nhiem_vu"][1]
            self.assertEqual(item["ten"], "Ôn lại 1 bài đã đạt")
            self.assertEqual(item["bai_ma_goc_id"], 10)
            review_lesson.return_value = None
            progress["nv_thi_thu"] = 1
            self.assertTrue(missions.list_missions(db, 7)["nhiem_vu"][1]["xong"])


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
