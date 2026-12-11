"""M1: Hồ sơ năng lực chỉ lấy bằng chứng thật (docs/02_quy_tac_nghiep_vu.md mục 2.1).

- Câu trống của bài Thi thử hết giờ và câu bài Đánh giá đầu vào không vào hồ sơ.
- Ngưỡng đạt chung: Viết/Dịch mặc định 6/10.
- Thanh kỹ năng chỉ tính tự làm đúng, dưới 5 câu thì "Chưa đủ dữ liệu".

Phần CSDL chạy trong một giao dịch rồi rollback, không để lại dữ liệu thử.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import text

from app.database.session import engine
from app.modules.practice.services import competency_service as cs


def _group(sk, tong, tu_dung, ho_tro=0):
    return {"ky_nang": sk, "tong": tong, "tu_lam_dung": tu_dung, "dung_nho_ho_tro": ho_tro}


class SkillCardsTest(unittest.TestCase):
    def test_small_sample_has_no_percent(self):
        card = cs.skill_cards([_group("nghe", 2, 2)], set())[1]
        self.assertEqual((card["ty_le_vung"], card["trang_thai_nhan"]), (None, "Chưa đủ dữ liệu"))

    def test_assisted_right_is_not_counted_as_right(self):
        card = cs.skill_cards([_group("doc", 10, 4, ho_tro=6)], set())[2]
        self.assertEqual(card["ty_le_vung"], 40)
        self.assertEqual(card["so_cau_nho_ho_tro"], 6)

    def test_placement_weak_skill_shows_before_practice_data(self):
        # Mới khảo sát xong, chưa luyện câu nào: kỹ năng yếu báo ngay, kỹ năng khác vẫn "Mới mở"
        cards = {c["ky_nang"]: c["trang_thai_nhan"] for c in cs.skill_cards([], {"nghe"})}
        self.assertEqual(cards["nghe"], "Cần ưu tiên bù")
        self.assertEqual(cards["doc"], "Mới mở")

    def test_writing_default_pass_mark_is_six(self):
        self.assertEqual(cs.pass_mark("viet_mo", None), 6.0)
        self.assertEqual(cs.pass_mark("chon_dap_an", None), 1.0)

    def test_placement_feedback_stays_in_assigned_level(self):
        nghe = {"thu_tu": 1, "cap_thu_tu": 1, "ky_nang": "nghe", "dang": "dien_chu",
                "nguong_dat": None, "trang_thai_thao_tac": "da_tra_loi", "diem": 1}
        doc = {**nghe, "thu_tu": 2, "ky_nang": "doc"}
        higher = {**doc, "thu_tu": 5, "cap_thu_tu": 2, "ky_nang": "viet", "diem": 0}
        retest = {**nghe, "thu_tu": 12, "diem": 0}
        self.assertEqual(cs._placement_feedback_at_level([nghe, doc, higher, retest], 1), ([], True))
        wrong = {**nghe, "diem": 0}
        self.assertEqual(cs._placement_feedback_at_level([wrong, doc, higher], 1), ([wrong], False))
        self.assertEqual(cs._placement_feedback_at_level([doc, higher], 1), ([], False))


class EvidenceMatrixTest(unittest.TestCase):
    def setUp(self):
        try:
            self.conn = engine.connect()
        except Exception as error:  # pragma: no cover - máy không có CSDL
            self.skipTest(f"Không kết nối được CSDL: {error}")
        self.trans = self.conn.begin()
        self.addCleanup(self.conn.close)
        self.addCleanup(self.trans.rollback)
        self.uid = self.conn.execute(text("SELECT id FROM nguoi_dung WHERE email = 'hv.thu@xianglingo.test'")).scalar()
        self.noi_dung_luyen_thi = self.conn.execute(text("SELECT id FROM noi_dung_luyen_thi WHERE loai = 'de_thi' LIMIT 1")).scalar()
        self.q = self.conn.execute(text("""
            SELECT id FROM cau_hoi
            WHERE cau_cha_id IS NULL AND ky_nang IS NOT NULL AND nhom_kien_thuc_id IS NOT NULL
              AND dang NOT IN ('viet_mo', 'dich_cau') LIMIT 1""")).scalar()
        if None in (self.uid, self.noi_dung_luyen_thi, self.q):
            self.skipTest("Thiếu tài khoản thử, đề thi hoặc câu hỏi")

    def _count(self):
        _, total = cs._load_competency_matrix(self.conn, self.uid, {})
        return total

    def _answer(self, tt, diem, loai_boc_cau=None):
        luot = int(self.conn.execute(text("""
            INSERT INTO luot_lam (nguoi_dung_id, bo_de_id, loai_boc_cau, trang_thai, nop_luc, ly_do_nop)
            VALUES (:u, :b, :lb, 'da_nop', NOW(), 'het_gio')"""),
            {"u": self.uid, "b": None if loai_boc_cau else self.noi_dung_luyen_thi, "lb": loai_boc_cau}).lastrowid)
        ans = int(self.conn.execute(text("""
            INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao, trang_thai_thao_tac)
            VALUES (:l, :q, 1, 1, :tt)"""), {"l": luot, "q": self.q, "tt": tt}).lastrowid)
        self.conn.execute(text("""
            INSERT INTO ket_qua_cham_cau_tra_loi (cau_tra_loi_id, lan, nguon, trang_thai, phien_ban_luu, diem)
            VALUES (:a, 1, 'code', 'hoan_tat', 1, :d)"""), {"a": ans, "d": diem})

    def test_blank_timeout_answer_is_not_evidence(self):
        before = self._count()
        self._answer("chua_thao_tac", 0)
        self.assertEqual(self._count(), before)

    def test_placement_answer_is_not_evidence(self):
        before = self._count()
        self._answer("da_tra_loi", 0, loai_boc_cau="danh_gia_dau_vao")
        self.assertEqual(self._count(), before)


if __name__ == "__main__":
    unittest.main()
