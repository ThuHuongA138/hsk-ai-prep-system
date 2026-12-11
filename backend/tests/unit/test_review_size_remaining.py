"""Lượt ôn Sổ tay chỉ lấy số câu còn thiếu của nhiệm vụ "Ôn 5 câu": đã ôn 2 câu hôm nay → lượt mới 3 câu,
ưu tiên câu chưa ôn hôm nay. Chạy trên CSDL thật trong giao dịch rồi rollback (commit của service thành savepoint).
"""
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import engine
from app.database.root_id import next_root_id
from app.modules.common.service_errors import RuleError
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
        self.db.execute(text("DELETE FROM so_tay_cau_sai WHERE nguoi_dung_id = :u"), p)
        roots = self.db.execute(text(f"""
            SELECT DISTINCT q.ma_goc_id FROM cau_hoi q
            JOIN noi_dung_luyen_thi_cau_hoi i ON i.cau_hoi_id = q.id JOIN noi_dung_luyen_thi b ON b.id = i.bo_de_id
            WHERE b.loai IN ('bai', 'cuoi_chu_de') AND q.trang_thai = 'da_dang' AND q.dang IN {nb.GRADABLE} LIMIT 6""")).scalars().all()
        if len(roots) < 6:
            self.skipTest("Không đủ câu hỏi để thử")
        for g in roots:
            self.db.execute(text("""INSERT INTO so_tay_cau_sai (nguoi_dung_id, cau_hoi_goc_id, trang_thai, han_on, cap_nhat_luc)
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

    def test_empty_notebook_at_zero_energy_can_start_separate_recovery(self):
        db = self.db
        uid = db.execute(text("""INSERT INTO nguoi_dung (vai_tro_id, email, ho_ten, mat_khau_bam, nang_luong)
            SELECT vai_tro_id, :email, 'Test sổ tay trống', 'test', 0 FROM nguoi_dung WHERE id = :u"""),
            {"email": f"empty-{uuid4().hex}@xianglingo.test", "u": self.uid}).lastrowid
        db.execute(text("INSERT INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, ly_do, so_luong) VALUES (:u, 'hoi_ngay', 1)"), {"u": uid})
        db.commit()
        with self.assertRaisesRegex(RuleError, "Sổ tay câu sai trống"):
            nb.start_review(db, uid, "so_tay")
        attempt = nb.start_review(db, uid, "on_ho_tro")
        self.assertEqual(nb.start_review(db, uid, "on_ho_tro"), attempt)
        self.assertEqual(len(self._roots_of(attempt)), nb.REVIEW_SIZE)
        self.assertEqual(nb.get_review(db, attempt, uid)["loai"], "on_ho_tro")
        self.assertEqual(db.execute(text("SELECT nang_luong FROM nguoi_dung WHERE id = :u"), {"u": uid}).scalar_one(), 0)
        for _ in range(nb.RECOVERY_DAILY_LIMIT):
            dummy_luot = int(db.execute(text(
                "INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, trang_thai, nop_luc, ly_do_nop) "
                "VALUES (:u, 'so_tay', 'da_nop', NOW(), 'nop_tay')"
            ), {"u": uid}).lastrowid)
            db.execute(text(
                "INSERT INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, luot_lam_id, ly_do, so_luong) VALUES (:u, :l, 'hoi_so_tay', 1)"
            ), {"u": uid, "l": dummy_luot})
        with self.assertRaisesRegex(RuleError, "hết lượt"):
            nb.start_review(db, uid, "on_ho_tro")

    def test_recovery_uses_fresh_matching_questions_at_zero_energy(self):
        db = self.db
        uid = db.execute(text("""INSERT INTO nguoi_dung (vai_tro_id, email, ho_ten, mat_khau_bam, nang_luong)
            SELECT vai_tro_id, :email, 'Test hồi năng lượng', 'test', 0 FROM nguoi_dung WHERE id = :u"""),
            {"email": f"recovery-{uuid4().hex}@xianglingo.test", "u": self.uid}).lastrowid
        db.execute(text("INSERT INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, ly_do, so_luong) VALUES (:u, 'hoi_ngay', 1)"), {"u": uid})
        original, level, group = db.execute(text("""
            SELECT p.ma_goc_id, p.cap_do_id, p.nhom_kien_thuc_id
            FROM noi_dung_luyen_thi t JOIN noi_dung_luyen_thi b ON b.chu_de_id = t.ma_goc_id
            JOIN noi_dung_luyen_thi_cau_hoi i ON i.bo_de_id = b.id JOIN cau_hoi p ON p.id = i.cau_hoi_id
            WHERE t.loai_chu_de = 'chinh' AND t.trang_thai = 'da_dang' AND b.trang_thai = 'da_dang'
              AND p.ky_nang = 'doc' AND p.trang_thai = 'da_dang' AND p.nhom_kien_thuc_id IS NOT NULL
            ORDER BY p.id LIMIT 1""")).one()
        db.execute(text("INSERT INTO so_tay_cau_sai (nguoi_dung_id, cau_hoi_goc_id, trang_thai) VALUES (:u, :q, 'can_on')"),
                   {"u": uid, "q": original})

        topic = next_root_id(db, "noi_dung_luyen_thi")
        db.execute(text("""INSERT INTO noi_dung_luyen_thi (id, ma_goc_id, phien_ban, loai, loai_chu_de, cap_do_id, ky_nang, ten, trang_thai)
            VALUES (:id, :id, 1, 'chu_de', 'bo_tro', :cap, 'doc', 'Test', 'da_dang')"""), {"id": topic, "cap": level})
        lesson = next_root_id(db, "noi_dung_luyen_thi")
        db.execute(text("""INSERT INTO noi_dung_luyen_thi (id, ma_goc_id, phien_ban, loai, chu_de_id, vi_tri, ten, trang_thai)
            VALUES (:id, :id, 1, 'bai', :topic, 1, 'Test', 'da_dang')"""), {"id": lesson, "topic": topic})
        fresh = set()
        for pos in range(1, 7):
            qid = next_root_id(db, "cau_hoi")
            db.execute(text("""INSERT INTO cau_hoi (id, ma_goc_id, phien_ban, dang, cap_do_id, ky_nang, nhom_kien_thuc_id, noi_dung, trang_thai)
                VALUES (:id, :id, 1, 'dien_chu', :cap, 'doc', :group, 'Test', 'da_dang')"""),
                {"id": qid, "cap": level, "group": None if pos == 6 else group})
            db.execute(text("INSERT INTO noi_dung_luyen_thi_cau_hoi (bo_de_id, cau_hoi_id, thu_tu) VALUES (:b, :q, :pos)"),
                       {"b": lesson, "q": qid, "pos": pos})
            db.execute(text("""INSERT INTO lua_chon_va_dap_an (cau_hoi_id, vai_tro, thu_tu, noi_dung)
                VALUES (:q, 'dap_an_chap_nhan', 1, '好')"""), {"q": qid})
            if pos == 1:
                old = db.execute(text("""INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, trang_thai)
                    VALUES (:u, 'so_tay', 'da_bo')"""), {"u": uid}).lastrowid
                db.execute(text("INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao) VALUES (:l, :q, 1, 1)"),
                           {"l": old, "q": qid})
            elif pos != 6:
                fresh.add(qid)

        notebook_attempt = nb.start_review(db, uid, "so_tay")
        self.assertEqual(self._roots_of(notebook_attempt), {original})
        level_order = db.execute(text("SELECT thu_tu FROM cap_do WHERE id = :id"), {"id": level}).scalar_one()
        with patch.object(nb.path_view, "current_proficiency", return_value={"thu_tu": level_order}):
            attempt = nb.start_review(db, uid, "on_ho_tro")
        self.assertEqual(len(self._roots_of(attempt)), nb.REVIEW_SIZE)
        self.assertTrue(fresh <= self._roots_of(attempt))
        self.assertEqual(nb.start_review(db, uid, "on_ho_tro"), attempt)
        self.assertEqual(db.execute(text("SELECT nang_luong FROM nguoi_dung WHERE id = :u"), {"u": uid}).scalar_one(), 0)
        for answer in nb._answers(db, attempt):
            qid = answer["cau_hoi_id"]
            result = nb.check_answer(db, attempt, uid, SimpleNamespace(
                cau_hoi_id=qid, phuong_an_chon_id=None, van_ban="好" if qid in fresh else None,
            ))
        self.assertEqual(result["nang_luong_hoi"], 1)
        self.assertEqual(db.execute(text("SELECT nang_luong FROM nguoi_dung WHERE id = :u"), {"u": uid}).scalar_one(), 1)
        self.assertEqual(db.execute(text("SELECT cau_hoi_goc_id FROM so_tay_cau_sai WHERE nguoi_dung_id = :u"), {"u": uid}).scalars().all(), [original])


if __name__ == "__main__":
    unittest.main()
