"""K6a: chưa có gợi ý soạn sẵn thì Gợi ý 1 bám từ hỏi của đề, không dùng một câu chung cho cả kỹ năng."""
from app.modules.practice.services.lesson_service import _FALLBACK_HINT_1, _hint_texts


def _h1(stem, skill="nghe", goi_y=None):
    return _hint_texts({"noi_dung": stem, "ky_nang": skill, "dang": "chon_mot", "goi_y": goi_y}, skill)[0]


def test_yes_no_question_points_to_affirm_negate():
    h = _h1("男的 会 说 汉语 吗？")
    assert "có / không" in h and "người nam" in h and h != _FALLBACK_HINT_1["nghe"]


def test_specific_question_words():
    assert "thời gian" in _h1("男的 几 点 去 学校？")
    assert "số lượng" in _h1("女的 家 有 几 口 人？")
    assert "địa điểm" in _h1("猫 在 哪儿？")
    assert "tên" in _h1("男的 叫 什么 名字？")
    assert "quốc tịch" in _h1("男的 是 哪 国 人？")
    assert "tính chất" in _h1("明天 天气 怎么样？", skill="doc")


def test_authored_hint_and_unknown_stem_keep_old_behaviour():
    assert _h1("男的 会 说 汉语 吗？", goi_y="Gợi ý của giảng viên") == "Gợi ý của giảng viên"
    assert _h1("Một đề không có từ hỏi") == _FALLBACK_HINT_1["nghe"]
