"""Đánh giá đầu vào: "Báo lỗi âm thanh" thay cho "Đổi câu khác" (K6d).

- Báo lỗi khi tệp âm thanh thật sự không có trên máy chủ: câu ghi `loi_ky_thuat`, không chấm điểm, sang câu kế.
- Báo lỗi khi âm thanh vẫn bình thường (gọi API trực tiếp): bị từ chối.
- Không còn đường đổi câu.
Chạy trên CSDL thật trong một giao dịch rồi rollback, không để lại dữ liệu thử.
"""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import engine
from app.modules.common.service_errors import RuleError
from app.modules.placement.endpoints.student_placement import router
from app.modules.placement.services import placement_service
from app.storage.static_media import UPLOADS_DIR


class PlacementAudioReportTest(unittest.TestCase):
    def setUp(self):
        try:
            self.conn = engine.connect()
        except Exception as error:  # pragma: no cover - máy không có CSDL
            self.skipTest(f"Không kết nối được CSDL: {error}")
        self.trans = self.conn.begin()
        self.addCleanup(self.conn.close)
        self.addCleanup(self.trans.rollback)
        self.uid = self.conn.execute(text("SELECT id FROM nguoi_dung WHERE email = 'hv.thu@xianglingo.test'")).scalar()
        rows = self.conn.execute(text("""
            SELECT q.id, q.tep_audio, l.id AS cap
            FROM cau_hoi q JOIN cap_do l ON l.id = q.cap_do_id
            WHERE q.tep_audio IS NOT NULL AND q.dang = 'chon_mot' AND q.cau_cha_id IS NULL
        """)).mappings().all()
        q = next((r for r in rows if (UPLOADS_DIR / r["tep_audio"]).is_file()), None)
        if self.uid is None or q is None:
            self.skipTest("Thiếu tài khoản thử hoặc câu có tệp âm thanh")
        self.qid = int(q["id"])
        # Dọn lượt đánh giá đầu vào cũ của tài khoản thử (chỉ trong giao dịch này) để mở lượt mới
        self.conn.execute(text("""
            UPDATE luot_lam SET trang_thai = 'da_bo'
            WHERE nguoi_dung_id = :u AND loai_boc_cau = 'danh_gia_dau_vao' AND trang_thai = 'dang_lam'
        """), {"u": self.uid})
        self.luot_id = int(self.conn.execute(text("""
            INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, trang_thai, vi_tri_hien_tai)
            VALUES (:u, 'danh_gia_dau_vao', 'dang_lam', 1)
        """), {"u": self.uid}).lastrowid)
        self.answer_id = int(self.conn.execute(text("""
            INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, cap_tham_do_id, seed_xao, trang_thai_thao_tac)
            VALUES (:l, :q, 1, :cap, 1, 'chua_thao_tac')
        """), {"l": self.luot_id, "q": self.qid, "cap": q["cap"]}).lastrowid)
        # Dữ liệu thử nằm ngoài savepoint của Session: commit/rollback bên trong dịch vụ không xóa mất nó
        self.db = Session(bind=self.conn, join_transaction_mode="create_savepoint")
        self.addCleanup(self.db.close)

    def _state(self):
        return self.db.execute(text("SELECT trang_thai_thao_tac FROM cau_tra_loi WHERE id = :a"),
                               {"a": self.answer_id}).scalar()

    def test_report_rejected_when_audio_plays_normally(self):
        with self.assertRaises(RuleError):
            placement_service.report_broken_audio(self.db, self.luot_id, self.uid, self.qid)
        self.assertEqual(self._state(), "chua_thao_tac")

    def test_report_when_file_missing_marks_technical_error_without_score(self):
        with tempfile.TemporaryDirectory() as empty, patch.object(placement_service, "UPLOADS_DIR", Path(empty)):
            res = placement_service.report_broken_audio(self.db, self.luot_id, self.uid, self.qid)
        self.assertEqual(self._state(), "loi_ky_thuat")
        graded = self.db.execute(text("SELECT COUNT(*) FROM ket_qua_cham WHERE cau_tra_loi_id = :a"),
                                 {"a": self.answer_id}).scalar()
        self.assertEqual(graded, 0)
        # Không đổi câu: vẫn đúng câu cũ ở vị trí 1, và đã sang vị trí 2
        self.assertEqual(self.db.execute(text("SELECT cau_hoi_id FROM cau_tra_loi WHERE id = :a"),
                                         {"a": self.answer_id}).scalar(), self.qid)
        self.assertEqual(res["hien_tai"]["thu_tu"], 2)
        reports = self.db.execute(text("SELECT COUNT(*) FROM bao_loi WHERE cau_tra_loi_id = :a"),
                                  {"a": self.answer_id}).scalar()
        self.assertEqual(reports, 1)

    def test_report_rejected_for_other_question(self):
        with tempfile.TemporaryDirectory() as empty, patch.object(placement_service, "UPLOADS_DIR", Path(empty)):
            with self.assertRaises(Exception):
                placement_service.report_broken_audio(self.db, self.luot_id, self.uid, self.qid + 999999)
        self.assertEqual(self._state(), "chua_thao_tac")

    def test_no_replace_question_path_left(self):
        self.assertFalse(hasattr(placement_service, "replace_broken_question"))
        self.assertFalse(hasattr(placement_service, "MAX_REPLACE_PER_SLOT"))
        self.assertFalse(any(r.path.endswith("/doi-cau") for r in router.routes))
        step = placement_service.get_session(self.db, self.luot_id, self.uid)["hien_tai"]
        self.assertNotIn("cho_phep_doi_cau", step)
        self.assertNotIn("so_lan_doi_con_lai", step)


if __name__ == "__main__":
    unittest.main()
