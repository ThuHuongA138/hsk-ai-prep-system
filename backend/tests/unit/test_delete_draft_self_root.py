"""Kiểm thử: xóa nháp phiên bản đầu (ma_goc_id trỏ chính nó) phải tắt kiểm tra FK tự tham chiếu.
Trước khi sửa, DELETE bị FK 1451 (fk_cau_hoi_goc / fk_bo_de_goc) chặn -> lỗi 500."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.common.sql_helpers import delete_draft_root_row


class _RecordingDb:
    def __init__(self):
        self.sqls = []

    def execute(self, stmt, params=None):
        self.sqls.append(str(stmt).strip())


def _run(db, row):
    delete_draft_root_row(db, row, lambda: db.execute("DELETE FROM bang WHERE id = :id", {"id": row["id"]}))


class DeleteDraftRootRowTest(unittest.TestCase):
    def test_self_root_toggles_fk_checks(self):
        db = _RecordingDb()
        _run(db, {"id": 5597, "ma_goc_id": 5597})
        self.assertEqual(
            db.sqls,
            ["SET FOREIGN_KEY_CHECKS = 0", "DELETE FROM bang WHERE id = :id", "SET FOREIGN_KEY_CHECKS = 1"],
        )

    def test_copied_root_deletes_directly(self):
        db = _RecordingDb()
        _run(db, {"id": 5598, "ma_goc_id": 441})
        self.assertEqual(db.sqls, ["DELETE FROM bang WHERE id = :id"])

    def test_fk_checks_reenabled_even_if_delete_raises(self):
        db = _RecordingDb()

        def boom():
            db.execute("DELETE FROM bang WHERE id = :id", {"id": 1})
            raise RuntimeError("lỗi giả")

        with self.assertRaises(RuntimeError):
            delete_draft_root_row(db, {"id": 9, "ma_goc_id": 9}, boom)
        self.assertEqual(db.sqls[-1], "SET FOREIGN_KEY_CHECKS = 1")


if __name__ == "__main__":
    unittest.main()
