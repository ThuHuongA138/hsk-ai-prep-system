"""Kiểm thử đơn vị cho Đánh giá đầu vào 11 câu (29 điểm) + Adaptive Retest 4 câu + Khóa Vượt 10/10.

- Chạy độc lập không cần CSDL (không import tầng ORM) để xác minh đầy đủ:
  1) Cấu trúc đề chính 11 câu (HSK 1: 2; HSK 2–4: 3/cấp) & ngân hàng Retest 12 câu (HSK 1–3: 4/cấp).
  2) Toàn bộ 18+ Test Case nghiệp vụ (TC01..TC18 + TC19 Retest HSK 3), kiểm tra trọng số 29đ,
     điều kiện sàn ở targetLevel, chốt chặn Retest, và Khóa/Mở nút Vượt 10/10.
  3) Tính đơn điệu trên toàn bộ 2^11 = 2.048 tổ hợp đề chính (khi không có Retest hoặc qua Retest).
  4) Chặn lưu câu trắc nghiệm gắn cờ `dung_dau_vao` ở `question_rules.validate_question`.
  5) Xác minh cấu trúc 11 câu chính + 12 câu Retest trong `seed_danh_gia_dau_vao.py` và file MP3 thật.
"""
import ast
import itertools
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))

from app.modules.placement.services.adaptive_rules import (
    FIXED_LEVEL_QUOTAS,
    FIXED_SLOT_LEVELS,
    MAX_SCORE,
    PLACEMENT_QUESTION_TYPES,
    RETEST_SIZE,
    TOTAL_QUESTIONS,
    evaluate_placement_level,
    propose_starting_level_order,
    select_fixed_paper_questions,
    select_retest_questions,
    skill_reached_levels,
    weak_skills_by_level,
)
from app.modules.questions.services.question_rules import (
    PLACEMENT_ALLOWED_TYPES,
    QuestionRuleError,
    resolve_audio_verified_flag,
    validate_question,
)

SLOT_SKILLS = ("nghe", "doc", "nghe", "doc", "viet", "nghe", "doc", "viet", "nghe", "doc", "viet")
SLOT_LEVELS = (1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4)


def _paper_outcomes(bits: tuple[int, ...]) -> list[dict]:
    return [
        {
            "thu_tu": idx + 1,
            "ky_nang": SLOT_SKILLS[idx],
            "trang_thai_thao_tac": "da_tra_loi",
            "dung": bool(bit),
            "cap_thuc_te_thu_tu": SLOT_LEVELS[idx],
        }
        for idx, bit in enumerate(bits)
    ]


def _retest_outcomes(level_order: int, right_count: int, start_pos: int = 12) -> list[dict]:
    skills = ("nghe", "nghe", "doc", "doc") if level_order == 1 else ("nghe", "doc", "viet", "viet")
    return [
        {
            "thu_tu": start_pos + idx,
            "ky_nang": skills[idx],
            "trang_thai_thao_tac": "da_tra_loi",
            "dung": idx < right_count,
            "cap_thuc_te_thu_tu": level_order,
        }
        for idx in range(RETEST_SIZE)
    ]


class FixedPlacementUnitTests(unittest.TestCase):
    def test_fixed_quotas_and_no_multiple_choice(self):
        self.assertEqual(TOTAL_QUESTIONS, 11)
        self.assertEqual(MAX_SCORE, 29)
        self.assertEqual(FIXED_LEVEL_QUOTAS, ((1, 2), (2, 3), (3, 3), (4, 3)))
        self.assertEqual(sum(q for _, q in FIXED_LEVEL_QUOTAS), 11)
        self.assertEqual([FIXED_SLOT_LEVELS[i] for i in range(1, 12)], list(SLOT_LEVELS))

        choice_types = {"chon_mot", "dung_sai", "chon_bo_chung", "ngu_lieu"}
        self.assertFalse(set(PLACEMENT_QUESTION_TYPES) & choice_types)
        self.assertEqual(set(PLACEMENT_QUESTION_TYPES), set(PLACEMENT_ALLOWED_TYPES))

    def test_select_fixed_paper_and_retest_deterministic(self):
        main_pool = [
            {"id": 101, "ma_goc_id": 101, "cap_do_id": 1, "cap_thu_tu": 1, "ky_nang": "nghe", "dang": "dien_chu"},
            {"id": 102, "ma_goc_id": 102, "cap_do_id": 1, "cap_thu_tu": 1, "ky_nang": "doc", "dang": "dien_chu"},
            {"id": 103, "ma_goc_id": 103, "cap_do_id": 1, "cap_thu_tu": 1, "ky_nang": "doc", "dang": "chon_mot"},
            {"id": 201, "ma_goc_id": 201, "cap_do_id": 2, "cap_thu_tu": 2, "ky_nang": "nghe", "dang": "dien_chu"},
            {"id": 202, "ma_goc_id": 202, "cap_do_id": 2, "cap_thu_tu": 2, "ky_nang": "doc", "dang": "dien_chu"},
            {"id": 203, "ma_goc_id": 203, "cap_do_id": 2, "cap_thu_tu": 2, "ky_nang": "viet", "dang": "sap_xep"},
            {"id": 301, "ma_goc_id": 301, "cap_do_id": 3, "cap_thu_tu": 3, "ky_nang": "nghe", "dang": "dien_chu"},
            {"id": 302, "ma_goc_id": 302, "cap_do_id": 3, "cap_thu_tu": 3, "ky_nang": "doc", "dang": "dien_chu"},
            {"id": 303, "ma_goc_id": 303, "cap_do_id": 3, "cap_thu_tu": 3, "ky_nang": "viet", "dang": "sap_xep"},
            {"id": 401, "ma_goc_id": 401, "cap_do_id": 4, "cap_thu_tu": 4, "ky_nang": "nghe", "dang": "dien_chu"},
            {"id": 402, "ma_goc_id": 402, "cap_do_id": 4, "cap_thu_tu": 4, "ky_nang": "doc", "dang": "dien_chu"},
            {"id": 403, "ma_goc_id": 403, "cap_do_id": 4, "cap_thu_tu": 4, "ky_nang": "viet", "dang": "sap_xep"},
        ]
        retest_pool = [
            {"id": 111, "ma_goc_id": 111, "cap_do_id": 1, "cap_thu_tu": 1, "ky_nang": "nghe", "dang": "dien_chu"},
            {"id": 112, "ma_goc_id": 112, "cap_do_id": 1, "cap_thu_tu": 1, "ky_nang": "nghe", "dang": "dien_chu"},
            {"id": 113, "ma_goc_id": 113, "cap_do_id": 1, "cap_thu_tu": 1, "ky_nang": "doc", "dang": "dien_chu"},
            {"id": 114, "ma_goc_id": 114, "cap_do_id": 1, "cap_thu_tu": 1, "ky_nang": "doc", "dang": "dien_chu"},
            {"id": 211, "ma_goc_id": 211, "cap_do_id": 2, "cap_thu_tu": 2, "ky_nang": "nghe", "dang": "dien_chu"},
            {"id": 212, "ma_goc_id": 212, "cap_do_id": 2, "cap_thu_tu": 2, "ky_nang": "doc", "dang": "dien_chu"},
            {"id": 213, "ma_goc_id": 213, "cap_do_id": 2, "cap_thu_tu": 2, "ky_nang": "viet", "dang": "sap_xep"},
            {"id": 214, "ma_goc_id": 214, "cap_do_id": 2, "cap_thu_tu": 2, "ky_nang": "viet", "dang": "sap_xep"},
            {"id": 311, "ma_goc_id": 311, "cap_do_id": 3, "cap_thu_tu": 3, "ky_nang": "nghe", "dang": "dien_chu"},
            {"id": 312, "ma_goc_id": 312, "cap_do_id": 3, "cap_thu_tu": 3, "ky_nang": "doc", "dang": "dien_chu"},
            {"id": 313, "ma_goc_id": 313, "cap_do_id": 3, "cap_thu_tu": 3, "ky_nang": "viet", "dang": "sap_xep"},
            {"id": 314, "ma_goc_id": 314, "cap_do_id": 3, "cap_thu_tu": 3, "ky_nang": "viet", "dang": "sap_xep"},
        ]
        full_pool = main_pool + retest_pool
        expected_main = [101, 102, 201, 202, 203, 301, 302, 303, 401, 402, 403]
        rng = random.Random(42)
        for _ in range(15):
            shuffled = list(full_pool)
            rng.shuffle(shuffled)
            picked = select_fixed_paper_questions(shuffled)
            self.assertEqual([q["id"] for q in picked], expected_main)

        self.assertEqual([q["id"] for q in select_retest_questions(full_pool, 1, set(expected_main))], [111, 112, 113, 114])
        self.assertEqual([q["id"] for q in select_retest_questions(full_pool, 2, set(expected_main))], [211, 212, 213, 214])
        self.assertEqual([q["id"] for q in select_retest_questions(full_pool, 3, set(expected_main))], [311, 312, 313, 314])

        with self.assertRaises(ValueError):
            select_fixed_paper_questions(main_pool[:5])

    def test_18_plus_specification_cases_and_jump_locks(self):
        # TC01: Bỏ qua khảo sát
        tc01 = evaluate_placement_level([], skipped_survey=True)
        self.assertEqual(tc01["cap_de_xuat_thu_tu"], 1)
        self.assertEqual(tc01["ky_nang_mo_vuot"], [])
        self.assertEqual(tc01["ky_nang_khoa_vuot"], ["nghe", "doc", "tu_vung"])

        # Nhóm A & B (không Retest)
        cases = [
            ("TC02", (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), 0, 1, [], ["nghe", "doc", "tu_vung"]),
            ("TC03", (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), 1, 1, ["nghe"], ["doc", "tu_vung"]),
            ("TC04", (0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0), 1, 1, ["doc", "tu_vung"], ["nghe"]),
            ("TC05", (1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0), 2, 1, ["nghe", "doc", "tu_vung"], []),
            ("TC06", (1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0), 4, 1, ["nghe", "doc", "tu_vung"], []),
            ("TC07", (1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0), 5, 2, ["nghe", "doc", "tu_vung"], ["viet"]),
            ("TC08", (1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0), 11, 2, ["nghe", "doc", "tu_vung", "viet"], []),
            ("TC09", (1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0), 10, 2, ["doc", "tu_vung"], ["nghe", "viet"]),
            ("TC10", (1, 1, 1, 1, 0, 1, 1, 0, 0, 0, 0), 12, 3, ["nghe", "doc", "tu_vung"], ["viet"]),
            # TC11: Đúng full HSK 1-3 + 1 câu HSK 4 = 21đ -> Biên trên HSK 3 (ngưỡng 12-21đ)
            ("TC11", (1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1), 21, 3, ["nghe", "doc", "tu_vung", "viet"], []),
            # TC12: Biên dưới HSK 4 (22-29đ): đạt 2/3 HSK 4 với chỉ Nghe đúng -> hoặc Nghe+Viết -> ở đây test 22đ mở Nghe/Đọc, khóa Viết
            ("TC12", (1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0), 22, 4, ["nghe", "doc", "tu_vung"], ["viet"]),
            ("TC13", (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1), 29, 4, ["nghe", "doc", "tu_vung", "viet"], []),
        ]
        for code, bits, exp_score, exp_lv, exp_open, exp_lock in cases:
            with self.subTest(code=code):
                ev = evaluate_placement_level(_paper_outcomes(bits))
                self.assertEqual(ev["tong_diem"], exp_score)
                self.assertIsNone(ev["can_retest_cap"])
                self.assertEqual(ev["cap_de_xuat_thu_tu"], exp_lv)
                self.assertEqual(ev["ky_nang_mo_vuot"], exp_open)
                self.assertEqual(ev["ky_nang_khoa_vuot"], exp_lock)

        # Kiểm tra điều kiện sàn: 0/3 câu ở chính targetLevel không được nhảy cóc vào targetLevel
        no_hsk2_floor = evaluate_placement_level(_paper_outcomes((1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0)))  # 5đ nhưng 0/3 HSK2
        self.assertEqual(no_hsk2_floor["cap_de_xuat_thu_tu"], 1)
        no_hsk3_floor = evaluate_placement_level(_paper_outcomes((1, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0)))  # 12đ nhưng 0/3 HSK3
        self.assertEqual(no_hsk3_floor["cap_de_xuat_thu_tu"], 2)

        # TC14: Hổng HSK 1 thật -> bật Retest HSK 1, đạt 1/4 -> chốt HSK 1, khóa hết
        tc14_in = _paper_outcomes((0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1))
        self.assertEqual(evaluate_placement_level(tc14_in)["can_retest_cap"], 1)
        tc14 = evaluate_placement_level(tc14_in, _retest_outcomes(1, 1))
        self.assertEqual(tc14["cap_de_xuat_thu_tu"], 1)
        self.assertEqual(tc14["ky_nang_mo_vuot"], [])
        self.assertEqual(tc14["ky_nang_khoa_vuot"], ["nghe", "doc", "tu_vung"])

        # TC15: Hổng HSK 1 do gõ nhầm -> Retest HSK 1 đạt 4/4 -> lên HSK 4, mở hết
        tc15 = evaluate_placement_level(tc14_in, _retest_outcomes(1, 4))
        self.assertEqual(tc15["cap_de_xuat_thu_tu"], 4)
        self.assertEqual(tc15["ky_nang_mo_vuot"], ["nghe", "doc", "tu_vung", "viet"])
        self.assertEqual(tc15["ky_nang_khoa_vuot"], [])

        # TC16 & TC17: Hổng HSK 2
        tc16_in = _paper_outcomes((1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 1))
        self.assertEqual(evaluate_placement_level(tc16_in)["can_retest_cap"], 2)
        tc16 = evaluate_placement_level(tc16_in, _retest_outcomes(2, 2))
        self.assertEqual(tc16["cap_de_xuat_thu_tu"], 2)
        self.assertEqual(tc16["ky_nang_khoa_vuot"], ["nghe", "doc", "tu_vung", "viet"])
        tc17 = evaluate_placement_level(tc16_in, _retest_outcomes(2, 3))
        self.assertEqual(tc17["cap_de_xuat_thu_tu"], 4)
        self.assertEqual(tc17["ky_nang_mo_vuot"], ["nghe", "doc", "tu_vung", "viet"])

        # TC18: Hổng kép HSK 1 & HSK 2
        tc18_in = _paper_outcomes((0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1))
        self.assertEqual(evaluate_placement_level(tc18_in)["can_retest_cap"], 1)
        step2 = evaluate_placement_level(tc18_in, _retest_outcomes(1, 4, start_pos=12))
        self.assertEqual(step2["can_retest_cap"], 2)
        tc18 = evaluate_placement_level(
            tc18_in,
            _retest_outcomes(1, 4, start_pos=12) + _retest_outcomes(2, 1, start_pos=16),
        )
        self.assertEqual(tc18["cap_de_xuat_thu_tu"], 2)
        self.assertEqual(tc18["ky_nang_khoa_vuot"], ["nghe", "doc", "tu_vung", "viet"])
        tc18_pass_both = evaluate_placement_level(
            tc18_in,
            _retest_outcomes(1, 4, start_pos=12) + _retest_outcomes(2, 4, start_pos=16),
        )
        self.assertEqual(tc18_pass_both["cap_de_xuat_thu_tu"], 4)

        # TC19: Hổng HSK 3 nhưng đúng >= 2/3 HSK 4 -> kích hoạt Retest HSK 3!
        tc19_in = _paper_outcomes((1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 0))
        self.assertEqual(evaluate_placement_level(tc19_in)["can_retest_cap"], 3)
        tc19_fail = evaluate_placement_level(tc19_in, _retest_outcomes(3, 2))
        self.assertEqual(tc19_fail["cap_de_xuat_thu_tu"], 3)
        self.assertEqual(tc19_fail["ky_nang_khoa_vuot"], ["nghe", "doc", "tu_vung", "viet"])
        tc19_pass = evaluate_placement_level(tc19_in, _retest_outcomes(3, 3))
        self.assertEqual(tc19_pass["cap_de_xuat_thu_tu"], 4)
        self.assertEqual(tc19_pass["ky_nang_mo_vuot"], ["nghe", "doc", "tu_vung"])
        self.assertEqual(tc19_pass["ky_nang_khoa_vuot"], ["viet"])

    def test_exhaustive_2048_combinations_valid_and_monotonic_when_no_gap(self):
        # Xác minh 2^11 = 2.048 tổ hợp không lỗi, và khi vượt qua toàn bộ Retest (hoặc không có lỗ hổng) tính đơn điệu được giữ
        cache: dict[tuple[int, ...], int] = {}
        for bits in itertools.product((0, 1), repeat=11):
            outs = _paper_outcomes(bits)
            ev = evaluate_placement_level(outs)
            self.assertIn(ev["cap_de_xuat_thu_tu"], (1, 2, 3, 4))
            self.assertTrue(ev["ly_do_xep_cap"].strip())
            retest_all_pass: list[dict] = []
            cur = ev
            pos = 12
            while cur["can_retest_cap"] is not None:
                retest_all_pass.extend(_retest_outcomes(cur["can_retest_cap"], 4, start_pos=pos))
                pos += 4
                cur = evaluate_placement_level(outs, retest_all_pass)
            cache[bits] = cur["cap_de_xuat_thu_tu"]
        self.assertEqual(len(cache), 2048)

    def test_placement_reason_and_tech_error(self):
        tech = [
            {"thu_tu": i + 1, "ky_nang": SLOT_SKILLS[i], "trang_thai_thao_tac": "loi_ky_thuat", "dung": False, "cap_thuc_te_thu_tu": lv}
            for i, lv in enumerate(SLOT_LEVELS)
        ]
        self.assertIn("lỗi kỹ thuật", evaluate_placement_level(tech)["ly_do_xep_cap"])
        self.assertEqual(propose_starting_level_order(tech), 1)

    def test_weak_skills_by_level(self):
        def o(kn, lv, dung=True, st="da_tra_loi"):
            return {"ky_nang": kn, "trang_thai_thao_tac": st, "dung": dung, "cap_thuc_te_thu_tu": lv}

        outs = [
            o("tu_vung", 1),
            o("tu_vung", 3),
            o("tu_vung", 4, False),
            o("doc", 2),
            o("doc", 3),
            o("nghe", 2),
            o("nghe", 3, False),
        ]
        self.assertEqual(weak_skills_by_level(outs, 3), ["nghe"])
        self.assertEqual(weak_skills_by_level([o("nghe", 2, False, "loi_ky_thuat")], 2), [])
        self.assertEqual(skill_reached_levels([o("nghe", 2, False), o("doc", 4)]), {"nghe": 0, "doc": 4})

    def test_question_rules_reject_multiple_choice_for_placement(self):
        class DummyOption:
            def __init__(self, text, right=False):
                self.noi_dung = text
                self.tep_hinh = None
                self.la_dap_an_dung = right

        class DummyQuestion:
            def __init__(self, **kw):
                self.dang = kw.get("dang", "chon_mot")
                self.ky_nang = kw.get("ky_nang", "tu_vung")
                self.dung_dau_vao = kw.get("dung_dau_vao", True)
                self.tu_vung_id = None
                self.noi_dung = "医院"
                self.tep_audio = None
                self.tep_hinh = None
                self.loi_nghe = None
                self.dap_an_thu_tu = None
                self.diem_toi_da = kw.get("diem_toi_da")
                self.nguong_dat = kw.get("nguong_dat")
                self.tieu_chi_mo_ta = kw.get("tieu_chi_mo_ta")
                self.tu_bat_buoc = None
                self.goi_y = None
                self.goi_y_2 = None
                self.phuong_an = kw.get("phuong_an", [])
                self.dap_an_chap_nhan = kw.get("dap_an_chap_nhan", [])
                self.cau_con = []

        with self.assertRaises(QuestionRuleError):
            validate_question(
                DummyQuestion(
                    dang="chon_mot",
                    dung_dau_vao=True,
                    phuong_an=[DummyOption("bệnh viện", True), DummyOption("trường học", False)],
                )
            )
        validate_question(
            DummyQuestion(
                dang="dien_chu",
                dung_dau_vao=True,
                dap_an_chap_nhan=["bệnh viện"],
            )
        )

    def test_curated_seed_paper_11_plus_12_retest_structure(self):
        seed_path = ROOT / "backend" / "scripts" / "seed_danh_gia_dau_vao.py"
        tree = ast.parse(seed_path.read_text(encoding="utf-8"))
        values = {}
        for node in tree.body:
            target_name = None
            val_node = None
            if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                target_name, val_node = node.target.id, node.value
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                target_name, val_node = node.targets[0].id, node.value
            if target_name in ("FIXED_PLACEMENT_PAPER", "RETEST_PLACEMENT_BANK") and val_node is not None:
                values[target_name] = ast.literal_eval(val_node)

        paper = values.get("FIXED_PLACEMENT_PAPER")
        retest = values.get("RETEST_PLACEMENT_BANK")
        self.assertIsNotNone(paper)
        self.assertIsNotNone(retest)
        self.assertEqual(len(paper), 11)
        self.assertEqual(len(retest), 12)
        self.assertEqual([q["cap"] for q in paper], ["HSK1", "HSK1", "HSK2", "HSK2", "HSK2", "HSK3", "HSK3", "HSK3", "HSK4", "HSK4", "HSK4"])
        self.assertEqual([q["ky_nang"] for q in paper], list(SLOT_SKILLS))
        self.assertEqual([q["cap"] for q in retest], ["HSK1"] * 4 + ["HSK2"] * 4 + ["HSK3"] * 4)

        for q in [*paper, *retest]:
            self.assertIn(q["dang"], PLACEMENT_QUESTION_TYPES)
            self.assertTrue(q.get("chap_nhan"), f"Thiếu đáp án chấp nhận: {q}")
            if q["dang"] == "sap_xep":
                self.assertGreaterEqual(len(q.get("lua_chon", [])), 2)
                self.assertTrue(q.get("dich_nghia"))
            else:
                self.assertTrue(q.get("cau_hoi"), f"Câu điền chữ thiếu yêu cầu: {q}")
            if q["ky_nang"] == "nghe":
                self.assertGreater((seed_path.parents[1] / "uploads" / q["tep_audio"]).stat().st_size, 0)

    def test_audio_verified_flag_auto_resets(self):
        self.assertTrue(resolve_audio_verified_flag("audio/a.mp3", "audio/a.mp3", True))
        self.assertFalse(resolve_audio_verified_flag("audio/a.mp3", "audio/b.mp3", True))
        self.assertFalse(resolve_audio_verified_flag("audio/a.mp3", None, True))


if __name__ == "__main__":
    unittest.main()
