"""Soạn và tạo băng Nghe HSK 3.0, rồi đăng phiên bản đề mới trong một giao dịch."""
import argparse
import asyncio
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import groupby
import json

import miniaudio
from sqlalchemy import text

from cap_nhat_de_thi_thu_hsk30 import MINUTES, SessionLocal, add_question
from _sim_exam_helper import CACHE_DIR, PCM_RATE, UPLOADS, ZH_NUM, _cache_file, _synth_one, encode_mp3, parse_dialogue
from app.integrations.ai.config import current_ai_config
from app.modules.exam_authoring.repositories import exam_rows
from app.modules.grading import load_set_items
from app.modules.mock_tests.services.readiness import SOURCE as PREP_SOURCE


SOURCE = "HSK 3.0 · Băng Nghe đồng bộ"
PARTS = {1: (5, 5, 5, 5), 2: (5, 10, 10), 3: (10, 10, 10), 4: (14, 18)}
LISTEN_MINUTES = {1: 12, 2: 17, 3: 23, 4: 20}
TRANSFER_MINUTES = {1: 3, 2: 3, 3: 5, 4: 5}
REPEATS = {1: 2, 2: 2, 3: 2, 4: 1}
MANIFEST = CACHE_DIR / "hsk30-listening-v1.json"


@dataclass(frozen=True)
class Item:
    part: int
    script: str
    qid: int | None = None
    passage_id: int | None = None
    passage: str = ""
    options: tuple[str, ...] = ()
    correct: int = 0
    images: bool = False


def picture_choices(part, script, answer, alternatives, seed):
    position = seed % 3
    options = list(alternatives)
    options.insert(position, answer)
    return Item(part, script, options=tuple(options), correct=position, images=True)


def text_choices(part, script, answer, wrong_a, wrong_b, seed):
    position = seed % 3
    options = [wrong_a, wrong_b]
    options.insert(position, answer)
    return Item(part, script, options=tuple(options), correct=position)


def basic_cues(index):
    places = ("学校", "医院", "商店", "书店", "银行", "车站", "饭店", "公园", "电影院", "家")
    foods = ("苹果", "西瓜", "面条", "米饭", "包子", "鸡蛋", "鱼", "饺子", "面包", "香蕉")
    actions = ("看书", "喝水", "写字", "睡觉", "跑步", "唱歌", "学习", "做饭", "看电视", "打电话")
    entries = (
        (f"我下午去{places[index]}。", "他下午去哪儿？", places),
        (f"我今天早上吃了{foods[index]}。", "他早上吃了什么？", foods),
        (f"弟弟在房间里{actions[index]}。", "弟弟在做什么？", actions),
        (f"我买了{index + 3}本书。", "他买了几本书？", tuple(f"{n}本" for n in range(3, 13))),
        (f"我和姐姐{index + 2}点见面。", "他们几点见面？", tuple(f"{n}点" for n in range(2, 12))),
    )
    return [text_choices(2, f"{line}\n问：{question}", words[index], words[(index + 2) % 10], words[(index + 4) % 10], index + offset)
            for offset, (line, question, words) in enumerate(entries)]


def level3_monologues(index):
    trades = ("修汽车", "卖水果", "教汉语", "做蛋糕", "修电脑", "送快递", "卖衣服", "拍照片", "照顾老人", "画画")
    venues = ("体育馆", "火车站", "电影院", "博物馆", "图书馆", "机场", "银行", "动物园", "公园", "饭店")
    hobbies = ("游泳", "踢足球", "拍照", "打篮球", "照顾小动物", "拉小提琴", "写故事", "看电影", "画画", "学跳舞")
    reasons = ("下雨", "车坏了", "身体不舒服", "临时有会议", "忘记带钥匙", "要照顾孩子", "收到改期通知", "找不到车票", "路上堵车", "电脑出了问题")
    people = ("老师", "邻居", "同事", "哥哥", "妹妹", "朋友", "司机", "姐姐", "同学", "经理")
    days = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日", "昨天", "今天", "明天")
    objects = ("手表", "书包", "手机", "词典", "眼镜", "帽子", "雨伞", "相机", "钱包", "外套")
    topics = ("学习方法", "健康饮食", "外地旅游", "交通安全", "节约用水", "野生动物", "社区活动", "手机使用", "毕业求职", "城市历史")
    entries = (
        (f"我叔叔以前在工厂工作，今年搬到小区附近。现在他每天{trades[index]}，下班后还有时间跟家人吃晚饭。", "他叔叔现在做什么工作？", trades),
        (f"大家明天不用来学校集合。请带上水和午饭，八点半到{venues[index]}门口，我会在那里等你们。", "大家明天去哪儿集合？", venues),
        (f"小时候我不知道自己喜欢什么。搬家以后，朋友带我去{hobbies[index]}。现在我每个星期都要抽时间去，不去还觉得少了点什么。", "说话人现在喜欢做什么？", hobbies),
        (f"她原来想下班后就去见朋友，后来因为{reasons[index]}，只好把见面时间改到下周。她刚给朋友发了消息。", "她为什么改了见面时间？", reasons),
        (f"昨天我找了半天，终于在{people[index]}那儿找到了我的钥匙。原来我前天去找他的时候，把钥匙放在桌子上了。", "说话人在谁那儿找到钥匙？", people),
        (f"老师发来的通知上写得很清楚，活动在{days[index]}开始。大家请提前十分钟到，有问题可以打电话问老师。", "活动什么时候开始？", days),
        (f"姐姐生日快到了。她上个月正好丢了{objects[index]}，所以我打算买一个新的送给她。礼物明天应该就能送到。", "他打算给姐姐买什么？", objects),
        (f"我最近读了一本主要讲{topics[index]}的书。它不太长，里面有不少有意思的例子，读完以后我想推荐给朋友。", "这本书主要讲什么？", topics),
        (f"火车晚了{index + 2}分钟，车站里的人都在等。广播说车马上就到，请大家把票提前拿出来。", "火车晚了几分钟？", tuple(f"{n}分钟" for n in range(2, 12))),
        (f"{venues[index]}附近新开了一家小店。我们进去买了两杯热茶，休息了一会儿，又继续往前走。", "这家小店在哪儿附近？", venues),
    )
    return [text_choices(3, f"{line}\n问：{question}", words[index], words[(index + 3) % 10], words[(index + 7) % 10], index + offset)
            for offset, (line, question, words) in enumerate(entries)]


def original(item, questions, part=None):
    question = questions[item["cau_hoi_id"]]
    parent_id = question["cau_cha_id"]
    passage = questions[parent_id]["loi_nghe"] or "" if parent_id else ""
    return Item(part or item["phan"], question["loi_nghe"] or "", question["id"], parent_id, passage)


def select_exams(db):
    return db.execute(text("""SELECT b.*, c.thu_tu AS level FROM noi_dung_luyen_thi b JOIN cap_do c ON c.id=b.cap_do_id
        WHERE b.loai='de_thi' AND b.trang_thai='da_dang' AND c.thu_tu BETWEEN 1 AND 4
          AND COALESCE(b.nguon,'') <> :prep_source
        ORDER BY c.thu_tu,b.ma_goc_id"""), {"prep_source": PREP_SOURCE}).mappings().all()


def sources(db):
    photos = db.execute(text("""SELECT DISTINCT q.id,q.tep_hinh,q.loi_nghe FROM cau_hoi q
        JOIN cap_do c ON c.id=q.cap_do_id JOIN lua_chon_va_dap_an a ON a.cau_hoi_id=q.id
        WHERE c.thu_tu=2 AND q.ky_nang='nghe' AND q.dang='dung_sai' AND q.tep_hinh IS NOT NULL
        AND q.trang_thai='da_dang' AND q.dung_thi_thu=1 AND a.la_dap_an_dung=1 AND a.thu_tu=1 ORDER BY q.id""")).all()
    photos = [(image, script) for _, image, script in photos if script and (UPLOADS / image).is_file()]
    unused_banks = db.execute(text("""SELECT p.id,q.id,q.loi_nghe FROM cau_hoi p JOIN cau_hoi q ON q.cau_cha_id=p.id
        JOIN cap_do c ON c.id=p.cap_do_id WHERE c.thu_tu=2 AND p.ky_nang='nghe' AND p.dung_thi_thu=1
        AND p.trang_thai='da_dang' AND q.trang_thai='da_dang' AND NOT EXISTS (
            SELECT 1 FROM noi_dung_luyen_thi_cau_hoi i JOIN noi_dung_luyen_thi b ON b.id=i.bo_de_id WHERE i.cau_hoi_id=q.id AND b.trang_thai='da_dang'
        ) ORDER BY p.id,q.id""")).all()
    banks = [list(rows) for _, rows in groupby(unused_banks, key=lambda row: row[0])]
    banks = [rows for rows in banks if len(rows) == 5]
    extra = db.execute(text("""SELECT q.id,q.loi_nghe FROM cau_hoi q JOIN cap_do c ON c.id=q.cap_do_id
        WHERE c.thu_tu=4 AND q.ky_nang='nghe' AND q.dang='chon_mot' AND q.dung_thi_thu=1
        AND q.trang_thai='da_dang' AND q.loi_nghe REGEXP '问[：:]'
        AND (SELECT COUNT(*) FROM lua_chon_va_dap_an p WHERE p.cau_hoi_id=q.id AND p.vai_tro='lua_chon')=4
        AND NOT EXISTS (SELECT 1 FROM noi_dung_luyen_thi_cau_hoi i JOIN noi_dung_luyen_thi b ON b.id=i.bo_de_id
                       WHERE i.cau_hoi_id=q.id AND b.trang_thai='da_dang') ORDER BY q.id""")).all()
    extras = [(qid, script) for qid, script in extra if len(parse_dialogue(script)) == 3]
    if len(photos) < 50 or len(banks) != 10 or len(extras) < 60:
        raise ValueError(f"Thiếu câu nguồn để dựng Nghe HSK 3.0 (ảnh {len(photos)}, bộ ghép {len(banks)}, hội thoại {len(extras)})")
    return photos, banks, extras


def listening_plan(db, exams):
    photos, banks, extras = sources(db)
    plans = []
    used_photos = set()
    all_images = sorted({image for image, _ in photos})
    for row, exam in enumerate(exams):
        level, index = exam["level"], row % 10
        items, questions, _ = load_set_items(db, exam["id"], resolve=True)
        listening = [item for item in items if not item["la_cau_vi_du"] and item["ky_nang"] == "nghe"]
        if level == 1:
            plan = [original(item, questions, 1) for item in listening if item["phan"] == 2]
            plan += basic_cues(index)
            plan += [original(item, questions) for item in listening if item["phan"] > 2]
        elif level == 2:
            plan = []
            seen_images = set()
            for idx, (image, script) in enumerate(photos):
                if idx in used_photos or image in seen_images:
                    continue
                alternatives = [path for path in all_images if path != image]
                offset = (index * 7 + idx * 3) % len(alternatives)
                plan.append(picture_choices(1, script.split("★", 1)[0].strip(), image,
                                            (alternatives[offset], alternatives[(offset + 13) % len(alternatives)]), idx))
                used_photos.add(idx)
                seen_images.add(image)
                if len(plan) == 5:
                    break
            plan += [original(item, questions) for item in listening if item["phan"] == 2]
            plan += [Item(2, script, qid, parent) for parent, qid, script in banks[index]]
            plan += [original(item, questions, 3) for item in listening if item["phan"] == 3]
        elif level == 3:
            plan = [original(item, questions) for item in listening if item["phan"] == 1]
            plan += [original(item, questions, 2) for item in listening if item["phan"] == 3]
            plan += level3_monologues(index)
        else:
            plan = [Item(1, script, qid) for qid, script in extras[index * 6:index * 6 + 6]]
            plan += [original(item, questions) for item in listening if questions[item["cau_hoi_id"]]["dang"] == "chon_mot"]
        observed = Counter(item.part for item in plan)
        if observed != dict(enumerate(PARTS[level], 1)) or any(not item.script.strip() for item in plan):
            raise ValueError(f"Đề {exam['id']} sai số câu theo phần hoặc thiếu lời nghe: {observed}")
        ids = [item.qid for item in plan if item.qid]
        if len(ids) != len(set(ids)):
            raise ValueError(f"Đề {exam['id']} có câu Nghe lặp")
        plans.append((exam, plan, exam_rows.list_items(db, exam["id"])))
    return plans


def timeline(level, plan):
    """Lượt lặp nằm trong băng; mỗi nhóm có đoạn nghe, các câu hỏi và khoảng trả lời."""
    repeats = REPEATS[level]
    for part, entries in groupby(enumerate(plan, 1), key=lambda pair: pair[1].part):
        groups = list(entries)
        yield part, 0, [("hoi", f"第{ZH_NUM[part]}部分。共{len(groups)}题。每题听{'两' if repeats == 2 else '一'}次。", 0.0)]
        for passage_id, block in groupby(groups, key=lambda pair: pair[1].passage_id if pair[1].passage else -pair[0]):
            numbered = list(block)
            first, item = numbered[0]
            last = numbered[-1][0]
            if passage_id > 0 and item.passage:
                turns = [("hoi", f"第{first}到{last}题。", 0.0)]
                episode = parse_dialogue(item.passage, first)
                episode.extend(turn for number, question in numbered for turn in [
                    ("hoi", f"第{number}题。", 0.9), *parse_dialogue(question.script, number)
                ])
            else:
                turns = [("hoi", f"第{first}题。", 0.0)]
                episode = parse_dialogue(item.script, first)
            if not episode:
                raise ValueError(f"Không tách được lời nghe ở câu {first}")
            for playback in range(repeats):
                role, phrase, _ = episode[0]
                turns.extend([(role, phrase, 1.6 if playback else 0.55), *episode[1:]])
            yield part, len(numbered), turns


def silence(samples):
    return bytes(samples * 2)


def transfer_announcement(level):
    minutes = "三" if TRANSFER_MINUTES[level] == 3 else "五"
    return f"听力部分结束。请用{minutes}分钟检查听力答案。"


def level_tape(level, records):
    """Độ dài mỗi phần lấy từ lời đọc và số câu; CTI chỉ công bố tổng phút Nghe."""
    slow = level <= 2
    ending = transfer_announcement(level)
    closing = _cache_file("hoi", slow, ending).read_bytes()
    segments = []
    for part, count, turns in records:
        pcm = bytearray()
        for role, phrase, pause in turns:
            speech = _cache_file(role, slow, phrase).read_bytes()
            if len(speech) <= 400:
                raise ValueError(f"Tệp giọng đọc bị thiếu: {phrase}")
            pcm.extend(silence(round(pause * PCM_RATE)))
            pcm.extend(speech)
        # Ít nhất bốn giây mỗi câu. Phần giới thiệu cũng có khoảng nghỉ để người làm chuẩn bị.
        pcm.extend(silence(round((count * 4 if count else 2) * PCM_RATE)))
        segments.append((part, count, pcm))
    main_samples = LISTEN_MINUTES[level] * 60 * PCM_RATE
    remaining = main_samples - (len(closing) + sum(len(pcm) for _, _, pcm in segments)) // 2
    if remaining < 0:
        raise ValueError(f"Băng HSK {level} vượt thời lượng Nghe {LISTEN_MINUTES[level]} phút")
    tape = bytearray()
    allocated = 0
    questions = 0
    for part, entries in groupby(segments, key=lambda row: row[0]):
        for _, count, pcm in entries:
            questions += count
            upto = remaining * questions // sum(PARTS[level])
            tape.extend(pcm)
            tape.extend(silence(upto - allocated))
            allocated = upto
        print(f"  Phần {part} kết thúc tại {len(tape) / 2 / PCM_RATE:.1f} giây")
    tape.extend(closing)
    if len(tape) != main_samples * 2:
        raise ValueError("Sai thời lượng phần Nghe")
    tape.extend(silence(TRANSFER_MINUTES[level] * 60 * PCM_RATE))
    encoded = encode_mp3(bytes(tape))
    expected = (LISTEN_MINUTES[level] + TRANSFER_MINUTES[level]) * 60
    actual = miniaudio.mp3_get_info(encoded).duration
    if abs(actual - expected) > 0.3:
        raise ValueError(f"HSK {level}: MP3 lệch thời lượng ({actual:.2f}/{expected} giây)")
    return encoded


def synthesize(plans):
    records_by_exam = [(exam, list(timeline(exam["level"], plan))) for exam, plan, _ in plans]
    texts = {}
    for exam, records in records_by_exam:
        level = exam["level"]
        slow = level <= 2
        for _, _, turns in records:
            texts.update(dict.fromkeys((role, slow, phrase) for role, phrase, _ in turns))
        texts["hoi", slow, transfer_announcement(level)] = None
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    missing = [(role, slow, txt) for role, slow, txt in texts if not (_cache_file(role, slow, txt).is_file() and _cache_file(role, slow, txt).stat().st_size > 400)]
    print(f"Cần tạo {len(missing)} đoạn giọng đọc mới", flush=True)

    async def run():
        limit = asyncio.Semaphore(12)
        config = current_ai_config()
        for index in range(0, len(missing), 60):
            batch = missing[index:index + 60]
            await asyncio.gather(*(_synth_one(limit, config, role, slow, phrase) for role, slow, phrase in batch))
            print(f"Đã tạo {index + len(batch)}/{len(missing)} đoạn", flush=True)

    asyncio.run(run())
    paths = {}
    for exam, records in records_by_exam:
        level = exam["level"]
        print(f"HSK {level} · Mã gốc {exam['ma_goc_id']}", flush=True)
        data = level_tape(level, records)
        digest = sha256(data).hexdigest()[:20]
        relative = f"exams/hsk30-listening/{exam['ma_goc_id']}-{digest}.mp3"
        dest = UPLOADS / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            part_path = dest.with_suffix(".partial")
            part_path.write_bytes(data)
            part_path.replace(dest)
        elif dest.read_bytes() != data:
            raise ValueError(f"Nội dung tệp không khớp: {relative}")
        paths[str(exam["id"])] = {"audio_sha256": sha256(data).hexdigest(), "plan_sha256": fingerprint(exam, plans)}
    return paths


def fingerprint(exam, plans):
    _, plan, previous_items = next(entry for entry in plans if entry[0]["id"] == exam["id"])
    settings = (exam["id"], exam["level"], REPEATS[exam["level"]], LISTEN_MINUTES[exam["level"]], TRANSFER_MINUTES[exam["level"]])
    manifest_data = (settings, [asdict(item) for item in plan], previous_items)
    return sha256(json.dumps(manifest_data, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def verified_paths(plans):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.keys() != {str(exam["id"]) for exam, _, _ in plans}:
        raise ValueError("Danh sách đề đã thay đổi sau khi dựng băng")
    paths = {}
    for exam, _, _ in plans:
        entry = manifest[str(exam["id"])]
        digest = entry["audio_sha256"]
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ValueError("Mã kiểm chứng băng Nghe không hợp lệ")
        relative = f"exams/hsk30-listening/{exam['ma_goc_id']}-{digest[:20]}.mp3"
        data = (UPLOADS / relative).read_bytes()
        if entry["plan_sha256"] != fingerprint(exam, plans) or sha256(data).hexdigest() != digest:
            raise ValueError(f"Nội dung đề hoặc băng Nghe đã thay đổi ở đề {exam['id']}")
        level = exam["level"]
        duration = (LISTEN_MINUTES[level] + TRANSFER_MINUTES[level]) * 60
        if abs(miniaudio.mp3_get_info(data).duration - duration) > 0.3:
            raise ValueError(f"Băng Nghe đề {exam['id']} sai thời lượng")
        paths[exam["id"]] = relative
    return paths


def publish(db, plans, paths):
    for exam, plan, previous_items in plans:
        current = exam_rows.find_exam(db, exam["id"], for_update=True)
        if not current or current["trang_thai"] != "da_dang" or exam_rows.list_items(db, exam["id"]) != previous_items:
            raise ValueError(f"Đề {exam['id']} đổi trong lúc dựng băng")
        version = exam_rows.latest_exam_version(db, exam["ma_goc_id"])
        if version != exam["phien_ban"]:
            raise ValueError(f"Đề {exam['id']} đã có phiên bản mới hơn")
        items = []
        for entry in plan:
            qid = entry.qid
            if qid is None:
                options = [{"tep_hinh" if entry.images else "noi_dung": option, "la_dap_an_dung": index == entry.correct}
                           for index, option in enumerate(entry.options)]
                qid = add_question(db, exam["nguoi_tao_id"], exam["cap_do_id"], skill="nghe", dang="chon_mot",
                                   loi_nghe=entry.script, phuong_an=options)[0]
            items.append({"cau_hoi_id": qid, "phan": entry.part, "la_cau_vi_du": False})
        # Số phần của Đọc/Viết trong HSK 2 dịch lên một vị trí vì Nghe còn ba phần.
        old_listening_parts = 4 if exam["level"] <= 2 else len(PARTS[exam["level"]])
        shift = len(PARTS[exam["level"]]) - old_listening_parts
        items.extend({**item, "phan": item["phan"] + shift} for item in previous_items if item["phan"] > old_listening_parts)
        if len({item["cau_hoi_id"] for item in items}) != len(items):
            raise ValueError(f"Đề {exam['id']} có câu bị lặp")
        new_id = exam_rows.insert_exam(db, {**exam, "nguon": SOURCE, "thoi_luong_phut": MINUTES[exam["level"]],
                                          "tep_audio_chung": paths[exam["id"]]},
                                       exam["ma_goc_id"], version + 1, exam["nguoi_tao_id"])
        exam_rows.replace_items(db, new_id, items)
        resolved, questions, options = load_set_items(db, new_id, resolve=True)
        scored = [item for item in resolved if not item["la_cau_vi_du"]]
        listening = [item for item in scored if item["ky_nang"] == "nghe"]
        if len(resolved) != len(items) or Counter(item["phan"] for item in listening) != dict(enumerate(PARTS[exam["level"]], 1)):
            raise ValueError(f"Đề {new_id} chưa khớp băng Nghe")
        for expected, item in zip(plan, listening, strict=True):
            question = questions[item["cau_hoi_id"]]
            parent = questions.get(question["cau_cha_id"])
            passage = (parent["loi_nghe"] or "") if parent else ""
            if expected.part != item["phan"] or question["loi_nghe"] != expected.script or passage != expected.passage:
                raise ValueError(f"Đề {new_id} lệch lời nghe ở câu {item['so_cau']}")
            option_owner = parent if question["dang"] == "chon_bo_chung" else question
            for option in options[option_owner["id"]]["lua_chon"]:
                if option["tep_hinh"] and not (UPLOADS / option["tep_hinh"]).is_file():
                    raise ValueError(f"Đề {new_id} thiếu hình phương án ở câu {item['so_cau']}")
        exam_rows.set_exam_status(db, exam["id"], "da_an")
        exam_rows.set_exam_status(db, new_id, "da_dang")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "render", "publish"))
    action = parser.parse_args().action
    with SessionLocal() as db:
        exams = select_exams(db)
        if len(exams) == 40 and all(exam["nguon"] == SOURCE for exam in exams):
            print("40 đề đã có băng Nghe mới.")
            return
        if any(exam["nguon"] == SOURCE for exam in exams) or Counter(exam["level"] for exam in exams) != {level: 10 for level in PARTS}:
            raise ValueError("Cần 10 đề cùng trạng thái cập nhật ở mỗi cấp HSK 1–4")
        plans = listening_plan(db, exams)
    if action == "check":
        print(f"Đã đối chiếu {sum(len(plan) for _, plan, _ in plans)} câu Nghe trong {len(plans)} đề.")
    elif action == "render":
        rendered = synthesize(plans)
        temporary = MANIFEST.with_suffix(".partial")
        temporary.write_text(json.dumps(rendered, indent=2), encoding="utf-8")
        temporary.replace(MANIFEST)
        print(f"Đã dựng {len(rendered)} băng, sẵn sàng đối soát trước khi đăng.")
    else:
        paths = verified_paths(plans)
        with SessionLocal.begin() as db:
            publish(db, plans, paths)
        print(f"Đã đăng {len(plans)} phiên bản có băng Nghe mới.")


if __name__ == "__main__":
    main()
