"""Cập nhật Đọc, Viết và tổng thời gian Thi thử bằng phiên bản đề mới, giữ nguyên băng Nghe."""
from pathlib import Path
import sys

from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database.session import SessionLocal
from app.modules.exam_authoring.repositories import exam_rows
from app.modules.questions.repositories import question_rows
from app.modules.questions.schemas.question_payload import QuestionIn
from app.modules.questions.services.question_rules import validate_question
from app.modules.questions.services.save_question import _child_values, _parent_values
from app.storage.static_media import UPLOADS_DIR


SOURCE = "HSK 3.0 · Cập nhật Đọc, Viết và thời gian"
MINUTES = {1: 35, 2: 55, 3: 78, 4: 80}
QUESTION_COUNTS = {1: 40, 2: 60, 3: 70, 4: 70}

# Mỗi bộ gồm năm chữ khuyết và một bộ phận nhiễu. Ngữ cảnh và Pinyin xác định chữ cần ghép.
COMPONENT_SETS = (
    (("⿰□青（qǐng，□问）", "讠"), ("⿰□也（tā，□们）", "亻"), ("⿰□子（hǎo，你□）", "女"), ("⿰□巴（bǎ，一□刀）", "扌"), ("⿰□可（hé，小□）", "氵")),
    (("⿵门□（wèn，□题）", "口"), ("⿱□心（xiǎng，□家）", "相"), ("⿰□长（zhāng，一□纸）", "弓"), ("⿰□也（dì，草□）", "土"), ("⿰□马（mā，妈□）", "女")),
    (("⿰□京（liáng，□快）", "冫"), ("⿰□半（bàn，同□）", "亻"), ("⿱□令（líng，□食）", "雨"), ("⿱□何（hé，□花）", "艹"), ("⿰□胡（hú，□水）", "氵")),
    (("⿰□少（miǎo，一□钟）", "禾"), ("⿰采□（cǎi，色□）", "彡"), ("⿰□交（jiào，学□）", "木"), ("⿰□良（liáng，□食）", "米"), ("⿰□主（zhù，□意）", "氵")),
    (("⿱昭□（zhào，□相）", "灬"), ("⿰□每（hǎi，大□）", "氵"), ("⿰□乞（chī，□饭）", "口"), ("⿺□云（yùn，□动）", "辶"), ("⿰□井（jiǎng，□话）", "讠")),
    (("⿱□早（cǎo，小□）", "艹"), ("⿱□乂（wén，□字）", "亠"), ("⿱合□（hé，□子）", "皿"), ("⿱音□（yì，□思）", "心"), ("⿰古□（gù，□事）", "攵")),
    (("⿰□包（pǎo，□步）", "足"), ("⿰□台（tái，□头）", "扌"), ("⿱□相（xiāng，□子）", "⺮"), ("⿱□生（xīng，□星）", "日"), ("⿰□才（cái，钱□）", "贝")),
    (("⿱□大（tiān，今□）", "一"), ("⿰其□（qī，星□）", "月"), ("⿰立□（zhàn，车□）", "占"), ("⿰□兑（shuō，□话）", "讠"), ("⿰□丁（dīng，□子）", "钅")),
    (("⿰□争（jìng，安□）", "青"), ("⿰□昌（chàng，□歌）", "口"), ("⿰□生（xìng，□格）", "忄"), ("⿰□且（zǔ，□成）", "纟"), ("⿰□良（làng，海□）", "氵")),
    (("⿰仓□（chuàng，□新）", "刂"), ("⿱□寺（děng，□一会儿）", "⺮"), ("⿰□羊（yàng，这□）", "木"), ("⿰□寸（fù，□近）", "亻"), ("⿰□舌（huà，电□）", "讠")),
)

HSK3_WORDS = (
    "照顾 习惯 迟到 打算 终于", "同意 认真 行李 可能 方便", "锻炼 选择 成绩 经过 影响",
    "要求 发现 办法 参加 准备", "联系 变化 解决 注意 机会", "放心 担心 开心 需要 比较",
    "感冒 记得 帮忙 休息 复习", "相信 了解 适合 简单 重要", "声音 清楚 以前 刚才 马上",
    "完成 发生 提高 坚持 介绍",
)

HSK4_TOPICS = (
    "介绍你第一次独立完成的一件事，说说你遇到的困难和收获。",
    "写一次你主动帮助别人的经历，说说事情的经过和你的感受。",
    "介绍一个值得朋友参观的地方，并说明你推荐它的原因。",
    "介绍一个改变了你生活的好习惯，说说你是如何养成它的。",
    "写一次你和同学合作的经历，说说你们遇到的问题和解决办法。",
    "介绍一次你尝试新活动的经历，说说你为什么尝试以及学到了什么。",
    "写一次和计划不一样的周末，说说你怎样改变安排以及结果如何。",
    "写一件你在学校或工作中学到的重要事情，并说明它对你的影响。",
    "介绍你想参加的一项社区活动，说明原因并说说你会怎样准备。",
    "写一次你收到建议的经历，说说你怎样使用这个建议以及事情有什么变化。",
)


def add_question(db, owner, level_id, *, skill="viet", **fields):
    question = QuestionIn(cap_do_id=level_id, ky_nang=skill, nguon_noi_dung="soan_voi_ai", **fields)
    validate_question(question)
    qid = question_rows.insert_question(db, _parent_values(question), None, 1, None, owner)
    question_rows.replace_options(db, qid, question.phuong_an, question.dap_an_chap_nhan)
    children = []
    for child in question.cau_con:
        child_id = question_rows.insert_question(db, _child_values(child), None, 1, qid, owner)
        question_rows.replace_options(db, child_id, child.phuong_an, child.dap_an_chap_nhan)
        children.append(child_id)
    question_rows.set_status(db, [qid, *children], "da_dang")
    return children or [qid]


def exam_item(qid, part):
    return {"cau_hoi_id": qid, "phan": part, "la_cau_vi_du": False}


def choices(values, correct_position):
    return [{"noi_dung": value, "la_dap_an_dung": index == correct_position} for index, value in enumerate(values)]


def reading_choice(stem, answer, wrong_a, wrong_b, seed):
    position = seed % 3
    options = [wrong_a, wrong_b]
    options.insert(position, answer)
    return {"dang": "chon_mot", "noi_dung": stem, "phuong_an": choices(options, position)}


def reading_items(db, exam, level, index, items):
    owner, level_id = exam["nguoi_tao_id"], exam["cap_do_id"]
    names = ("小林", "小王", "小陈", "小周", "小郑", "小刘", "小马", "小黄", "小何", "小李")
    name = names[index]
    if level <= 2:
        # HSK 1: ghép ảnh, ghép câu, điền từ, đọc hiểu. HSK 2: ghép ảnh, điền từ, ghép câu, đọc hiểu.
        if level == 1:
            part_map = {6: 5, 7: 6, 8: 7}
            readings = (
                (f"{name}今天去学校，明天去医院。\n★ 他今天去哪儿？", "学校", "医院", "商店"),
                (f"{name}的书在桌子上，杯子在椅子上。\n★ 书在哪儿？", "桌子上", "椅子上", "床上"),
                (f"{name}弟弟{index + 6}岁，妹妹{index + 4}岁。\n★ 谁大一点儿？", "弟弟", "妹妹", "不知道"),
                (f"{name}不喝茶，也不喝咖啡。他想喝水。\n★ 他想喝什么？", "水", "茶", "咖啡"),
                (f"上午{index % 3 + 8}点，{name}和妈妈坐车去看爷爷。\n★ 他和谁一起去？", "妈妈", "爸爸", "哥哥"),
            )
        else:
            part_map = {5: 5, 6: 6, 8: 7}
            readings = (
                (f"{name}本来想坐公共汽车去上班，但是今天起得晚，所以叫了一辆出租车。\n★ 他今天怎么上班？", "坐出租车", "坐公共汽车", "走路"),
                (f"这件衣服不算贵，但是颜色太深了。{name}决定再看看别的。\n★ 他没有买这件衣服，主要是因为：", "不喜欢颜色", "衣服太贵", "衣服太小"),
                (f"{name}约朋友{index % 4 + 3}点在电影院门口见面。朋友来早了，就先去买票。\n★ 谁先到？", "朋友", name, "都没到"),
                (f"昨天{name}的手机没电了，没能给姐姐打电话。今天早上他已经给她打过电话了。\n★ 昨天为什么没打电话？", "手机没电", "忘了号码", "姐姐不在家"),
                (f"{name}想学游泳。老师让他先练习在水里呼吸，等他不怕水了，再练习别的动作。\n★ 老师让他先练什么？", "在水里呼吸", "跳进水里", "游到对面"),
            )
        result = [item for item in items if item["phan"] < 5]
        result += sorted(({**item, "phan": part_map[item["phan"]]} for item in items if item["phan"] in part_map), key=lambda item: item["phan"])
        for offset, entry in enumerate(readings):
            question = reading_choice(*entry, index + offset)
            result.append(exam_item(add_question(db, owner, level_id, skill="doc", **question)[0], 8))
        return result + [item for item in items if item["phan"] > 8]
    if level == 3:
        group_part = 6
        groups = (
            (f"{name}到这个城市工作才一个月。以前下班以后他直接回家，现在每周三晚上都去社区中心上课。老师让大家一起做活动，所以他已经认识了几位新朋友。",
             (("他什么时候上课？", "每周三晚上", "每天早上", "周末下午"), ("上课以后他有什么变化？", "认识了一些朋友", "换了一份工作", "搬到了别的城市"))),
            (f"{name}打算给弟弟买一本书当生日礼物。他去了两家书店，都没有找到想买的那本。店员告诉他可以网上订，三天后送到。因为离生日还有一周，他就这样做了。",
             (("他为什么在网上订书？", "书店里没有那本书", "弟弟不喜欢纸质书", "书店离家太远"), ("书什么时候送到？", "三天后", "当天", "一周后"))),
        )
        scored = [item for item in items if item["phan"] == 6 and not item["la_cau_vi_du"]]
        before = [item for item in items if item["phan"] < 6 or item["phan"] == 6 and item["la_cau_vi_du"]] + scored[:6]
        for offset, (passage, entries) in enumerate(groups):
            children = [reading_choice(*entry, index + j) for j, entry in enumerate(entries, offset * 2)]
            ids = add_question(db, owner, level_id, skill="doc", dang="ngu_lieu", noi_dung=passage, cau_con=children)
            before.extend(exam_item(qid, group_part) for qid in ids)
        return before + [item for item in items if item["phan"] > group_part]

    # HSK 4: 15 câu đọc hiểu ở phần 4, sau đó 7 câu chọn câu để điền vào hai đoạn.
    formats = {qid: kind for qid, kind in db.execute(text("""SELECT q.id,q.dang FROM noi_dung_luyen_thi_cau_hoi i
        JOIN cau_hoi q ON q.id=i.cau_hoi_id WHERE i.bo_de_id=:id"""), {"id": exam["id"]})}
    comprehension = [{**item, "phan": 4} for item in items if item["phan"] in (4, 5)
                     and not item["la_cau_vi_du"] and formats[item["cau_hoi_id"]] == "chon_mot"]
    if len(comprehension) != 15:
        raise ValueError(f"Đề {exam['id']} không có đủ 15 câu đọc hiểu để chuyển phần")
    activities = ("读书交流会", "旧物交换会", "社区音乐会", "摄影展", "书画展", "环保讲座", "周末义卖", "手工体验课", "电影讨论会", "校园招聘会")
    issue = ("噪声", "垃圾分类", "照明", "停车", "饮水", "能源浪费", "道路积水", "交通拥堵", "网络安全", "食品浪费")[index]
    passages = (
        (f"社区准备举办一次{activities[index]}。刚开始，{name}以为只要在微信群里发通知就可以了，{{}}。大家开会讨论之后，决定在门口贴一张海报，{{}}。活动结束时，许多居民主动留下来收拾场地，{{}}。",
         ("但几位老人表示自己平时很少看手机", "让不上网的居民也能看到活动信息", "这让组织活动的志愿者觉得自己的努力很值得")),
        (f"学校请学生调查校园里的{issue}问题。为了让报告更可靠，老师没有要求大家立刻得出结论，{{}}。一个星期后，几个小组把记录放在一起比较，发现问题集中在少数地点，{{}}。他们提出先挑一个地方试行改进办法，{{}}。这个计划虽然还需要时间，{{}}。",
         ("而是让大家先记录每天见到的实际情况", "并不是整个校园都存在同样的问题", "再根据一周后的变化决定是否推广", "但比一开始就到处实施更稳妥")),
    )
    group_part, first_number = 5, 58
    entries = (
        ("学校最初打算怎么做？", ("先观察和记录", "马上更换设备", "让家长自己处理", "请别的学校接手")),
        ("为什么先选择一个地点？", ("便于比较措施实施前后的情况", "其他地点计划停用", "只有那里有老师", "所有地点情况完全一样")),
        ("校方准备什么时候决定是否推广？", ("试行一个月并收集反馈后", "这周公布通知时", "学生开始记录之前", "等到下学年结束再决定")),
    )
    children = []
    for offset, (stem, options) in enumerate(entries):
        position = (index + offset) % len(options)
        rotated = list(options[1:])
        rotated.insert(position, options[0])
        children.append({"dang": "chon_mot", "noi_dung": stem, "phuong_an": choices(rotated, position)})
    group = add_question(db, owner, level_id, skill="doc", dang="ngu_lieu",
                         noi_dung=f"有人向学校反映，校园里的{issue}问题影响了日常学习。校方没有直接更换设备，而是先请学生观察和记录。随后，学校决定只在一个地点试行改进方案，这样可以比较实施前后的情况。一个月后，校方会收集反馈，再决定是否把同样的办法推广到其他地方。",
                         cau_con=children)
    result = [item for item in items if item["phan"] <= 3] + comprehension[:8] + comprehension[-4:]
    result.extend(exam_item(qid, 4) for qid in group)
    for passage, answers in passages:
        numbers = range(first_number, first_number + len(answers))
        options = sorted(answers)
        ids = add_question(db, owner, level_id, skill="doc", dang="ngu_lieu",
                           noi_dung=passage.format(*(f"（{number}）" for number in numbers)),
                           phuong_an=[{"noi_dung": answer} for answer in options],
                           cau_con=[{"dang": "chon_bo_chung", "dap_an_thu_tu": options.index(answer) + 1,
                                     "noi_dung": f"选择第{number}空的句子。"} for number, answer in zip(numbers, answers)])
        result.extend(exam_item(qid, group_part) for qid in ids)
        first_number += len(answers)
    return result + [item for item in items if item["phan"] > 5]


def writing_items(db, exam, level, index, items, images):
    owner, level_id = exam["nguoi_tao_id"], exam["cap_do_id"]
    if level == 1:
        return items
    if level == 2:
        entries = COMPONENT_SETS[index]
        parts = sorted({component for _, component in entries} | {"忄" if index != 8 else "木"})
        ids = add_question(db, owner, level_id, dang="ngu_lieu",
                           noi_dung="根据拼音和词语，选择缺少的部件。",
                           phuong_an=[{"noi_dung": part} for part in parts],
                           cau_con=[{"dang": "chon_bo_chung", "noi_dung": stem,
                                     "dap_an_thu_tu": parts.index(component) + 1} for stem, component in entries])
        return [item for item in items if item["phan"] < 9] + [exam_item(qid, 9) for qid in ids] + [
            item for item in items if item["phan"] == 10
        ]
    if level == 3:
        fill = [{**item, "phan": 7} for item in items if item["phan"] == 8]
        sentences = [exam_item(add_question(
            db, owner, level_id, dang="viet_mo", noi_dung="请用所给的词语写一个完整的句子。",
            tu_bat_buoc=word, diem_toi_da=10, nguong_dat=6,
            tieu_chi_mo_ta="10 điểm. Dùng đúng nghĩa và đúng vị trí của từ đã cho (4 điểm), câu hoàn chỉnh và đúng ngữ pháp (4 điểm), chữ Hán và dấu câu (2 điểm). Chấp nhận mọi câu hợp lý.",
        )[0], 8) for word in HSK3_WORDS[index].split()]
        return [item for item in items if item["phan"] < 7] + fill + sentences
    essay = add_question(
        db, owner, level_id, dang="viet_mo",
        noi_dung=f"请写一篇不少于80字的短文。{HSK4_TOPICS[index]}",
        diem_toi_da=10, nguong_dat=6,
        tieu_chi_mo_ta="10 điểm. Bám sát chủ đề và đủ ý (4 điểm), tổ chức đoạn mạch lạc (2 điểm), dùng từ, ngữ pháp và chữ Hán (4 điểm). Đề yêu cầu ít nhất 80 chữ Hán. Nếu thiếu chữ, cần ghi rõ trong nhận xét và trừ tối đa 2 điểm ở mục nội dung tùy mức độ thiếu.",
    )[0]
    return [item for item in items if item["phan"] < 6] + [
        exam_item(qid, 6) for qid in images[index * 5:index * 5 + 5]
    ] + [exam_item(essay, 7)]


def upgrade(db):
    from app.modules.mock_tests.services.readiness import SOURCE as PREP_SOURCE

    exams = db.execute(text("""SELECT b.*, c.thu_tu AS level FROM noi_dung_luyen_thi b JOIN cap_do c ON c.id=b.cap_do_id
        WHERE b.loai='de_thi' AND b.trang_thai='da_dang' AND c.thu_tu BETWEEN 1 AND 4
          AND COALESCE(b.nguon,'') <> :prep_source
        ORDER BY c.thu_tu, b.ma_goc_id FOR UPDATE"""), {"prep_source": PREP_SOURCE}).mappings().all()
    updated_sources = {SOURCE, "HSK 3.0 · Băng Nghe đồng bộ"}
    if any(exam["nguon"] in updated_sources for exam in exams):
        if all(exam["nguon"] in updated_sources for exam in exams):
            return 0
        raise ValueError("Kho đề đang có cả phiên bản cũ và phiên bản đã cập nhật")
    if any(sum(exam["level"] == level for exam in exams) != 10 for level in MINUTES):
        raise ValueError("Bản dữ liệu này cần đúng 10 đề đã đăng ở mỗi cấp")
    images = [qid for qid, path in db.execute(text("""SELECT q.id, q.tep_hinh FROM cau_hoi q
        JOIN cap_do c ON c.id=q.cap_do_id WHERE c.thu_tu=4 AND q.ky_nang='viet' AND q.dang='viet_mo'
        AND q.trang_thai='da_dang' AND q.dung_thi_thu=1 AND q.tep_hinh IS NOT NULL
        AND q.tu_bat_buoc IS NOT NULL ORDER BY q.id""")) if (UPLOADS_DIR / path).is_file()]
    if len(images) < 50:
        raise ValueError("Kho đề cần 50 câu đặt câu theo hình HSK 4 có tệp hình")

    for idx, exam in enumerate(exams):
        level = exam["level"]
        version = exam_rows.latest_exam_version(db, exam["ma_goc_id"])
        if version != exam["phien_ban"]:
            raise ValueError(f"Đề {exam['id']} có bản nháp mới hơn")
        items = reading_items(db, exam, level, idx % 10, exam_rows.list_items(db, exam["id"]))
        items = writing_items(db, exam, level, idx % 10, items, images)
        if len({item["cau_hoi_id"] for item in items}) != len(items) or sum(not item["la_cau_vi_du"] for item in items) != QUESTION_COUNTS[level]:
            raise ValueError(f"Sai số câu hoặc có câu lặp ở đề {exam['id']}")
        new_id = exam_rows.insert_exam(db, {**exam, "thoi_luong_phut": MINUTES[level], "nguon": SOURCE},
                                       exam["ma_goc_id"], version + 1, exam["nguoi_tao_id"])
        exam_rows.replace_items(db, new_id, items)
        exam_rows.set_exam_status(db, exam["id"], "da_an")
        exam_rows.set_exam_status(db, new_id, "da_dang")
    return len(exams)


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        count = upgrade(session)
    print(f"Đã cập nhật {count} đề Thi thử bằng phiên bản mới.")
