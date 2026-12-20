"""Nạp bộ đề cố định 11 câu + 12 câu Adaptive Retest (4 HSK 1, 4 HSK 2, 4 HSK 3) cho Khảo sát đầu vào.

- Chạy an toàn nhiều lần (idempotent): không tạo trùng câu hỏi nếu đã nạp.
- Đề chính 11 câu (29 điểm, thứ tự cố định):
  * HSK 1 (2 câu · 1đ/câu): Câu 1 Nghe, Câu 2 Đọc/Từ vựng
  * HSK 2 (3 câu · 2đ/câu): Câu 3 Nghe, Câu 4 Đọc/Từ vựng, Câu 5 Viết (`sap_xep`)
  * HSK 3 (3 câu · 3đ/câu): Câu 6 Nghe, Câu 7 Đọc/Từ vựng, Câu 8 Viết (`sap_xep`)
  * HSK 4 (3 câu · 4đ/câu): Câu 9 Nghe, Câu 10 Đọc/Từ vựng, Câu 11 Viết (`sap_xep`)
- Bộ Retest 12 câu (nạp sau để giữ thứ tự ưu tiên id/ma_goc_id sau đề chính 11 câu):
  * Retest HSK 1 (4 câu): 2 Nghe + 2 Đọc/Từ vựng
  * Retest HSK 2 (4 câu): 1 Nghe + 1 Đọc/Từ vựng + 2 Viết
  * Retest HSK 3 (4 câu): 1 Nghe + 1 Đọc/Từ vựng + 2 Viết
"""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.database.root_id import next_root_id
from app.database.session import SessionLocal
from app.storage.static_media import UPLOADS_DIR

NHOM_KIEN_THUC = [
    ("chao_hoi_giao_tiep", "Chào hỏi và giao tiếp cơ bản", "Lời chào, cảm ơn, xin lỗi, giới thiệu tên và quốc tịch"),
    ("gia_dinh_nghe_nghiep", "Gia đình và nghề nghiệp", "Đại từ nhân xưng, thành viên gia đình, nghề nghiệp cơ bản"),
    ("so_dem_luong_tu", "Số đếm và lượng từ", "Số đếm, lượng từ phổ biến (个, 本, 杯, 件, 张, 条...)"),
    ("thoi_gian_lich_hen", "Thời gian và lịch hẹn", "Giờ giấc, thứ ngày tháng năm, mốc thời gian và đổi lịch hẹn"),
    ("vi_tri_phuong_huong", "Vị trí và phương hướng", "Từ chỉ vị trí (上, 下, 里, 前, 后), động từ 在, đi lại"),
    ("phu_dinh_nghi_van", "Phủ định và câu hỏi", "Phân biệt 不 / 没 / 别, đại từ nghi vấn (什么, 谁, 哪儿, 怎么, 多少, 几)"),
    ("tro_tu_dong_thai", "Trợ từ động thái 了 / 过 / 着", "Biểu thị hành động hoàn thành, kinh nghiệm đã từng, trạng thái tiếp diễn"),
    ("bo_ngu", "Bổ ngữ kết quả, xu hướng, khả năng", "Bổ ngữ kết quả (完, 懂, 见), bổ ngữ xu hướng, bổ ngữ mức độ 得"),
    ("cau_so_sanh_nhan_manh", "Câu so sánh và câu chữ 把 / 被", "So sánh với 比 / 没有 / 一样, cấu trúc câu chữ 把 và câu bị động 被"),
    ("lien_tu_quan_he", "Liên từ đối lập, nhân quả, giả thiết", "虽然…但是, 因为…所以, 如果…就, 不仅…而且, 无论…都"),
]

# Đề chính cố định 11 câu (2–3–3–3)
FIXED_PLACEMENT_PAPER: list[dict] = [
    # HSK 1 (2 câu: Nghe, Đọc/TV)
    {
        "cap": "HSK1",
        "ky_nang": "nghe",
        "dang": "dien_chu",
        "nhom": "thoi_gian_lich_hen",
        "noi_dung": "我们明天上午九点见。",
        "tep_audio": "audio/khao_sat/nghe_de_viet_hsk1_02.mp3",
        "cau_hoi": "Hai người hẹn gặp lúc mấy giờ? Ghi cả giờ và buổi bằng tiếng Việt.",
        "dich_nghia": "Mai chúng ta gặp lúc 9 giờ sáng.",
        "tieu_chi": "Nêu đủ 9 giờ và buổi sáng.",
        "giai_thich": "上午九点 là 9 giờ sáng. 上午 chỉ buổi sáng và 九点 là 9 giờ.",
        "chap_nhan": ["9 giờ sáng", "chín giờ sáng", "9h sáng", "09:00", "lúc 9 giờ sáng",
                      "sáng mai lúc 9 giờ", "9 giờ sáng mai", "9 giờ buổi sáng", "9h00 sáng", "9 AM"],
    },
    {
        "cap": "HSK1",
        "ky_nang": "doc",
        "dang": "dien_chu",
        "nhom": "gia_dinh_nghe_nghiep",
        "noi_dung": "爸爸在医院工作。",
        "pinyin": "bàba zài yīyuàn gōngzuò",
        "cau_hoi": "Bố làm việc ở đâu? Trả lời ngắn bằng tiếng Việt.",
        "dich_nghia": "Bố làm việc ở bệnh viện.",
        "tieu_chi": "Nhận diện từ vựng nơi chốn HSK 1 (医院) và cấu trúc 在…工作.",
        "giai_thich": "医院 (yīyuàn) là bệnh viện; 在医院工作 nghĩa là làm việc ở bệnh viện.",
        "chap_nhan": ["bệnh viện", "ở bệnh viện", "tại bệnh viện", "nhà thương", "trong bệnh viện",
                      "bố làm việc ở bệnh viện"],
    },
    # HSK 2 (3 câu: Nghe, Đọc/TV, Viết)
    {
        "cap": "HSK2",
        "ky_nang": "nghe",
        "dang": "dien_chu",
        "nhom": "vi_tri_phuong_huong",
        "noi_dung": "你的手机在桌子上。",
        "tep_audio": "audio/khao_sat/nghe_hsk2_08.mp3",
        "cau_hoi": "Chiếc điện thoại đang đặt ở đâu? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Điện thoại của bạn ở trên bàn.",
        "tieu_chi": "Xác định vị trí đồ vật là ở trên bàn.",
        "giai_thich": "桌子 (zhuōzi) là cái bàn, 在桌子上 nghĩa là ở trên bàn.",
        "chap_nhan": ["trên bàn", "ở trên bàn", "trên cái bàn", "trên mặt bàn", "nằm trên bàn", "đặt trên bàn",
                      "điện thoại ở trên bàn"],
    },
    {
        "cap": "HSK2",
        "ky_nang": "doc",
        "dang": "dien_chu",
        "nhom": "tro_tu_dong_thai",
        "noi_dung": "我没坐过飞机。我坐过火车。",
        "pinyin": "wǒ méi zuò guo fēijī. wǒ zuò guo huǒchē",
        "cau_hoi": "Người nói đã từng đi bằng phương tiện gì? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Tôi chưa từng đi máy bay. Tôi đã từng đi tàu hỏa.",
        "tieu_chi": "Phân biệt 没坐过 và 坐过 để xác định phương tiện là tàu hỏa.",
        "giai_thich": "过 chỉ trải nghiệm đã có. 没坐过飞机 là chưa từng đi máy bay, còn 坐过火车 là đã từng đi tàu hỏa.",
        "chap_nhan": ["tàu hỏa", "tàu hoả", "xe lửa", "đi tàu hỏa", "đi xe lửa",
                      "đã từng đi tàu hỏa", "đã từng đi xe lửa", "bằng tàu hỏa", "bằng xe lửa",
                      "tàu lửa", "đi tàu lửa", "đi bằng tàu hỏa", "đi bằng xe lửa"],
    },
    {
        "cap": "HSK2",
        "ky_nang": "viet",
        "dang": "sap_xep",
        "nhom": "cau_so_sanh_nhan_manh",
        "lua_chon": ["我哥哥", "比", "我", "高", "很多"],
        "dich_nghia": "Anh trai tôi cao hơn tôi rất nhiều.",
        "tieu_chi": "Sắp xếp đúng cấu trúc so sánh chữ 比: A + 比 + B + Tính từ + Mức độ.",
        "giai_thich": "Cấu trúc so sánh chữ 比: 我哥哥 (A) + 比 + 我 (B) + 高 + 很多.",
        "chap_nhan": ["我哥哥比我高很多"],
    },
    # HSK 3 (3 câu: Nghe, Đọc/TV, Viết - không Pinyin ở Đọc & Viết)
    {
        "cap": "HSK3",
        "ky_nang": "nghe",
        "dang": "dien_chu",
        "nhom": "bo_ngu",
        "noi_dung": "这个问题太难了，我回答不了。",
        "tep_audio": "audio/khao_sat/nghe_hsk3_10.mp3",
        "cau_hoi": "Người nói không làm được việc gì? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Câu hỏi này khó quá, tôi không trả lời được.",
        "tieu_chi": "Nêu được hành động không thể thực hiện là trả lời câu hỏi.",
        "giai_thich": "回答不了 nghĩa là không thể trả lời. 不了 đi sau động từ biểu thị không thể thực hiện.",
        "chap_nhan": ["trả lời", "trả lời câu hỏi", "trả lời câu này", "trả lời câu hỏi này",
                      "không trả lời được", "không trả lời được câu hỏi", "không thể trả lời câu hỏi", "không trả lời nổi",
                      "trả lời câu hỏi đó", "không thể trả lời", "không trả lời được câu hỏi này"],
    },
    {
        "cap": "HSK3",
        "ky_nang": "doc",
        "dang": "dien_chu",
        "nhom": "thoi_gian_lich_hen",
        "noi_dung": "会议八点开始，小李八点半才到。他迟到了。",
        "cau_hoi": "Trong câu trên, 迟到 nghĩa là gì? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Cuộc họp bắt đầu lúc 8 giờ, đến 8 giờ rưỡi Tiểu Lý mới tới. Anh ấy đến muộn.",
        "tieu_chi": "Hiểu 迟到 là đến muộn / đến trễ.",
        "giai_thich": "Tiểu Lý tới sau giờ bắt đầu cuộc họp. 迟到 (chídào) nghĩa là đến muộn.",
        "chap_nhan": ["đến muộn", "đến trễ", "tới muộn", "tới trễ", "đi muộn", "đến muộn giờ", "đến trễ giờ",
                      "đi trễ", "trễ giờ", "muộn giờ"],
    },
    {
        "cap": "HSK3",
        "ky_nang": "viet",
        "dang": "sap_xep",
        "nhom": "cau_so_sanh_nhan_manh",
        "lua_chon": ["他", "把", "手机", "忘在", "出租车上了"],
        "dich_nghia": "Anh ấy để quên điện thoại trên xe taxi rồi.",
        "tieu_chi": "Sắp xếp đúng cấu trúc câu chữ 把: S + 把 + O + V + Kết quả.",
        "giai_thich": "Câu chữ 把 diễn tả tác động lên tân ngữ xác định: 他 + 把 + 手机 + 忘在 + 出租车上了.",
        "chap_nhan": ["他把手机忘在出租车上了"],
    },
    # HSK 4 (3 câu: Nghe, Đọc/TV, Viết)
    {
        "cap": "HSK4",
        "ky_nang": "nghe",
        "dang": "dien_chu",
        "nhom": "lien_tu_quan_he",
        "noi_dung": "我本来打算坐地铁去机场，结果地铁停运了，只好打车。",
        "tep_audio": "audio/khao_sat/nghe_de_viet_hsk4_10.mp3",
        "cau_hoi": "Cuối cùng người nói đi sân bay bằng phương tiện gì? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Ban đầu tôi định đi tàu điện ngầm ra sân bay, nhưng tàu ngừng chạy nên đành đi taxi.",
        "tieu_chi": "Xác định taxi là phương tiện thực tế người nói chọn sau chuyển ngoặt 本来…结果…只好.",
        "giai_thich": "本来 nêu dự định ban đầu (tàu điện ngầm). 只好打车 cho biết cuối cùng người nói đành đi taxi.",
        "chap_nhan": ["taxi", "đi taxi", "xe taxi", "bằng taxi", "bắt taxi", "gọi taxi", "đi bằng taxi",
                      "đi xe taxi", "đi bằng xe taxi", "tắc xi", "xe tắc xi"],
    },
    {
        "cap": "HSK4",
        "ky_nang": "doc",
        "dang": "dien_chu",
        "nhom": "lien_tu_quan_he",
        "noi_dung": "无论明天下不下雨，比赛都会举行。",
        "cau_hoi": "Nếu trời mưa thì trận đấu sẽ thế nào? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Dù ngày mai mưa hay không, trận đấu vẫn sẽ diễn ra.",
        "tieu_chi": "Khẳng định trận đấu vẫn diễn ra khi trời mưa.",
        "giai_thich": "无论…都… diễn tả kết quả không đổi dù điều kiện thay đổi; 举行 nghĩa là tổ chức, diễn ra.",
        "chap_nhan": ["trận đấu vẫn diễn ra", "trận đấu vẫn được tổ chức", "trời mưa trận đấu vẫn diễn ra",
                      "có mưa vẫn thi đấu", "dù mưa hay không trận đấu vẫn diễn ra", "vẫn diễn ra",
                      "vẫn tổ chức", "vẫn thi đấu", "diễn ra", "trận đấu diễn ra", "trận đấu vẫn sẽ diễn ra",
                      "vẫn diễn ra bình thường", "trận đấu vẫn diễn ra bình thường"],
    },
    {
        "cap": "HSK4",
        "ky_nang": "viet",
        "dang": "sap_xep",
        "nhom": "cau_so_sanh_nhan_manh",
        "lua_chon": ["那场会议", "因为", "天气原因", "被", "推迟到", "下周一了"],
        "dich_nghia": "Cuộc họp đó vì lý do thời tiết nên bị hoãn đến thứ Hai tuần sau rồi.",
        "tieu_chi": "Sắp xếp đúng câu phức nguyên nhân + bị động chữ 被.",
        "giai_thich": "Chủ ngữ chịu tác động (那场会议) + nguyên nhân (因为天气原因) + 被 + động từ kết quả (推迟到下周一了).",
        "chap_nhan": [
            "那场会议因为天气原因被推迟到下周一了",
            "因为天气原因那场会议被推迟到下周一了",
        ],
    },
]

# Ngân hàng 12 câu Adaptive Retest (4 HSK 1, 4 HSK 2, 4 HSK 3)
RETEST_PLACEMENT_BANK: list[dict] = [
    # Retest HSK 1: 2 Nghe + 2 Đọc/Từ vựng
    {
        "cap": "HSK1",
        "ky_nang": "nghe",
        "dang": "dien_chu",
        "nhom": "gia_dinh_nghe_nghiep",
        "noi_dung": "我有一个女儿。",
        "tep_audio": "audio/khao_sat/nghe_hsk1_01.mp3",
        "cau_hoi": "Người nói đang nói gì? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Tôi có một đứa con gái.",
        "tieu_chi": "Nghe hiểu từ 女儿 (con gái).",
        "giai_thich": "女儿 (nǚ'ér) nghĩa là con gái.",
        "chap_nhan": ["Tôi có một đứa con gái.", "con gái", "một con gái", "một đứa con gái", "gái", "bé gái", "một bé gái",
                      "có một con gái"],
    },
    {
        "cap": "HSK1",
        "ky_nang": "nghe",
        "dang": "dien_chu",
        "nhom": "chao_hoi_giao_tiep",
        "noi_dung": "我想喝水。",
        "tep_audio": "audio/khao_sat/nghe_hsk1_03.mp3",
        "cau_hoi": "Người nói muốn uống gì? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Tôi muốn uống nước.",
        "tieu_chi": "Nghe hiểu động từ 喝 và danh từ 水.",
        "giai_thich": "想喝水 (xiǎng hē shuǐ) nghĩa là muốn uống nước.",
        "chap_nhan": ["nước", "uống nước", "một chút nước", "nước uống", "muốn uống nước", "uống một chút nước"],
    },
    {
        "cap": "HSK1",
        "ky_nang": "doc",
        "dang": "dien_chu",
        "nhom": "chao_hoi_giao_tiep",
        "noi_dung": "今天天气很好。",
        "pinyin": "jīntiān tiānqì hěn hǎo",
        "cau_hoi": "Thời tiết hôm nay như thế nào? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Hôm nay thời tiết rất đẹp.",
        "tieu_chi": "Hiểu 天气很好 là thời tiết rất đẹp / rất tốt.",
        "giai_thich": "天气 (tiānqì) là thời tiết, 很好 là rất đẹp / rất tốt.",
        "chap_nhan": ["rất đẹp", "đẹp", "rất tốt", "tốt", "thời tiết rất đẹp", "trời rất đẹp", "trời đẹp",
                      "thời tiết đẹp", "thời tiết rất tốt", "hôm nay trời rất đẹp"],
    },
    {
        "cap": "HSK1",
        "ky_nang": "doc",
        "dang": "dien_chu",
        "nhom": "gia_dinh_nghe_nghiep",
        "noi_dung": "我妈妈喜欢吃苹果。",
        "pinyin": "wǒ māma xǐhuan chī píngguǒ",
        "cau_hoi": "Mẹ của người nói thích ăn loại quả gì? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Mẹ tôi thích ăn táo.",
        "tieu_chi": "Nhận diện từ 苹果 (táo).",
        "giai_thich": "苹果 (píngguǒ) là quả táo.",
        "chap_nhan": ["táo", "quả táo", "trái táo", "ăn táo", "thích ăn táo", "mẹ thích ăn táo"],
    },
    # Retest HSK 2: 1 Nghe + 1 Đọc/Từ vựng + 2 Viết
    {
        "cap": "HSK2",
        "ky_nang": "nghe",
        "dang": "dien_chu",
        "nhom": "tro_tu_dong_thai",
        "noi_dung": "我已经吃过早饭了。",
        "tep_audio": "audio/khao_sat/nghe_hsk2_05.mp3",
        "cau_hoi": "Người nói đã ăn bữa nào rồi? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Tôi đã ăn sáng rồi.",
        "tieu_chi": "Nghe hiểu 早饭 (bữa sáng).",
        "giai_thich": "早饭 (zǎofàn) nghĩa là bữa sáng; 已经…过…了 diễn tả việc đã hoàn thành.",
        "chap_nhan": ["bữa sáng", "ăn sáng", "cơm sáng", "đã ăn sáng", "đã ăn sáng rồi", "sáng",
                      "bữa ăn sáng", "ăn sáng rồi", "đã ăn bữa sáng", "đã ăn bữa sáng rồi"],
    },
    {
        "cap": "HSK2",
        "ky_nang": "doc",
        "dang": "dien_chu",
        "nhom": "lien_tu_quan_he",
        "noi_dung": "因为下雨，所以我们没去公园。",
        "pinyin": "yīnwèi xiàyǔ, suǒyǐ wǒmen méi qù gōngyuán",
        "cau_hoi": "Vì trời mưa nên họ đã không đi đâu? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Vì trời mưa nên chúng tôi không đi công viên.",
        "tieu_chi": "Hiểu cặp 因为…所以… và từ 公园 (công viên).",
        "giai_thich": "公园 (gōngyuán) là công viên; 没去公园 là không đi công viên.",
        "chap_nhan": ["công viên", "đi công viên", "đến công viên", "tới công viên", "không đi công viên",
                      "không đến công viên", "không đi đến công viên", "họ không đi công viên"],
    },
    {
        "cap": "HSK2",
        "ky_nang": "viet",
        "dang": "sap_xep",
        "nhom": "cau_so_sanh_nhan_manh",
        "lua_chon": ["今天", "比", "昨天", "冷", "一点儿"],
        "dich_nghia": "Hôm nay lạnh hơn hôm qua một chút.",
        "tieu_chi": "Đúng cấu trúc so sánh chữ 比 kèm bổ ngữ số lượng 一点儿.",
        "giai_thich": "今天 + 比 + 昨天 + 冷 + 一点儿.",
        "chap_nhan": ["今天比昨天冷一点儿"],
    },
    {
        "cap": "HSK2",
        "ky_nang": "viet",
        "dang": "sap_xep",
        "nhom": "chao_hoi_giao_tiep",
        "lua_chon": ["请", "你", "帮我", "关一下", "窗户"],
        "dich_nghia": "Nhờ bạn đóng giúp tôi cửa sổ với.",
        "tieu_chi": "Đúng câu cầu khiến lịch sự 请 + Chủ ngữ + 帮我 + Động từ + Tân ngữ.",
        "giai_thich": "请 + 你 + 帮我 + 关一下 + 窗户.",
        "chap_nhan": ["请你帮我关一下窗户"],
    },
    # Retest HSK 3: 1 Nghe + 1 Đọc/Từ vựng + 2 Viết
    {
        "cap": "HSK3",
        "ky_nang": "nghe",
        "dang": "dien_chu",
        "nhom": "thoi_gian_lich_hen",
        "noi_dung": "周末我打算带孩子去动物园。",
        "tep_audio": "audio/khao_sat/nghe_hsk3_11.mp3",
        "cau_hoi": "Cuối tuần người nói định đưa con đi đâu? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Cuối tuần tôi định đưa con đi sở thú.",
        "tieu_chi": "Nghe hiểu 动物园 (sở thú / vườn bách thú).",
        "giai_thich": "动物园 (dòngwùyuán) là sở thú / vườn bách thú.",
        "chap_nhan": ["sở thú", "đi sở thú", "vườn bách thú", "đi vườn bách thú", "công viên động vật",
                      "vườn thú", "đi vườn thú", "đến sở thú", "đưa con đi sở thú"],
    },
    {
        "cap": "HSK3",
        "ky_nang": "doc",
        "dang": "dien_chu",
        "nhom": "lien_tu_quan_he",
        "noi_dung": "如果明天不下雨，我们就去爬山。",
        "cau_hoi": "Nếu ngày mai không mưa thì họ dự định đi làm gì? Trả lời bằng tiếng Việt.",
        "dich_nghia": "Nếu mai không mưa thì chúng tôi đi leo núi.",
        "tieu_chi": "Hiểu câu điều kiện 如果…就… và cụm 去爬山 (đi leo núi).",
        "giai_thich": "爬山 (páshān) nghĩa là leo núi.",
        "chap_nhan": ["leo núi", "đi leo núi", "trèo núi", "đi trèo núi", "sẽ đi leo núi", "dự định đi leo núi",
                      "đi leo núi nếu trời không mưa"],
    },
    {
        "cap": "HSK3",
        "ky_nang": "viet",
        "dang": "sap_xep",
        "nhom": "vi_tri_phuong_huong",
        "lua_chon": ["我", "在超市", "买了", "一些", "水果"],
        "dich_nghia": "Tôi đã mua một ít trái cây ở siêu thị.",
        "tieu_chi": "Trật tự trạng ngữ địa điểm đặt trước động từ: S + 在 + Địa điểm + V + O.",
        "giai_thich": "Trong tiếng Trung, địa điểm thực hiện hành động đứng trước động từ: 我 + 在超市 + 买了 + 一些 + 水果.",
        "chap_nhan": ["我在超市买了一些水果", "在超市我买了一些水果"],
    },
    {
        "cap": "HSK3",
        "ky_nang": "viet",
        "dang": "sap_xep",
        "nhom": "thoi_gian_lich_hen",
        "lua_chon": ["哥哥", "每天", "都", "锻炼", "身体"],
        "dich_nghia": "Anh trai mỗi ngày đều tập thể dục.",
        "tieu_chi": "Trạng ngữ thời gian và phó từ 都 đặt trước động từ.",
        "giai_thich": "哥哥 + 每天 + 都 + 锻炼 + 身体.",
        "chap_nhan": ["哥哥每天都锻炼身体", "每天哥哥都锻炼身体"],
    },
]


def _fixed_question_id(db, item: dict, cap_id: int, nhom_id: int) -> int:
    audio = item.get("tep_audio")
    if audio and (not (UPLOADS_DIR / audio).is_file() or not (UPLOADS_DIR / audio).stat().st_size):
        raise ValueError(f"Thiếu tệp nghe của đề khảo sát: {audio}")

    dang = item["dang"]
    stem = " / ".join(item["lua_chon"]) if dang == "sap_xep" else item["noi_dung"]
    scored = dang in ("dich_cau", "viet_mo")
    fields = {
        "dang": dang,
        "cap_do_id": cap_id,
        "ky_nang": item["ky_nang"],
        "nhom_kien_thuc_id": nhom_id,
        "noi_dung": stem,
        "pinyin": item.get("pinyin"),
        "dich_nghia": item["dich_nghia"],
        "tieu_chi_mo_ta": item.get("tieu_chi"),
        "giai_thich": item["giai_thich"],
        "goi_y": item.get("cau_hoi"),
        "tep_audio": audio,
        "loi_nghe": stem if audio else None,
        "diem_toi_da": 10 if scored else None,
        "nguong_dat": 6 if scored else None,
    }
    options = [
        (role, order, value)
        for role, values in (("lua_chon", item.get("lua_chon", [])), ("dap_an_chap_nhan", item["chap_nhan"]))
        for order, value in enumerate(values, start=1)
    ]
    existing = db.execute(
        text("""SELECT * FROM cau_hoi
                WHERE cap_do_id = :cap_do_id AND dang = :dang AND noi_dung = :noi_dung
                  AND dung_on_luyen = 0 AND dung_thi_thu = 0
                  AND trang_thai = 'da_dang' AND cau_cha_id IS NULL
                ORDER BY id"""),
        fields,
    ).mappings().all()
    for row in existing:
        if any(row[name] != value for name, value in fields.items()):
            continue
        stored_options = db.execute(
            text("""SELECT vai_tro, thu_tu, noi_dung FROM lua_chon_va_dap_an
                    WHERE cau_hoi_id = :id ORDER BY vai_tro, thu_tu"""),
            {"id": row["id"]},
        ).all()
        if sorted(tuple(option) for option in stored_options) == sorted(options):
            return int(row["id"])

    qid = next_root_id(db, "cau_hoi")
    columns = ", ".join(fields)
    values = ", ".join(f":{name}" for name in fields)
    db.execute(
        text(f"""INSERT INTO cau_hoi
                 (id, ma_goc_id, phien_ban, dung_on_luyen, dung_thi_thu, dung_dau_vao,
                  nguon_noi_dung, trang_thai, {columns})
                 VALUES (:id, :id, 1, 0, 0, 0, 'tu_soan', 'da_dang', {values})"""),
        {**fields, "id": qid},
    )
    db.execute(
        text("""INSERT INTO lua_chon_va_dap_an (cau_hoi_id, vai_tro, thu_tu, la_dap_an_dung, noi_dung)
                VALUES (:id, :role, :order, 0, :answer)"""),
        [{"id": qid, "role": role, "order": order, "answer": answer} for role, order, answer in options],
    )
    return qid


def seed_fixed_paper(db) -> tuple[list[int], list[int]]:
    from app.modules.placement.services.placement_service import _load_fixed_paper, _load_retest_paper

    db.execute(
        text("""INSERT IGNORE INTO chu_diem_kien_thuc (ma, ten, mo_ta, trang_thai)
                VALUES (:ma, :ten, :mo_ta, 'hoat_dong')"""),
        [{"ma": ma, "ten": ten, "mo_ta": mo_ta} for ma, ten, mo_ta in NHOM_KIEN_THUC],
    )
    topics = dict(db.execute(text("SELECT ma,id FROM chu_diem_kien_thuc")).all())
    levels = dict(db.execute(text("SELECT ma,id FROM cap_do WHERE trang_thai='da_dang'")).all())
    fixed_ids = [_fixed_question_id(db, item, levels[item["cap"]], topics[item["nhom"]]) for item in FIXED_PLACEMENT_PAPER]
    retest_ids = [_fixed_question_id(db, item, levels[item["cap"]], topics[item["nhom"]]) for item in RETEST_PLACEMENT_BANK]
    db.execute(text("UPDATE cau_hoi SET dung_dau_vao = 0 WHERE dung_dau_vao = 1"))
    db.execute(text("UPDATE cau_hoi SET dung_dau_vao = 1 WHERE id = :id"), [{"id": qid} for qid in [*fixed_ids, *retest_ids]])
    issued = _load_fixed_paper(db)
    if [item["id"] for item in issued] != fixed_ids:
        raise ValueError("Đề thực tế không khớp 11 câu hoặc sai thứ tự đã soạn.")
    for lv_order in (1, 2, 3):
        retest_picked = _load_retest_paper(db, lv_order, set(fixed_ids))
        if len(retest_picked) != 4:
            raise ValueError(f"Retest HSK {lv_order} không đủ 4 câu.")
    return [int(item["id"]) for item in issued], retest_ids


def main() -> None:
    if (os.getenv("DB_HOST") or "localhost") not in ("localhost", "127.0.0.1", "::1"):
        raise SystemExit("Chỉ nạp đề vào CSDL cục bộ.")
    with SessionLocal.begin() as db:
        fixed_ids, retest_ids = seed_fixed_paper(db)
    print(f"Đã nạp 11 câu khảo sát chính: {fixed_ids}")
    print(f"Đã nạp 12 câu Adaptive Retest: {retest_ids}")


if __name__ == "__main__":
    main()
