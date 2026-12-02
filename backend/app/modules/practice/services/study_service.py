"""Dịch vụ trang Học bài tách biệt và chuỗi bài 'Bắt đầu từ số 0'.

- Không thêm bảng CSDL mới:
  + Chuỗi bài 'Bắt đầu từ số 0' (4 bài) được biên soạn chuẩn cho người chưa biết gì về tiếng Trung
    (Pinyin, 4 thanh điệu, biến điệu thanh, đọc gợi nhớ tiếng Việt, câu giao tiếp đầu tiên).
  + Bài học HSK 1–4 gom nhóm trực tiếp từ bảng `tu_vung` đã xuất bản (8 từ / bài), gắn thêm
    âm đọc gợi nhớ tiếng Việt và giải thích biến điệu từ `pinyin_guide`.
  + Tiến độ hoàn thành bài học lưu trong `luot_lam` (`loai_boc_cau = 'on_ho_tro'`, `trang_thai = 'da_nop'`).
  + Xác thực hoàn thành thật sự trên máy chủ dựa trên kết quả Nghe & Viết từng từ trong bài.
  + Ở HSK 2+: hoàn thành lần đầu mỗi bài học mới được cộng +1 năng lượng (không vượt trần,
    ghi vào `nhat_ky_thuong` với `ly_do = 'thuong_cuoi_thua'` để `v_doi_soat_nang_luong` luôn cân bằng).
"""
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.common.service_errors import ConflictError, NotFoundError, RuleError
from app.modules.practice.services import path_view
from app.modules.practice.services.pinyin_guide import (
    analyze_pinyin,
    build_character_mnemonic_detail,
    build_pinyin_distractors,
    build_pronunciation_guide,
    build_sentence_breakdown,
    build_sentence_breakdown_detail,
    build_stroke_guide,
    count_verified_study_words,
    evaluate_speaking_attempt,
    fallback_study_reply,
    fold_pinyin_answer,
    marked_to_numbered_pinyin,
    resolve_mouth_video,
)
from app.storage.static_media import UPLOADS_DIR

STUDY_WORDS_PER_LESSON = path_view.STUDY_WORDS_PER_LESSON

_FALLBACK_WORD_MEANINGS = ("xin chào", "tạm biệt", "cảm ơn bạn")
_FALLBACK_HAN_CHOICES = ("你", "好", "大", "他", "妈", "喝")


def _attach_word_choices(cards: list[dict]) -> list[dict]:
    """Gắn sẵn 3 câu kiểm tra cuối từ (âm đọc, nghĩa, mặt chữ Hán) và phân tích câu."""
    n = len(cards)
    out = []
    for idx, c in enumerate(cards):
        distractors = [cards[(idx + step) % n]["nghia"] for step in range(1, min(4, n))]
        uniq = list(dict.fromkeys([c["nghia"], *distractors]))
        for extra in _FALLBACK_WORD_MEANINGS:
            if len(uniq) >= 3:
                break
            if extra not in uniq:
                uniq.append(extra)
        uniq = uniq[:3]
        shift = idx % len(uniq) if uniq else 0
        choices = uniq[shift:] + uniq[:shift]

        han_distractors = [cards[(idx + step) % n]["chu_han"] for step in range(1, min(4, n))]
        han_uniq = list(dict.fromkeys([c["chu_han"], *han_distractors]))
        for extra_h in _FALLBACK_HAN_CHOICES:
            if len(han_uniq) >= 3:
                break
            if extra_h not in han_uniq:
                han_uniq.append(extra_h)
        han_uniq = han_uniq[:3]
        h_shift = (idx + 1) % len(han_uniq) if han_uniq else 0
        han_choices = han_uniq[h_shift:] + han_uniq[:h_shift]

        out.append({
            **c,
            "nghe_lua_chon": choices,
            "buoc5_am_lua_chon": build_pinyin_distractors(c["pinyin"], shift_seed=idx),
            "buoc5_chu_lua_chon": han_choices,
            "buoc2_phan_tich": build_sentence_breakdown(c, cards),
            "buoc2_phan_tich_chi_tiet": build_sentence_breakdown_detail(c, cards),
        })
    return out

# 4 bài nhập môn tách biệt hoàn toàn với HSK 1
ZERO_START_LESSONS: list[dict] = [
    {
        "bai_so": 1,
        "ten": "Bài 1: Làm quen Pinyin — Thanh mẫu & Vận mẫu",
        "mo_ta": "Hiểu cách ghép phụ âm (thanh mẫu) và nguyên âm (vận mẫu) để tự đọc mặt chữ Pinyin ngay buổi đầu.",
        "giai_thich": [
            "Pinyin là hệ phiên âm Latin giúp người mới đọc được chữ Hán mà chưa cần nhớ mặt chữ phức tạp.",
            "Mỗi âm tiết tiếng Trung gồm 3 phần: Thanh mẫu (phụ âm đầu) + Vận mẫu (vần) + Thanh điệu (dấu giọng).",
            "Một số phụ âm đọc khác tiếng Việt: b đọc như p nhẹ (không bật hơi), d đọc như t nhẹ, g đọc như c/k, q đọc gần tr bật hơi, x đọc gần x nhẹ.",
        ],
        "the_tu": [
            {"chu_han": "爸", "pinyin": "bà", "nghia": "bố, ba", "ghi_chu": "b đọc gần như p nhẹ, không bật hơi (pà)", "vd_cau": "爸爸好。", "vd_pinyin": "Bàba hǎo.", "vd_nghia": "Chào bố ạ."},
            {"chu_han": "妈", "pinyin": "mā", "nghia": "mẹ, má", "ghi_chu": "m đọc như m tiếng Việt, kéo ngang giọng (ma~)", "vd_cau": "妈妈在家。", "vd_pinyin": "Māma zài jiā.", "vd_nghia": "Mẹ đang ở nhà."},
            {"chu_han": "大", "pinyin": "dà", "nghia": "to, lớn", "ghi_chu": "d đọc như t nhẹ (tà), không đọc là đ", "vd_cau": "很大。", "vd_pinyin": "Hěn dà.", "vd_nghia": "Rất to."},
            {"chu_han": "他", "pinyin": "tā", "nghia": "anh ấy, ông ấy", "ghi_chu": "t đọc như th bật hơi nhẹ (tha~)", "vd_cau": "他是老师。", "vd_pinyin": "Tā shì lǎoshī.", "vd_nghia": "Anh ấy là giáo viên."},
            {"chu_han": "哥", "pinyin": "gē", "nghia": "anh trai", "ghi_chu": "g đọc như c/k, vần e đọc gần ưa (cưa~)", "vd_cau": "哥哥好。", "vd_pinyin": "Gēge hǎo.", "vd_nghia": "Chào anh trai."},
            {"chu_han": "喝", "pinyin": "hē", "nghia": "uống", "ghi_chu": "h đọc khẽ ở cổ họng (hưa~)", "vd_cau": "喝茶。", "vd_pinyin": "Hē chá.", "vd_nghia": "Uống trà."},
            {"chu_han": "去", "pinyin": "qù", "nghia": "đi", "ghi_chu": "q bật hơi nhẹ gần tr, u sau q đọc là uy (trùy)", "vd_cau": "我去学校。", "vd_pinyin": "Wǒ qù xuéxiào.", "vd_nghia": "Tôi đi đến trường."},
            {"chu_han": "谢", "pinyin": "xiè", "nghia": "cảm ơn", "ghi_chu": "x đọc gần x nhẹ, ie đọc iê (xiề)", "vd_cau": "谢谢你。", "vd_pinyin": "Xièxie nǐ.", "vd_nghia": "Cảm ơn bạn."},
        ],
    },
    {
        "bai_so": 2,
        "ten": "Bài 2: 4 Thanh điệu tiếng Trung (mā · má · mǎ · mà)",
        "mo_ta": "Phân biệt 4 thanh điệu cốt lõi và thanh nhẹ — đổi dấu là đổi nghĩa hoàn toàn.",
        "giai_thich": [
            "Thanh 1 (mā): đọc cao và kéo ngang đều giọng — như «Maa~ kéo giọng ngang».",
            "Thanh 2 (má): đọc từ giữa lên cao — như «Má? ngạc nhiên giọng lên» (gần dấu sắc tiếng Việt).",
            "Thanh 3 (mǎ): hạ giọng xuống thấp rồi hơi luyến lên — như «Mả hỏi hạ xuống rồi lên» (gần dấu hỏi).",
            "Thanh 4 (mà): hạ giọng dứt khoát từ cao xuống thấp — như «Mà nói bình thường hạ giọng cuối» (gần dấu huyền dứt khoát).",
            "Thanh nhẹ (ma): không có dấu, đọc ngắn và nhẹ hơn âm trước.",
        ],
        "the_tu": [
            {"chu_han": "妈", "pinyin": "mā", "nghia": "mẹ (Thanh 1)", "ghi_chu": "Maa~ kéo giọng ngang, đều và cao", "vd_cau": "妈妈。", "vd_pinyin": "Māma.", "vd_nghia": "Mẹ."},
            {"chu_han": "麻", "pinyin": "má", "nghia": "cây gai / tê (Thanh 2)", "ghi_chu": "Má? ngạc nhiên giọng đi lên", "vd_cau": "麻烦你。", "vd_pinyin": "Máfán nǐ.", "vd_nghia": "Làm phiền bạn."},
            {"chu_han": "马", "pinyin": "mǎ", "nghia": "con ngựa (Thanh 3)", "ghi_chu": "Mả hỏi hạ giọng xuống thấp rồi hơi lên", "vd_cau": "一匹马。", "vd_pinyin": "Yī pǐ mǎ.", "vd_nghia": "Một con ngựa."},
            {"chu_han": "骂", "pinyin": "mà", "nghia": "mắng (Thanh 4)", "ghi_chu": "Mà nói dứt khoát, hạ giọng cuối", "vd_cau": "别骂他。", "vd_pinyin": "Bié mà tā.", "vd_nghia": "Đừng mắng anh ấy."},
            {"chu_han": "吗", "pinyin": "ma", "nghia": "trợ từ hỏi «không?» (Thanh nhẹ)", "ghi_chu": "Đọc ngắn, nhẹ, đặt cuối câu hỏi", "vd_cau": "你好吗？", "vd_pinyin": "Nǐ hǎo ma?", "vd_nghia": "Bạn khỏe không?"},
            {"chu_han": "好", "pinyin": "hǎo", "nghia": "tốt, khỏe (Thanh 3)", "ghi_chu": "Hảo — hạ xuống rồi luyến nhẹ lên", "vd_cau": "很好。", "vd_pinyin": "Hěn hǎo.", "vd_nghia": "Rất tốt."},
        ],
    },
    {
        "bai_so": 3,
        "ten": "Bài 3: Quy tắc Biến điệu thanh (nǐ hǎo → ní hảo)",
        "mo_ta": "Giải thích vì sao viết nǐ hǎo nhưng người Trung đọc là ní hảo, cùng quy tắc đổi dấu của 不 (bù) và 一 (yī).",
        "giai_thich": [
            "Quy tắc 1 — Hai thanh 3 đi liền (3 + 3 → 2 + 3): Khi hai chữ đều là thanh 3 đứng cạnh nhau, chữ đầu đọc thành thanh 2 để khỏi bị nặng giọng. Vì vậy viết là nǐ hǎo nhưng đọc là «ní hảo»!",
            "Quy tắc 2 — Chữ 不 (bù, không): Bình thường là thanh 4 (pù), nhưng đứng trước một chữ thanh 4 khác thì đổi thành thanh 2 (bú). Ví dụ: 不对 (bù duì) đọc là «bú duì».",
            "Quy tắc 3 — Chữ 一 (yī, số 1): Đứng trước thanh 4 đọc thành thanh 2 (yí), đứng trước thanh 1/2/3 đọc thành thanh 4 (yì). Ví dụ: 一下 đọc là «yí xià», 一点 đọc là «yì diǎn».",
        ],
        "the_tu": [
            {"chu_han": "你好", "pinyin": "nǐ hǎo", "nghia": "Xin chào", "ghi_chu": "Viết nǐ hǎo (3+3) nhưng đọc thành ní hảo (2+3)", "vd_cau": "你好！很高兴认识你。", "vd_pinyin": "Nǐ hǎo! Hěn gāoxìng rènshi nǐ.", "vd_nghia": "Xin chào! Rất vui được quen bạn."},
            {"chu_han": "很好", "pinyin": "hěn hǎo", "nghia": "Rất tốt, rất khỏe", "ghi_chu": "Hai thanh 3 đi liền → hěn đọc thành hén (hấn hảo)", "vd_cau": "我很好。", "vd_pinyin": "Wǒ hěn hǎo.", "vd_nghia": "Tôi rất khỏe."},
            {"chu_han": "不对", "pinyin": "bù duì", "nghia": "Không đúng", "ghi_chu": "bù đứng trước thanh 4 duì → đọc bú duì", "vd_cau": "这样不对。", "vd_pinyin": "Zhèyàng bù duì.", "vd_nghia": "Làm vậy không đúng."},
            {"chu_han": "不客气", "pinyin": "bù kèqi", "nghia": "Đừng khách sáo", "ghi_chu": "bù đứng trước thanh 4 kè → đọc bú kèqi", "vd_cau": "谢谢！— 不客气。", "vd_pinyin": "Xièxie! — Bù kèqi.", "vd_nghia": "Cảm ơn! — Đừng khách sáo."},
            {"chu_han": "一下", "pinyin": "yīxià", "nghia": "một chút, một lát", "ghi_chu": "yī đứng trước thanh 4 xià → đọc yí xià", "vd_cau": "请等一下。", "vd_pinyin": "Qǐng děng yīxià.", "vd_nghia": "Xin đợi một chút."},
            {"chu_han": "一点", "pinyin": "yīdiǎn", "nghia": "một chút, một ít", "ghi_chu": "yī đứng trước thanh 3 diǎn → đọc yì diǎn", "vd_cau": "客气一点。", "vd_pinyin": "Kèqi yīdiǎn.", "vd_nghia": "Khách khí một chút."},
        ],
    },
    {
        "bai_so": 4,
        "ten": "Bài 4: Câu giao tiếp đầu tiên cho người mới",
        "mo_ta": "Học trọn 8 câu giao tiếp thông dụng nhất để nghe hiểu và mở miệng nói được ngay trong ngày đầu.",
        "giai_thich": [
            "Với người mới bắt đầu, học trọn câu ngắn kèm âm đọc gợi nhớ giúp phản xạ giao tiếp nhanh hơn nhiều so với học từ rời.",
            "Hãy bấm nút loa nghe giọng chuẩn nhiều lần, sau đó sang tab Nói để ghi âm và tự so sánh giọng mình với giọng mẫu.",
        ],
        "the_tu": [
            {"chu_han": "我走啊", "pinyin": "wǒ zǒu a", "nghia": "Tôi đi đây", "ghi_chu": "wǒ + zǒu là 2 thanh 3 → đọc wó zǒu a", "vd_cau": "我走啊，再见！", "vd_pinyin": "Wǒ zǒu a, zàijiàn!", "vd_nghia": "Tôi đi đây, tạm biệt!"},
            {"chu_han": "慢走", "pinyin": "màn zǒu", "nghia": "Về nhé / Đi cẩn thận nhé", "ghi_chu": "Câu tiễn khách rất lịch sự trong tiếng Trung", "vd_cau": "您慢走。", "vd_pinyin": "Nín màn zǒu.", "vd_nghia": "Ngài về cẩn thận nhé."},
            {"chu_han": "再见", "pinyin": "zàijiàn", "nghia": "Tạm biệt", "ghi_chu": "Hai thanh 4 liên tiếp, đọc rõ và dứt khoát", "vd_cau": "明天见，再见！", "vd_pinyin": "Míngtiān jiàn, zàijiàn!", "vd_nghia": "Hẹn ngày mai, tạm biệt!"},
            {"chu_han": "请等一下", "pinyin": "qǐng děng yīxià", "nghia": "Xin đợi một chút", "ghi_chu": "qǐng + děng biến điệu thành qíng děng; yī + xià đọc yí xià", "vd_cau": "请等一下，我马上来。", "vd_pinyin": "Qǐng děng yīxià, wǒ mǎshàng lái.", "vd_nghia": "Xin đợi một chút, tôi tới ngay."},
            {"chu_han": "别客气", "pinyin": "bié kèqi", "nghia": "Xin đừng khách khí", "ghi_chu": "bié nghĩa là «đừng»", "vd_cau": "别客气，请坐。", "vd_pinyin": "Bié kèqi, qǐng zuò.", "vd_nghia": "Đừng khách khí, mời ngồi."},
            {"chu_han": "对不起", "pinyin": "duìbuqǐ", "nghia": "Xin lỗi", "ghi_chu": "Âm bu ở giữa đọc nhẹ", "vd_cau": "对不起，我来晚了。", "vd_pinyin": "Duìbuqǐ, wǒ lái wǎn le.", "vd_nghia": "Xin lỗi, tôi đến muộn rồi."},
            {"chu_han": "没关系", "pinyin": "méi guānxi", "nghia": "Không sao đâu", "ghi_chu": "Câu đáp lại lịch sự cho «对不起»", "vd_cau": "没关系，别担心。", "vd_pinyin": "Méi guānxi, bié dānxīn.", "vd_nghia": "Không sao đâu, đừng lo."},
            {"chu_han": "谢谢你", "pinyin": "xièxie nǐ", "nghia": "Cảm ơn bạn", "ghi_chu": "Chữ 谢 thứ hai đọc thanh nhẹ", "vd_cau": "非常谢谢你！", "vd_pinyin": "Fēicháng xièxie nǐ!", "vd_nghia": "Vô cùng cảm ơn bạn!"},
        ],
    },
]


def _enrich_card(item: dict, show_am_boi_default: bool = True) -> dict:
    py_info = analyze_pinyin(item.get("pinyin"))
    ex_info = analyze_pinyin(item.get("vd_pinyin")) if item.get("vd_pinyin") else None
    pinyin_so = marked_to_numbered_pinyin(item.get("pinyin"))
    video_url = resolve_mouth_video(
        UPLOADS_DIR,
        item["chu_han"],
        pinyin_so,
        word_id=item.get("id"),
        explicit_url=item.get("video_khau_hinh"),
    )
    mnemonic = build_character_mnemonic_detail(
        item.get("chu_han") or "",
        item.get("pinyin") or "",
        item.get("nghia") or "",
        am_boi=py_info["am_boi"],
        ghi_chu=item.get("ghi_chu") or "",
    )
    return {
        "id": item.get("id"),
        "chu_han": item["chu_han"],
        "pinyin": item.get("pinyin") or "",
        "pinyin_so": pinyin_so,
        "pinyin_doc": py_info["pinyin_doc"],
        "am_boi": py_info["am_boi"],
        "bien_dieu": py_info["bien_dieu"],
        "nghia": item.get("nghia") or "",
        "ghi_chu": item.get("ghi_chu") or "",
        "meo_nho_chu": mnemonic["tom_tat"],
        "meo_nho_chi_tiet": mnemonic,
        "cach_viet": build_stroke_guide(item.get("chu_han") or ""),
        "vd_cau": item.get("vd_cau") or "",
        "vd_pinyin": item.get("vd_pinyin") or "",
        "vd_pinyin_doc": ex_info["pinyin_doc"] if ex_info else "",
        "vd_am_boi": ex_info["am_boi"] if ex_info else "",
        "vd_bien_dieu": ex_info["bien_dieu"] if ex_info else [],
        "vd_nghia": item.get("vd_nghia") or "",
        "vd_audio": item.get("vd_audio"),
        "video_khau_hinh": video_url,
        "huong_dan_phat_am": build_pronunciation_guide(item.get("pinyin")),
        "hien_am_boi_mac_dinh": show_am_boi_default,
    }


def _build_practice_tabs(cards: list[dict], cap_thu_tu: int) -> dict:
    """Dựng 4 tab thực hành (Nghe, Đọc, Viết, Nói) trực tiếp từ danh sách thẻ từ của bài học.
    Độ khó tăng dần theo `cap_thu_tu`: cấp thấp nhiều gợi ý + pinyin đầy đủ; cấp cao giảm gợi ý."""
    if not cards:
        return {"nghe": [], "doc": [], "viet": [], "noi": []}

    listen_items = []
    read_items = []
    write_items = []
    speak_items = []

    for idx, c in enumerate(cards):
        # Phương án nhiễu tất định lấy từ các thẻ khác trong cùng bài
        distractors = [cards[(idx + step) % len(cards)]["nghia"] for step in range(1, min(4, len(cards)))]
        choices_raw = [c["nghia"], *distractors]
        # Giữ duy nhất, xoay vị trí theo idx để đáp án đúng không luôn ở vị trí đầu
        uniq = list(dict.fromkeys(choices_raw))
        shift = idx % len(uniq)
        choices = uniq[shift:] + uniq[:shift]

        listen_text = c["vd_cau"] if (cap_thu_tu >= 3 and c["vd_cau"]) else c["chu_han"]
        listen_meaning = c["vd_nghia"] if (cap_thu_tu >= 3 and c["vd_cau"] and c["vd_nghia"]) else c["nghia"]
        if listen_meaning != c["nghia"]:
            d_ex = [
                (cards[(idx + step) % len(cards)]["vd_nghia"] or cards[(idx + step) % len(cards)]["nghia"])
                for step in range(1, min(4, len(cards)))
            ]
            u_ex = list(dict.fromkeys([listen_meaning, *d_ex]))
            s_ex = idx % len(u_ex)
            choices = u_ex[s_ex:] + u_ex[:s_ex]

        listen_items.append({
            "id": idx + 1,
            "chu_han_nghe": listen_text,
            "audio": c["vd_audio"] if (listen_text == c["vd_cau"] and c["vd_audio"]) else None,
            "pinyin_goi_y": (c["vd_pinyin"] if listen_text == c["vd_cau"] else c["pinyin"]) if cap_thu_tu <= 2 else "",
            "am_boi_goi_y": (c["vd_am_boi"] if listen_text == c["vd_cau"] else c["am_boi"]) if cap_thu_tu <= 1 else "",
            "lua_chon": choices,
            "dap_an": listen_meaning,
            "giai_thich": f"{c['chu_han']} ({c['pinyin']}) = {c['nghia']}" + (f" · Câu mẫu: {c['vd_cau']} ({c['vd_nghia']})" if c["vd_cau"] else ""),
        })

        # Tab Đọc: hiển thị câu ví dụ (hoặc từ) có hỗ trợ bật/tắt pinyin
        read_items.append({
            "id": idx + 1,
            "chu_han": c["vd_cau"] or c["chu_han"],
            "pinyin": c["vd_pinyin"] or c["pinyin"],
            "am_boi": c["vd_am_boi"] or c["am_boi"],
            "nghia": c["vd_nghia"] or c["nghia"],
            "tu_chinh": c["chu_han"],
            "nghia_tu_chinh": c["nghia"],
            "hien_pinyin_mac_dinh": cap_thu_tu <= 2,
            "audio": c["vd_audio"],
        })

        # Tab Viết: gõ đúng phiên âm pinyin hoặc chữ Hán tương ứng với nghĩa
        write_items.append({
            "id": idx + 1,
            "nghia": c["nghia"],
            "chu_han": c["chu_han"],
            "pinyin": c["pinyin"],
            "am_boi": c["am_boi"] if cap_thu_tu <= 1 else "",
            "goi_y": c["ghi_chu"] or (f"Gợi ý âm đọc: {c['am_boi']}" if cap_thu_tu <= 2 and c["am_boi"] else f"Từ gồm {len(c['chu_han'])} chữ Hán"),
        })

        # Tab Nói: nghe mẫu -> ghi âm tự phát lại so sánh (KHÔNG chấm điểm AI)
        speak_items.append({
            "id": idx + 1,
            "chu_han": c["vd_cau"] or c["chu_han"],
            "tu_goc": c["chu_han"],
            "pinyin": c["vd_pinyin"] or c["pinyin"],
            "pinyin_doc": c["vd_pinyin_doc"] or c["pinyin_doc"],
            "am_boi": c["vd_am_boi"] or c["am_boi"],
            "bien_dieu": c["vd_bien_dieu"] or c["bien_dieu"],
            "nghia": c["vd_nghia"] or c["nghia"],
            "audio": c["vd_audio"],
        })

    return {"nghe": listen_items, "doc": read_items, "viet": write_items, "noi": speak_items}


def _zero_done_set(db: Session, uid: int) -> set[int]:
    rows = db.execute(
        text("""SELECT DISTINCT vi_tri_hien_tai FROM luot_lam
                WHERE nguoi_dung_id = :u AND loai_boc_cau = 'on_ho_tro'
                  AND ky_nang = 'nghe' AND trang_thai = 'da_nop'"""),
        {"u": uid},
    ).all()
    return {int(r[0]) for r in rows if r[0] is not None}


def _hsk_done_map(db: Session, uid: int) -> dict[int, set[int]]:
    rows = db.execute(
        text("""SELECT cap_do_id, vi_tri_hien_tai FROM luot_lam
                WHERE nguoi_dung_id = :u AND loai_boc_cau = 'on_ho_tro'
                  AND ky_nang = 'tu_vung' AND trang_thai = 'da_nop' AND cap_do_id IS NOT NULL"""),
        {"u": uid},
    ).mappings().all()
    out: dict[int, set[int]] = {}
    for r in rows:
        pos = int(r["vi_tri_hien_tai"] or 0)
        if pos >= 1:
            out.setdefault(int(r["cap_do_id"]), set()).add(pos)
    return out


def get_study_overview(db: Session, uid: int) -> dict:
    """Tổng quan khu vực Học bài:
    - Phần 'Bắt đầu từ số 0' (4 bài, luôn mở, miễn năng lượng)
    - Các cấp HSK 1–4 với danh sách bài học nhóm từ bảng `tu_vung`, phần trăm hoàn thành và trạng thái khóa/mở."""
    lv = path_view.levels(db)
    opened_ids = path_view.opened_levels(db, uid, "tu_vung", lv)
    zero_done = _zero_done_set(db, uid)
    hsk_done = _hsk_done_map(db, uid)

    # Nạp toàn bộ từ vựng đã xuất bản 1 lần rồi nhóm theo cấp -> bài 8 từ
    vocab_rows = db.execute(
        text("""SELECT id, cap_do_id, chu_han, pinyin, nghia
                FROM tu_vung WHERE trang_thai = 'xuat_ban' ORDER BY cap_do_id, id""")
    ).mappings().all()
    by_cap: dict[int, list[dict]] = {}
    for r in vocab_rows:
        by_cap.setdefault(int(r["cap_do_id"]), []).append(dict(r))

    nhap_mon_list = [
        {
            "bai_so": l["bai_so"],
            "ten": l["ten"],
            "mo_ta": l["mo_ta"],
            "so_the": len(l["the_tu"]),
            "da_hoc": l["bai_so"] in zero_done,
        }
        for l in ZERO_START_LESSONS
    ]
    zero_completed = sum(1 for x in nhap_mon_list if x["da_hoc"])

    cap_list = []
    for l in lv:
        cid = int(l["id"])
        thu_tu = int(l["thu_tu"])
        is_open = (cid in opened_ids) or (thu_tu == 1)
        words = by_cap.get(cid, [])
        done_set = hsk_done.get(cid, set())
        lessons = []
        for idx in range(0, len(words), STUDY_WORDS_PER_LESSON):
            bai_so = (idx // STUDY_WORDS_PER_LESSON) + 1
            chunk = words[idx:idx + STUDY_WORDS_PER_LESSON]
            preview = " · ".join(w["chu_han"] for w in chunk[:4])
            lessons.append({
                "bai_so": bai_so,
                "ten": f"Bài {bai_so}: {preview}",
                "so_tu": len(chunk),
                "da_hoc": bai_so in done_set,
            })
        tong_bai = len(lessons)
        da_hoc = sum(1 for b in lessons if b["da_hoc"])
        phan_tram = round(100 * da_hoc / tong_bai) if tong_bai > 0 else 0
        cap_list.append({
            "id": cid,
            "ma": l["ma"],
            "ten": l["ten"],
            "thu_tu": thu_tu,
            "mo": is_open,
            "mien_nang_luong": thu_tu <= 1,
            "so_tu": len(words),
            "tong_bai": tong_bai,
            "da_hoc": da_hoc,
            "phan_tram": phan_tram,
            "danh_sach_bai": lessons,
        })

    return {
        "nhap_mon": {
            "ten": "Bắt đầu từ số 0",
            "mo_ta": "Pinyin, 4 thanh điệu, quy tắc biến điệu, đọc gợi nhớ tiếng Việt và câu giao tiếp đầu tiên.",
            "mien_nang_luong": True,
            "da_hoc": zero_completed,
            "tong_bai": len(nhap_mon_list),
            "phan_tram": round(100 * zero_completed / len(nhap_mon_list)),
            "danh_sach_bai": nhap_mon_list,
        },
        "cap_do": cap_list,
        **path_view.energy_and_kn(db, uid),
    }


def get_zero_lesson(db: Session, uid: int, bai_so: int) -> dict:
    lesson = next((l for l in ZERO_START_LESSONS if l["bai_so"] == bai_so), None)
    if lesson is None:
        raise NotFoundError("Không tìm thấy bài nhập môn này")
    done_set = _zero_done_set(db, uid)
    cards = _attach_word_choices([_enrich_card(item, show_am_boi_default=True) for item in lesson["the_tu"]])
    first_han = cards[0]["chu_han"] if cards else "你好"
    return {
        "loai": "nhap_mon",
        "cap_do_id": None,
        "ten_cap_do": "Bắt đầu từ số 0",
        "cap_thu_tu": 0,
        "bai_so": bai_so,
        "tong_bai": len(ZERO_START_LESSONS),
        "ten": lesson["ten"],
        "mo_ta": lesson["mo_ta"],
        "muc_tieu": f"Nắm vững kiến thức nền và hoàn thành trọn vẹn {len(cards)} từ/câu mẫu trong bài qua Nghe – Đọc – Viết – Nói và xác nhận hiểu.",
        "giai_thich": lesson["giai_thich"],
        "goi_y_hoi": [
            "Thanh 3 đọc như thế nào cho đúng?",
            f"Giải thích cách đọc và dùng từ «{first_han}»",
            "Vì sao nǐ hǎo lại đọc thành ní hảo?",
            "Có mẹo nào nhớ nhanh các từ trong bài này không?",
        ],
        "mien_nang_luong": True,
        "da_hoc": bai_so in done_set,
        "the_tu": cards,
        "thuc_hanh": _build_practice_tabs(cards, cap_thu_tu=0),
    }


def get_hsk_study_lesson(db: Session, uid: int, cap_do_id: int, bai_so: int) -> dict:
    lv = path_view.levels(db)
    level = next((l for l in lv if int(l["id"]) == cap_do_id), None)
    if level is None:
        raise NotFoundError("Không tìm thấy cấp độ HSK")
    thu_tu = int(level["thu_tu"])
    opened_ids = path_view.opened_levels(db, uid, "tu_vung", lv)
    if thu_tu > 1 and cap_do_id not in opened_ids:
        raise ConflictError(f"{level['ten']} chưa mở khóa. Hoàn thành 100% cấp trước hoặc vượt cấp để mở.")

    words = [
        dict(r)
        for r in db.execute(
            text("""SELECT id, chu_han, pinyin, nghia, vd_cau, vd_pinyin, vd_nghia, vd_audio
                    FROM tu_vung WHERE cap_do_id = :c AND trang_thai = 'xuat_ban' ORDER BY id"""),
            {"c": cap_do_id},
        ).mappings().all()
    ]
    tong_bai = (len(words) + STUDY_WORDS_PER_LESSON - 1) // STUDY_WORDS_PER_LESSON if words else 0
    if bai_so < 1 or bai_so > tong_bai:
        raise NotFoundError("Không tìm thấy bài học này")

    start = (bai_so - 1) * STUDY_WORDS_PER_LESSON
    chunk = words[start:start + STUDY_WORDS_PER_LESSON]
    cards = _attach_word_choices([_enrich_card(w, show_am_boi_default=(thu_tu <= 2)) for w in chunk])
    done_set = _hsk_done_map(db, uid).get(cap_do_id, set())

    preview = " · ".join(w["chu_han"] for w in chunk[:4])
    first_han = cards[0]["chu_han"] if cards else ""
    explanations = [
        f"Bài học gồm {len(cards)} từ vựng trọng tâm của {level['ten']} kèm câu ví dụ thực tế và phát âm chuẩn.",
        (
            "Ở cấp HSK 1–2, mỗi từ đều có Pinyin đầy đủ, âm đọc gợi nhớ tiếng Việt và chú thích biến điệu để bạn đọc đúng ngay."
            if thu_tu <= 2
            else "Ở cấp HSK 3–4, hãy ưu tiên đọc mặt chữ Hán và nghe trọn câu trước khi mở Pinyin hỗ trợ."
        ),
        (
            "HSK 1 miễn hoàn toàn năng lượng — bạn thoải mái học và luyện lại không giới hạn."
            if thu_tu <= 1
            else "Hoàn thành lần đầu bài học mới ở cấp này sẽ cộng ngay +1 năng lượng (không vượt quá trần năng lượng hiện tại)."
        ),
    ]

    return {
        "loai": "hsk",
        "cap_do_id": cap_do_id,
        "ten_cap_do": level["ten"],
        "cap_thu_tu": thu_tu,
        "bai_so": bai_so,
        "tong_bai": tong_bai,
        "ten": f"{level['ten']} · Bài {bai_so}: {preview}",
        "mo_ta": f"Học tuần tự từng từ trong {len(cards)} từ vựng & câu mẫu của {level['ten']}.",
        "muc_tieu": f"Ghi nhớ mặt chữ, phát âm chuẩn và đặt câu với {len(cards)} từ trọng tâm ({preview}) qua đủ bước Nghe – Đọc – Viết – Nói và xác nhận hiểu.",
        "giai_thich": explanations,
        "goi_y_hoi": [
            f"Giải thích cách dùng từ «{first_han}» trong giao tiếp",
            "Đặt thêm 1 câu ví dụ dễ nhớ cho từ đang học",
            "Có mẹo phân biệt các từ dễ nhầm trong bài này không?",
            "Giải thích ngữ pháp câu ví dụ hiện tại",
        ],
        "mien_nang_luong": thu_tu <= 1,
        "da_hoc": bai_so in done_set,
        "the_tu": cards,
        "thuc_hanh": _build_practice_tabs(cards, cap_thu_tu=thu_tu),
    }


def _verify_lesson_words(cards: list[dict], ket_qua_tu: list[dict] | None) -> None:
    """Xác thực học viên đã thực sự hoàn thành bước Nghe & Viết của các từ trong bài trước khi ghi hoàn thành."""
    if not cards:
        return
    if not ket_qua_tu:
        raise RuleError("Hãy hoàn thành đầy đủ các từ trong bài (Nghe & Viết) trước khi kết thúc bài học.")
    passed = count_verified_study_words(cards, ket_qua_tu)
    if passed < len(cards):
        raise RuleError(f"Bạn mới hoàn thành {passed}/{len(cards)} từ trong bài. Hãy học xong tất cả các từ để hoàn thành bài học.")


def complete_study_lesson(
    db: Session,
    uid: int,
    loai: str,
    cap_do_id: int | None,
    bai_so: int,
    ket_qua_tu: list[dict] | None = None,
) -> dict:
    """Đánh dấu hoàn thành một bài học:
    - Xác thực kết quả học thật sự của các từ trong bài (`ket_qua_tu`) nếu là lần hoàn thành đầu tiên.
    - Lưu vào `luot_lam` (`loai_boc_cau = 'on_ho_tro'`, idempotent theo `(uid, cap_do_id, ky_nang, bai_so)`).
    - Nếu là bài HSK 2+ hoàn thành LẦN ĐẦU: cộng +1 năng lượng (tối đa bằng trần năng lượng cấp hiện tại),
      ghi đối soát `nhat_ky_thuong` (`ly_do = 'thuong_cuoi_thua'`).
    - Kiểm tra xem vừa đạt 100% bài học cấp hiện tại để tự mở khóa cấp tiếp theo hay không."""
    lv = path_view.levels(db)
    if not lv:
        raise RuleError("Hệ thống chưa có cấp độ HSK")

    before_prof = path_view.current_proficiency(db, uid, lv)
    before_order = int(before_prof["thu_tu"]) if before_prof else 1

    if loai == "nhap_mon":
        zero_item = next((l for l in ZERO_START_LESSONS if l["bai_so"] == bai_so), None)
        if zero_item is None:
            raise NotFoundError("Không tìm thấy bài nhập môn")
        hsk1 = next((l for l in lv if int(l["thu_tu"]) == 1), lv[0])
        target_cap_id = int(hsk1["id"])
        target_skill = "nghe"
        target_order = 0
        expected_cards = [{"chu_han": t["chu_han"], "pinyin": t["pinyin"], "nghia": t["nghia"]} for t in zero_item["the_tu"]]
    elif loai == "hsk":
        if not cap_do_id:
            raise RuleError("Thiếu mã cấp độ HSK")
        level = next((l for l in lv if int(l["id"]) == cap_do_id), None)
        if level is None:
            raise NotFoundError("Không tìm thấy cấp độ HSK")
        target_order = int(level["thu_tu"])
        opened_ids = path_view.opened_levels(db, uid, "tu_vung", lv)
        if target_order > 1 and cap_do_id not in opened_ids:
            raise ConflictError("Cấp độ này chưa được mở khóa")
        all_words = [
            dict(r)
            for r in db.execute(
                text("""SELECT id, chu_han, pinyin, nghia FROM tu_vung
                        WHERE cap_do_id = :c AND trang_thai = 'xuat_ban' ORDER BY id"""),
                {"c": cap_do_id},
            ).mappings().all()
        ]
        tong_bai = (len(all_words) + STUDY_WORDS_PER_LESSON - 1) // STUDY_WORDS_PER_LESSON if all_words else 0
        if bai_so < 1 or bai_so > tong_bai:
            raise NotFoundError("Không tìm thấy bài học này")
        start = (bai_so - 1) * STUDY_WORDS_PER_LESSON
        expected_cards = all_words[start:start + STUDY_WORDS_PER_LESSON]
        target_cap_id = cap_do_id
        target_skill = "tu_vung"
    else:
        raise RuleError("Loại bài học không hợp lệ")

    nang_luong_cong = 0
    lan_dau = False
    try:
        db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
        existing = db.execute(
            text("""SELECT id FROM luot_lam
                    WHERE nguoi_dung_id = :u AND loai_boc_cau = 'on_ho_tro'
                      AND cap_do_id = :c AND ky_nang = :k AND vi_tri_hien_tai = :p
                      AND trang_thai = 'da_nop' LIMIT 1"""),
            {"u": uid, "c": target_cap_id, "k": target_skill, "p": bai_so},
        ).first()

        if existing is None:
            _verify_lesson_words(expected_cards, ket_qua_tu)
            lan_dau = True
            luot_id = int(
                db.execute(
                    text("""INSERT INTO luot_lam
                            (nguoi_dung_id, loai_boc_cau, cap_do_id, ky_nang, trang_thai, vi_tri_hien_tai, nop_luc, ly_do_nop)
                            VALUES (:u, 'on_ho_tro', :c, :k, 'da_nop', :p, NOW(), 'nop_tay')"""),
                    {"u": uid, "c": target_cap_id, "k": target_skill, "p": bai_so},
                ).lastrowid
            )
            # HSK 2+: hoàn thành lần đầu bài học mới -> cộng +1 năng lượng (không vượt trần)
            if loai == "hsk" and target_order >= 2:
                cur_e, max_e = path_view.sync_user_energy(db, uid, auto_commit=False)
                if cur_e < max_e:
                    ins = db.execute(
                        text("""INSERT IGNORE INTO nhat_ky_thuong (nguoi_dung_id, luot_lam_id, ly_do, so_luong)
                                VALUES (:u, :l, 'thuong_cuoi_thua', 1)"""),
                        {"u": uid, "l": luot_id},
                    )
                    if ins.rowcount:
                        db.execute(
                            text("UPDATE nguoi_dung SET nang_luong = nang_luong + 1 WHERE id = :u"),
                            {"u": uid},
                        )
                        nang_luong_cong = 1
        db.commit()
    except Exception:
        db.rollback()
        raise

    after_prof = path_view.current_proficiency(db, uid, lv)
    after_order = int(after_prof["thu_tu"]) if after_prof else before_order
    cap_moi_mo = (
        {"id": after_prof["id"], "ten": after_prof["ten"], "thu_tu": after_order}
        if after_prof and after_order > before_order
        else None
    )
    stats = path_view.energy_and_kn(db, uid)
    return {
        "da_hoan_thanh": True,
        "lan_dau": lan_dau,
        "nang_luong_cong": nang_luong_cong,
        "cap_moi_mo": cap_moi_mo,
        "nang_luong": stats["nang_luong"],
        "nang_luong_toi_da": stats["nang_luong_toi_da"],
        "trinh_do": stats["trinh_do"],
    }
