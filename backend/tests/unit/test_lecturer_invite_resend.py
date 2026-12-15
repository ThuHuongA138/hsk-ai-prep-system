from unittest import TestCase
from unittest.mock import MagicMock, patch

from app.modules.admin.services import lecturer_invite
from app.modules.auth.services.enforce_request_limit import RateLimitedError
from app.modules.common.service_errors import RuleError
from app.security.roles import Role


class LecturerInviteResendTests(TestCase):
    def setUp(self):
        self.db = MagicMock()
        self.row = {
            "email": "teacher@example.com",
            "ho_ten": "Teacher",
            "vai_tro_id": int(Role.GIANG_VIEN),
            "trang_thai": "hoat_dong",
            "co_mk": True,
            "giay_tu_khi_cap_link": None,
        }
        self.db.execute.return_value.mappings.return_value.first.return_value = self.row

    def resend(self):
        return lecturer_invite.resend_invite(self.db, 1, 2, "192.0.2.1")

    def test_smtp_failure_keeps_the_old_token_and_counts_the_request(self):
        with (
            patch.object(lecturer_invite, "check_and_record_request") as limit,
            patch.object(lecturer_invite, "_send_invite", return_value=False),
            patch.object(lecturer_invite, "issue_account_token") as issue,
            self.assertRaisesRegex(RuleError, "Liên kết cũ"),
        ):
            self.resend()

        limit.assert_called_once_with(self.db, lecturer_invite.PURPOSE, "teacher@example.com", "192.0.2.1")
        issue.assert_not_called()
        self.db.commit.assert_not_called()
        self.db.rollback.assert_called_once()

    def test_only_replaces_token_after_smtp_accepts_the_email(self):
        events = MagicMock()
        events.send.return_value = True
        self.db.commit = events.commit
        with (
            patch.object(lecturer_invite, "check_and_record_request", events.limit),
            patch.object(lecturer_invite, "_send_invite", events.send),
            patch.object(lecturer_invite, "issue_account_token", events.issue),
        ):
            result = self.resend()

        self.assertIn("Đã gửi lại", result["message"])
        self.assertEqual([entry[0] for entry in events.mock_calls], ["limit", "send", "issue", "commit"])

    def test_cooldown_after_initial_invitation_prevents_another_send(self):
        self.row["giay_tu_khi_cap_link"] = 2
        with (
            patch.object(lecturer_invite, "AUTH_RESEND_MIN_SECONDS", 60),
            patch.object(lecturer_invite, "check_and_record_request") as limit,
            patch.object(lecturer_invite, "_send_invite") as send,
            self.assertRaises(RateLimitedError) as error,
        ):
            self.resend()

        self.assertEqual(error.exception.retry_after_seconds, 58)
        limit.assert_not_called()
        send.assert_not_called()

    def test_shared_rate_limit_prevents_email_and_token_change(self):
        with (
            patch.object(lecturer_invite, "check_and_record_request", side_effect=RateLimitedError(None)),
            patch.object(lecturer_invite, "_send_invite") as send,
            patch.object(lecturer_invite, "issue_account_token") as issue,
            self.assertRaises(RateLimitedError),
        ):
            self.resend()

        send.assert_not_called()
        issue.assert_not_called()
