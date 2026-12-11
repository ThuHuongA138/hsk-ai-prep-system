"""Kiểm thử đơn vị các lỗi phát hiện khi đóng vai Học viên trên web:
- Hỏi Xiang gọi phương án theo đúng thứ tự/nhãn học viên thấy (đã xáo trộn theo seed).
- Đánh giá đầu vào HSK L mở HSK 1..L cho cả 4 kỹ năng (K3).
"""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.grading import displayed_choice_labels, shuffle_choice_options
from app.modules.placement.services import placement_service
from app.modules.practice.services import path_view

LEVELS = [{"id": 11, "thu_tu": 1}, {"id": 12, "thu_tu": 2}, {"id": 13, "thu_tu": 3}, {"id": 14, "thu_tu": 4}]


def _choice_q():
    q = {"id": 5, "dang": "chon_mot", "cau_cha_id": None}
    opts = {5: {"lua_chon": [{"id": i, "noi_dung": t, "tep_hinh": None, "la_dap_an_dung": i == 2}
                             for i, t in ((1, "小王"), (2, "李明"), (3, "王老师"))], "chap_nhan": []}}
    return q, opts


class DisplayedLabelsTest(unittest.TestCase):
    def test_labels_follow_shuffled_screen_order(self):
        q, opts = _choice_q()
        seed = 123457
        screen = [o["id"] for o in shuffle_choice_options(q, opts, seed)]
        shown = displayed_choice_labels(q, opts, seed, numbered=True)
        self.assertEqual([o["id"] for _, o in shown], screen)
        self.assertEqual([lab for lab, _ in shown], ["1", "2", "3"])

    def test_mock_exam_keeps_letters_and_original_order(self):
        q, opts = _choice_q()
        shown = displayed_choice_labels(q, opts, None, numbered=False)
        self.assertEqual([(lab, o["id"]) for lab, o in shown], [("A", 1), ("B", 2), ("C", 3)])


class _Rows:
    def __init__(self, rows):
        self.rows = rows

    def mappings(self):
        return self

    def all(self):
        return self.rows


class _Db:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, *_a, **_k):
        return _Rows(self.rows)


class PlacementSkillUnlockTest(unittest.TestCase):
    """K3: trình độ khảo sát HSK L mở HSK 1..L cho cả 4 kỹ năng, cấp trên khóa (khớp thanh cấp trang chủ)."""

    def _state(self, base_order, *, recorded_energy=0, exams_passed=()):
        none = {sk: set() for sk in path_view.SKILLS}
        db = Mock()
        db.execute.return_value.scalar_one.return_value = recorded_energy
        with (
            patch.object(path_view, "assessed_level_order", return_value=base_order),
            patch.object(path_view, "practiced_skill_orders", return_value=none),
            patch.object(path_view, "level_tests", return_value={"bat_dau_cap": {12}, "vuot_chang": {11}}),
            patch.object(path_view, "_mock_exam_stats", return_value=(set(exams_passed), {})),
        ):
            return path_view._compute_proficiency_state(db, 1, LEVELS)

    def test_hsk2_opens_hsk1_and_hsk2_for_every_skill(self):
        st = self._state(2)
        self.assertEqual(st["cur_order"], 2)
        with patch.object(path_view, "_compute_proficiency_state", return_value=st):
            for sk in ("nghe", "doc", "tu_vung"):
                self.assertEqual(path_view.opened_levels(None, 1, sk, LEVELS), {11, 12}, sk)
            self.assertEqual(path_view.opened_levels(None, 1, "viet", LEVELS), {12})

    def test_writing_hsk2_is_locked_at_hsk1_and_opens_after_passing_hsk1(self):
        with (
            patch.object(path_view, "levels", return_value=LEVELS),
            patch.object(path_view, "_compute_proficiency_state", return_value=self._state(1)) as state,
        ):
            self.assertFalse(path_view.opened_levels(None, 1, "viet", LEVELS[1:]))
            state.assert_called_once_with(None, 1, LEVELS)
        advanced = self._state(1, exams_passed={1})
        with patch.object(path_view, "_compute_proficiency_state", return_value=advanced):
            self.assertEqual(path_view.opened_levels(None, 1, "viet", LEVELS), {12})

    def test_hsk3_opens_up_to_hsk3_for_every_skill(self):
        st = self._state(3)
        for sk in path_view.SKILLS:
            self.assertEqual(st["skill_orders"][sk], {1, 2, 3}, sk)

    def test_previously_recorded_level_stays_open(self):
        self.assertEqual(self._state(3, recorded_energy=5)["cur_order"], 4)

    def test_higher_passed_exam_still_advances_level(self):
        self.assertEqual(self._state(1, exams_passed={3})["cur_order"], 4)

    def test_legacy_skill_tests_do_not_promote_or_open_a_new_level(self):
        state = self._state(1)
        self.assertEqual(state["cur_order"], 1)
        self.assertEqual(state["skill_orders"]["nghe"], {1})

    def test_legacy_skill_test_endpoint_only_resumes_existing_attempts(self):
        from app.modules.common.service_errors import RuleError
        from app.modules.practice.services import level_test_service

        db = Mock()
        lookup = db.execute.return_value.scalar_one_or_none
        for kind in ("bat_dau_cap", "vuot_chang"):
            with self.subTest(kind=kind):
                lookup.return_value = None
                with self.assertRaises(RuleError):
                    level_test_service.start(db, 1, kind, 12, "nghe")
                lookup.return_value = 42
                self.assertEqual(level_test_service.start(db, 1, kind, 12, "nghe"), 42)
        db.commit.assert_not_called()

    def test_advanced_level_requires_general_unlock_even_when_one_skill_advanced(self):
        state = {"cur_order": 2, "skill_orders": {"nghe": {1, 2, 3}}}
        with patch.object(path_view, "_compute_proficiency_state", return_value=state):
            self.assertEqual(path_view.opened_levels(None, 1, "nghe", LEVELS), {11, 12})
            state["cur_order"] = 3
            self.assertEqual(path_view.opened_levels(None, 1, "nghe", LEVELS), {11, 12, 13})


class ReviewProgressGateTest(unittest.TestCase):
    def test_topic_skip_opens_only_after_weak_skill_passes_first_topic(self):
        from app.modules.common.service_errors import ConflictError
        from app.modules.practice.services import skip_service

        level = {"id": 13, "thu_tu": 3, "ten": "HSK 3"}
        db = Mock()
        db.execute.return_value.scalar_one_or_none.return_value = 42
        for skill, first_lesson, final_lesson, locked in (
            ("nghe", "chua_dat", "da_xong", True),
            ("nghe", "da_vuot", "da_xong", True),
            ("nghe", "da_xong", "khoa", True),
            ("nghe", "da_xong", "da_xong", False),
            ("doc", "chua_hoc", "khoa", False),
        ):
            lands = [
                {"co_bai": False, "ma_goc_id": 10, "mo": True, "o": []},
                {"co_bai": True, "ma_goc_id": 11, "mo": True, "ten": "Chủ đề 1", "o": [
                    {"trang_thai": first_lesson}, {"trang_thai": "chua_xuat_ban"}, {"trang_thai": final_lesson},
                ]},
                {"co_bai": True, "ma_goc_id": 13, "mo": False, "o": []},
            ]
            target = {"ma_goc_id": 13, "cap_do_id": level["id"], "ky_nang": skill}
            with (
                self.subTest(skill=skill, first_lesson=first_lesson, final_lesson=final_lesson),
                patch.object(path_view, "levels", return_value=[level]),
                patch.object(path_view, "skill_levels", return_value=[level]),
                patch.object(path_view, "opened_levels", return_value={13}),
                patch.object(path_view, "level_tests", return_value={}),
                patch.object(path_view, "build_map", return_value=lands),
                patch.object(path_view, "summarize", return_value={"bai_tiep": None}),
                patch.object(path_view, "energy_and_kn", return_value={}),
                patch.object(path_view, "placement_jump_locks", return_value=(3, {"nghe"})),
                patch.object(skip_service, "_target", return_value=target),
            ):
                self.assertIs(path_view.skill_path(db, 1, skill, 13)["vuot_bi_khoa"], locked)
                if locked:
                    with self.assertRaisesRegex(ConflictError, "Chủ đề 1"):
                        skip_service.start_skip(db, 13, 1)
                else:
                    self.assertEqual(skip_service.start_skip(db, 13, 1), 42)

    def test_only_students_without_progress_go_to_placement(self):
        db = Mock()
        db.execute.return_value.scalar_one_or_none.return_value = None
        db.execute.return_value.mappings.return_value.first.return_value = None
        with patch.object(placement_service, "has_learning_progress", return_value=False) as has_progress:
            self.assertEqual(placement_service.entry_gate(db, 1)["tu_dong_chuyen_huong"], "/danh-gia-dau-vao")
            has_progress.return_value = True
            self.assertIsNone(placement_service.entry_gate(db, 1)["tu_dong_chuyen_huong"])

    def test_unpublished_slots_and_empty_topics_do_not_block_published_lessons(self):
        topics = [{"ma_goc_id": i, "ten": f"Chủ đề {i}", "muc_tieu": None} for i in range(1, 4)]

        def lesson(root, position):
            return {"ma_goc_id": root, "vi_tri": position, "loai": "cuoi_chu_de" if position == 5 else "bai",
                    "ten": f"Bài {position}", "muc_tieu": None, "so_cau": 5}

        first_topic = [lesson(11, 1), lesson(13, 3)]
        for published, done, expected_3, expected_next in (
            (first_topic, (), "khoa", "khoa"),
            (first_topic, (11,), "chua_hoc", "khoa"),
            (first_topic, (11, 13), "da_xong", "chua_hoc"),
            ([*first_topic, lesson(15, 5)], (11, 13), "da_xong", "khoa"),
            ([*first_topic, lesson(15, 5)], (11, 13, 15), "da_xong", "chua_hoc"),
        ):
            db = Mock()
            db.execute.side_effect = [_Rows(rows) for rows in (topics, published, [], [lesson(31, 1)])]
            with (
                self.subTest(done=done, has_final=len(published) == 3),
                patch.object(path_view, "lesson_progress", return_value={root: {"dat": True} for root in done}),
                patch.object(path_view, "skip_targets", return_value=set()),
                patch.object(path_view, "level_passed_over", return_value=False),
                patch.object(path_view, "land_offset", return_value=0),
            ):
                first, empty, next_topic = path_view.build_map(db, 1, 13, "nghe")
                self.assertEqual(first["o"][1]["trang_thai"], "chua_xuat_ban")
                self.assertEqual(first["o"][2]["trang_thai"], expected_3)
                self.assertFalse(empty["thu_hoach"])
                self.assertEqual(next_topic["o"][0]["trang_thai"], expected_next)


    def test_open_review_level_does_not_require_intro_or_study_progress(self):
        levels = [{**level, "ten": f"HSK {level['thu_tu']}"} for level in LEVELS]
        slot = {"ma_goc_id": 21, "ten": "Bài 1", "vi_tri": 1, "loai": "bai",
                "trang_thai": "dang_lam", "luot_dang_lam": 42}
        land = {"mo": True, "ten": "Chủ đề", "o": [slot]}
        with (
            patch.object(path_view, "skill_levels", return_value=levels),
            patch.object(path_view, "opened_levels", return_value={11}),
            patch.object(path_view, "build_map", return_value=[land]),
            patch.object(path_view, "energy_and_kn", return_value={}),
        ):
            result = path_view.skill_path(None, 1, "nghe", 11)
            locked = path_view.skill_path(None, 1, "nghe", 12)
            locked_hsk3 = path_view.skill_path(None, 1, "nghe", 13)
        self.assertTrue(result["cap_do"]["mo"])
        self.assertEqual(result["chu_de"][0]["o"][0]["luot_dang_lam"], 42)
        self.assertEqual(result["bai_tiep"]["ma_goc_id"], 21)
        self.assertFalse(locked["cap_do"]["mo"])
        self.assertEqual(locked["chu_de"][0]["o"][0]["trang_thai"], "khoa")
        self.assertIsNone(locked_hsk3["kiem_tra_cap"])
        self.assertEqual(locked_hsk3["chu_de"][0]["o"][0]["trang_thai"], "khoa")


class RegisterNameTest(unittest.TestCase):
    def test_extra_spaces_are_collapsed(self):
        from app.modules.auth.schemas.register_request import RegisterRequest
        body = RegisterRequest(ho_ten="  HV   Thu   Nghiem  ", email="a@b.test", password="Abcdefg123")
        self.assertEqual(body.ho_ten, "HV Thu Nghiem")

    def test_control_characters_rejected(self):
        from pydantic import ValidationError
        from app.modules.auth.schemas.register_request import RegisterRequest
        with self.assertRaises(ValidationError):
            RegisterRequest(ho_ten="A\x00B", email="a@b.test", password="Abcdefg123")


class NotebookXiangSkippedTest(unittest.TestCase):
    def test_skipped_question_cannot_ask_xiang(self):
        from app.modules.common.service_errors import ConflictError
        from app.modules.mistake_notebook.services import notebook_service as nb
        orig = (nb._attempt, nb._answers)
        nb._attempt = lambda *a, **k: {"id": 1, "nguoi_dung_id": 1, "trang_thai": "dang_lam"}
        nb._answers = lambda *a, **k: [{"cau_hoi_id": 7, "xac_nhan_luc": "x", "trang_thai_thao_tac": "bo_qua"}]
        try:
            with self.assertRaises(ConflictError):
                nb.review_context(None, 1, 1, 7)
        finally:
            nb._attempt, nb._answers = orig



class _VerDb:
    """CSDL giả cho _resolve_versions: câu 10 (gốc 10) có bản mới 11; câu 20 (gốc 20) đã ẩn hẳn."""

    def __init__(self, pinned=None):
        self.pinned = pinned or []

    def execute(self, stmt, params=None):
        sql = str(stmt)
        if "SELECT id, ma_goc_id FROM cau_hoi" in sql:
            rows = [(10, 10), (20, 20), (30, 30)]
        elif "trang_thai = 'da_dang'" in sql:
            rows = [(10, 11), (30, 30)]
        else:
            rows = self.pinned
        return _Rows(rows)


class ResolveVersionsTest(unittest.TestCase):
    ITEMS = [{"cau_hoi_id": 10, "la_cau_vi_du": 0}, {"cau_hoi_id": 20, "la_cau_vi_du": 0}, {"cau_hoi_id": 30, "la_cau_vi_du": 1}]

    def test_new_attempt_uses_latest_published_and_drops_hidden(self):
        from app.modules.grading.question_loader import _resolve_versions
        out = _resolve_versions(_VerDb(), [dict(i) for i in self.ITEMS], None)
        self.assertEqual([i["cau_hoi_id"] for i in out], [11, 30])

    def test_started_attempt_keeps_pinned_versions(self):
        from app.modules.grading.question_loader import _resolve_versions
        out = _resolve_versions(_VerDb(pinned=[(10, 10), (20, 20)]), [dict(i) for i in self.ITEMS], 99)
        self.assertEqual([i["cau_hoi_id"] for i in out], [10, 20, 30])


if __name__ == "__main__":
    unittest.main()
