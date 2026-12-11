"""Quy tắc kiểu Khan Academy (30/11/2026):
- Nhiệm vụ Sổ tay chỉ đòi số câu ôn được ngay (không tính câu đã củng cố).
- "Tự làm đúng" dùng chung cho củng cố và hồi năng lượng: được Xiang / lời giải hỗ trợ TRƯỚC khi trả lời thì không tính,
  xem lời giải SAU khi trả lời vẫn tính.
- Kiểm tra vượt / Bắt đầu cấp / Vượt chặng: 1 lượt/ngày, tính cả lượt bỏ dở.

Chạy trên CSDL thật trong một giao dịch rồi rollback, không để lại dữ liệu thử.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import text

from app.database.session import engine
from app.modules.mistake_notebook.services import notebook_service as nb


class KhanRulesTest(unittest.TestCase):
    def setUp(self):
        try:
            self.conn = engine.connect()
        except Exception as error:  # pragma: no cover - máy không có CSDL
            self.skipTest(f"Không kết nối được CSDL: {error}")
        self.trans = self.conn.begin()
        self.addCleanup(self.conn.close)
        self.addCleanup(self.trans.rollback)
        self.db = self.conn
        self.uid = self.db.execute(text("SELECT id FROM nguoi_dung WHERE email = 'hv.thu@xianglingo.test'")).scalar()
        if self.uid is None:
            self.skipTest("Thiếu tài khoản thử")

    def _free_roots(self, n):
        """Câu gốc ôn được (đang đăng, chấm tự động, thuộc bài Ôn luyện) mà học viên chưa có trong Sổ tay."""
        rows = self.db.execute(text(f"""
            SELECT DISTINCT q.ma_goc_id FROM cau_hoi q
            JOIN noi_dung_luyen_thi_cau_hoi i ON i.cau_hoi_id = q.id JOIN noi_dung_luyen_thi b ON b.id = i.bo_de_id
            WHERE b.loai IN ('bai', 'cuoi_chu_de') AND q.trang_thai = 'da_dang' AND q.dang IN {nb.GRADABLE}
              AND NOT EXISTS(SELECT 1 FROM so_tay_cau_sai s WHERE s.nguoi_dung_id = :u AND s.cau_hoi_goc_id = q.ma_goc_id)
            LIMIT {n}"""), {"u": self.uid}).scalars().all()
        if len(rows) < n:
            self.skipTest("Không đủ câu hỏi để thử")
        return [int(r) for r in rows]

    def _note(self, root, state):
        self.db.execute(text("""INSERT INTO so_tay_cau_sai (nguoi_dung_id, cau_hoi_goc_id, trang_thai, han_on, cap_nhat_luc)
                                VALUES (:u, :g, :t, CURDATE(), NOW())"""), {"u": self.uid, "g": root, "t": state})

    def _review_answer(self, root, answered_at="NOW()"):
        qid = self.db.execute(text("SELECT id FROM cau_hoi WHERE ma_goc_id = :g ORDER BY phien_ban DESC LIMIT 1"),
                              {"g": root}).scalar()
        luot = int(self.db.execute(text(f"""
            INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, trang_thai, nop_luc, ly_do_nop)
            VALUES (:u, 'so_tay', 'da_nop', {answered_at}, 'nop_tay')"""), {"u": self.uid}).lastrowid)
        ans = int(self.db.execute(text(f"""
            INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao, trang_thai_thao_tac, xac_nhan_luc)
            VALUES (:l, :q, 1, 1, 'da_tra_loi', {answered_at})"""), {"l": luot, "q": qid}).lastrowid)
        self.db.execute(text("""INSERT INTO ket_qua_cham_cau_tra_loi (cau_tra_loi_id, lan, nguon, trang_thai, phien_ban_luu, diem)
                                VALUES (:a, 1, 'code', 'hoan_tat', 0, 1)"""), {"a": ans})
        return luot, ans

    def test_mission_target_ignores_consolidated_questions(self):
        before = nb.reviewable_count(self.db, self.uid)
        a, b = self._free_roots(2)
        self._note(a, "da_cung_co")
        self.assertEqual(nb.reviewable_count(self.db, self.uid), before)
        self._note(b, "can_on")
        self.assertEqual(nb.reviewable_count(self.db, self.uid), before + 1)

    def test_solution_viewed_after_answer_still_counts(self):
        (root,) = self._free_roots(1)
        luot, ans = self._review_answer(root, "NOW() - INTERVAL 2 MINUTE")
        self.db.execute(text("UPDATE cau_tra_loi SET xem_loi_giai_luc = NOW() WHERE id = :a"), {"a": ans})
        self.assertEqual(nb.self_correct_count(self.db, self.uid, luot), 1)

    def test_xiang_help_before_answer_does_not_count(self):
        (root,) = self._free_roots(1)
        _, earlier = self._review_answer(root, "NOW() - INTERVAL 10 MINUTE")  # lượt trước trong ngày
        self.db.execute(text("""INSERT INTO tin_nhan_hoi_xiang (cau_tra_loi_id, vai, noi_dung, tao_luc)
                                VALUES (:a, 'xiang', 'giải thích', NOW() - INTERVAL 5 MINUTE)"""), {"a": earlier})
        luot, _ = self._review_answer(root)
        self.assertEqual(nb.self_correct_count(self.db, self.uid, luot), 0)

if __name__ == "__main__":
    unittest.main()
