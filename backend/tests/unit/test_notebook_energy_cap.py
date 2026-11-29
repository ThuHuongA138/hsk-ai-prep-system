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


if __name__ == "__main__":
    unittest.main()
