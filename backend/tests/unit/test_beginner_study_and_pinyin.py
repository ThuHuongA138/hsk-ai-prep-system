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


    def test_wav_f0_tone_verifier_catches_ba_rising_vs_falling(self):
        import array
        import math
        from app.modules.practice.services.pinyin_guide import (
            check_wav_single_syllable_tone,
            enforce_gemini_tone_consistency,
            pcm16_to_wav_bytes,
        )

        def synth_contour(f0_fn, dur=0.35, sr=16000) -> bytes:
            n = int(dur * sr)
            phase = 0.0
            samples = array.array("h")
            # Thêm 0.05s im lặng đầu/cuối giống ghi âm thực tế
            pad = [0] * int(0.05 * sr)
            samples.extend(pad)
            for i in range(n):
                t = i / n
                f0 = f0_fn(t)
                phase += 2.0 * math.pi * f0 / sr
                env = min(1.0, t / 0.08, (1.0 - t) / 0.08)
                val = 0.65 * math.sin(phase) + 0.25 * math.sin(2.0 * phase) + 0.10 * math.sin(3.0 * phase)
                samples.append(int(max(-1.0, min(1.0, val * env)) * 18000))
            samples.extend(pad)
            return pcm16_to_wav_bytes(samples.tobytes(), sample_rate=sr)

        wav_t1 = synth_contour(lambda t: 215.0)                             # bā: ngang cao
        wav_t2 = synth_contour(lambda t: 145.0 + 70.0 * t)                  # bá: đi lên (dấu sắc)
        wav_t3 = synth_contour(lambda t: 155.0 - 50.0 * math.sin(math.pi * t))  # bǎ: xuống thấp rồi lên
        wav_t4 = synth_contour(lambda t: 230.0 - 105.0 * t)                 # bà: rơi mạnh xuống thấp

        # Đọc `bá` (thanh 2 đi lên) cho mẫu `bà` (thanh 4) -> BẮT ĐƯỢC NGAY là sai thanh
        bad_t2_on_t4 = check_wav_single_syllable_tone(wav_t2, "bà")
        self.assertIsNotNone(bad_t2_on_t4)
        self.assertFalse(bad_t2_on_t4["khop"])
        self.assertEqual(bad_t2_on_t4["huong"], "len")
        self.assertEqual(bad_t2_on_t4["pinyin_nghe_duoc"], "bá")

        # Đọc ngang `bā` cho mẫu `bà` -> BẮT ĐƯỢC
        bad_t1_on_t4 = check_wav_single_syllable_tone(wav_t1, "bà")
        self.assertIsNotNone(bad_t1_on_t4)
        self.assertFalse(bad_t1_on_t4["khop"])

        # Đọc đúng từng thanh -> KHỚP
        self.assertTrue(check_wav_single_syllable_tone(wav_t4, "bà")["khop"])
        self.assertTrue(check_wav_single_syllable_tone(wav_t2, "má")["khop"])
        self.assertTrue(check_wav_single_syllable_tone(wav_t1, "mā")["khop"])
        self.assertTrue(check_wav_single_syllable_tone(wav_t3, "mǎ")["khop"])

        # Đọc lệch các thanh còn lại -> BẮT ĐƯỢC
        self.assertFalse(check_wav_single_syllable_tone(wav_t4, "má")["khop"])
        self.assertFalse(check_wav_single_syllable_tone(wav_t4, "mā")["khop"])
        self.assertFalse(check_wav_single_syllable_tone(wav_t2, "mǎ")["khop"])

        # Từ nhiều âm tiết -> trả None (không bác bỏ nhầm)
        self.assertIsNone(check_wav_single_syllable_tone(wav_t2, "nǐ hǎo"))

        # Hậu kiểm Gemini: dù AI khen nhầm `tot` cho bản ghi `bá` khi mẫu là `爸 (bà)` -> ép hạ về `can_cai_thien`
        overridden = enforce_gemini_tone_consistency(
            {"muc": "tot", "dung_thanh_dieu": True, "pinyin_nghe_duoc": "bà", "nghe_duoc": "爸", "nhan_xet": "Chuẩn rồi!"},
            wav_t2,
            "爸",
            "bà",
        )
        self.assertEqual(overridden["muc"], "can_cai_thien")
        self.assertIn("bá", overridden["nhan_xet"])
        self.assertIn("Thanh 4", overridden["nhan_xet"])

        # Nếu đọc đúng `bà` + Gemini chấm `tot` -> giữ nguyên `tot`
        kept = enforce_gemini_tone_consistency(
            {"muc": "tot", "dung_thanh_dieu": True, "pinyin_nghe_duoc": "bà", "nghe_duoc": "爸", "nhan_xet": "Chuẩn rồi!"},
            wav_t4,
            "爸",
            "bà",
        )
        self.assertEqual(kept["muc"], "tot")


if __name__ == "__main__":
    unittest.main()
