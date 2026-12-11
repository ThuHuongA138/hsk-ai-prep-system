"""Kiểm thử đơn vị bảo mật phiên đăng nhập (mục 3.3.1, 3.3.2 báo cáo).

- JWT mang phien_ban_phien (`pv`); token lệch phiên bản hoặc thiếu `pv` bị từ chối 401.
- Chặn dò mật khẩu đăng nhập: quá 5 lần sai / 15 phút theo email thì phải chờ.
- Đổi mật khẩu: lưu bản băm mới và tăng phien_ban_phien (hồi quy lỗi NameError trước đây).
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest
from unittest import mock

import jwt
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.modules.account_profile.services import profile_service
from app.modules.auth.services import authenticate_user as auth_svc, login_throttle, resend_verification as resend_svc
from app.security import current_user
from app.security.password_hasher import hash_password
from app.security.roles import Role
from app.security.token_issuer import create_access_token
from app.security.token_verifier import verify_access_token


def _user(pv: int, trang_thai: int = 1, email_da_xac_minh: int = 1, vai_tro: int = 1) -> dict:
    return {"ma_nguoi_dung": 7, "ho_ten": "Hoc vien", "email": "hv@example.com", "vai_tro": vai_tro,
            "trang_thai": trang_thai, "email_da_xac_minh": email_da_xac_minh, "phien_ban_phien": pv}


def _bearer(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


class TokenVersionTest(unittest.TestCase):
    def test_token_round_trip_keeps_user_and_session_version(self):
        self.assertEqual(verify_access_token(create_access_token(7, 3)), (7, 3))

    def test_token_without_version_claim_is_rejected(self):
        now = datetime.now(timezone.utc)
        legacy = jwt.encode({"sub": "7", "iat": now, "exp": now + timedelta(minutes=5)},
                            JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        self.assertIsNone(verify_access_token(legacy))

    def test_current_user_accepts_matching_version(self):
        with mock.patch.object(current_user, "find_user_by_id", return_value=_user(pv=2)):
            user = current_user.get_current_user(_bearer(create_access_token(7, 2)), db=None)
        self.assertEqual(user["ma_nguoi_dung"], 7)

    def test_current_user_rejects_revoked_token(self):
        # Khóa / đổi vai trò / đổi mật khẩu làm phien_ban_phien tăng từ 2 lên 3
        with mock.patch.object(current_user, "find_user_by_id", return_value=_user(pv=3)):
            with self.assertRaises(HTTPException) as ctx:
                current_user.get_current_user(_bearer(create_access_token(7, 2)), db=None)
        self.assertEqual(ctx.exception.status_code, 401)


class LoginThrottleTest(unittest.TestCase):
    def setUp(self):
        login_throttle._by_email.clear()
        login_throttle._by_ip.clear()

    def test_blocks_after_five_failures_and_resets_on_success(self):
        for _ in range(login_throttle.EMAIL_LIMIT - 1):
            login_throttle.record_failure("a@x.vn", "1.1.1.1")
        self.assertIsNone(login_throttle.retry_after_seconds("a@x.vn", "1.1.1.1"))
        login_throttle.record_failure("a@x.vn", "1.1.1.1")
        wait = login_throttle.retry_after_seconds("a@x.vn", "1.1.1.1")
        self.assertIsNotNone(wait)
        self.assertGreater(wait, 0)
        login_throttle.reset("a@x.vn")
        self.assertIsNone(login_throttle.retry_after_seconds("a@x.vn", "2.2.2.2"))

    def test_blocks_ip_trying_many_emails(self):
        for i in range(login_throttle.IP_LIMIT):
            login_throttle.record_failure(f"u{i}@x.vn", "9.9.9.9")
        self.assertIsNotNone(login_throttle.retry_after_seconds("new@x.vn", "9.9.9.9"))


class _Result:
    def __init__(self, value=None):
        self.value = value

    def scalar_one(self):
        return self.value


class _FakeDb:
    def __init__(self, stored_hash: str):
        self.stored_hash = stored_hash
        self.statements: list[tuple[str, dict]] = []
        self.committed = False

    def execute(self, statement, params=None):
        sql = str(statement)
        self.statements.append((sql, params or {}))
        return _Result(self.stored_hash if sql.strip().startswith("SELECT mat_khau_bam") else None)

    def commit(self):
        self.committed = True

    def rollback(self):
        pass


class ChangePasswordTest(unittest.TestCase):
    def setUp(self):
        profile_service._fails.clear()

    def test_change_password_saves_new_hash_and_bumps_session_version(self):
        db = _FakeDb(hash_password("MatKhauCu@123"))
        profile_service.change_password(db, 7, "MatKhauCu@123", "MatKhauMoi@456")
        updates = [(sql, p) for sql, p in db.statements if sql.strip().startswith("UPDATE nguoi_dung")]
        self.assertEqual(len(updates), 1)
        self.assertIn("phien_ban_phien = phien_ban_phien + 1", updates[0][0])
        self.assertTrue(updates[0][1]["h"].startswith("pbkdf2_sha256$"))
        self.assertTrue(db.committed)

    def test_change_password_rejects_same_password(self):
        db = _FakeDb(hash_password("MatKhauCu@123"))
        with self.assertRaises(profile_service.RuleError):
            profile_service.change_password(db, 7, "MatKhauCu@123", "MatKhauCu@123")


class EmailVerificationGateTest(unittest.TestCase):
    def _auth_row(self, verified: bool, role: int = int(Role.HOC_VIEN)) -> dict:
        return {
            "ma_nguoi_dung": 7,
            "ho_ten": "Hoc vien",
            "email": "hv@example.com",
            "vai_tro": role,
            "trang_thai": 1,
            "email_da_xac_minh": int(verified),
            "email_xac_minh_luc": "2026-12-07" if verified else None,
            "mat_khau_bam": hash_password("MatKhau@123"),
        }

    def test_unverified_student_with_right_password_raises_email_not_verified(self):
        with mock.patch.object(auth_svc, "find_user_by_email", return_value=self._auth_row(verified=False)):
            with self.assertRaises(auth_svc.EmailNotVerifiedError):
                auth_svc.authenticate_user(None, "hv@example.com", "MatKhau@123")

    def test_unverified_student_with_wrong_password_still_raises_invalid_credentials(self):
        with mock.patch.object(auth_svc, "find_user_by_email", return_value=self._auth_row(verified=False)):
            with self.assertRaises(auth_svc.InvalidCredentialsError):
                auth_svc.authenticate_user(None, "hv@example.com", "SaiMatKhau@123")

    def test_unverified_lecturer_can_still_authenticate_and_keep_session(self):
        row = self._auth_row(verified=False, role=int(Role.GIANG_VIEN))
        with mock.patch.object(auth_svc, "find_user_by_email", return_value=row):
            user = auth_svc.authenticate_user(None, "hv@example.com", "MatKhau@123")
        self.assertEqual(user["vai_tro"], int(Role.GIANG_VIEN))
        with mock.patch.object(current_user, "find_user_by_id",
                               return_value=_user(pv=1, email_da_xac_minh=0, vai_tro=int(Role.GIANG_VIEN))):
            me = current_user.get_current_user(_bearer(create_access_token(7, 1)), db=None)
        self.assertEqual(me["vai_tro"], int(Role.GIANG_VIEN))

    def test_current_user_blocks_unverified_student_token(self):
        with mock.patch.object(current_user, "find_user_by_id", return_value=_user(pv=1, email_da_xac_minh=0)):
            with self.assertRaises(HTTPException) as ctx:
                current_user.get_current_user(_bearer(create_access_token(7, 1)), db=None)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(ctx.exception.detail["ma_loi"], "EMAIL_CHUA_XAC_MINH")

    def test_resend_verification_by_email_issues_token_only_when_unverified(self):
        db = _FakeDb("")
        with mock.patch.object(resend_svc, "check_and_record_request"), \
                mock.patch.object(resend_svc, "find_user_by_email", return_value=self._auth_row(verified=False)), \
                mock.patch.object(resend_svc, "issue_account_token") as issue_tok:
            out = resend_svc.resend_verification(db, "HV@example.com", "1.2.3.4")
        self.assertIsNotNone(out["gui_email"])
        self.assertEqual(out["gui_email"]["email"], "hv@example.com")
        issue_tok.assert_called_once()
        self.assertTrue(db.committed)

        db2 = _FakeDb("")
        with mock.patch.object(resend_svc, "check_and_record_request"), \
                mock.patch.object(resend_svc, "find_user_by_email", return_value=self._auth_row(verified=True)), \
                mock.patch.object(resend_svc, "issue_account_token") as issue_tok2:
            out2 = resend_svc.resend_verification(db2, "HV@example.com", "1.2.3.4")
        self.assertIsNone(out2["gui_email"])
        issue_tok2.assert_not_called()


if __name__ == "__main__":
    unittest.main()
