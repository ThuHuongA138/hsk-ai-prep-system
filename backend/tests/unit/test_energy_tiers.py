"""Kiểm thử hệ thống Năng lượng mở rộng theo Trình độ HSK (5 -> 6 -> 8 -> 10) và đối soát sổ cái năng lượng."""
import unittest

from sqlalchemy import text

from app.database.session import engine
from app.modules.practice.services import path_view
from sqlalchemy.orm import Session


class TestEnergyTiers(unittest.TestCase):
    def test_max_energy_by_hsk_order(self):
        self.assertEqual(path_view.max_energy_for_order(1), 5)
        self.assertEqual(path_view.max_energy_for_order(2), 6)
        self.assertEqual(path_view.max_energy_for_order(3), 8)
        self.assertEqual(path_view.max_energy_for_order(4), 10)
        self.assertEqual(path_view.max_energy_for_order(None), 5)

    def test_sync_energy_level_up_and_daily_refill_keep_ledger_balanced(self):
        """Mở giao dịch thử nghiệm rồi rollback hoàn toàn để chứng minh sổ dư lưu khớp 100% với phát sinh sổ cái."""
        conn = engine.connect()
        trans = conn.begin()
        db = Session(bind=conn)
        try:
            res = db.execute(
                text("""INSERT INTO nguoi_dung (vai_tro_id, email, ho_ten, mat_khau_bam, trang_thai, nang_luong)
                        VALUES (1, 'test_energy_tier_tmp@example.com', 'Test Tier', 'hash', 'hoat_dong', 5)""")
            )
            uid = int(res.lastrowid)
            db.execute(
                text("INSERT INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, ly_do, so_luong) VALUES (:u, 'khoi_tao', 5)"),
                {"u": uid},
            )

            # 1) Thăng cấp lên HSK 3 (trần 8): năng lượng tự cộng +3 từ 5 -> 8
            cur, max_e = path_view.sync_user_energy(db, uid, max_e=8, auto_commit=False)
            self.assertEqual((cur, max_e), (8, 8))

            # 2) Thăng tiếp lên HSK 4 (trần 10): năng lượng tự cộng +2 từ 8 -> 10
            cur, max_e = path_view.sync_user_energy(db, uid, max_e=10, auto_commit=False)
            self.assertEqual((cur, max_e), (10, 10))

            # Gọi lặp lại phải idempotent (không cộng thừa)
            cur, max_e = path_view.sync_user_energy(db, uid, max_e=10, auto_commit=False)
            self.assertEqual((cur, max_e), (10, 10))

            # Kiểm tra đối soát số dư lưu khớp 100% với tổng cộng - trừ + hoàn
            row = db.execute(
                text("""
                    SELECT n.nang_luong AS so_du_luu,
                           COALESCE(t.cong, 0) - COALESCE(c.tru, 0) + COALESCE(c.hoan, 0) AS so_du_tinh
                    FROM nguoi_dung n
                    LEFT JOIN (
                        SELECT nguoi_dung_id, SUM(so_luong) AS cong
                        FROM nhat_ky_nang_luong_kinh_nghiem
                        WHERE nguoi_dung_id = :u
                          AND ly_do IN ('khoi_tao','nv_so_tay','nv_on_luyen','nv_thi_thu',
                                        'hoi_ngay','thang_cap_nl','hoi_so_tay','thuong_cuoi_chu_de')
                        GROUP BY nguoi_dung_id
                    ) t ON t.nguoi_dung_id = n.id
                    LEFT JOIN (
                        SELECT l.nguoi_dung_id,
                               SUM(a.nang_luong_tru) AS tru,
                               SUM(a.nang_luong_hoan) AS hoan
                        FROM cau_tra_loi a
                        JOIN luot_lam l ON l.id = a.luot_lam_id
                        WHERE l.nguoi_dung_id = :u
                        GROUP BY l.nguoi_dung_id
                    ) c ON c.nguoi_dung_id = n.id
                    WHERE n.id = :u
                """),
                {"u": uid},
            ).mappings().one()
            self.assertEqual(int(row["so_du_luu"]), 10)
            self.assertEqual(int(row["so_du_tinh"]), 10)
        finally:
            db.close()
            trans.rollback()
            conn.close()

    def test_unique_active_attempt_blocks_duplicate_on_ho_tro(self):
        from sqlalchemy.exc import IntegrityError
        from uuid import uuid4

        conn = engine.connect()
        trans = conn.begin()
        db = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            uid = int(db.execute(
                text("INSERT INTO nguoi_dung (vai_tro_id, email, ho_ten, mat_khau_bam) VALUES (1, :e, 'U', 'h')"),
                {"e": f"u-{uuid4().hex}@example.com"},
            ).lastrowid)
            cap_id = int(db.execute(text("SELECT id FROM cap_do ORDER BY thu_tu LIMIT 1")).scalar_one())
            db.execute(
                text("INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, cap_do_id, ky_nang, trang_thai) VALUES (:u, 'on_ho_tro', :c, 'doc', 'dang_lam')"),
                {"u": uid, "c": cap_id},
            )
            with self.assertRaises(IntegrityError):
                db.execute(
                    text("INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, cap_do_id, ky_nang, trang_thai) VALUES (:u, 'on_ho_tro', :c, 'doc', 'dang_lam')"),
                    {"u": uid, "c": cap_id},
                )
            db.rollback()
        finally:
            db.close()
            trans.rollback()
            conn.close()


if __name__ == "__main__":
    unittest.main()
