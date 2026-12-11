"""Kiểm tra & bổ sung ngân hàng câu cho Đánh giá đầu vào 10 câu (dạng hiểu, không trắc nghiệm).

- Mặc định CHẠY THỬ (dry-run): chỉ đọc dữ liệu, in báo cáo, KHÔNG ghi gì vào CSDL.
- Thêm tham số --apply để thực sự tạo câu.

Ở chế độ --apply, script chỉ làm một việc chắc chắn đúng:
  Chuyển câu Từ vựng chon_mot đang có thành câu dien_chu (học viên gõ nghĩa tiếng Việt).
  - noi_dung giữ nguyên chữ Hán của từ; phuong_an.vai_tro = 'dap_an_chap_nhan' nhận đáp án
    đúng đang có làm biến thể nghĩa, nên câu được chấm tất định, không cần AI.
  - Chỉ bật cho khảo sát (dung_dau_vao = 1, dung_on_luyen = 0, dung_thi_thu = 0) để không
    làm hỏng bài Ôn luyện (bài Ôn luyện cần gõ chữ Hán chứ không phải nghĩa tiếng Việt).

Phần Đọc/Nghe dạng dich_cau script chỉ BÁO CÁO (không tự nhân bản), vì phải xem tận dữ liệu:
câu Đọc cần sẵn dich_nghia là nghĩa của chính câu/đoạn đó; câu Nghe cần tep_audio và tệp thật.

Cách chạy (trong thư mục backend, đã kích hoạt venv và có .env):
    python scripts/seed_khao_sat_10_cau.py            # chạy thử, xem báo cáo
    python scripts/seed_khao_sat_10_cau.py --apply    # ghi thật
"""
from pathlib import Path
import argparse
import re
import sys

# Console Windows mặc định cp1252 không in được tiếng Việt
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.database.root_id import next_root_id
from app.database.session import SessionLocal
from app.storage.static_media import UPLOADS_DIR

TARGET_PER_CELL = 6

CELLS = [
    ("tu_vung", "dien_chu", "Câu 1-3: gõ nghĩa tiếng Việt của từ"),
    ("doc", "dich_cau", "Câu 4-6: gõ nghĩa câu đọc"),
    ("nghe", "dich_cau", "Câu 7-8: nghe rồi gõ nghĩa (bắt buộc có tệp audio)"),
    ("viet", "dich_cau", "Câu 9: dịch câu Trung sang Việt"),
    ("viet", "sap_xep", "Câu 10: sắp xếp từ thành câu"),
]


def bien_the_nghia(nghia: str) -> list:
    """Tách một nghĩa tiếng Việt thành các biến thể chấp nhận.

    Dữ liệu gốc hay gộp nhiều nghĩa: 'kế hoạch; lên kế hoạch', 'chân (phần cẳng, đùi)'.
    Nếu chỉ nhận nguyên chuỗi thì học viên gõ 'chân' hoặc 'kế hoạch' sẽ bị chấm sai oan.
    """
    text = (nghia or "").strip()
    if not text:
        return []
    core = re.sub(r"\([^)]*\)", " ", text).strip()
    parts = [text, core]
    for chunk in [core] + re.findall(r"\(([^)]*)\)", text):
        parts.extend(p.strip() for p in re.split(r"[;,/]", chunk) if p.strip())
    seen, out = set(), []
    for p in parts:
        p = " ".join(p.split())
        if p and p.lower() not in seen:
            seen.add(p.lower())
            out.append(p)
    return out


DOC_SEED = [
    # (cấp, câu Hán, pinyin, nghĩa chuẩn, biến thể chấp nhận, từ khoá cốt lõi <=20 ký tự)
    ("HSK1", "我 每天 七 点 起床。", "Wǒ měitiān qī diǎn qǐchuáng.",
     "Mỗi ngày tôi dậy lúc bảy giờ.", ["Hằng ngày tôi thức dậy lúc 7 giờ"], "dậy,7 giờ"),
    ("HSK1", "他 在 学校 学习 汉语。", "Tā zài xuéxiào xuéxí Hànyǔ.",
     "Anh ấy học tiếng Trung ở trường.", ["Anh ấy học tiếng Hán ở trường"], "học,trường"),
    ("HSK1", "今天 天气 很 好。", "Jīntiān tiānqì hěn hǎo.",
     "Hôm nay thời tiết rất đẹp.", ["Hôm nay trời rất đẹp"], "hôm nay,thời tiết"),
    ("HSK1", "我 妈妈 喜欢 吃 苹果。", "Wǒ māma xǐhuan chī píngguǒ.",
     "Mẹ tôi thích ăn táo.", ["Mẹ tôi rất thích ăn táo"], "mẹ,táo"),
    ("HSK2", "因为 下雨， 所以 我们 没 去 公园。", "Yīnwèi xiàyǔ, suǒyǐ wǒmen méi qù gōngyuán.",
     "Vì trời mưa nên chúng tôi không đi công viên.",
     ["Trời mưa nên chúng tôi không đến công viên"], "mưa,công viên"),
    ("HSK2", "这 件 衣服 比 那 件 贵。", "Zhè jiàn yīfu bǐ nà jiàn guì.",
     "Cái áo này đắt hơn cái áo kia.", ["Bộ quần áo này đắt hơn bộ kia"], "đắt hơn"),
    ("HSK2", "他 学 了 两 年 汉语。", "Tā xué le liǎng nián Hànyǔ.",
     "Anh ấy đã học tiếng Trung hai năm.", ["Anh ấy học tiếng Trung được hai năm rồi"], "hai năm"),
    ("HSK2", "请 你 帮 我 关 一下 窗户。", "Qǐng nǐ bāng wǒ guān yíxià chuānghu.",
     "Bạn giúp tôi đóng cửa sổ với.", ["Nhờ bạn đóng giúp tôi cửa sổ"], "cửa sổ"),
    ("HSK3", "虽然 工作 很 忙， 但是 他 每天 都 锻炼 身体。",
     "Suīrán gōngzuò hěn máng, dànshì tā měitiān dōu duànliàn shēntǐ.",
     "Dù công việc rất bận nhưng ngày nào anh ấy cũng tập thể dục.",
     ["Công việc tuy bận nhưng anh ấy vẫn tập thể dục mỗi ngày"], "bận,tập thể dục"),
    ("HSK3", "这 道 菜 做 得 太 咸 了， 我 吃 不 下。", "Zhè dào cài zuò de tài xián le, wǒ chī bú xià.",
     "Món này nấu mặn quá, tôi ăn không nổi.", ["Món ăn này quá mặn, tôi không ăn được nữa"], "mặn,không ăn"),
    ("HSK3", "如果 明天 不 下雨， 我们 就 去 爬山。", "Rúguǒ míngtiān bú xiàyǔ, wǒmen jiù qù páshān.",
     "Nếu mai không mưa thì chúng tôi đi leo núi.", ["Mai không mưa thì chúng ta sẽ đi leo núi"], "leo núi"),
    ("HSK3", "他 把 手机 忘 在 出租车 上 了。", "Tā bǎ shǒujī wàng zài chūzūchē shàng le.",
     "Anh ấy để quên điện thoại trên xe taxi.", ["Anh ấy bỏ quên điện thoại ở trên taxi"], "quên,taxi"),
    ("HSK4", "随着 经济 的 发展， 城市 的 生活 越来越 方便。",
     "Suízhe jīngjì de fāzhǎn, chéngshì de shēnghuó yuèláiyuè fāngbiàn.",
     "Cùng với sự phát triển của kinh tế, cuộc sống ở thành phố ngày càng tiện lợi.",
     ["Kinh tế phát triển nên cuộc sống thành phố ngày càng tiện"], "kinh tế,tiện"),
    ("HSK4", "他 之所以 放弃 这 份 工作， 是 因为 工资 太 低。",
     "Tā zhīsuǒyǐ fàngqì zhè fèn gōngzuò, shì yīnwèi gōngzī tài dī.",
     "Anh ấy bỏ công việc này là vì lương quá thấp.",
     ["Vì lương thấp quá nên anh ấy từ bỏ công việc này"], "lương,thấp"),
    ("HSK4", "会议 被 推迟 到 下 周一 了。", "Huìyì bèi tuīchí dào xià zhōuyī le.",
     "Cuộc họp bị hoãn đến thứ Hai tuần sau.", ["Cuộc họp hoãn tới thứ hai tuần sau"], "hoãn,thứ hai"),
    ("HSK4", "这 本 书 对 我 的 影响 很 大。", "Zhè běn shū duì wǒ de yǐngxiǎng hěn dà.",
     "Cuốn sách này ảnh hưởng đến tôi rất nhiều.", ["Quyển sách này có ảnh hưởng lớn tới tôi"], "ảnh hưởng"),
]


NGHE_SEED = [
    # Câu 7-8: nghe MỘT câu rồi gõ nghĩa. Câu khác hẳn DOC_SEED để học viên không gặp lại câu đã đọc.
    # (cấp, câu Hán, pinyin, nghĩa chuẩn, biến thể chấp nhận, từ khoá cốt lõi <=20 ký tự)
    ("HSK1", "我 有 一 个 女儿。", "Wǒ yǒu yí ge nǚ'ér.",
     "Tôi có một đứa con gái.", ["Tôi có một con gái"], "con gái"),
    ("HSK1", "明天 我 去 医院。", "Míngtiān wǒ qù yīyuàn.",
     "Ngày mai tôi đi bệnh viện.", ["Mai tôi đến bệnh viện"], "bệnh viện"),
    ("HSK1", "我 想 喝 水。", "Wǒ xiǎng hē shuǐ.",
     "Tôi muốn uống nước.", ["Tôi muốn uống chút nước"], "uống nước"),
    ("HSK1", "他 是 我 的 老师。", "Tā shì wǒ de lǎoshī.",
     "Anh ấy là thầy giáo của tôi.", ["Ông ấy là giáo viên của tôi"], "thầy,giáo viên"),
    ("HSK2", "我 已经 吃 过 早饭 了。", "Wǒ yǐjīng chī guo zǎofàn le.",
     "Tôi đã ăn sáng rồi.", ["Tôi ăn bữa sáng rồi"], "ăn sáng"),
    ("HSK2", "火车站 离 这儿 很 远。", "Huǒchēzhàn lí zhèr hěn yuǎn.",
     "Ga tàu cách đây rất xa.", ["Nhà ga cách chỗ này rất xa"], "ga,xa"),
    ("HSK2", "她 每天 早上 都 去 跑步。", "Tā měitiān zǎoshang dōu qù pǎobù.",
     "Sáng nào cô ấy cũng đi chạy bộ.", ["Mỗi sáng cô ấy đều đi chạy bộ"], "chạy"),
    ("HSK2", "你 的 手机 在 桌子 上。", "Nǐ de shǒujī zài zhuōzi shàng.",
     "Điện thoại của bạn ở trên bàn.", ["Điện thoại bạn nằm trên bàn"], "điện thoại,bàn"),
    ("HSK3", "我 刚才 在 超市 买 了 一些 水果。", "Wǒ gāngcái zài chāoshì mǎi le yìxiē shuǐguǒ.",
     "Lúc nãy tôi đã mua ít trái cây ở siêu thị.", ["Vừa nãy tôi mua một ít hoa quả ở siêu thị"],
     "siêu thị,trái cây"),
    ("HSK3", "这 个 问题 太 难 了， 我 回答 不 了。", "Zhè ge wèntí tài nán le, wǒ huídá bù liǎo.",
     "Câu hỏi này khó quá, tôi không trả lời được.", ["Vấn đề này khó quá, tôi không trả lời nổi"],
     "khó,trả lời"),
    ("HSK3", "周末 我 打算 带 孩子 去 动物园。", "Zhōumò wǒ dǎsuàn dài háizi qù dòngwùyuán.",
     "Cuối tuần tôi định đưa con đi sở thú.", ["Cuối tuần tôi tính dẫn con đi vườn bách thú"],
     "cuối tuần,sở thú"),
    ("HSK3", "电梯 坏 了， 我们 只 好 走 楼梯。", "Diàntī huài le, wǒmen zhǐ hǎo zǒu lóutī.",
     "Thang máy hỏng rồi, chúng tôi đành đi cầu thang bộ.", ["Thang máy bị hư nên chúng tôi phải đi thang bộ"],
     "thang máy,hỏng"),
    ("HSK4", "为了 保护 环境， 我们 应该 少 用 塑料袋。",
     "Wèile bǎohù huánjìng, wǒmen yīnggāi shǎo yòng sùliàodài.",
     "Để bảo vệ môi trường, chúng ta nên dùng ít túi ni lông.",
     ["Muốn bảo vệ môi trường thì chúng ta nên hạn chế dùng túi nhựa"], "môi trường,túi"),
    ("HSK4", "他 的 建议 得到 了 大家 的 支持。", "Tā de jiànyì dédào le dàjiā de zhīchí.",
     "Đề xuất của anh ấy được mọi người ủng hộ.", ["Ý kiến của anh ấy nhận được sự ủng hộ của mọi người"],
     "ủng hộ"),
    ("HSK4", "这 次 比赛 的 结果 让 人 很 意外。", "Zhè cì bǐsài de jiéguǒ ràng rén hěn yìwài.",
     "Kết quả cuộc thi lần này khiến người ta rất bất ngờ.", ["Kết quả trận đấu này làm mọi người bất ngờ"],
     "kết quả,bất ngờ"),
    ("HSK4", "即使 遇到 困难， 他 也 从来 不 放弃。", "Jíshǐ yùdào kùnnan, tā yě cónglái bú fàngqì.",
     "Dù gặp khó khăn, anh ấy cũng chưa bao giờ bỏ cuộc.", ["Kể cả khi gặp khó khăn anh ấy cũng không bỏ cuộc"],
     "khó khăn,bỏ cuộc"),
]


def _tts_file(noi_dung: str, slow: bool, ten: str) -> str:
    """Đọc câu bằng giọng tiếng Trung có sẵn của dự án (edge-tts), lưu vào uploads; trả đường dẫn tep_audio."""
    from app.integrations.ai.media import speech_pcm
    from app.modules.exam_authoring.services.listening_audio import _encode, _silence

    pcm = _silence(0.5) + speech_pcm(noi_dung.replace(" ", ""), "nu", slow=slow) + _silence(0.5)
    data, ext = _encode(pcm)
    rel = f"audio/khao_sat/{ten}.{ext}"
    (UPLOADS_DIR / "audio" / "khao_sat").mkdir(parents=True, exist_ok=True)
    (UPLOADS_DIR / rel).write_bytes(data)
    return rel


def apply_nghe(db, levels: dict, apply: bool) -> int:
    """Thêm câu Nghe dạng dich_cau (nghe một câu rồi gõ nghĩa) cho câu 7-8, kèm tệp audio đọc bằng TTS."""
    created = 0
    for idx, (cap_ma, noi_dung, pinyin, nghia, bien_the, tu_bat_buoc) in enumerate(NGHE_SEED, start=1):
        lv = levels.get(cap_ma)
        if not lv:
            continue
        if db.execute(
            text("""
                SELECT 1 FROM cau_hoi
                WHERE cap_do_id = :c AND ky_nang = 'nghe' AND dang = 'dich_cau' AND noi_dung = :nd
                LIMIT 1
            """),
            {"c": lv["id"], "nd": noi_dung},
        ).first():
            continue
        if not apply:
            print("  " + cap_ma + ": SẼ TẠO nghe/dich_cau + audio " + repr(noi_dung[:28]))
            created += 1
            continue
        audio = _tts_file(noi_dung, slow=cap_ma in ("HSK1", "HSK2"), ten=f"nghe_{cap_ma.lower()}_{idx:02d}")
        new_id = _insert_question(
            db, lv["id"], "nghe", "dich_cau", noi_dung, pinyin, nghia,
            [nghia, *bien_the], tu_bat_buoc, 10.0,
        )
        db.execute(
            text("UPDATE cau_hoi SET tep_audio = :a, loi_nghe = :ln WHERE id = :id"),
            {"a": audio, "ln": noi_dung, "id": new_id},
        )
        print("  " + cap_ma + ": + nghe/dich_cau id " + str(new_id) + " " + audio)
        created += 1
    return created


def _insert_question(db, cap_id, ky_nang, dang, noi_dung, pinyin, nghia, bien_the, tu_bat_buoc, diem_toi_da):
    new_id = next_root_id(db, "cau_hoi")
    db.execute(
        text("""
            INSERT INTO cau_hoi (
                id, ma_goc_id, phien_ban, dang, cap_do_id, ky_nang, nhom_kien_thuc_id,
                dung_on_luyen, dung_thi_thu, dung_dau_vao,
                noi_dung, pinyin, dich_nghia, tu_bat_buoc, diem_toi_da, nguong_dat,
                nguon_noi_dung, trang_thai
            ) VALUES (
                :id, :id, 1, :dang, :cap, :kn, NULL,
                0, 0, 1,
                :nd, :py, :dn, :kw, :dmax, :dpass,
                'tu_soan', 'da_dang'
            )
        """),
        {"id": new_id, "dang": dang, "cap": cap_id, "kn": ky_nang, "nd": noi_dung,
         "py": pinyin, "dn": nghia, "kw": tu_bat_buoc, "dmax": diem_toi_da,
         "dpass": None if diem_toi_da is None else 6.0},
    )
    for idx, bien in enumerate(bien_the, start=1):
        db.execute(
            text("""
                INSERT INTO lua_chon_va_dap_an (cau_hoi_id, vai_tro, thu_tu, la_dap_an_dung, noi_dung)
                VALUES (:q, 'dap_an_chap_nhan', :t, 0, :nd)
            """),
            {"q": new_id, "t": idx, "nd": bien},
        )
    return new_id


def apply_doc(db, levels: dict, apply: bool) -> int:
    """Thêm câu Đọc dạng dich_cau (gõ nghĩa câu) cho câu 4-6."""
    created = 0
    for cap_ma, noi_dung, pinyin, nghia, bien_the, tu_bat_buoc in DOC_SEED:
        lv = levels.get(cap_ma)
        if not lv:
            continue
        if db.execute(
            text("""
                SELECT 1 FROM cau_hoi
                WHERE cap_do_id = :c AND ky_nang = 'doc' AND dang = 'dich_cau' AND noi_dung = :nd
                LIMIT 1
            """),
            {"c": lv["id"], "nd": noi_dung},
        ).first():
            continue
        if not apply:
            print("  " + cap_ma + ": SẼ TẠO doc/dich_cau " + repr(noi_dung[:28]))
            created += 1
            continue
        new_id = _insert_question(
            db, lv["id"], "doc", "dich_cau", noi_dung, pinyin, nghia,
            [nghia, *bien_the], tu_bat_buoc, 10.0,
        )
        print("  " + cap_ma + ": + doc/dich_cau id " + str(new_id) + " " + repr(noi_dung[:24]))
        created += 1
    return created


    print()
    print("--- NGHE có audio, lời nghe MỘT CÂU (tái dùng được audio cho câu 7-8) ---")
    dem = db.execute(
        text("""
            SELECT c.ma, COUNT(*) AS n
            FROM cau_hoi q JOIN cap_do c ON c.id = q.cap_do_id
            WHERE q.ky_nang = 'nghe' AND q.tep_audio IS NOT NULL
              AND q.loi_nghe IS NOT NULL AND q.loi_nghe <> ''
              AND q.loi_nghe NOT LIKE CONCAT('%', CHAR(10), '%')
            GROUP BY c.ma ORDER BY c.thu_tu
        """)
    ).mappings().all()
    for r in dem:
        print("  " + str(r["ma"]) + ": " + str(r["n"]) + " câu một-dòng")
    mot_dong = db.execute(
        text("""
            SELECT c.ma, q.id, q.loi_nghe, q.tep_audio
            FROM cau_hoi q JOIN cap_do c ON c.id = q.cap_do_id
            WHERE q.ky_nang = 'nghe' AND q.tep_audio IS NOT NULL
              AND q.loi_nghe IS NOT NULL AND q.loi_nghe <> ''
              AND q.loi_nghe NOT LIKE CONCAT('%', CHAR(10), '%')
            ORDER BY q.cap_do_id, q.id LIMIT 10
        """)
    ).mappings().all()
    for r in mot_dong:
        print("  " + str(r["ma"]) + " id=" + str(r["id"])
              + " | " + repr(str(r["loi_nghe"])[:60]) + " | " + str(r["tep_audio"]))


def la_tu_han(stem: str) -> bool:
    """Chỉ nhận từ đơn thuần chữ Hán, ngắn (1-6 chữ) - tránh câu điền khuyết hay đoạn văn."""
    if not (1 <= len(stem) <= 6):
        return False
    return all(0x4E00 <= ord(ch) <= 0x9FFF for ch in stem)


def _levels(db) -> dict:
    rows = db.execute(text("SELECT id, ma, thu_tu FROM cap_do ORDER BY thu_tu")).mappings().all()
    return {r["ma"]: dict(r) for r in rows}


def _count_cell(db, cap_id: int, ky_nang: str, dang: str) -> int:
    return int(db.execute(
        text("""
            SELECT COUNT(*) FROM cau_hoi
            WHERE cap_do_id = :c AND ky_nang = :kn AND dang = :d
              AND trang_thai = 'da_dang' AND dung_dau_vao = 1 AND cau_cha_id IS NULL
        """),
        {"c": cap_id, "kn": ky_nang, "d": dang},
    ).scalar_one())


def print_readiness(db, levels: dict) -> None:
    print()
    print("=== BẢNG SẴN SÀNG (câu đã bật dung_dau_vao = 1) ===")
    print("Ô cần".ljust(34) + "".join(f"{ma:>8}" for ma in levels))
    missing = []
    for ky_nang, dang, note in CELLS:
        label = ky_nang + "/" + dang
        line = label.ljust(34)
        for ma, lv in levels.items():
            n = _count_cell(db, int(lv["id"]), ky_nang, dang)
            line += f"{n:>8}"
            if n == 0:
                missing.append(label + " @ " + ma)
        print(line)
    print()
    print("Ghi chú: " + "; ".join(n for _, _, n in CELLS))
    if missing:
        print()
        print(f"CÒN THIẾU {len(missing)} ô:")
        for m in missing:
            print("  - " + m)
    else:
        print()
        print("Đủ câu cho cả 5 ô ở 4 cấp.")


def probe_vocab_sources(db, levels: dict) -> None:
    """In thử vài câu Từ vựng chon_mot đủ điều kiện chuyển thành dien_chu để kiểm tra tay."""
    print()
    print("=== MẪU CÂU TỪ VỰNG CÓ THỂ CHUYỂN (chon_mot -> dien_chu) ===")
    for ma, lv in levels.items():
        rows = db.execute(
            text("""
                SELECT q.id, q.noi_dung, MAX(CASE WHEN pa.la_dap_an_dung = 1 THEN pa.noi_dung END) AS dap_an
                FROM cau_hoi q
                JOIN lua_chon_va_dap_an pa ON pa.cau_hoi_id = q.id
                WHERE q.cap_do_id = :c AND q.ky_nang = 'tu_vung' AND q.dang = 'chon_mot'
                  AND q.trang_thai = 'da_dang' AND q.cau_cha_id IS NULL AND q.dung_on_luyen = 1
                GROUP BY q.id, q.noi_dung
                HAVING dap_an IS NOT NULL
                ORDER BY q.id LIMIT 3
            """),
            {"c": lv["id"]},
        ).mappings().all()
        for r in rows:
            print("  " + ma + ": id=" + str(r["id"]) + " | " + repr(r["noi_dung"]) + " -> " + repr(r["dap_an"]))
        if not rows:
            print("  " + ma + ": (không có câu Từ vựng chon_mot nào có đáp án đúng)")


def convert_vocab(db, levels: dict, apply: bool) -> int:
    """Tạo câu dien_chu từ câu chon_mot Từ vựng. Chạy nhiều lần không tạo trùng."""
    created = 0
    for ma, lv in levels.items():
        existing = _count_cell(db, int(lv["id"]), "tu_vung", "dien_chu")
        if existing >= TARGET_PER_CELL:
            print("  " + ma + f": đã có {existing} câu dien_chu, bỏ qua")
            continue

        rows = db.execute(
            text("""
                SELECT q.id, q.noi_dung, q.pinyin, q.nhom_kien_thuc_id,
                       MAX(CASE WHEN pa.la_dap_an_dung = 1 THEN pa.noi_dung END) AS dap_an
                FROM cau_hoi q
                JOIN lua_chon_va_dap_an pa ON pa.cau_hoi_id = q.id
                WHERE q.cap_do_id = :c AND q.ky_nang = 'tu_vung' AND q.dang = 'chon_mot'
                  AND q.trang_thai = 'da_dang' AND q.cau_cha_id IS NULL AND q.dung_on_luyen = 1
                GROUP BY q.id, q.noi_dung, q.pinyin, q.nhom_kien_thuc_id
                HAVING dap_an IS NOT NULL
                ORDER BY q.id
            """),
            {"c": lv["id"]},
        ).mappings().all()

        need = TARGET_PER_CELL - existing
        for r in rows:
            if need <= 0:
                break
            stem = (r["noi_dung"] or "").strip()
            nghia = (r["dap_an"] or "").strip()
            if not la_tu_han(stem) or not nghia or len(nghia) > 40:
                continue
            if db.execute(
                text("""
                    SELECT 1 FROM cau_hoi
                    WHERE cap_do_id = :c AND ky_nang = 'tu_vung' AND dang = 'dien_chu' AND noi_dung = :nd
                    LIMIT 1
                """),
                {"c": lv["id"], "nd": stem},
            ).first():
                continue

            if not apply:
                print("  " + ma + ": SẼ TẠO dien_chu " + repr(stem) + " (nghĩa: " + repr(nghia) + ")")
                need -= 1
                created += 1
                continue

            new_id = next_root_id(db, "cau_hoi")
            db.execute(
                text("""
                    INSERT INTO cau_hoi (
                        id, ma_goc_id, phien_ban, dang, cap_do_id, ky_nang, nhom_kien_thuc_id,
                        dung_on_luyen, dung_thi_thu, dung_dau_vao,
                        noi_dung, pinyin, dich_nghia, diem_toi_da, nguong_dat,
                        nguon_noi_dung, trang_thai
                    ) VALUES (
                        :id, :id, 1, :dang, :cap, 'tu_vung', :nhom,
                        0, 0, 1,
                        :nd, :py, :dn, NULL, NULL,
                        'tu_soan', 'da_dang'
                    )
                """),
                {"id": new_id, "dang": "dien_chu", "cap": lv["id"], "nhom": r["nhom_kien_thuc_id"],
                 "nd": stem, "py": r["pinyin"], "dn": nghia},
            )
            for idx, bien_the in enumerate(bien_the_nghia(nghia), start=1):
                db.execute(
                    text("""
                        INSERT INTO lua_chon_va_dap_an (cau_hoi_id, vai_tro, thu_tu, la_dap_an_dung, noi_dung)
                        VALUES (:q, 'dap_an_chap_nhan', :t, 0, :nd)
                    """),
                    {"q": new_id, "t": idx, "nd": bien_the},
                )
            print("  " + ma + ": + dien_chu " + repr(stem) + " = " + repr(nghia) + " (id " + str(new_id) + ")")
            need -= 1
            created += 1
    return created


def probe_doc_nghe(db, levels: dict) -> None:
    """Báo cáo khả năng dựng câu dich_cau cho Đọc/Nghe (chưa tự động tạo)."""
    print()
    print("=== KHẢ NĂNG DỰNG CÂU ĐỌC/NGHE DẠNG dich_cau (chỉ báo cáo) ===")
    for ma, lv in levels.items():
        for ky_nang in ("doc", "nghe"):
            row = db.execute(
                text("""
                    SELECT COUNT(*) AS tong,
                           SUM(dich_nghia IS NOT NULL AND dich_nghia <> '') AS co_nghia,
                           SUM(tep_audio IS NOT NULL) AS co_audio
                    FROM cau_hoi
                    WHERE cap_do_id = :c AND ky_nang = :kn
                      AND trang_thai = 'da_dang' AND cau_cha_id IS NULL
                """),
                {"c": lv["id"], "kn": ky_nang},
            ).mappings().first()
            print("  " + ma + " " + ky_nang + ": tổng " + str(row["tong"])
                  + ", có nghĩa câu " + str(row["co_nghia"] or 0)
                  + ", có audio " + str(row["co_audio"] or 0))

    print()
    print("--- Mẫu ĐỌC có nghĩa câu (có nhân bản thành dich_cau được không?) ---")
    docs = db.execute(
        text("""
            SELECT c.ma, q.id, q.dang, q.noi_dung, q.dich_nghia
            FROM cau_hoi q JOIN cap_do c ON c.id = q.cap_do_id
            WHERE q.ky_nang = 'doc' AND q.dich_nghia IS NOT NULL AND q.dich_nghia <> ''
              AND q.trang_thai = 'da_dang' AND q.cau_cha_id IS NULL
            ORDER BY q.cap_do_id, q.id LIMIT 6
        """)
    ).mappings().all()
    for r in docs:
        print("  " + str(r["ma"]) + " id=" + str(r["id"]) + " " + str(r["dang"])
              + " | " + repr(str(r["noi_dung"])[:110]) + " | nghia=" + repr(str(r["dich_nghia"])[:90]))

    print()
    print("--- Mẫu NGHE có lời nghe + nghĩa (nguồn duy nhất dựng được câu nghe hiểu) ---")
    nghes = db.execute(
        text("""
            SELECT c.ma, q.id, q.dang, q.loi_nghe, q.noi_dung, q.dich_nghia, q.tep_audio
            FROM cau_hoi q JOIN cap_do c ON c.id = q.cap_do_id
            WHERE q.ky_nang = 'nghe' AND q.tep_audio IS NOT NULL
              AND q.loi_nghe IS NOT NULL AND q.loi_nghe <> ''
              AND q.dich_nghia IS NOT NULL AND q.dich_nghia <> ''
            ORDER BY q.cap_do_id, q.id LIMIT 6
        """)
    ).mappings().all()
    for r in nghes:
        print("  " + str(r["ma"]) + " id=" + str(r["id"]) + " " + str(r["dang"])
              + " | loi_nghe=" + repr(str(r["loi_nghe"])[:90])
              + " | nghia=" + repr(str(r["dich_nghia"])[:70]))

    rows = db.execute(
        text("""
            SELECT c.ma, q.ky_nang, q.noi_dung, q.dich_nghia, q.tep_audio
            FROM cau_hoi q JOIN cap_do c ON c.id = q.cap_do_id
            WHERE q.ky_nang IN ('doc', 'nghe') AND q.tep_audio IS NOT NULL
              AND q.dich_nghia IS NOT NULL AND q.dich_nghia <> ''
            LIMIT 6
        """)
    ).mappings().all()
    for r in rows:
        p = UPLOADS_DIR / str(r["tep_audio"]).lstrip("/").replace("uploads/", "", 1)
        print("  mẫu " + str(r["ma"]) + " " + str(r["ky_nang"]) + ": audio_ton_tai=" + str(p.exists())
              + " | " + repr(str(r["noi_dung"])[:40]) + " | " + repr(str(r["dich_nghia"])[:60]))


def main() -> None:
    parser = argparse.ArgumentParser(description="Kiểm tra / bổ sung ngân hàng câu khảo sát 10 câu")
    parser.add_argument("--apply", action="store_true", help="Ghi thật vào CSDL (mặc định chỉ chạy thử)")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        levels = _levels(db)
        print_readiness(db, levels)
        probe_vocab_sources(db, levels)
        probe_doc_nghe(db, levels)

        print()
        print("=== CHUYỂN CÂU TỪ VỰNG chon_mot -> dien_chu ===")
        created = convert_vocab(db, levels, apply=args.apply)
        print()
        print("=== THÊM CÂU ĐỌC dạng dich_cau (câu 4-6) ===")
        created_doc = apply_doc(db, levels, apply=args.apply)
        print()
        print("=== THÊM CÂU NGHE dạng dich_cau + audio (câu 7-8) ===")
        created_nghe = apply_nghe(db, levels, apply=args.apply)
        if args.apply:
            db.commit()
            print()
            print(f"ĐÃ GHI: +{created} câu dien_chu, +{created_doc} câu doc/dich_cau, +{created_nghe} câu nghe/dich_cau.")
            print()
            print("Bảng sau khi ghi:")
            print_readiness(db, levels)
        else:
            db.rollback()
            print()
            print(f"CHẠY THỬ: sẽ tạo {created} câu dien_chu + {created_doc} câu doc/dich_cau"
                  f" + {created_nghe} câu nghe/dich_cau. Thêm --apply để ghi thật.")
    finally:
        db.close()


if __name__ == "__main__":
    main()