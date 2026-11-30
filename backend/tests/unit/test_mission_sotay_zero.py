"""Nhiệm vụ "Ôn N câu trong Sổ tay" khi không còn câu cần ôn: mục tiêu 0, ẩn đi, không cho nhận thưởng."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.common.service_errors import RuleError
from app.modules.mistake_notebook.services import missions


class MissionSoTayZeroTest(unittest.TestCase):
    def setUp(self):
        self.m = missions.MISSIONS[0]

    def test_no_reviewable_and_no_progress_means_not_applicable(self):
        can, _ = missions._effective_target(self.m, 0, 0)
        self.assertEqual(can, 0)

    def test_fewer_than_five_targets_the_count(self):
        can, ten = missions._effective_target(self.m, 3, 0)
        self.assertEqual(can, 3)
        self.assertIn("3 câu", ten)

    def test_five_or_more_keeps_five(self):
        can, _ = missions._effective_target(self.m, 7, 2)
        self.assertEqual(can, 5)

    def test_progress_today_keeps_target_even_if_queue_empty(self):
        can, _ = missions._effective_target(self.m, 0, 4)
        self.assertEqual(can, 4)

    def test_claim_refused_when_not_applicable(self):
        class _Db:
            def execute(self, *a, **k):
                return None

            def rollback(self):
                return None

        originals = missions.path_view.sync_user_energy, missions._progress, missions._reviewable
        try:
            missions.path_view.sync_user_energy = lambda db, uid, auto_commit: (1, 5)
            missions._progress = lambda db, uid: {"nv_so_tay": 0, "nv_on_luyen": 0, "nv_thi_thu": 0}
            missions._reviewable = lambda db, uid: 0
            with self.assertRaises(RuleError):
                missions.claim(_Db(), 1, "nv_so_tay")
        finally:
            missions.path_view.sync_user_energy, missions._progress, missions._reviewable = originals


if __name__ == "__main__":
    unittest.main()
