"""Chuyển toàn bộ tài liệu HSK 1–4 đang đăng sang chuẩn HSK 3.0, bỏ hẳn nội dung HSK 2.0 (K6e).

- Cẩm nang Nghe / Đọc / Viết: viết lại theo đúng cấu trúc đề thi thử trên Xianglingo (khung HSK 3.0, mục 6 nghiệp vụ).
- Sổ tay từ vựng: tạo lại từ kho `tu_vung` (đã nạp theo HSK 3.0).
- Cẩm nang ngữ pháp Viết HSK 1–2 và 4 đề cương: cập nhật nguồn, bỏ mốc "2027" sai (HSK 3.0 thi chính thức từ 13/12/2026).

Mỗi tài liệu được đăng thành PHIÊN BẢN MỚI (bản cũ tự chuyển đã ẩn, không ghi đè tệp cũ, đúng mục 6.5).
Chạy lại an toàn: tài liệu nào đang đăng đã mang nguồn mới thì bỏ qua.

Cách dùng (trong thư mục backend):  python scripts/chuyen_tai_lieu_hsk30.py
"""
from pathlib import Path
import sys
import warnings

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import text  # noqa: E402

from app.database.session import SessionLocal  # noqa: E402
from app.modules.materials.endpoints.lecturer_materials import MaterialIn  # noqa: E402
from app.modules.materials.services import material_service  # noqa: E402
from app.storage.private_files import delete_file, save_document  # noqa: E402
from seed_tai_lieu_bo_sung import VOCAB_TIPS, WRITING_GUIDES, StudyPdf  # noqa: E402

SOURCE = ("Nhóm Xianglingo biên soạn theo khung HSK 3.0 (GF0025-2021; CTI thi chính thức từ 13/12/2026); "
          "cấu trúc đề khớp đề thi thử trên Xianglingo")
NOTE_CTI = ("Cấu trúc dưới đây khớp với đề thi thử trên Xianglingo. Trước ngày thi thật, hãy xem lại thông báo "
            "chính thức của CTI (chinesetest.cn) vì CTI có thể điều chỉnh chi tiết từng phần.")
OUT_DIR = Path(__file__).resolve().parent / "data" / "cam_nang_hsk30"

# Thông tin chung mỗi cấp (khớp cap_do và docs/02_quy_tac_nghiep_vu.md mục thi thử)
LEVEL = {
    1: {"tu": "300 từ", "de": "40 câu (20 Nghe + 20 Đọc), 40 phút, 200 điểm, đạt từ 120", "pinyin": True, "nghe_lan": 2},
    2: {"tu": "500 từ (lũy kế)", "de": "60 câu (25 Nghe + 25 Đọc + 10 Viết), 60 phút, 300 điểm, đạt từ 180", "pinyin": True, "nghe_lan": 2},
    3: {"tu": "1.000 từ (lũy kế)", "de": "70 câu (30 Nghe + 30 Đọc + 10 Viết), 85 phút, 300 điểm, đạt từ 180", "pinyin": False, "nghe_lan": 2},
    4: {"tu": "2.000 từ (lũy kế)", "de": "70 câu (32 Nghe + 32 Đọc + 6 Viết), 85 phút, 300 điểm, đạt từ 180", "pinyin": False, "nghe_lan": 1},
}

SKILL_VI = {"nghe": "Nghe", "doc": "Đọc", "viet": "Viết"}

# (cấp, kỹ năng) → các phần: (tiêu đề phần, cách làm, bẫy hay gặp, ví dụ)
PARTS = {
    (1, "nghe"): [
        ("Phần 1 (Câu 1–5): Nghe cụm từ, xem tranh, chọn Đúng / Sai",
         "Nhìn tranh trước khi nghe, đoán sẵn 1–2 từ có thể xuất hiện (đồ vật, con vật, hành động).",
         "Tranh và từ nghe được thường gần nghĩa nhưng khác nhau: 猫 (mèo) / 狗 (chó), 喝茶 / 喝水.",
         "Nghe: 看书 (kàn shū — đọc sách). Tranh là người đang xem ti vi → Sai."),
        ("Phần 2 (Câu 6–10): Nghe một câu, chọn tranh A / B / C đúng",
         "Lướt nhanh 3 tranh, tìm điểm khác nhau (số lượng, người, nơi chốn) rồi chỉ nghe đúng điểm đó.",
         "Số và giờ hay bị đổi: 三个 / 四个, 七点 / 十点.",
         "Nghe: 我有三个杯子。 → Chọn tranh có ba cái cốc."),
        ("Phần 3 (Câu 11–15): Nghe hội thoại ngắn, nối với tranh A–F",
         "Đánh dấu ngay tranh đã dùng; mỗi tranh chỉ dùng một lần nên câu cuối dễ hơn.",
         "Câu hỏi và câu trả lời có thể nói về hai người khác nhau; chú ý câu trả lời.",
         "Nghe: 你在做什么？—我在打电话。 → Tranh người đang gọi điện."),
        ("Phần 4 (Câu 16–20): Nghe câu và câu hỏi, chọn A / B / C",
         "Đọc 3 lựa chọn trước để biết câu hỏi hỏi gì (giờ, nơi, người, số).",
         "Lựa chọn sai thường cũng xuất hiện trong bài nghe; chỉ chọn cái trả lời đúng câu hỏi.",
         "Nghe: 我明天去北京。问：他明天去哪儿？ A 北京 B 学校 C 医院 → A."),
    ],
    (1, "doc"): [
        ("Phần 1 (Câu 21–25): Nhìn tranh và từ, chọn Đúng / Sai",
         "Đọc Pinyin nếu chưa chắc mặt chữ; so từ với thứ chính trong tranh.",
         "Từ gần nghĩa: 米饭 / 面条, 椅子 / 桌子.",
         "Từ 电视 (diànshì — ti vi), tranh là máy tính → Sai."),
        ("Phần 2 (Câu 26–30): Đọc câu, nối với tranh A–F",
         "Tìm động từ chính trong câu trước, rồi tìm tranh có hành động đó.",
         "Hai tranh có thể cùng nơi chốn nhưng khác hành động.",
         "我很喜欢这本书。 → Tranh người đang cầm sách."),
        ("Phần 3 (Câu 31–35): Ghép câu hỏi với câu trả lời",
         "Nhìn từ để hỏi: 几 / 多少 → số; 哪儿 → nơi; 谁 → người; 什么时候 → thời gian.",
         "Câu trả lời có từ giống câu hỏi chưa chắc là đúng; xét nghĩa.",
         "你喝水吗？ → 不喝，谢谢。"),
        ("Phần 4 (Câu 36–40): Chọn từ điền vào chỗ trống",
         "Xác định chỗ trống cần loại từ gì (danh từ, động từ, lượng từ) rồi mới xét nghĩa.",
         "Lượng từ đi cố định với danh từ: 一本书, 一个人, 一杯茶.",
         "你叫什么（名字）？"),
    ],
    (2, "nghe"): [
        ("Phần 1 (Câu 1–5): Nghe câu, xem tranh, chọn Đúng / Sai",
         "Nhìn tranh, nêu nhanh trong đầu: ai, làm gì, ở đâu.",
         "Câu phủ định 没 / 不 làm đảo nghĩa: 他没去 ≠ 他去了.",
         "Nghe: 她每天早上跑步。 Tranh người đang bơi → Sai."),
        ("Phần 2 (Câu 6–10): Nghe hội thoại, nối với tranh A–F",
         "Tìm từ khóa chỉ hành động hoặc đồ vật trong lượt lời thứ hai.",
         "Tranh nhiễu có cùng nhân vật nhưng khác hành động.",
         "Nghe: 你怎么了？—我生病了。 → Tranh người nằm trên giường bệnh."),
        ("Phần 3 (Câu 11–20): Nghe hội thoại 2 lượt lời, chọn A / B / C",
         "Đọc 3 lựa chọn trước; chúng cho biết câu hỏi về giờ, nơi, giá tiền hay lý do.",
         "Người nói thường sửa lại ý ở lượt sau: 不是八点，是九点.",
         "女：你几点下班？男：六点，今天要晚一点儿。问：男的几点下班？"),
        ("Phần 4 (Câu 21–25): Nghe hội thoại 4–5 lượt lời, chọn A / B / C",
         "Ghi nhanh 1–2 chữ cho mỗi lượt lời; câu hỏi thường hỏi ý cuối.",
         "Câu hỏi có thể hỏi về người NỮ hoặc người NAM; nghe kỹ 问 hỏi ai.",
         "问：女的为什么不去？ → nghe đoạn có 因为…所以…"),
    ],
    (2, "doc"): [
        ("Phần 1 (Câu 26–30): Đọc câu, nối với tranh A–F",
         "Gạch chân động từ chính và danh từ chính rồi tìm tranh.",
         "Câu có 正在 / 着 tả hành động đang diễn ra; chọn tranh đúng thời điểm.",
         "每个星期六，我都去打篮球。 → Tranh chơi bóng rổ."),
        ("Phần 2 (Câu 31–35): Chọn từ điền vào chỗ trống",
         "Đọc cả câu, xác định chỗ trống cần tính từ, động từ hay phó từ.",
         "Sau 很 cần tính từ; sau 比 không dùng 很.",
         "这儿的羊肉很好吃，但是也很（贵）。"),
        ("Phần 3 (Câu 36–40): Đọc đoạn ngắn, phán đoán câu ★ Đúng / Sai",
         "Đọc câu ★ trước, rồi tìm trong đoạn đúng thông tin đó.",
         "Câu ★ thường đổi số, thời gian hoặc dùng từ trái nghĩa.",
         "现在是11点30分，他们已经游了20分钟了。★ 他们11点开始游泳。 → Sai (11:10)."),
        ("Phần 4 (Câu 41–50): Ghép câu với câu phản hồi phù hợp",
         "Xác định chức năng câu: hỏi, mời, cảm ơn, xin lỗi, rồi tìm câu đáp đúng chức năng.",
         "Có lựa chọn cùng chủ đề nhưng không đáp đúng câu hỏi.",
         "他还在教室里学习。 → 是啊，明天就要考试了。"),
    ],
    (2, "viet"): [
        ("Phần 1 (Câu 51–55): Sắp xếp từ thành câu",
         "Tìm chủ ngữ và động từ chính trước; đặt thời gian và 在 + nơi chốn trước động từ.",
         "Bổ ngữ với 得 đứng sau động từ: 起得很早, không viết 很早起得.",
         "奶奶 / 每天早上 / 起 / 得 / 很 / 早 → 奶奶每天早上起得很早。"),
        ("Phần 2 (Câu 56–60): Viết chữ Hán theo Pinyin",
         "Đọc cả câu để chọn đúng chữ trong nhóm đồng âm, rồi mới viết.",
         "Chữ đồng âm: 新 / 心 (xīn), 进 / 近 (jìn), 完 / 玩 (wán).",
         "虽然是（xīn）认识的同学…… → 新."),
    ],
    (3, "nghe"): [
        ("Phần 1 (Câu 1–10): Nghe hội thoại ngắn, nối với tranh A–F",
         "Lướt các tranh trước khi băng chạy; mỗi tranh chỉ dùng một lần.",
         "Đề không có Pinyin; nhận diện từ bằng âm, không đợi nhìn chữ.",
         "Nghe: 你知道怎么去那儿吗？—坐地铁最方便。 → Tranh ga tàu điện ngầm."),
        ("Phần 2 (Câu 11–20): Nghe một đoạn, phán đoán câu ★ Đúng / Sai",
         "Đọc câu ★ trước khi nghe, gạch chân ý chính cần kiểm tra.",
         "Đoạn nghe dùng từ đồng nghĩa với câu ★ (健康 / 身体好): vẫn là Đúng.",
         "★ 他希望自己很健康。 Nghe: 我每天锻炼，就是想让身体好一点儿。 → Đúng."),
        ("Phần 3 (Câu 21–30): Nghe hội thoại, chọn A / B / C",
         "Đọc 3 lựa chọn để đoán câu hỏi; chú ý từ chỉ nguyên nhân, kết quả, thái độ.",
         "Lựa chọn nhiễu lấy nguyên từ trong bài nghe nhưng sai người hoặc sai thời điểm.",
         "问：男的是什么意思？ → nghe giọng điệu và câu cuối của người nam."),
    ],
    (3, "doc"): [
        ("Phần 1 (Câu 31–40): Ghép câu với câu phản hồi phù hợp",
         "Nhóm các câu theo chủ đề trước (mua sắm, đi lại, học tập) rồi ghép trong nhóm.",
         "Câu đáp phải khớp cả chủ ngữ và thời gian, không chỉ khớp chủ đề.",
         "你知道怎么去那儿吗？ → 你可以坐104路公共汽车。"),
        ("Phần 2 (Câu 41–50): Chọn từ điền vào chỗ trống",
         "Xác định loại từ cần điền; với danh từ trừu tượng xét từ đi kèm (声音 / 样子).",
         "Từ gần nghĩa: 还是 / 或者, 一定 / 必须, 声音 / 声.",
         "她说话的（声音）多好听啊！"),
        ("Phần 3 (Câu 51–60): Đọc đoạn ngắn, chọn A / B / C",
         "Đọc câu hỏi ★ trước, rồi đọc đoạn để tìm câu chứa câu trả lời.",
         "Đáp án đúng thường diễn đạt lại ý trong đoạn, không lặp nguyên văn.",
         "您来早了一点儿，现在才八点半。★ 会议最可能几点开始？ → muộn hơn 8:30."),
    ],
    (3, "viet"): [
        ("Phần 1 (Câu 61–65): Sắp xếp từ thành câu (完成句子)",
         "Tìm cấu trúc đặc biệt trước: câu chữ 把, câu chữ 被, câu so sánh 比, bổ ngữ xu hướng.",
         "把 + tân ngữ + động từ + thành phần khác: 把作业写完了, không để động từ đứng trơ.",
         "作业 / 把 / 我 / 写完了 → 我把作业写完了。"),
        ("Phần 2 (Câu 66–70): Viết chữ Hán theo Pinyin",
         "Đọc nghĩa cả câu trước; HSK 3 không in Pinyin ở phần khác nên phải nhớ mặt chữ.",
         "Chữ dễ nhầm nét: 关 / 美, 己 / 已, 买 / 卖.",
         "没（guān）系，别难过。 → 关."),
    ],
    (4, "nghe"): [
        ("Phần 1 (Câu 1–14): Phán đoán ★ Đúng / Sai và hội thoại ngắn chọn A / B / C / D",
         "Băng chỉ phát MỘT lần: đọc câu ★ và 4 lựa chọn trước khi băng chạy, nghe xong chọn ngay.",
         "Câu ★ đổi kế hoạch hoặc thời gian: 打算下午去 / 上午已经去了.",
         "★ 他打算下午去银行。 Nghe: 我上午已经去过银行了，下午想休息。 → Sai."),
        ("Phần 2 (Câu 15–32): Hội thoại dài và đoạn văn, mỗi bài 2 câu hỏi",
         "Mỗi bài có 2 câu hỏi theo thứ tự nội dung; đọc cả 2 nhóm lựa chọn trước.",
         "Câu hỏi về quan điểm hoặc ý chính thường nằm ở cuối đoạn.",
         "问：这段话主要谈的是什么？ → chọn ý bao quát, không chọn chi tiết."),
    ],
    (4, "doc"): [
        ("Phần 1 (Câu 33–42): Chọn từ điền vào chỗ trống",
         "Xét kết hợp từ cố định (由…负责, 给…留下印象) và sắc thái từ gần nghĩa.",
         "Cặp hay thi: 经验 / 经历, 尽管 / 不管, 适合 / 合适.",
         "她每天都（坚持）走路上下班，所以身体一直很不错。"),
        ("Phần 2 (Câu 43–57): Sắp xếp 3 câu A–B–C thành đoạn, và đọc đoạn ngắn chọn A–D",
         "Sắp xếp: tìm câu mở đầu (có chủ ngữ đầy đủ, không có 但是 / 所以 / 他 ở đầu), rồi nối theo liên từ.",
         "Câu có 却 / 但是 / 所以 không thể đứng đầu đoạn.",
         "A 所以我决定… B 我以前不太喜欢运动 C 但是医生说… → B C A."),
        ("Phần 3 (Câu 58–64): Đọc đoạn văn dài, trả lời câu hỏi A–D",
         "Đọc câu hỏi trước, đánh dấu từ khóa, quét đoạn tìm từ khóa đó.",
         "Đáp án nhiễu đúng một nửa (đúng chủ thể nhưng sai kết quả).",
         "★ 世界上第一部无声电影： → tìm đoạn nói về năm và nơi ra đời."),
    ],
    (4, "viet"): [
        ("Phần 1 (Câu 65–69): Hoàn thành câu (sắp xếp từ)",
         "Dựng khung Chủ ngữ + Trạng ngữ + Động từ + Bổ ngữ + Tân ngữ, rồi gắn liên từ và trợ từ.",
         "Vị trí 了 / 过 / 着 và trạng ngữ chỉ cách thức (认真地, 慢慢地) đứng trước động từ.",
         "被 / 他的手机 / 弟弟 / 弄坏了 → 他的手机被弟弟弄坏了。"),
        ("Phần 2 (Câu 70): Nhìn tranh, dùng từ cho sẵn đặt câu (AI chấm theo tiêu chí)",
         "Viết 1–2 câu tả đúng tranh và BẮT BUỘC dùng từ cho sẵn; câu đơn đúng tốt hơn câu dài sai.",
         "Quên dùng từ bắt buộc hoặc dùng sai loại từ (động từ dùng như danh từ) bị trừ nhiều điểm.",
         "Từ: 干净。 Tranh người lau bàn → 她把桌子擦得很干净。"),
    ],
}

PLAN = {
    "nghe": [
        "Ngày 1–2: Làm các bài Ôn luyện Nghe của cấp này; câu sai tự vào Sổ tay.",
        "Ngày 3–4: Nghe lại câu sai, đọc lời thoại rồi nghe lại lần nữa không nhìn chữ.",
        "Ngày 5: Ôn Sổ tay; luyện đọc trước lựa chọn trong 5 giây trước mỗi câu.",
        "Ngày 6: Làm Kiểm tra cuối thửa Nghe.",
        "Ngày 7: Làm 1 lượt Thi thử, xem Chẩn đoán AI để biết phần còn yếu.",
    ],
    "doc": [
        "Ngày 1–2: Làm các bài Ôn luyện Đọc; tra từ lạ bằng nút Tra từ.",
        "Ngày 3–4: Ôn sổ tay từ vựng của cấp, tập trung các cặp từ gần nghĩa.",
        "Ngày 5: Ôn Sổ tay câu sai; với câu điền từ, nói lý do chọn trước khi bấm Kiểm tra.",
        "Ngày 6: Làm Kiểm tra cuối thửa Đọc, bấm giờ.",
        "Ngày 7: Làm 1 lượt Thi thử, xem Chẩn đoán AI để biết phần còn yếu.",
    ],
    "viet": [
        "Ngày 1–2: Làm các bài Ôn luyện Viết dạng sắp xếp; đọc to câu đúng sau mỗi câu.",
        "Ngày 3–4: Luyện viết chữ theo Pinyin với các nhóm chữ đồng âm, gần nét.",
        "Ngày 5: Ôn Sổ tay câu sai; hỏi Xiang khi chưa hiểu vì sao sai.",
        "Ngày 6: Làm Kiểm tra cuối thửa Viết.",
        "Ngày 7: Làm 1 lượt Thi thử, xem điểm từng câu Viết và lời nhận xét.",
    ],
}


def _guide_pdf(cap: int, skill: str, title: str, desc: str) -> bytes:
    info = LEVEL[cap]
    pdf = StudyPdf(title, desc)
    pdf.add_cover_banner(f"Cẩm nang làm bài {SKILL_VI[skill]} · HSK {cap} · Chuẩn HSK 3.0")
    pdf.section_heading("1. Tổng quan đề HSK " + str(cap) + " (HSK 3.0)")
    overview = [f"Từ vựng: {info['tu']}.", f"Đề thi: {info['de']}.",
                "Đề có in Pinyin." if info["pinyin"] else "Đề không in Pinyin, phải nhận mặt chữ Hán."]
    if skill == "nghe":
        overview.append("Mỗi câu Nghe được phát " + ("MỘT lần." if info["nghe_lan"] == 1 else "hai lần."))
    pdf.bullet_list(overview)
    pdf.paragraph(NOTE_CTI)
    for i, (head, how, trap, example) in enumerate(PARTS[(cap, skill)], start=2):
        pdf.section_heading(f"{i}. {head}")
        pdf.bullet_list([f"Cách làm: {how}", f"Bẫy hay gặp: {trap}", f"Ví dụ: {example}"])
    pdf.section_heading(f"{len(PARTS[(cap, skill)]) + 2}. Kế hoạch ôn 7 ngày trên Xianglingo")
    pdf.bullet_list(PLAN[skill])
    return bytes(pdf.output())


def _grammar_pdf(cap: int, title: str, desc: str) -> bytes:
    cfg = WRITING_GUIDES[cap]
    pdf = StudyPdf(title, desc)
    pdf.add_cover_banner(f"Cẩm nang Ngữ pháp Viết · HSK {cap} · Chuẩn HSK 3.0")
    pdf.section_heading("Dùng cẩm nang này thế nào")
    if cap == 1:
        pdf.bullet_list(["Đề HSK 1 (HSK 3.0) chỉ có Nghe và Đọc, không có phần Viết.",
                         "Ngữ pháp ở đây giúp làm bài Ôn luyện Viết HSK 1 và chuẩn bị cho phần Viết bắt đầu từ HSK 2."])
    else:
        pdf.bullet_list(["Từ HSK 3.0, đề HSK 2 có phần Viết 10 câu: câu 51–55 sắp xếp từ thành câu, câu 56–60 viết chữ Hán theo Pinyin.",
                         "Cách làm từng phần xem thêm Cẩm nang làm bài Viết HSK 2 (HSK 3.0)."])
    for sec_title, bullets in cfg["sections"]:
        pdf.section_heading(sec_title)
        pdf.bullet_list(bullets)
    return bytes(pdf.output())


def _vocab_count(cap: int, n: int, total: int) -> str:
    return f"{n} từ của HSK 1" if cap == 1 else f"{n} từ mới của HSK {cap} (lũy kế HSK 1–{cap}: {total} từ)"


def _vocab_pdf(cap: int, words: list[dict], total: int, title: str) -> bytes:
    pdf = StudyPdf(title, f"{_vocab_count(cap, len(words), total)} kèm Pinyin, nghĩa và câu ví dụ")
    pdf.add_cover_banner(f"Học liệu Từ vựng · HSK {cap} · Chuẩn HSK 3.0")
    pdf.section_heading(f"1. Cách học từ vựng HSK {cap}")
    pdf.bullet_list(VOCAB_TIPS[cap] + [f"Sổ tay này gồm các từ MỚI của HSK {cap}; ôn kèm sổ tay các cấp dưới vì đề HSK {cap} dùng cả từ cũ."])
    pdf.section_heading(f"2. Bảng {len(words)} từ mới HSK {cap}")
    for idx, w in enumerate(words, start=1):
        if pdf.get_y() > 262:
            pdf.add_page()
        pdf.set_x(16)
        pdf.set_font("ViFont", "B", 10.5)
        pdf.set_text_color(165, 28, 28)
        pdf.cell(68, 6, f"{idx}. {w['chu_han']}   [{w['pinyin']}]")
        pdf.set_font("ViFont", "B", 10)
        pdf.set_text_color(28, 35, 43)
        pdf.multi_cell(110, 6, w["nghia"])
        if w.get("vd_cau"):
            line = f"VD: {w['vd_cau']}" + (f" ({w['vd_pinyin']})" if w.get("vd_pinyin") else "") \
                + (f" — {w['vd_nghia']}" if w.get("vd_nghia") else "")
            pdf.set_x(22)
            pdf.set_font("ViFont", "", 9.2)
            pdf.set_text_color(75, 85, 99)
            pdf.multi_cell(172, 5.2, line)
        pdf.ln(1.2)
    return bytes(pdf.output())


def _syllabus_pdf(row: dict) -> bytes:
    from nang_cap_hsk30_toan_dien import HSK30_SYLLABUS_DOCS  # chỉ dùng nội dung đề cương đã có
    cap = next(c for c, s in HSK30_SYLLABUS_DOCS.items() if s["ten"] == row["ten"])
    spec = HSK30_SYLLABUS_DOCS[cap]
    pdf = StudyPdf(spec["ten"], spec["mo_ta"])
    pdf.add_cover_banner(f"Đề cương HSK 3.0 · HSK {cap} · Thi chính thức từ 13/12/2026")
    for heading, items in spec["bullets"]:
        pdf.section_heading(heading.replace(" (áp dụng từ 2027)", ""))
        pdf.bullet_list(items)
    pdf.paragraph(NOTE_CTI)
    return bytes(pdf.output())


def _targets(db) -> list[dict]:
    """Mọi tài liệu đang đăng có cấp HSK 1–4, kèm mô tả cách tạo lại."""
    rows = db.execute(text("""
        SELECT t.id, t.ma_goc_id, t.ten, t.mo_ta, t.nguon, t.ky_nang, t.cap_do_id, c.thu_tu AS cap
        FROM tai_lieu t JOIN cap_do c ON c.id = t.cap_do_id
        WHERE t.trang_thai = 'da_dang' ORDER BY c.thu_tu, t.ky_nang, t.id""")).mappings().all()
    return [dict(r) for r in rows]


def _build(db, r: dict) -> tuple[str, str, bytes]:
    cap, skill, name = int(r["cap"]), r["ky_nang"], r["ten"]
    if name.startswith("Cẩm nang làm bài"):
        title = f"Cẩm nang làm bài {SKILL_VI[skill]} HSK {cap} (HSK 3.0)"
        desc = (f"Cấu trúc {len(PARTS[(cap, skill)])} phần {SKILL_VI[skill]} HSK {cap} theo HSK 3.0, cách làm, "
                f"bẫy hay gặp, ví dụ và kế hoạch ôn 7 ngày.")
        return title, desc, _guide_pdf(cap, skill, title, desc)
    if name.startswith("Cẩm nang Ngữ pháp"):
        title = f"Cẩm nang Ngữ pháp & Ghép câu Viết HSK {cap} (HSK 3.0)"
        return title, WRITING_GUIDES[cap]["mo_ta"], _grammar_pdf(cap, title, WRITING_GUIDES[cap]["mo_ta"])
    if name.startswith("Sổ tay Từ vựng"):
        words = [dict(w) for w in db.execute(text("""
            SELECT chu_han, pinyin, nghia, vd_cau, vd_pinyin, vd_nghia FROM tu_vung
            WHERE cap_do_id = :c AND trang_thai = 'xuat_ban' ORDER BY id"""), {"c": r["cap_do_id"]}).mappings()]
        total = int(db.execute(text("""SELECT COUNT(*) FROM tu_vung t JOIN cap_do c ON c.id = t.cap_do_id
                                       WHERE t.trang_thai = 'xuat_ban' AND c.thu_tu <= :n"""), {"n": cap}).scalar_one())
        title = f"Sổ tay Từ vựng HSK {cap} (HSK 3.0)"
        desc = f"{_vocab_count(cap, len(words), total)} theo HSK 3.0, kèm Pinyin, nghĩa tiếng Việt và câu ví dụ."
        return title, desc, _vocab_pdf(cap, words, total, title)
    if name.startswith("Đề cương"):
        return name, r["mo_ta"], _syllabus_pdf(r)
    raise RuntimeError(f"Chưa có cách tạo lại tài liệu #{r['id']} “{name}”")


def main() -> int:
    db = SessionLocal()
    try:
        uid = db.execute(text("""SELECT u.id FROM nguoi_dung u JOIN vai_tro v ON v.id = u.vai_tro_id
                                 WHERE v.ma = 'giang_vien' ORDER BY u.id LIMIT 1""")).scalar_one()
        targets = _targets(db)
        db.rollback()
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        done = 0
        for r in targets:
            if r["nguon"] == SOURCE:
                print(f"· Đã theo HSK 3.0: #{r['id']} {r['ten']}")
                continue
            title, desc, data = _build(db, r)
            db.rollback()
            (OUT_DIR / f"tai_lieu_{r['ma_goc_id']}.pdf").write_bytes(data)
            relative = save_document(data, "pdf")
            body = MaterialIn(ten=title, mo_ta=desc, nguon=SOURCE, cap_do_id=r["cap_do_id"], ky_nang=r["ky_nang"],
                              duong_dan=relative)
            try:
                new_id = material_service.update_material(db, r["id"], body, uid)
            except Exception:
                delete_file(relative)
                raise
            material_service.change_status(db, new_id, "dang")  # bản cũ cùng mã gốc tự chuyển đã ẩn
            done += 1
            print(f"→ #{r['id']} → #{new_id}: {title} ({len(data) // 1024} KB)")

        # HSK 2 có phần Viết từ HSK 3.0 nhưng chưa có cẩm nang làm bài Viết → tạo mới
        title = "Cẩm nang làm bài Viết HSK 2 (HSK 3.0)"
        if not db.execute(text("SELECT 1 FROM tai_lieu WHERE ten = :t"), {"t": title}).first():
            level_id = db.execute(text("SELECT id FROM cap_do WHERE thu_tu = 2")).scalar_one()
            db.rollback()
            desc = "Cấu trúc 2 phần Viết HSK 2 theo HSK 3.0, cách làm, bẫy hay gặp, ví dụ và kế hoạch ôn 7 ngày."
            data = _guide_pdf(2, "viet", title, desc)
            (OUT_DIR / "cam_nang_hsk2_viet_hsk30.pdf").write_bytes(data)
            relative = save_document(data, "pdf")
            body = MaterialIn(ten=title, mo_ta=desc, nguon=SOURCE, cap_do_id=level_id, ky_nang="viet", duong_dan=relative)
            try:
                new_id = material_service.create_material(db, body, uid)
            except Exception:
                delete_file(relative)
                raise
            material_service.change_status(db, new_id, "dang")
            done += 1
            print(f"→ Mới #{new_id}: {title}")
        db.rollback()
        print(f"Xong: {done} tài liệu đăng bản HSK 3.0 mới.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
