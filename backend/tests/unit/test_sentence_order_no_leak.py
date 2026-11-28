"""Kiểm thử chống lộ đáp án câu Sắp xếp (sap_xep) trước khi chấm.

- Đề bài dạng liệt kê mảnh "A / B / C" (thường ghi đúng thứ tự đáp án) không được gửi cho Học viên.
- Các mảnh luôn được xáo ổn định và không bao giờ trùng thứ tự đáp án, kể cả khi không có seed (phòng Thi thử).
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.grading import shuffle_choice_options, student_stem


def _question(qid: int, noi_dung: str, pieces: list[str], answer: str) -> tuple[dict, dict]:
    q = {"id": qid, "cau_cha_id": None, "dang": "sap_xep", "noi_dung": noi_dung}
    options = {qid: {
        "lua_chon": [{"id": qid * 10 + i, "noi_dung": p, "tep_hinh": None} for i, p in enumerate(pieces)],
        "chap_nhan": [{"noi_dung": answer}, {"noi_dung": answer + "。"}],
    }}
    return q, options


class SentenceOrderNoLeakTest(unittest.TestCase):
    def test_piece_list_stem_is_hidden(self):
        for stem in ("这个计划 / 恐怕 / 很难 / 实现 / 得了", "已经被秘书 ／ 保险柜里了 ／ 那份重要合同 ／ 锁进"):
            self.assertIsNone(student_stem({"dang": "sap_xep", "noi_dung": stem}))

    def test_other_stems_are_kept(self):
        self.assertEqual(student_stem({"dang": "sap_xep", "noi_dung": "请把下面的词语排成句子"}), "请把下面的词语排成句子")
        self.assertEqual(student_stem({"dang": "chon_mot", "noi_dung": "A / B"}), "A / B")

    def test_pieces_never_come_back_in_answer_order(self):
        pieces = ["我家", "离", "学校", "不远"]
        for qid in range(1, 400):
            q, options = _question(qid, "我家 / 离 / 学校 / 不远", list(pieces), "我家离学校不远")
            for seed in (None, 7, 123456):
                shown = [p["noi_dung"] for p in shuffle_choice_options(q, options, seed)]
                self.assertCountEqual(shown, pieces)
                self.assertNotEqual("".join(shown), "我家离学校不远")

    def test_scramble_is_stable_for_reload(self):
        q, options = _question(42, "", ["今天", "天气", "很好"], "今天天气很好")
        first = shuffle_choice_options(q, options, None)
        again = shuffle_choice_options(q, options, None)
        self.assertEqual([p["id"] for p in first], [p["id"] for p in again])


if __name__ == "__main__":
    unittest.main()
