"""Nhiệm vụ "Hoàn thành 1 bài Ôn luyện" (K5b): bài đã nộp, có ít nhất 1 câu được trả lời là tính, không cần đúng hết.

Chạy trên CSDL thật trong một giao dịch rồi rollback, không để lại dữ liệu thử.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import text

from app.database.session import engine
from app.modules.mistake_notebook.services import missions


class MissionOnLuyenTest(unittest.TestCase):
    def setUp(self):
        try:
            self.conn = engine.connect()
        except Exception as error:  # pragma: no cover - máy không có CSDL
            self.skipTest(f"Không kết nối được CSDL: {error}")
        self.trans = self.conn.begin()
        self.addCleanup(self.conn.close)
        self.addCleanup(self.trans.rollback)
        self.uid = self.conn.execute(text("SELECT id FROM nguoi_dung WHERE email = 'hv.thu@xianglingo.test'")).scalar()
        self.noi_dung_luyen_thi = self.conn.execute(text("SELECT id FROM noi_dung_luyen_thi WHERE loai = 'bai' LIMIT 1")).scalar()
        self.qids = [r[0] for r in self.conn.execute(text("SELECT id FROM cau_hoi WHERE cau_cha_id IS NULL LIMIT 2")).all()]
        if self.uid is None or self.noi_dung_luyen_thi is None or len(self.qids) < 2:
            self.skipTest("Thiếu tài khoản thử, bài Ôn luyện hoặc câu hỏi")
        self.before = missions._progress(self.conn, self.uid)["nv_on_luyen"]

    def _submit(self, states):
        luot = int(self.conn.execute(text("""
            INSERT INTO luot_lam (nguoi_dung_id, bo_de_id, trang_thai, nop_luc, ly_do_nop)
            VALUES (:u, :b, 'da_nop', NOW(), 'nop_tay')"""), {"u": self.uid, "b": self.noi_dung_luyen_thi}).lastrowid)
        for i, (qid, tt) in enumerate(zip(self.qids, states), start=1):
            self.conn.execute(text("""
                INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao, trang_thai_thao_tac)
                VALUES (:l, :q, :t, 1, :tt)"""), {"l": luot, "q": qid, "t": i, "tt": tt})

    def test_lesson_with_wrong_or_skipped_answers_counts(self):
        # Câu trả lời chưa có điểm (sai hoặc chờ chấm) và 1 câu bỏ qua: vẫn tính là hoàn thành
        self._submit(["da_tra_loi", "bo_qua"])
        self.assertEqual(missions._progress(self.conn, self.uid)["nv_on_luyen"], self.before + 1)

    def test_lesson_all_skipped_does_not_count(self):
        self._submit(["bo_qua", "bo_qua"])
        self.assertEqual(missions._progress(self.conn, self.uid)["nv_on_luyen"], self.before)


if __name__ == "__main__":
    unittest.main()
