"""Kiểm thử đơn vị Quản trị viên: bắt buộc lý do khi khóa/đổi vai trò, trả lại việc đang xử lý của Giảng viên."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.admin.services import admin_service as svc
from app.modules.common.service_errors import RuleError


class _Res:
    def __init__(self, row=None, rowcount=0):
        self.row, self.rowcount = row, rowcount

    def mappings(self):
        return self

    def first(self):
        return self.row


class _Db:
    def __init__(self, role=3):
        self.role, self.sql = role, []

    def execute(self, stmt, params=None):
        sql = str(stmt)
        self.sql.append(sql)
        if sql.startswith("SELECT id, vai_tro_id"):
            return _Res({"id": 9, "vai_tro_id": self.role, "trang_thai": "hoat_dong"})
        if "UPDATE bao_loi_va_phuc_khao SET nguoi_xu_ly_id" in sql:
            return _Res(rowcount=2)
        return _Res(rowcount=0)

    def commit(self):
        pass

    def rollback(self):
        pass


class AdminLockRoleTest(unittest.TestCase):
    def test_lock_and_role_change_require_reason(self):
        with self.assertRaises(RuleError):
            svc.set_locked(_Db(), 1, 9, True, None)
        with self.assertRaises(RuleError):
            svc.set_role(_Db(), 1, 9, 1, "  ")

    def test_unlock_reason_optional(self):
        db = _Db()
        db.execute = lambda stmt, params=None: _Res({"id": 9, "vai_tro_id": 3, "trang_thai": "khoa"}) \
            if str(stmt).startswith("SELECT id, vai_tro_id") else _Res()
        self.assertEqual(svc.set_locked(db, 1, 9, False, None), "Đã mở khóa tài khoản")

    def test_locking_lecturer_releases_claimed_reports(self):
        db = _Db(role=3)
        msg = svc.set_locked(db, 1, 9, True, "Vi phạm quy định")
        self.assertTrue(any("UPDATE bao_loi_va_phuc_khao SET nguoi_xu_ly_id = NULL" in s for s in db.sql))
        self.assertIn("trả lại 2", msg)

    def test_lecturer_to_student_releases_but_student_to_lecturer_does_not(self):
        db = _Db(role=3)
        self.assertIn("trả lại", svc.set_role(db, 1, 9, 1, "Thôi giảng dạy"))
        db2 = _Db(role=1)
        svc.set_role(db2, 1, 9, 3, "Tuyển làm giảng viên")
        self.assertFalse(any("UPDATE bao_loi_va_phuc_khao" in s for s in db2.sql))


if __name__ == "__main__":
    unittest.main()
