"""Kiểm thử bộ chấm câu trả lời ngắn 3 lớp (không cần CSDL, không cần ai_ready)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.placement.services.short_answer_grading import (
    build_keywords,
    grade_meaning,
    keyword_hits,
    matches_variants,
    normalize_vi,
    strip_diacritics,
)

CALL_Q = {
    "noi_dung": "因为下雨，所以比赛推迟到下周。",
    "dich_nghia": "Vì trời mưa nên trận đấu hoãn đến tuần sau.",
    "tu_bat_buoc": "trời mưa,hoãn,tuần sau",
    "diem_toi_da": 10,
    "nguong_dat": 6,
}
VOCAB_Q = {
    "noi_dung": "开始",
    "dich_nghia": "bắt đầu",
    "tu_bat_buoc": "",
    "diem_toi_da": 10,
    "nguong_dat": 6,
}


class ShortAnswerGradingTests(unittest.TestCase):
    def test_normalize_and_strip(self):
        self.assertEqual(normalize_vi("  Bắt, đầu!  "), "bắtđầu")
        self.assertEqual(strip_diacritics("Bắt đầu"), "bat dau")

    def test_variant_matching(self):
        variants = ["bắt đầu", "khởi đầu"]
        self.assertTrue(matches_variants("Bắt đầu", variants))
        self.assertTrue(matches_variants("bat dau", variants))  # gõ thiếu dấu
        self.assertTrue(matches_variants("thì bắt đầu", variants))  # thêm từ đệm
        self.assertFalse(matches_variants("kết thúc", variants))
        self.assertFalse(matches_variants("", variants))

    def test_variant_match_short_circuits_ai(self):
        r = grade_meaning(VOCAB_Q, ["bắt đầu", "khởi đầu"], "khởi đầu")
        self.assertTrue(r["hieu"])
        self.assertEqual(r["nguon"], "bien_the")
        self.assertEqual(r["so_lan"], 0)
        self.assertEqual(r["diem"], 10.0)

    def test_empty_answer_is_not_understood(self):
        r = grade_meaning(CALL_Q, [], "   ")
        self.assertFalse(r["hieu"])
        self.assertEqual(r["diem"], 0.0)
        self.assertFalse(r["can_xem_lai"])

    def test_keywords_from_question(self):
        kws = build_keywords(CALL_Q, CALL_Q["dich_nghia"])
        self.assertEqual(kws, ["trời mưa", "hoãn", "tuần sau"])
        self.assertEqual(keyword_hits("trời mưa nên hoãn sang tuần sau", kws), 3)
        self.assertEqual(keyword_hits("trời mưa", kws), 1)  # thiếu dấu vẫn khớp

    def test_fallback_layer_without_ai_uses_keywords(self):
        # Không có AI trong môi trường test -> phải rơi xuống lưới từ khoá, không được raise
        ok = grade_meaning(CALL_Q, [], "vì trời mưa nên trận đấu bị hoãn tới tuần sau", allow_ai=False)
        bad = grade_meaning(CALL_Q, [], "hôm nay tôi đi học", allow_ai=False)
        self.assertTrue(ok["hieu"], ok)
        self.assertFalse(bad["hieu"], bad)
        self.assertIn("từ khoá", ok["ly_do"])

    def test_threshold_is_half_of_keywords(self):
        # 2/3 từ khoá là đạt ngưỡng (làm tròn lên một nửa)
        r = grade_meaning(CALL_Q, [], "trời mưa và hoãn", allow_ai=False)
        self.assertTrue(r["hieu"], r)

    def test_deterministic_only_mode_never_calls_ai(self):
        # allow_ai=False: dùng cho nhánh rẽ cần kết quả tức thời, không được gọi AI
        r = grade_meaning(CALL_Q, [], "trời mưa nên hoãn tới tuần sau", allow_ai=False)
        self.assertTrue(r["hieu"], r)
        self.assertEqual(r["nguon"], "code")
        self.assertEqual(r["so_lan"], 0)


if __name__ == "__main__":
    unittest.main()