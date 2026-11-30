"""Thi thử: câu Viết lưu/sửa trong lúc AI đang chấm (trước khi khóa nộp) không bị ghi 0 điểm hay chấm theo bản cũ."""
from app.modules.mock_tests.services import attempt_service as svc


class _FakeDb:
    def __init__(self):
        self.calls = []

    def execute(self, stmt, params=None):
        self.calls.append((str(stmt), params or {}))


def _run(monkeypatch, current_text, graded):
    q = {"id": 7, "dang": "viet_mo", "cau_cha_id": None}
    monkeypatch.setattr(svc, "load_items", lambda *a, **k: ([{"la_cau_vi_du": 0, "cau_hoi_id": 7}], {7: q}, {}))
    monkeypatch.setattr(svc, "_answers", lambda db, l: {7: {"id": 70, "cau_hoi_id": 7, "van_ban": current_text,
                                                             "phuong_an_chon_id": None, "phien_ban_luu": 3}})
    monkeypatch.setattr(svc, "is_correct", lambda *a: None)
    db = _FakeDb()
    svc._submit_locked(db, {"id": 1, "bo_de_id": 2}, "het_gio", graded)
    return next(p for s, p in db.calls if "ket_qua_cham" in s and p.get("a") == 70), \
        next(s for s, p in db.calls if "ket_qua_cham" in s and p.get("a") == 70)


def test_text_changed_while_grading_waits_for_lecturer(monkeypatch):
    params, sql = _run(monkeypatch, "我喜欢学习汉语。", {70: ("我喜欢", (8.0, "", "", "", "ai"))})
    assert "'loi'" in sql and "d" not in params


def test_text_saved_after_grading_started_not_zero(monkeypatch):
    params, sql = _run(monkeypatch, "我喜欢学习汉语。", {})
    assert "'loi'" in sql and "d" not in params


def test_text_matches_graded_uses_ai_score(monkeypatch):
    params, sql = _run(monkeypatch, " 我喜欢学习汉语。 ", {70: ("我喜欢学习汉语。", (8.0, "tốt", "", "", "ai"))})
    assert "'hoan_tat'" in sql and params["d"] == 8.0


def test_blank_answer_scores_zero(monkeypatch):
    params, sql = _run(monkeypatch, None, {})
    assert "'hoan_tat'" in sql and "0)" in sql
