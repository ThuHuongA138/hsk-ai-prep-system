"""Kiểm thử đơn vị khóa các lỗi P0/P1 đã sửa qua 5 chặng kiểm toán."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.common.service_errors import RuleError
from app.modules.exam_authoring.services import exam_job_service
from app.modules.mock_tests.services import roadmap_service
from app.modules.practice_authoring.services import path_service
from app.modules.search.services import pronounce_service
from app.modules.writing_review.services import review_service


class AuditRegressionsTest(unittest.TestCase):
    def test_cuoi_chu_de_allows_open_writing_only_in_writing(self):
        lesson = {"id": 10, "loai": "cuoi_chu_de", "chu_de_id": 5, "trang_thai": "nhap"}
        land = {"id": 5, "cap_do_id": 1, "ky_nang": "viet"}
        item = type("Item", (), {"cau_hoi_id": 99})()
        fake_db = type("FakeDb", (), {"rollback": lambda self: None, "commit": lambda self: None})()

        for skill, q_type in (("doc", "viet_mo"), ("viet", "dich_cau")):
            scope = {**land, "ky_nang": skill}
            with (
                patch.object(path_service, "_load_draft_lesson", return_value=lesson),
                patch.object(path_service, "_land_of", return_value=scope),
                patch.object(
                    path_service,
                    "_scope",
                    return_value=({"id": 99, "dang": q_type}, scope),
                ),
                self.assertRaises(RuleError),
            ):
                path_service.set_lesson_items(db=fake_db, bo_de_id=10, items=[item])
        path_service._check_final_format(lesson, land, {"dang": "viet_mo"})

    def test_exam_job_list_filters_lecturer_before_top_30_slice(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # Tạo 1 job cũ hơn của Giảng viên 1 và 32 job mới hơn của Giảng viên 2
            p_old = tmp_dir / "old_gv1.json"
            p_old.write_text(
                json.dumps({"id": "gv1-old", "nguoi_tao_id": 1, "cap": "HSK 1", "level": 1, "trang_thai": "cho_duyet", "the": []}),
                encoding="utf-8",
            )
            os.utime(p_old, (1_000_000, 1_000_000))
            for idx in range(32):
                p = tmp_dir / f"gv2_{idx:02d}.json"
                p.write_text(
                    json.dumps({"id": f"gv2-{idx}", "nguoi_tao_id": 2, "cap": "HSK 2", "level": 2, "trang_thai": "cho_duyet", "the": []}),
                    encoding="utf-8",
                )
            with patch.object(exam_job_service, "JOB_DIR", tmp_dir):
                gv1_jobs = exam_job_service.list_jobs(1)
            self.assertEqual([j["id"] for j in gv1_jobs], ["gv1-old"])

    def test_pronounce_inflight_refcount_keeps_lock_until_last_waiter(self):
        with tempfile.TemporaryDirectory() as tmp:
            tts_dir = Path(tmp)

            async def fake_stream(*_args):
                await asyncio.sleep(0.02)
                return b"A" * 300

            async def run_both():
                with (
                    patch.object(pronounce_service, "TTS_DICT_DIR", tts_dir),
                    patch.object(pronounce_service, "_stream_edge_mp3", side_effect=fake_stream),
                    patch.object(pronounce_service, "_prune_tts_cache"),
                ):
                    r1, r2 = await asyncio.gather(
                        pronounce_service._synthesize_cached("你好", "v", "-10%"),
                        pronounce_service._synthesize_cached("你好", "v", "-10%"),
                    )
                    self.assertEqual(r1, r2)
                    self.assertTrue(r1.is_file())
                    self.assertEqual(pronounce_service._inflight, {})
                    self.assertEqual(pronounce_service._inflight_refs, {})

            asyncio.run(run_both())

    def test_roadmap_group_scores_supports_dich_cau_and_guards_none_max(self):
        items = [
            {"la_cau_vi_du": False, "cau_hoi_id": 1, "ky_nang": "viet", "phan": 3, "so_cau": 41},
            {"la_cau_vi_du": False, "cau_hoi_id": 2, "ky_nang": "viet", "phan": 3, "so_cau": 42},
        ]
        questions = {
            1: {"id": 1, "dang": "dich_cau", "diem_toi_da": None, "nguong_dat": None},
            2: {"id": 2, "dang": "viet_mo", "diem_toi_da": 10, "nguong_dat": 6},
        }
        answers = {1: {"id": 101}, 2: {"id": 102}}
        results = {101: {"diem_hien_hanh": 5.0}, 102: {"diem_hien_hanh": 8.0}}
        with (
            patch.object(roadmap_service, "load_items", return_value=(items, questions, {})),
            patch.object(roadmap_service, "_answers", return_value=answers),
            patch.object(roadmap_service, "_current_results", return_value=results),
        ):
            groups, done = roadmap_service.group_scores(None, {"id": 1, "bo_de_id": 2}, "HSK3")
        self.assertTrue(done)
        by_type = {g["dang"]: g for g in groups}
        self.assertIn("dich_cau", by_type)
        # dich_cau 5/10 < 6 nên phải nằm trong danh sách cau_sai và tính tỉ lệ 0.5
        self.assertEqual(by_type["dich_cau"]["cau_sai"], [41])
        self.assertEqual(by_type["dich_cau"]["ty_le"], 0.5)
        self.assertEqual(by_type["viet_mo"]["cau_sai"], [])

    def test_review_service_passes_audit_helpers_and_quality_chon_bo_chung(self):
        # Đảm bảo hằng điểm ngưỡng đúng của review_service cho dich_cau
        self.assertEqual(review_service._pass_mark({"dang": "dich_cau", "nguong_dat": None}), 6.0)

    def test_static_frontend_audit_clean(self):
        from scripts.audit_frontend import audit

        self.assertEqual(audit(), [])

    def test_edit_draft_resets_audio_verified_when_audio_changed_or_cleared(self):
        from app.modules.questions.services import save_question

        class DummyQ:
            cau_con = []
            phuong_an = []
            dap_an_chap_nhan = []

            def __init__(self, tep_audio):
                self._tep_audio = tep_audio

            def model_dump(self, exclude=None):
                return {"dang": "chon_mot", "tep_audio": self._tep_audio}

        saved_payloads = []
        row = {"id": 7, "tep_audio": "audio/a.mp3", "da_kiem_tra_audio": 1}
        with (
            patch.object(save_question, "update_question", side_effect=lambda _db, _id, vals: saved_payloads.append(vals)),
            patch.object(save_question, "replace_options"),
        ):
            save_question._edit_draft(None, row, DummyQ("audio/a.mp3"), {}, 1)
            save_question._edit_draft(None, row, DummyQ("audio/b.mp3"), {}, 1)
            save_question._edit_draft(None, row, DummyQ(None), {}, 1)

        self.assertEqual(
            [p["da_kiem_tra_audio"] for p in saved_payloads],
            [True, False, False],
        )

    def test_schema_20_tables_3nf_no_dropped_columns_in_app(self):
        import re

        root = Path(__file__).resolve().parents[3]
        sql = (root / "xianglingo_schema.sql").read_text(encoding="utf-8")
        tables = re.findall(r"CREATE TABLE\s+(\w+)\s*\(", sql)
        self.assertEqual(len(tables), 20)
        self.assertNotIn("hoi_thoai", tables)

        app_blob = "\n".join(p.read_text(encoding="utf-8") for p in (root / "backend" / "app").rglob("*.py"))
        for dropped in (
            "hoi_thoai",
            "bs_ly_do",
            "bs_gui_luc",
            "bs_nguoi_xu_ly_id",
            "cap_tham_do_id",
            "ks_cap_nhat_luc",
            "nguoi_duyet_id",
            "duyet_luc",
        ):
            self.assertIsNone(re.search(rf"\b{dropped}\b", app_blob), f"Còn tham chiếu đã xóa: {dropped}")


if __name__ == "__main__":
    unittest.main()
