"""Kiểm thử bộ chấm câu trả lời tự luận ngắn."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.placement.services.short_answer_grading import (
    matches_variants,
    normalize_vi,
    strip_diacritics,
)

class ShortAnswerGradingTests(unittest.TestCase):
    def test_normalize_and_strip(self):
        self.assertEqual(normalize_vi("  Bắt, đầu!  "), "bắtđầu")
        self.assertEqual(strip_diacritics("Bắt đầu"), "bat dau")

    def test_variant_matching(self):
        variants = ["bắt đầu", "khởi đầu"]
        self.assertTrue(matches_variants("Bắt đầu", variants))
        self.assertTrue(matches_variants("bat dau", variants))  # gõ thiếu dấu
        self.assertFalse(matches_variants("không bắt đầu", variants))
        self.assertFalse(matches_variants("kết thúc", variants))
        self.assertFalse(matches_variants("", variants))

    def test_answer_requires_all_approved_information(self):
        variants = ["sáng mai lúc 8 giờ", "ngày mai lúc 8 giờ sáng"]
        self.assertTrue(matches_variants("Sáng mai, lúc 8 giờ!", variants))
        self.assertFalse(matches_variants("8 giờ", variants))
        self.assertFalse(matches_variants("sáng mai lúc 9 giờ", variants))

    def test_added_negation_cannot_pass(self):
        variants = ["Vì trời mưa nên trận đấu hoãn đến tuần sau."]
        self.assertFalse(matches_variants("Vì trời mưa nên trận đấu không hoãn đến tuần sau.", variants))


if __name__ == "__main__":
    unittest.main()
