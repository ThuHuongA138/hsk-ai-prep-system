"""Kiểm thử đơn vị cho quy đổi Pinyin -> âm đọc gợi nhớ tiếng Việt & giải thích biến điệu."""
import unittest

from app.modules.practice.services.pinyin_guide import analyze_pinyin


class TestPinyinGuide(unittest.TestCase):
    def test_four_tones_ma(self):
        res = analyze_pinyin("mā má mǎ mà")
        self.assertEqual(res["pinyin_doc"], "mā má mǎ mà")
        self.assertEqual(res["am_boi"], "ma má mả mà")
        self.assertEqual(res["bien_dieu"], [])

    def test_tone_3_sandhi_ni_hao(self):
        res = analyze_pinyin("nǐ hǎo")
        self.assertEqual(res["pinyin_doc"], "ní hǎo")
        self.assertEqual(res["am_boi"], "ní hảo")
        self.assertTrue(any("Biến điệu thanh 3" in n for n in res["bien_dieu"]))

    def test_bu_sandhi_before_tone_4(self):
        res = analyze_pinyin("bù duì")
        self.assertEqual(res["pinyin_doc"], "bú duì")
        self.assertTrue(any("bù" in n and "bú" in n for n in res["bien_dieu"]))

    def test_yi_sandhi_rules(self):
        r4 = analyze_pinyin("yīxià")
        self.assertEqual(r4["pinyin_doc"], "yí xià")
        self.assertTrue(any("yí" in n for n in r4["bien_dieu"]))

        r3 = analyze_pinyin("yīdiǎn")
        self.assertEqual(r3["pinyin_doc"], "yì diǎn")
        self.assertTrue(any("yì" in n for n in r3["bien_dieu"]))

    def test_empty_input(self):
        res = analyze_pinyin("")
        self.assertEqual(res, {"pinyin_goc": "", "pinyin_doc": "", "am_boi": "", "bien_dieu": []})


if __name__ == "__main__":
    unittest.main()
