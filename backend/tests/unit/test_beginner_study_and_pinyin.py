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


class TestStudyVerificationAndSpeaking(unittest.TestCase):
    def test_fold_and_verify_requires_real_completion(self):
        from app.modules.practice.services.pinyin_guide import count_verified_study_words, fold_pinyin_answer

        self.assertEqual(fold_pinyin_answer("Nǐ hǎo!"), "nihao")
        cards = [
            {"chu_han": "你好", "pinyin": "nǐ hǎo", "nghia": "Xin chào"},
            {"chu_han": "再见", "pinyin": "zàijiàn", "nghia": "Tạm biệt"},
        ]
        # Bấm hoàn thành trống -> 0/2
        self.assertEqual(count_verified_study_words(cards, []), 0)
        # Mới hoàn thành 1/2 từ -> 1/2
        self.assertEqual(
            count_verified_study_words(cards, [{"chu_han": "你好", "nghe_chon": "Xin chào", "viet_nhap": "ni hao"}]),
            1,
        )
        # Hoàn thành đủ cả 2 từ (hỗ trợ cả da_nghe=True của luồng 4 bước lẫn nghe_chon cũ) -> 2/2
        self.assertEqual(
            count_verified_study_words(
                cards,
                [
                    {"chu_han": "你好", "da_nghe": True, "viet_nhap": "ni hao"},
                    {"chu_han": "再见", "da_nghe": True, "viet_nhap": "再见"},
                ],
            ),
            2,
        )

    def test_speaking_feedback_levels(self):
        from app.modules.practice.services.pinyin_guide import evaluate_speaking_attempt

        # Đủ chuẩn: khớp đúng chữ Hán + độ tin cậy cao + tốc độ rõ
        good = evaluate_speaking_attempt("你好", "nǐ hǎo", "ní hảo", "你好", do_tin_cay=0.95, thoi_luong_ms=900)
        self.assertEqual(good["muc"], "tot")

        # Khớp chữ nhưng độ tin cậy thấp -> KHÔNG khen xuất sắc, chỉ rõ thanh cần chỉnh
        unclear = evaluate_speaking_attempt("对不起", "duìbuqǐ", "", "对不起", do_tin_cay=0.65, thoi_luong_ms=1100)
        self.assertEqual(unclear["muc"], "can_cai_thien")
        self.assertIn("thanh thứ 4", unclear["can_cai_thien"])

        # Đọc quá nhanh -> nhắc đọc chậm, giữ độ dài thanh
        fast = evaluate_speaking_attempt("对不起", "duìbuqǐ", "", "对不起", do_tin_cay=0.95, thoi_luong_ms=200)
        self.assertEqual(fast["muc"], "can_cai_thien")
        self.assertIn("chậm", fast["nhan_xet"])

        # Khớp một phần -> chỉ đúng chữ & thanh điệu cần sửa
        partial = evaluate_speaking_attempt("谢谢你", "xièxie nǐ", "", "谢谢", do_tin_cay=0.8, thoi_luong_ms=900)
        self.assertEqual(partial["muc"], "can_cai_thien")
        self.assertIn("你", partial["can_cai_thien"])

        # Không nghe rõ -> không báo đúng
        empty = evaluate_speaking_attempt("你好", "nǐ hǎo", "", "")
        self.assertEqual(empty["muc"], "can_cai_thien")

    def test_numbered_pinyin_and_contextual_fallback(self):
        from app.modules.practice.services.pinyin_guide import (
            fallback_study_reply,
            is_pinyin_write_correct,
            marked_to_numbered_pinyin,
            numbered_to_marked_pinyin,
        )

        self.assertEqual(numbered_to_marked_pinyin("ni3"), "nǐ")
        self.assertEqual(numbered_to_marked_pinyin("ma1 ma2 ma3 ma4"), "mā má mǎ mà")
        self.assertEqual(marked_to_numbered_pinyin("nǐ hǎo"), "ni3 hao3")
        self.assertTrue(is_pinyin_write_correct("ni3", "nǐ", "你"))
        self.assertTrue(is_pinyin_write_correct("nǐ", "nǐ", "你"))
        self.assertFalse(is_pinyin_write_correct("ni2", "nǐ", "你"))

        reply = fallback_study_reply(
            "Phải nhập như thế nào?",
            {"buoc_so": 3, "chu_han": "你", "pinyin": "nǐ", "pinyin_so": "ni3", "nghia": "bạn"},
        )
        self.assertIn("ni3", reply)
        self.assertIn("nǐ", reply)

    def test_bilingual_tts_splits_chinese_and_strips_pinyin(self):
        from app.modules.practice.services.pinyin_guide import split_bilingual_speech_segments

        segs = split_bilingual_speech_segments(
            "Để đọc đúng từ 对不起, bạn hãy đọc thành duì bu qǐ với giọng tự nhiên nhé."
        )
        self.assertIn(("zh", "对不起"), segs)
        vi_joined = " ".join(txt for lang, txt in segs if lang == "vi")
        self.assertNotIn("duì", vi_joined)
        self.assertNotIn("qǐ", vi_joined)

        # Từ tiếng Việt bình thường có dấu sắc/huyền (`làm`, `mà`, `kéo`, `pà`, `ba`) phải được giữ nguyên
        vi_cmp = split_bilingual_speech_segments(
            "Đừng lo nè, bạn làm đúng rồi mà! Chữ 爸 (bà) đọc gần giống chữ pà hoặc ba trong tiếng Việt đó!"
        )
        cmp_text = " ".join(txt for lang, txt in vi_cmp if lang == "vi")
        self.assertIn("làm", cmp_text)
        self.assertIn("mà", cmp_text)
        self.assertIn("pà", cmp_text)
        self.assertIn("ba", cmp_text)
        self.assertNotIn("bà", cmp_text)

        # Bộ thủ đơn lẻ (`亻`, `讠`) phải chuyển sang tên tiếng Việt để TTS không rơi vào chữ câm, chữ Hán hoàn chỉnh vẫn giữ
        rad_segs = split_bilingual_speech_segments("Viết bộ 亻 bên trái trước rồi viết chữ 也 bên phải nhé!")
        rad_vi = " ".join(txt for lang, txt in rad_segs if lang == "vi")
        self.assertIn("bộ nhân đứng", rad_vi)
        self.assertNotIn("bộ bộ", rad_vi)
        self.assertIn(("zh", "也"), rad_segs)

    def test_expressive_tts_chunks_vary_prosody_and_bump_energy(self):
        from app.modules.practice.services.pinyin_guide import (
            plan_expressive_speech_chunks,
            split_bilingual_speech_segments,
        )

        segs = split_bilingual_speech_segments("Tuyệt vời! Chữ 爸 nghĩa là bố. Nghe rõ chưa?")
        chunks = plan_expressive_speech_chunks(segs)
        vi_chunks = [c for c in chunks if c[0] == "vi"]
        zh_chunks = [c for c in chunks if c[0] == "zh"]
        self.assertEqual(len(zh_chunks), 1)
        # Chữ Hán xen trong câu giảng phải đọc chậm rãi (-6%) và giữ nguyên cao độ (+0Hz) để không méo thanh điệu
        self.assertEqual(zh_chunks[0][2:], ("-6%", "+0Hz"))
        # "Tuyệt vời!" nhấn chậm nhẹ (-4%, +10Hz); các câu sau giữ nhịp vừa phải (+4%..+10%), không dồn dập
        self.assertEqual(vi_chunks[0][2:], ("-4%", "+10Hz"))
        pitches = [c[3] for c in vi_chunks]
        self.assertTrue(len(set(pitches)) >= 2)
        self.assertTrue(all(4 <= int(c[2].strip("+%")) <= 10 for c in vi_chunks[1:]))

    def test_fallback_reply_explains_vietnamese_sound_when_hard_to_hear(self):
        from app.modules.practice.services.pinyin_guide import fallback_study_reply

        reply = fallback_study_reply(
            "Trời ơi tôi nghe nó khó nghe quá",
            {"buoc_so": 1, "chu_han": "爸", "pinyin": "bà", "am_boi": "pà", "nghia": "bố, ba"},
        )
        self.assertIn("爸", reply)
        self.assertIn("pà", reply)
        self.assertIn("tiếng Việt", reply)

    def test_resolve_mouth_video_from_uploads(self):
        import tempfile
        from pathlib import Path
        from app.modules.practice.services.pinyin_guide import marked_to_numbered_pinyin, mouth_video_slug, resolve_mouth_video

        self.assertEqual(mouth_video_slug(marked_to_numbered_pinyin("duìbuqǐ")), "dui4_bu_qi3")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Chưa có file -> trả None
            self.assertIsNone(resolve_mouth_video(root, "爸", "ba4"))
            # Có file khớp slug -> tự trả /media/khau_hinh/ba4.mp4
            kh = root / "khau_hinh"
            kh.mkdir()
            (kh / "ba4.mp4").write_bytes(b"0" * 512)
            self.assertEqual(resolve_mouth_video(root, "爸", "ba4"), "/media/khau_hinh/ba4.mp4")
            # Có file theo tu_{id} -> ưu tiên tu_{id}.mp4
            (kh / "tu_7.mp4").write_bytes(b"0" * 512)
            self.assertEqual(resolve_mouth_video(root, "爸", "ba4", word_id=7), "/media/khau_hinh/tu_7.mp4")

    def test_pronunciation_guide_handles_sandhi_and_articulation(self):
        from app.modules.practice.services.pinyin_guide import build_pronunciation_guide

        # nǐ hǎo biến điệu thành ní (thanh 2) + hǎo (thanh 3)
        g_nh = build_pronunciation_guide("nǐ hǎo")
        self.assertEqual([x["thanh"] for x in g_nh], [2, 3])
        self.assertEqual(g_nh[0]["nhom_khau_hinh"], "rang")
        self.assertEqual(g_nh[1]["nhom_khau_hinh"], "cuong_hong")

        # qù có âm ü -> nhóm tron_moi
        g_qu = build_pronunciation_guide("qù")
        self.assertEqual(g_qu[0]["thanh"], 4)
        self.assertEqual(g_qu[0]["nhom_khau_hinh"], "tron_moi")

    def test_four_step_completion_strict_gates(self):
        from app.modules.practice.services.pinyin_guide import (
            build_pinyin_distractors,
            build_stroke_guide,
            count_verified_study_words,
        )

        stroke = build_stroke_guide("爸")
        self.assertIn("8 nét", stroke)
        self.assertIn("父", stroke)
        opts_ba = build_pinyin_distractors("bà", shift_seed=1)
        self.assertEqual(len(opts_ba), 3)
        self.assertIn("bà", opts_ba)

        cards = [{"chu_han": "妈", "pinyin": "mā", "nghia": "mẹ"}]
        # Chưa nghe xong Bước 1 (da_nghe=False) -> không được tính
        self.assertEqual(
            count_verified_study_words(
                cards,
                [{"chu_han": "妈", "da_nghe": False, "da_doc": True, "da_viet": True, "da_noi": True}],
            ),
            0,
        )
        # Chưa nghe đọc câu Bước 2 (da_doc=False) -> không được tính
        self.assertEqual(
            count_verified_study_words(
                cards,
                [{"chu_han": "妈", "da_nghe": True, "da_doc": False, "da_viet": True, "da_noi": True}],
            ),
            0,
        )
        # Chưa qua Bước 3 nhìn mặt chữ & cách viết (da_viet=False, viet_nhap="") -> không được tính
        self.assertEqual(
            count_verified_study_words(
                cards,
                [{"chu_han": "妈", "da_nghe": True, "da_doc": True, "da_viet": False, "viet_nhap": "", "da_noi": True}],
            ),
            0,
        )
        # Chưa hoàn thành Bước 4 nói (da_noi=False) -> không được tính
        self.assertEqual(
            count_verified_study_words(
                cards,
                [{"chu_han": "妈", "da_nghe": True, "da_doc": True, "da_viet": True, "da_noi": False}],
            ),
            0,
        )
        # Hoàn thành đủ 4 bước (không cần kiểm tra cuối từ Bước 5) -> 1/1
        self.assertEqual(
            count_verified_study_words(
                cards,
                [{"chu_han": "妈", "da_nghe": True, "da_doc": True, "da_viet": True, "da_noi": True}],
            ),
            1,
        )

    def test_sentence_breakdown_for_reteaching(self):
        from app.modules.practice.services.pinyin_guide import build_sentence_breakdown

        baba = {"chu_han": "爸", "pinyin": "bà", "nghia": "bố, ba", "vd_cau": "爸爸好。"}
        parts_baba = build_sentence_breakdown(baba)
        self.assertEqual(parts_baba[0], "爸 (bà) = bố, ba")
        self.assertIn("好 = tốt, khỏe / chào", parts_baba)
        self.assertFalse(any("爸爸 =" in p for p in parts_baba))

        mama = {"chu_han": "妈", "pinyin": "mā", "nghia": "mẹ, má", "vd_cau": "妈妈在家。"}
        parts_mama = build_sentence_breakdown(mama)
        self.assertIn("妈 (mā) = mẹ, má", parts_mama)
        self.assertIn("在 = ở, đang ở", parts_mama)
        self.assertIn("家 = nhà", parts_mama)

    def test_conversational_tts_text_and_wav_header(self):
        from app.modules.practice.services.pinyin_guide import (
            build_conversational_tts_text,
            pcm16_to_wav_bytes,
            split_bilingual_speech_segments,
        )

        segs = split_bilingual_speech_segments("Sẵn sàng chưa? Đây là từ 爸 (bà), nghĩa là bố đó!")
        spoken = build_conversational_tts_text(segs)
        self.assertIn("爸", spoken)
        self.assertNotIn("bà", spoken)

        wav = pcm16_to_wav_bytes(b"\x00\x00" * 240, sample_rate=24000)
        self.assertTrue(wav.startswith(b"RIFF"))
        self.assertEqual(wav[8:12], b"WAVE")
        self.assertEqual(len(wav), 44 + 480)

    def test_character_mnemonic_explains_components(self):
        from app.modules.practice.services.pinyin_guide import (
            build_character_mnemonic,
            build_character_mnemonic_detail,
        )

        detail = build_character_mnemonic_detail("爸", "bà", "bố, ba")
        self.assertEqual(len(detail["cac_phan"]), 2)
        self.assertEqual(detail["cac_phan"][0]["chu"], "父")
        self.assertEqual(detail["cac_phan"][0]["pinyin"], "fù")
        self.assertEqual(detail["cac_phan"][1]["pinyin"], "bā")
        self.assertIn("父", detail["tom_tat"])
        self.assertIn("fù", detail["tom_tat"])

        m_baba = build_character_mnemonic("爸", "bà", "bố, ba")
        self.assertIn("父", m_baba)
        self.assertIn("巴", m_baba)

        # Từ ghép HSK chưa có trong bảng vẫn ghép gợi ý từ thành phần đã biết
        m_comp = build_character_mnemonic("大马", "dà mǎ", "ngựa lớn")
        self.assertIn("大", m_comp)

        # Tượng hình quen thuộc: 木 (cây), 人 (người bước đi), 火 (đống lửa), 休 (người tựa cây nghỉ ngơi)
        xiu = build_character_mnemonic_detail("休", "xiū", "nghỉ ngơi")
        self.assertEqual([p["chu"] for p in xiu["cac_phan"]], ["亻", "木"])
        self.assertIn("nghỉ ngơi", xiu["tom_tat"])
        self.assertIn("cái cây", build_character_mnemonic("木", "mù", "cây, gỗ"))
        self.assertIn("lửa", build_character_mnemonic("火", "huǒ", "lửa"))
        self.assertIn("bước đi", build_character_mnemonic("人", "rén", "người"))

        # Từ bất kỳ vẫn có mẹo nhớ gọn, không trả rỗng
        m_other = build_character_mnemonic("茶", "chá", "trà", am_boi="trá")
        self.assertIn("茶", m_other)
        self.assertIn("trà", m_other)

    def test_sentence_breakdown_detail_includes_pinyin_in_order(self):
        from app.modules.practice.services.pinyin_guide import analyze_pinyin, build_sentence_breakdown_detail

        baba = {"chu_han": "爸", "pinyin": "bà", "nghia": "bố, ba", "vd_cau": "爸爸好。"}
        detail = build_sentence_breakdown_detail(baba)
        self.assertEqual([d["chu"] for d in detail], ["爸爸", "好"])
        self.assertEqual(detail[0]["pinyin"], "bàba")
        self.assertEqual(detail[0]["am_boi"], "pà pa")
        self.assertEqual(detail[1]["pinyin"], "hǎo")
        self.assertEqual(detail[1]["am_boi"], "hảo")
        self.assertIn("tốt", detail[1]["nghia"])

        horse = {"chu_han": "马", "pinyin": "mǎ", "nghia": "con ngựa", "vd_cau": "一匹马。"}
        horse_detail = build_sentence_breakdown_detail(horse)
        self.assertEqual([d["chu"] for d in horse_detail], ["一", "匹", "马"])
        self.assertTrue(all(d["pinyin"] and d["am_boi"] and d["nghia"] for d in horse_detail))
        self.assertEqual(horse_detail[1]["am_boi"], "phỉ")
        self.assertIn(" ", analyze_pinyin("xuéxiào")["am_boi"])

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
