"""Chuẩn hóa Ôn luyện và bài ôn tổng hợp HSK 1–4. Dựng audio trước, đăng nội dung sau."""
import argparse
import asyncio
from hashlib import sha256

import miniaudio
from sqlalchemy import text

from _sim_exam_helper import CACHE_DIR, PCM_RATE, UPLOADS, _cache_file, _synth_one, encode_mp3, parse_dialogue, silence
from cap_nhat_de_thi_thu_hsk30 import SessionLocal, add_question, exam_item, choices
from app.integrations.ai.config import current_ai_config
from app.modules.exam_authoring.repositories import exam_rows
from app.modules.grading import load_set_items
from app.modules.mock_tests.services.readiness import SOURCE, MINUTES
from app.modules.practice_authoring.services import path_service

VERSION = "Luyện thêm dạng câu tương ứng với đề Thi thử HSK 3.0."
COMPONENTS = (
    ("⿰□木（lín，树□）", "木"), ("⿰□寺（shí，□间）", "日"), ("⿰□子（hǎo，很□）", "女"),
    ("⿰□古（gū，□娘）", "女"), ("⿰□白（pāi，□照）", "扌"), ("⿰□也（dì，□方）", "土"),
    ("⿰□尔（nǐ，□好）", "亻"), ("⿰□下（xià，□一跳）", "口"), ("⿰□少（chǎo，□菜）", "火"),
    ("⿰□里（lǐ，道□）", "王"), ("⿰□目（xiāng，互□）", "木"), ("⿰□羊（yáng，太□）", "阝"),
    ("⿰□每（hǎi，大□）", "氵"), ("⿱□元（wán，□成）", "宀"), ("⿰□攵（fàng，□学）", "方"),
    ("⿰□兆（tiào，□舞）", "足"), ("⿰□票（piào，□亮）", "氵"), ("⿰□亡（máng，很□）", "忄"),
)
WORDS = "终于 认真 发现 根据 选择 提高 参加 适合 负责 安排 影响 注意 刚才 需要 了解 愿意 习惯 照顾 决定 迟到 继续 解决 复习 练习 遇到 改变 检查 准时 完成 比较 经过 明白 记得 忘记 热情 祝福".split()
ESSAYS = (
    "介绍你为一次重要活动做的准备，并说说活动的结果。", "写一次你向别人学习新技能的经历，并谈谈你的感受。",
    "介绍一次你独自处理的小问题，并说明你以后会怎么做。", "谈谈你为改善生活习惯做过的努力，以及你取得的变化。",
    "写一次你和同伴分工完成任务的过程，并说说有什么收获。", "谈谈你如何帮助新同学适应环境，并举一个例子。",
    "介绍你参观过的一处地方，说说给你留下印象的细节。", "介绍一次你为家人准备的惊喜，说说你是怎样安排的。",
    "谈谈一次你遇到的误会，以及你用什么方法解决了它。", "介绍一件你想在今年完成的事，说说原因和计划。",
    "写一次你在团队活动中改变主意的经历，并说明原因。", "写一次你解决学习困难的经历，并说说你想给别人什么建议。",
)
FILL = (
    ("我想买一件蓝（lán）色的衣服。", "蓝"), ("请（qǐng）你在门口等我。", "请"), ("这条路很（jìn），走五分钟就到了。", "近"),
    ("她下午要去（yín）行取钱。", "银"), ("我们（yì）起坐地铁回家吧。", "一"), ("昨天我买了两（běn）词典。", "本"),
    ("月（liang）出来了，广场上还有人在跳舞。", "亮"), ("今天有点（lěng），记得带外套。", "冷"), ("这个字怎么（xiě）？", "写"),
)
RUBRIC = "满分10分：内容和任务完成4分，语法和表达4分，字词和标点2分。符合题意的不同答案均可。"
PHOTO_DESCRIPTIONS = {
    "航班": "一架客机。", "哭": "一个小孩在哭，旁边有两位大人。", "整理": "一位女士正在书架前拿书或放书。",
    "联系": "一位坐在车里的女士正在打电话。", "爬山": "一位徒步者背着装有登山装备的大背包。",
    "乒乓球": "一位运动员正在准备打乒乓球。", "省力": "一位女士把一篮衣服放进洗衣机。",
    "商量": "两位医务人员在看文件、交谈。", "阳光": "一位女士打着伞，把手伸到伞外。", "减肥": "一位女士正在跑步锻炼。",
}
PLACES = ("学校", "图书馆", "医院", "商店", "机场", "公园", "书店", "饭店", "体育馆", "银行", "车站", "电影院")
SUBJECTS = ("读书会", "志愿活动", "摄影比赛", "健康讲座", "社区演出", "旧书交换")
MATCHES = (
    ("你想喝什么？", "我想喝水。"), ("现在几点？", "已经九点了。"), ("这本书是谁的？", "是我姐姐的。"),
    ("你怎么回家？", "我坐公共汽车。"), ("外面冷吗？", "今天很暖和。"), ("你为什么没有去？", "因为我昨天生病了。"),
    ("请问你找哪位？", "我想找李老师。"), ("你什么时候到的？", "我是上午到的。"),
    ("这件衣服多少钱？", "一百二十块。"), ("你周末打算做什么？", "我准备去游泳。"),
    ("手机怎么关了？", "手机没电了。"), ("谁借了我的笔？", "是你前面的同学。"),
    ("你们准备在哪里见面？", "在电影院的门口。"), ("为什么要提前买票？", "现场可能已经没有票了。"),
    ("你觉得这次活动怎么样？", "大家分工明确，做得挺顺利。"), ("请问报告什么时候交？", "最晚周五下班之前。"),
    ("你同意他刚才的建议吗？", "先试一试，再根据结果决定吧。"), ("这里的网怎么用？", "密码贴在门口的墙上。"),
)
CLOZE = {
    1: (
        ("我家离学校很（ ）。", "近"), ("她每天（ ）家吃饭。", "回"), ("窗外正在（ ）雨。", "下"),
        ("这条裙子是红（ ）的。", "色"), ("你想（ ）杯茶吗？", "喝"), ("请给我（ ）张票。", "两"),
        ("那（ ）书是我买的。", "本"), ("你会（ ）汉字吗？", "写"), ("我在学校（ ）老师。", "等"),
        ("我爸爸的生日是五月（ ）号。", "三"), ("今天我（ ）在家休息。", "想"), ("桌子上（ ）一个杯子。", "有"),
    ),
    2: (
        ("他走得太（ ），我追不上。", "快"), ("这道数学题很（ ），我不会做。", "难"), ("请（ ）窗户，外面很冷。", "关"),
        ("下星期有考试，我得好好（ ）。", "复习"), ("他生病了，今天没去（ ）。", "上班"), ("吃饭前先（ ）手。", "洗"),
        ("（ ）我住得远，所以每天六点起床。", "因为"), ("这件衣服太大了，我想（ ）一件。", "换"), ("我来（ ）你认识几位新同学。", "介绍"),
        ("她（ ）没进教室，还在走廊里。", "还"), ("这条路上没有商店，你可以先（ ）一点水。", "买"), ("弟弟把篮球（ ）在门后面了。", "放"),
    ),
    3: (
        ("这张照片很珍贵，我会好好（ ）。", "保存"), ("请先（ ）设备，再开始录音。", "检查"), ("解释了两次，大家终于（ ）了这个规定。", "明白"),
        ("时间比较紧，我们得重新（ ）工作。", "安排"), ("他已经（ ）了申请，还在等消息。", "提交"), ("那本书我下周一定（ ）给你。", "还"),
        ("他总是认真复习，成绩有了明显的（ ）。", "提高"), ("如果你不舒服，就先（ ）一下。", "休息"), ("我们要（ ）现有的材料把桌子修好。", "利用"),
        ("为了准备比赛，他们坚持每天（ ）。", "练习"), ("这家店只（ ）现金。", "接受"), ("我们（ ）了半小时才找到钥匙。", "花"),
    ),
    4: (
        ("出发之前，请（ ）每位队员都收到了通知。", "确认"), ("有了新的证据，我们应该（ ）原来的判断。", "调整"), ("他努力学习汉语的主要（ ）是成为翻译。", "目的"),
        ("报告引用了不同地区的数据，结论比较（ ）。", "可靠"), ("请把意见整理成清单，便于我们逐条（ ）。", "处理"), ("这个方案还需要在实际工作中反复（ ）。", "检验"),
        ("他们都尽了力，比赛的（ ）仍然让人遗憾。", "结果"), ("会议结束以后，主持人把各组建议（ ）成一份文件。", "汇总"), ("尽管事情很急，他仍然保持（ ）。", "冷静"),
        ("这个活动的对象是青少年，地点应当（ ）他们出行。", "方便"), ("如果忽视安全，可能会（ ）新的问题。", "造成"), ("有些现象看似相似，产生的（ ）却完全不同。", "原因"),
    ),
}


def group(prompt, bank, children, **fields):
    return dict(dang="ngu_lieu", noi_dung=prompt, phuong_an=[dict(noi_dung=v) if isinstance(v, str) else v for v in bank],
                cau_con=children, **fields)


def component_group(entries):
    bank = sorted({part for _, part in entries} | {"钅", "讠", "艹"})
    children = [dict(dang="chon_bo_chung", noi_dung=stem, dap_an_thu_tu=bank.index(part) + 1) for stem, part in entries]
    return group("根据拼音和词语，选择缺少的部件。", bank, children)


def fill(index):
    stem, answer = FILL[index % len(FILL)]
    return dict(dang="dien_chu", noi_dung=stem.replace(answer, "", 1), dap_an_chap_nhan=[answer])


def writing_open(word, image=None):
    description = PHOTO_DESCRIPTIONS[word] if image else None
    required = "雨伞" if image and word == "阳光" else word
    return dict(dang="viet_mo", noi_dung="看图，用所给的词语写一个完整的句子。" if image else "用所给的词语写一个完整的句子。",
                tu_bat_buoc=required, tep_hinh=image, mo_ta_hinh=description, diem_toi_da=10, nguong_dat=6, tieu_chi_mo_ta=RUBRIC)


def essay(index):
    return dict(dang="viet_mo", noi_dung="请写一篇不少于80字的短文。" + ESSAYS[index], diem_toi_da=10, nguong_dat=6,
                tieu_chi_mo_ta="满分10分：完成题目与不少于80字4分，结构衔接2分，词汇语法3分，字词标点1分。")


def lessons(db, skill, level):
    return db.execute(text("""SELECT DISTINCT b.*, t.vi_tri AS theme_pos, c.id AS level_id,
        COALESCE(b.nguoi_tao_id,t.nguoi_tao_id,(SELECT e.nguoi_tao_id FROM noi_dung_luyen_thi e
          WHERE e.loai='de_thi' AND e.cap_do_id=c.id AND e.trang_thai='da_dang' AND e.nguoi_tao_id IS NOT NULL
          ORDER BY e.id LIMIT 1)) AS content_owner
        FROM noi_dung_luyen_thi t JOIN cap_do c ON c.id=t.cap_do_id JOIN noi_dung_luyen_thi b ON b.chu_de_id=t.ma_goc_id
        WHERE t.loai='chu_de' AND t.trang_thai='da_dang' AND b.trang_thai='da_dang'
          AND b.loai IN ('bai','cuoi_chu_de') AND t.ky_nang=:s AND c.thu_tu=:l
        ORDER BY theme_pos,b.vi_tri,b.id"""), {"s": skill, "l": level}).mappings().all()


def install_questions(db, lesson, skill, specs, practice=True):
    ids = []
    for spec in specs:
        ids.extend(add_question(db, lesson["content_owner"], lesson["level_id"], skill=skill,
                                dung_on_luyen=practice, dung_thi_thu=not practice, **spec))
    return ids


def revise_lesson(db, lesson, skill, specs, replace_kinds=()):
    if (lesson["muc_tieu"] or "").endswith(VERSION):
        return
    if path_service._latest(db, lesson["ma_goc_id"]) != lesson["phien_ban"]:
        raise ValueError(f"Bài {lesson['id']} có bản nháp mới hơn")
    ids = install_questions(db, lesson, skill, specs)
    items, questions, _ = load_set_items(db, lesson["id"], resolve=True)
    remove = {item["cau_hoi_id"] for item in [it for it in items if questions[it["cau_hoi_id"]]["dang"] in replace_kinds][-len(ids):]}
    kept = [item for item in items if item["cau_hoi_id"] not in remove]
    updated = {**lesson, "muc_tieu": f"{(lesson['muc_tieu'] or '').strip()}\n{VERSION}".strip()}
    new_id = path_service._insert(db, updated, lesson["ma_goc_id"], lesson["phien_ban"] + 1, lesson["content_owner"])
    contents = kept + [exam_item(qid, None) for qid in ids]
    if len(contents) < path_service.LESSON_MIN[lesson["loai"]]:
        raise ValueError("Bài không đủ câu")
    exam_rows.replace_items(db, new_id, contents)
    path_service._publish(db, {"id": new_id, "ma_goc_id": lesson["ma_goc_id"]})


def writing_photos(db):
    return [(row.tep_hinh, row.tu_bat_buoc) for row in db.execute(text("""SELECT q.tep_hinh,q.tu_bat_buoc FROM cau_hoi q
        JOIN cap_do c ON c.id=q.cap_do_id WHERE c.thu_tu=4 AND q.ky_nang='viet' AND q.dang='viet_mo'
        AND q.tep_hinh IS NOT NULL AND q.tu_bat_buoc IS NOT NULL AND q.trang_thai='da_dang'
        AND q.nguon_noi_dung IS NULL AND NOT EXISTS (
          SELECT 1 FROM noi_dung_luyen_thi_cau_hoi i JOIN noi_dung_luyen_thi b ON b.id=i.bo_de_id
          WHERE i.cau_hoi_id=q.id AND b.loai='de_thi' AND b.trang_thai='da_dang')
        ORDER BY q.id DESC LIMIT 10""")).all() if (UPLOADS / row.tep_hinh).is_file()]


def upgrade_writing(db):
    photos = writing_photos(db)
    if len(photos) < 10:
        raise ValueError("Thiếu 10 ảnh đặt câu HSK 4")
    for index, lesson in enumerate(lessons(db, "viet", 4)):
        slot = lesson["vi_tri"]
        if slot not in (2, 4, 5):
            continue
        img, word = photos[(index // 5 * 3 + (2, 4, 5).index(slot)) % 8]
        specs = [writing_open(word, img)]
        if slot >= 4:
            specs.append(essay(index // 5 * 2 + (slot - 4)))
        revise_lesson(db, lesson, "viet", specs, ("sap_xep",))
    for index, lesson in enumerate(lessons(db, "viet", 3)):
        if lesson["vi_tri"] in (2, 4, 5):
            words = WORDS[index:index + (2 if lesson["vi_tri"] == 5 else 1)]
            revise_lesson(db, lesson, "viet", [writing_open(w) for w in words], ("sap_xep",))
    for index, lesson in enumerate(lessons(db, "viet", 2)):
        if lesson["vi_tri"] not in (2, 4, 5):
            continue
        pairs = [COMPONENTS[(index * 2 + n) % len(COMPONENTS)] for n in range(2)]
        revise_lesson(db, lesson, "viet", [component_group(pairs), fill(index)], ("sap_xep",))
    for lesson in lessons(db, "viet", 1):
        exam_rows.set_exam_status(db, lesson["id"], "da_an")
    db.execute(text("""UPDATE noi_dung_luyen_thi t JOIN cap_do c ON c.id=t.cap_do_id SET t.trang_thai='da_an'
        WHERE t.loai='chu_de' AND t.ky_nang='viet' AND c.thu_tu=1 AND t.trang_thai='da_dang'"""))


def photo_pairs(db, level):
    rows = db.execute(text("""SELECT DISTINCT q.id,q.tep_hinh,q.loi_nghe FROM cau_hoi q
        JOIN cap_do c ON c.id=q.cap_do_id JOIN lua_chon_va_dap_an a ON a.cau_hoi_id=q.id
        WHERE c.thu_tu=:level AND q.ky_nang='nghe' AND q.dang='dung_sai' AND q.tep_hinh IS NOT NULL
          AND q.trang_thai='da_dang' AND q.dung_thi_thu=1 AND a.la_dap_an_dung=1 AND a.thu_tu=1
        ORDER BY q.id"""), {"level": level}).all()
    pictures, captions = set(), set()
    pairs = []
    for row in rows:
        if not row.loi_nghe or not (UPLOADS / row.tep_hinh).is_file():
            continue
        script = row.loi_nghe.split("★", 1)[0].strip()
        normalized = "".join(script.split()).strip("。！？")
        if row.tep_hinh in pictures or normalized in captions or any(mark in script for mark in ("\n", "：")):
            continue
        pictures.add(row.tep_hinh)
        captions.add(normalized)
        pairs.append((row.tep_hinh, script))
    return pairs


def matching(prompt, pairs, seed, field="noi_dung", images=False, extra=()):
    shuffled = list(pairs[1:] + pairs[:1]) if seed % 2 else list(reversed(pairs))
    bank = [dict(tep_hinh=answer) if images else answer for answer, _ in shuffled]
    children = [dict(dang="chon_bo_chung", dap_an_thu_tu=shuffled.index(pair) + 1, **{field: pair[1]}) for pair in pairs]
    return group(prompt, bank + list(extra), children)


def choice(stem, correct, distractors, seed, *, listening=False, images=False):
    opts = list(distractors)
    position = seed % (len(opts) + 1)
    opts.insert(position, correct)
    if images:
        options = [dict(tep_hinh=v, la_dap_an_dung=i == position) for i, v in enumerate(opts)]
    else:
        options = choices(opts, position)
    item = dict(dang="chon_mot", phuong_an=options)
    item["loi_nghe" if listening else "noi_dung"] = stem
    return item


def listen_block(level, variant, pictures):
    practice = variant < 2
    offset = variant * (4 if level <= 2 else 3)
    if level <= 2:
        pairs = pictures[offset:offset + 4]
        if len(pairs) != 4:
            raise ValueError(f"Thiếu ảnh nghe HSK {level}")
        pic, line = pairs[0]
        first = choice(line, pic, [p for p, _ in pairs[1:3]], variant, listening=True, images=True)
        block = [first, matching("听录音，选择相应的图片。", pairs[1:], variant, "loi_nghe", images=True)]
        if not practice:
            numbers = ("八点", "九点", "十点", "十一点")
            place = PLACES[variant]
            script = f"女：我们什么时候去{place}？\n男：{numbers[variant]}。问：他们几点去{place}？"
            block.append(choice(script, numbers[variant], numbers[:2], variant, listening=True))
        return block
    subject = SUBJECTS[(variant + 1) % len(SUBJECTS)]
    places = (PLACES[variant], PLACES[(variant + 2) % len(PLACES)], PLACES[(variant + 4) % len(PLACES)])
    if level == 3:
        pairs = [(pic, f"女：你听，老师在说什么？\n男：{line}") for pic, line in pictures[offset:offset + 3]]
        if len(pairs) != 3:
            raise ValueError("Thiếu ảnh Nghe HSK 3")
        trip = f"女：今天的活动改地方了吗？\n男：是的，我们下午去{places[0]}集合。\n问：他们去哪儿集合？"
        time_slot = ("星期六上午", "星期日下午", "星期一晚上", "星期三上午")[variant]
        note = (f"我们原来计划在周五举行{subject}。大家周五要考试，所以活动改到了{time_slot}。"
                "老师提醒大家提前十分钟到，别忘了带上学生证。\n问：活动改到什么时候？")
        return [matching("听录音，选择相应的图片。", pairs, variant, "loi_nghe", images=True),
                choice(note, time_slot, ("星期五下午", "星期二中午"), variant, listening=True),
                choice(trip, places[0], places[1:], variant, listening=True)]
    passage = (f"学校本来打算在周日下午举办{subject}。天气预报说当天下午会下大雨，负责人决定上午在室内举行。"
               "参加的人需要提前一天报名。报名成功后，学校会发一条确认信息，告诉大家该从哪个入口进去。"
               "如果参加不了，请早点联系负责人，把名额留给其他同学。")
    q1 = choice("问：活动为什么改时间？", "下午可能有大雨", ("参加的人太少", "负责人要出差", "上午有考试"), variant, listening=True)
    q2 = choice("问：报名成功以后会发生什么？", "收到确认信息", ("可以选座位", "需要重新报名", "会拿到纸质门票"), variant + 1, listening=True)
    if variant == 2:
        passage = ("图书馆本月要举办一个旧书交换活动。因为一楼正在维修，活动会在三楼的会议室举行。"
                   "请每人带一本自己愿意交换的书。页数没有限制，但是书不能缺页，也不能有明显破损。"
                   "为了让大家有足够的时间挑选，交换开始后，图书馆会把结束时间延长半个小时。")
        q1 = choice("问：活动为什么安排在三楼？", "一楼正在维修", ("三楼有电脑", "需要检查每个人的书", "读者要求延长时间"), variant, listening=True)
        q2 = choice("问：参加者带来的书有什么要求？", "不能缺页或明显破损", ("只能是新书", "必须是小说", "必须有三百页"), variant + 1, listening=True)
    elif variant == 3:
        passage = ("本周的社区摄影比赛原定在公园举行。工作人员发现公园入口附近的路正在施工，"
                   "于是把集合地点换到了地铁站旁边的广场。已经报名的人不用再次报名，但要在比赛开始前领取号码。"
                   "不能按时到的参赛者，可以提前打电话和工作人员约定领取时间。")
        q1 = choice("问：参加者现在应该在哪里集合？", "地铁站旁的广场", ("公园入口", "社区办公室", "图书馆门口"), variant, listening=True)
        q2 = choice("问：已经报名的人比赛前还需要做什么？", "领取号码", ("再次报名", "交一份照片说明", "预约摄影设备"), variant + 1, listening=True)
    block = [group(None, [], [q1, q2], loi_nghe=passage)]
    if not practice:
        dialogue = (f"女：明天的{subject}材料都准备好了吗？\n男：大部分好了，只缺两张活动照片。"
                    "\n女：那我下午拍完就发给你。\n问：他们还缺什么？")
        note = (f"我第一次参加{subject}时，原以为把自己的工作做好就够了。后来才发现，如果大家不及时交流，"
                "即使每个人的任务都完成了，活动还是可能出问题。从那以后，我每天都会花几分钟了解团队的进展。"
                "\n问：说话人后来养成了什么习惯？")
        block = [choice(dialogue, "活动照片", ("当天的名单", "书面计划", "活动地点"), variant, listening=True), *block,
                 choice(note, "了解团队进展", ("每天写日记", "提前离开现场", "每天安排新活动"), variant + 1, listening=True)]
    return block


def read_block(level, variant, pictures):
    match_offset = variant * 3 if level <= 2 else min(variant * 3 + 6, 15)
    pairs = [(answer, stem) for stem, answer in MATCHES[match_offset:match_offset + 3]]
    block = []
    if level <= 2:
        pairs_image = pictures[variant * 3:variant * 3 + 3]
        block.append(matching("看图，选择和句子相符的图片。", pairs_image, variant, images=True))
    if level <= 3:
        block.append(matching("选择合适的答句。", pairs, variant))
    offset = variant * 3
    cloze = [(answer, stem) for stem, answer in CLOZE[level][offset:offset + 3]]
    block.append(matching("选择合适的词填空。", cloze, variant + 1))
    place = PLACES[(variant + level * 2) % len(PLACES)]
    if level <= 2:
        other = [p for p in PLACES if p != place][:2]
        day = ("星期一", "星期二", "星期三", "星期四")[variant]
        stem = (f"小王今天要在家学习。他打算{day}和妹妹一起去{place}。"
                f"\n他们{day}要去哪儿？")
        block.append(choice(stem, place, other, variant))
    elif level == 3:
        subject = SUBJECTS[(variant + 2) % len(SUBJECTS)]
        passage = (f"小林原来想一个人准备{subject}，可是只剩三天，事情做不完。"
                   "同学建议把工作分成几部分，每个人负责一部分。小林同意了。他们在周三以前完成了准备工作。")
        block.append(group(passage, [], [
            choice("小林开始时遇到什么问题？", "时间不够", ("没有同学帮忙", "找不到活动地点"), variant),
            choice("他们后来是怎么解决的？", "大家分工合作", ("把活动推迟", "请老师代替"), variant + 1),
        ]))
    else:
        subject = SUBJECTS[(variant + 3) % len(SUBJECTS)]
        passage = (f"第一次组织{subject}时，社团只通过手机发布通知。一些居民平时很少看手机，"
                   "到了活动当天才听说。第二次，社团在小区门口贴了通知，还请志愿者向居民解释报名方法。"
                   "虽然比以前多花了一些时间，参加的人却更多。负责人发现，通知发出以后，还要确认目标人群真的看到了。")
        block.append(group(passage, [], [
            choice("第一次为什么有居民错过消息？", "他们很少看手机", ("报名时间太长", "不能线下参加", "志愿者说错了地点"), variant),
            choice("负责人主要明白了什么？", "应确认通知传达到目标人群", ("只能用手机通知", "通知写得越长越好", "不需要改进报名方式"), variant + 1),
        ]))
        block.append(matching(f"选择合适的句子填入短文。\n学校举办{subject}时，学生先讨论遇到的问题，（一）。"
                              "试行一周后，大家再记录出现的变化，（二）。最终老师根据这些结果修改了计划。",
                              [("然后挑出最需要解决的问题", "（一）"), ("并把结果交给负责老师", "（二）")],
                              variant, extra=("所有活动都已经结束了",)))
    return block


def prep_writing(level, variant, photos):
    if level == 2:
        entries = (
            (("⿰□交（xiào，学□）", "木"), ("⿰□兆（tiào，□高）", "足")),
            (("⿰□果（kè，上□）", "讠"), ("⿰□不（huài，□了）", "土")),
        )[variant]
        fills = (
            (("请给我一（zhāng）白纸。", "张"), ("弟弟很（gāo），已经一米八了。", "高")),
            (("今天有（fēng），别忘了关窗。", "风"), ("你家附近有（chāo）市吗？", "超")),
        )[variant]
        return [component_group(entries), *[dict(dang="dien_chu", noi_dung=stem, dap_an_chap_nhan=[answer]) for stem, answer in fills]]
    if level == 3:
        fills = (
            (("我把护（zhào）放在书包里了。", "照"), ("天气不太好，航班可（néng）晚一点儿。", "能")),
            (("这次比赛的（jié）果已经出来了。", "结"), ("他的声音听起来很熟（xī）。", "悉")),
        )[variant]
        words = (("提醒", "缺少"), ("主动", "耐心"))[variant]
        return [*[dict(dang="dien_chu", noi_dung=stem, dap_an_chap_nhan=[answer]) for stem, answer in fills],
                *[writing_open(word) for word in words]]
    image, word = photos[8 + variant]
    return [writing_open(word, image), essay(10 + variant)]


def plans(db):
    pics = {level: photo_pairs(db, level) for level in (1, 2)}
    plan = {}
    for level in MINUTES:
        for variant in range(4):
            assets = pics.get(level, pics[2])
            plan[level, variant] = {
                "nghe": listen_block(level, variant, assets),
                "doc": read_block(level, variant, assets[-12:]),
            }
    return plan


def listening_items(specs):
    for spec in specs:
        for item in spec.get("cau_con", [spec]):
            yield spec.get("loi_nghe", "") if item is not spec else "", item


def audio_path(kind, level, script):
    key = sha256(f"{kind}|{level}|{script}".encode()).hexdigest()[:22]
    return f"audio/on_luyen_hsk30/{level}-{key}.mp3"


def reading_turns(script):
    return parse_dialogue(script.replace("。问：", "。\n问："), 1)


def tape_path(level, variant, specs):
    return audio_path(f"readiness-{variant}", level, repr(specs))


def audio_jobs(curriculum):
    jobs = {}
    for (level, variant), blocks in curriculum.items():
        specs = blocks["nghe"]
        turns_for_tape = []
        number = 0
        for spec in specs:
            previous_parent = ""
            for parent, item in listening_items([spec]):
                script = item["loi_nghe"]
                number += 1
                if variant < 2:
                    full_script = f"{parent}\n{script}" if parent else script
                    relative = audio_path("practice", level, full_script)
                    jobs[relative] = (level, reading_turns(full_script), 0)
                    continue
                repeated = reading_turns(script)
                if parent and parent != previous_parent:
                    turns_for_tape.extend(reading_turns(parent))
                turns_for_tape.append(("hoi", f"第{number}题。", 0.8))
                turns_for_tape.extend(repeated)
                if level < 4:
                    role, line, _ = repeated[0]
                    turns_for_tape.extend([(role, line, 1.4), *repeated[1:]])
                turns_for_tape.append(("pause", "", 12))
                previous_parent = parent
        if variant >= 2:
            jobs[tape_path(level, variant, specs)] = (level, turns_for_tape, MINUTES[level]["nghe"] * 60)
    return jobs


def render_audio(curriculum):
    jobs = audio_jobs(curriculum)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    config = current_ai_config()
    segments = {(role, level <= 2, line) for level, turns, _ in jobs.values() for role, line, _ in turns if line}

    async def synthesize():
        semaphore = asyncio.Semaphore(4)
        tasks = [_synth_one(semaphore, config, role, slow, line) for role, slow, line in sorted(segments)]
        for i, task in enumerate(asyncio.as_completed(tasks), 1):
            await task
            if i % 25 == 0 or i == len(tasks):
                print(f"Tạo giọng đọc {i}/{len(tasks)}", flush=True)

    asyncio.run(synthesize())
    for relative, (level, turns, seconds) in jobs.items():
        target = UPLOADS / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        clips = []
        for role, line, pause in turns:
            clips.append(silence(pause) + (_cache_file(role, level <= 2, line).read_bytes() if line else b""))
        if seconds:
            budget = seconds * PCM_RATE * 2
            space = budget - sum(map(len, clips))
            if space < 0:
                raise ValueError(f"Băng Nghe HSK {level} vượt thời lượng.")
            available = max(0, space - 30 * PCM_RATE * 2)
            count = sum(role == "pause" for role, _, _ in turns)
            extra_seconds = available // (count * PCM_RATE * 2)
            for index, (role, _, _) in enumerate(turns):
                if role == "pause":
                    clips[index] += silence(extra_seconds)
            clips.append(bytes(budget - sum(map(len, clips))))
        media = encode_mp3(b"".join(clips))
        duration = miniaudio.mp3_get_info(media).duration
        if not duration or (seconds and abs(duration - seconds) > 0.3):
            raise ValueError(f"Băng {relative} sai thời lượng.")
        target.write_bytes(media)
    print(f"Đã tạo và kiểm tra {len(jobs)} tệp Nghe.")


def upgrade_listening_reading(db, curriculum):
    for level in MINUTES:
        for skill in ("nghe", "doc"):
            active = lessons(db, skill, level)
            regular = next(lesson for lesson in active if lesson["vi_tri"] == 4)
            final = next(lesson for lesson in active if lesson["vi_tri"] == 5)
            for variant, lesson in enumerate((regular, final)):
                specs = curriculum[level, variant][skill]
                if skill == "nghe":
                    for parent, item in listening_items(specs):
                        script = item["loi_nghe"]
                        full_script = f"{parent}\n{script}" if parent else script
                        item["tep_audio"] = audio_path("practice", level, full_script)
                if lesson["loai"] == "bai" and skill == "doc":
                    specs = specs[:1]
                revise_lesson(db, lesson, skill, specs, ("chon_mot", "dung_sai"))


def publish_readiness(db, curriculum):
    photos = writing_photos(db)
    for level, timings in MINUTES.items():
        owner = db.execute(text("""SELECT c.id AS level_id,b.nguoi_tao_id AS content_owner FROM noi_dung_luyen_thi b
            JOIN cap_do c ON c.id=b.cap_do_id WHERE b.loai='de_thi' AND b.trang_thai='da_dang'
            AND b.nguoi_tao_id IS NOT NULL AND c.thu_tu=:c ORDER BY b.id LIMIT 1"""), {"c": level}).mappings().one()
        for variant in (2, 3):
            code = f"ON-TONG-HSK{level}-{variant - 1}"
            if db.execute(text("SELECT 1 FROM noi_dung_luyen_thi WHERE ma_de=:m"), {"m": code}).scalar():
                continue
            blocks = curriculum[level, variant]
            tape = tape_path(level, variant, blocks["nghe"])
            items = []
            part = 0
            for skill in timings:
                specs = prep_writing(level, variant - 2, photos) if skill == "viet" else blocks[skill]
                for spec in specs:
                    part += 1
                    ids = install_questions(db, owner, skill, [spec], practice=False)
                    items.extend(exam_item(qid, part) for qid in ids)
            info = {"cap_do_id": owner["level_id"], "ma_de": code, "ten": f"Ôn tổng hợp HSK {level}",
                    "nguon": SOURCE, "thoi_luong_phut": sum(timings.values()), "tep_audio_chung": tape}
            eid = exam_rows.insert_exam(db, info, None, 1, owner["content_owner"])
            exam_rows.replace_items(db, eid, items)
            exam_rows.set_exam_status(db, eid, "da_dang")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "render", "publish"))
    action = parser.parse_args().action
    with SessionLocal() as db:
        curriculum = plans(db)
    if action == "render":
        render_audio(curriculum)
        return
    if action == "publish":
        missing = [path for path in audio_jobs(curriculum) if not (UPLOADS / path).is_file()]
        if missing:
            raise ValueError(f"Thiếu {len(missing)} tệp Nghe, cần dựng trước khi đăng.")
    with SessionLocal() as db:
        upgrade_writing(db)
        upgrade_listening_reading(db, curriculum)
        publish_readiness(db, curriculum)
        if action == "publish":
            db.commit()
        else:
            db.rollback()
    print("Đã kiểm tra nội dung." if action == "check" else "Đã đăng nội dung Ôn luyện và 8 bài ôn tổng hợp.")


if __name__ == "__main__":
    main()
