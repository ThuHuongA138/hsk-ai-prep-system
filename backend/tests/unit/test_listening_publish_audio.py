"""Kiểm thử đơn vị: đăng câu Nghe độc lập bắt buộc tệp âm thanh thật và xác nhận đã nghe kiểm tra."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.questions.services import question_status as qs
from app.modules.questions.services.question_rules import QuestionRuleError


class _Result:
    def __init__(self, value):
        self.value = value

    def scalar_one(self):
        return self.value


class _FakeDb:
    """Giả lập CSDL: trả số câu chưa xác nhận audio, ghi lại lệnh UPDATE."""

    def __init__(self, unverified):
        self.unverified = unverified
        self.updates = []

    def execute(self, stmt, params=None):
        sql = str(stmt)
        if sql.startswith("UPDATE"):
            self.updates.append(params)
        return _Result(self.unverified)


def _row(**kw):
    base = {"id": 1, "ky_nang": "nghe", "dung_on_luyen": 1, "dung_dau_vao": 0, "tep_audio": None}
    base.update(kw)
    return base


class ListeningPublishAudioTest(unittest.TestCase):
    def setUp(self):
        self._orig = qs._audio_file_exists
        qs._audio_file_exists = lambda rel: rel == "audio/that.mp3"

    def tearDown(self):
        qs._audio_file_exists = self._orig

    def test_not_listening_or_exam_only_is_skipped(self):
        qs._check_listening_audio(_FakeDb(1), _row(ky_nang="doc"), [], False)
        qs._check_listening_audio(_FakeDb(1), _row(dung_on_luyen=0, dung_dau_vao=0), [], False)

    def test_missing_audio_or_file_is_rejected(self):
        with self.assertRaises(QuestionRuleError):
            qs._check_listening_audio(_FakeDb(0), _row(), [], True)
        with self.assertRaises(QuestionRuleError):
            qs._check_listening_audio(_FakeDb(0), _row(tep_audio="audio/mat.mp3"), [], True)

    def test_unverified_requires_confirmation(self):
        with self.assertRaises(QuestionRuleError):
            qs._check_listening_audio(_FakeDb(1), _row(tep_audio="audio/that.mp3"), [], False)

    def test_confirmation_marks_audio_verified(self):
        db = _FakeDb(1)
        qs._check_listening_audio(db, _row(tep_audio="audio/that.mp3"), [], True)
        self.assertEqual(len(db.updates), 1)

    def test_already_verified_needs_no_confirmation(self):
        db = _FakeDb(0)
        qs._check_listening_audio(db, _row(tep_audio="audio/that.mp3"), [], False)
        self.assertEqual(db.updates, [])

    def test_path_outside_uploads_is_not_a_valid_file(self):
        self.assertFalse(self._orig("../../app/main.py"))
        self.assertFalse(self._orig("audio/khong_ton_tai_tam.mp3"))


if __name__ == "__main__":
    unittest.main()
