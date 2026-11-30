"""Lượt ôn Sổ tay chỉ lấy số câu còn thiếu của nhiệm vụ "Ôn 5 câu": đã ôn 2 câu hôm nay → lượt mới 3 câu,
ưu tiên câu chưa ôn hôm nay. Chạy trên CSDL thật trong giao dịch rồi rollback (commit của service thành savepoint).
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import engine
from app.modules.mistake_notebook.services import notebook_service as nb


class ReviewSizeRemainingTest(unittest.TestCase):
    def setUp(self):
        try:
            self.conn = engine.connect()
        except Exception as error:  # pragma: no cover - máy không có CSDL
            self.skipTest(f"Không kết nối được CSDL: {error}")
        self.trans = self.conn.begin()
        self.addCleanup(self.conn.close)
        self.addCleanup(self.trans.rollback)
        self.db = Session(bind=self.conn, join_transaction_mode="create_savepoint")
        self.addCleanup(self.db.close)
        self.uid = self.db.execute(text("SELECT id FROM nguoi_dung WHERE email = 'hv.thu@xianglingo.test'")).scalar()
        if self.uid is None:
            self.skipTest("Thiếu tài khoản thử")
        p = {"u": self.uid}
        # trạng thái sạch: không lượt Sổ tay đang mở, không câu nào ôn hôm nay, đúng 6 câu cần ôn
        self.db.execute(text("UPDATE luot_lam SET trang_thai = 'da_bo' WHERE nguoi_dung_id = :u AND loai_boc_cau = 'so_tay' AND trang_thai = 'dang_lam'"), p)
        self.db.execute(text("""UPDATE cau_tra_loi a JOIN luot_lam l ON l.id = a.luot_lam_id SET a.xac_nhan_luc = NOW() - INTERVAL 2 DAY
                                WHERE l.nguoi_dung_id = :u AND l.loai_boc_cau = 'so_tay' AND a.xac_nhan_luc >= CURDATE()"""), p)
        self.db.execute(text("DELETE FROM so_tay WHERE nguoi_dung_id = :u"), p)
        roots = self.db.execute(text(f"""
            SELECT DISTINCT q.ma_goc_id FROM cau_hoi q
            JOIN bo_de_cau_hoi i ON i.cau_hoi_id = q.id JOIN bo_de b ON b.id = i.bo_de_id
            WHERE b.loai IN ('bai', 'cuoi_thua') AND q.trang_thai = 'da_dang' AND q.dang IN {nb.GRADABLE} LIMIT 6""")).scalars().all()
        if len(roots) < 6:
            self.skipTest("Không đủ câu hỏi để thử")
        for g in roots:
            self.db.execute(text("""INSERT INTO so_tay (nguoi_dung_id, cau_hoi_goc_id, trang_thai, han_on, cap_nhat_luc)
                                    VALUES (:u, :g, 'can_on', CURDATE(), NOW())"""), {"u": self.uid, "g": g})
        self.roots = [int(g) for g in roots]

    def _roots_of(self, luot):
        return set(self.db.execute(text("""SELECT c.ma_goc_id FROM cau_tra_loi a JOIN cau_hoi c ON c.id = a.cau_hoi_id
                                           WHERE a.luot_lam_id = :l"""), {"l": luot}).scalars().all())

    def test_nothing_reviewed_today_gives_five(self):
        luot = nb.start_review(self.db, self.uid)
        self.assertEqual(len(self._roots_of(luot)), 5)

    def test_two_reviewed_today_gives_three_new_ones(self):
        first = nb.start_review(self.db, self.uid)
        done = sorted(self._roots_of(first))[:2]
        # trả lời 2 câu rồi thoát lượt
        self.db.execute(text("""UPDATE cau_tra_loi a JOIN cau_hoi c ON c.id = a.cau_hoi_id SET a.xac_nhan_luc = NOW(), a.trang_thai_thao_tac = 'da_tra_loi'
                                WHERE a.luot_lam_id = :l AND c.ma_goc_id IN :g""").bindparams(
                                    __import__("sqlalchemy").bindparam("g", expanding=True)), {"l": first, "g": done})
        nb.abandon(self.db, first, self.uid)
        second = nb.start_review(self.db, self.uid)
        roots = self._roots_of(second)
        self.assertEqual(len(roots), 3)
        self.assertFalse(roots & set(done), "không lấy lại câu đã ôn hôm nay khi còn câu khác")


if __name__ == "__main__":
    unittest.main()
