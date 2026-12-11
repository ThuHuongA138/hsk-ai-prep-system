"""Đổi đề 30 câu Nghe HSK 1 "Hội thoại ngắn hằng ngày" từ tiếng Việt sang tiếng Trung (K6b).

Đề tiếng Việt làm Đánh giá đầu vào lẫn ngôn ngữ (các câu HSK 2–4 đều ra đề tiếng Trung). Giống các câu khác:
noi_dung = câu hỏi tiếng Trung (tách từ bằng khoảng trắng), pinyin = phiên âm, dich_nghia = câu tiếng Việt cũ
(chỉ hiện sau khi Kiểm tra, bài đánh giá đầu vào không gửi dich_nghia).
Cập nhật cả CSDL lẫn scripts/data/hsk1_nghe_on_luyen.json. Chạy lại an toàn: câu đã đổi thì bỏ qua.

Cách dùng: python scripts/doi_de_nghe_hsk1_tieng_trung.py
"""
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import text  # noqa: E402

from app.database.session import SessionLocal  # noqa: E402

DATA = BACKEND / "scripts" / "data" / "hsk1_nghe_on_luyen.json"

# câu tiếng Việt cũ -> (đề tiếng Trung, pinyin)
STEMS = {
    "Người nam tên gì?": ("男的 叫 什么 名字？", "Nánde jiào shénme míngzi?"),
    "Người nữ là ai?": ("女的 是 什么 人？", "Nǚde shì shénme rén?"),
    "Người nam là người nước nào?": ("男的 是 哪 国 人？", "Nánde shì nǎ guó rén?"),
    "Người nữ được nhắc đến có quan hệ gì với người nói?": ("她 是 谁？", "Tā shì shéi?"),
    "Người nam có biết nói tiếng Trung không?": ("男的 会 说 汉语 吗？", "Nánde huì shuō Hànyǔ ma?"),
    "Gia đình người nữ có bao nhiêu người?": ("女的 家 有 几 口 人？", "Nǚde jiā yǒu jǐ kǒu rén?"),
    "Gia đình người nữ có mấy người?": ("女的 家 有 几 口 人？", "Nǚde jiā yǒu jǐ kǒu rén?"),
    "Con gái người nam bao nhiêu tuổi?": ("男的 的 女儿 几 岁 了？", "Nánde de nǚ'ér jǐ suì le?"),
    "Người nữ có mấy quả táo?": ("女的 有 几 个 苹果？", "Nǚde yǒu jǐ gè píngguǒ?"),
    "Ai là bác sĩ?": ("谁 是 医生？", "Shéi shì yīshēng?"),
    "Con trai người nữ đang ở đâu?": ("女的 的 儿子 在 哪儿？", "Nǚde de érzi zài nǎr?"),
    "Người nam đi học lúc mấy giờ?": ("男的 几 点 去 学校？", "Nánde jǐ diǎn qù xuéxiào?"),
    "Hôm nay là thứ mấy?": ("今天 星期 几？", "Jīntiān xīngqī jǐ?"),
    "Khi nào người nam xem phim?": ("男的 什么 时候 看 电影？", "Nánde shénme shíhou kàn diànyǐng?"),
    "Buổi sáng người nữ làm gì?": ("女的 上午 做 什么？", "Nǚde shàngwǔ zuò shénme?"),
    "Người được nhắc đến đang làm gì?": ("他 在 做 什么？", "Tā zài zuò shénme?"),
    "Người nữ muốn uống gì?": ("女的 想 喝 什么？", "Nǚde xiǎng hē shénme?"),
    "Người nam thích ăn loại quả nào?": ("男的 喜欢 吃 什么 水果？", "Nánde xǐhuan chī shénme shuǐguǒ?"),
    "Người nữ đi đâu?": ("女的 去 哪儿？", "Nǚde qù nǎr?"),
    "Quyển sách giá bao nhiêu?": ("这 本 书 多少 钱？", "Zhè běn shū duōshao qián?"),
    "Con mèo ở đâu?": ("猫 在 哪儿？", "Māo zài nǎr?"),
    "Bố người nam làm nghề gì?": ("男的 的 爸爸 做 什么 工作？", "Nánde de bàba zuò shénme gōngzuò?"),
    "Ngày được nhắc đến là ngày nào?": ("今天 是 几 月 几 号？", "Jīntiān shì jǐ yuè jǐ hào?"),
    "Người nam ăn cơm lúc mấy giờ?": ("男的 几 点 吃饭？", "Nánde jǐ diǎn chīfàn?"),
    "Người nam đến trường bằng cách nào?": ("男的 怎么 去 学校？", "Nánde zěnme qù xuéxiào?"),
    "Quyển sách ở đâu?": ("书 在 哪儿？", "Shū zài nǎr?"),
    "Ngày mai thời tiết thế nào?": ("明天 天气 怎么样？", "Míngtiān tiānqì zěnmeyàng?"),
}


def main() -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    items = [c for lesson in data["bai"] for c in lesson["cau"]] + data["cuoi_chu_de"]
    changed_json = 0
    for c in items:
        if c["noi_dung"] in STEMS:
            vi = c["noi_dung"]
            c["noi_dung"], c["pinyin"] = STEMS[vi]
            c["dich_nghia"] = vi
            changed_json += 1
    if changed_json:
        DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    db = SessionLocal()
    try:
        changed_db = 0
        for vi, (zh, py) in STEMS.items():
            changed_db += db.execute(
                text("""UPDATE cau_hoi SET noi_dung = :zh, pinyin = :py, dich_nghia = COALESCE(dich_nghia, :vi)
                        WHERE noi_dung = :vi AND ky_nang = 'nghe' AND cau_cha_id IS NULL
                          AND cap_do_id = (SELECT id FROM cap_do WHERE ma = 'HSK1')"""),
                {"zh": zh, "py": py, "vi": vi},
            ).rowcount
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    print(f"JSON: đổi {changed_json} câu; CSDL: đổi {changed_db} dòng cau_hoi")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
