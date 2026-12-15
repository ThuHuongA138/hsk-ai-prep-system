from unittest import TestCase
from unittest.mock import MagicMock, call, patch

from app.integrations.email.smtp_sender import EmailSendError
from app.modules.auth.services import request_password_reset as reset
from app.modules.auth.services import resend_verification as resend


class AuthEmailDeliveryTests(TestCase):
    def setUp(self):
        self.email = "hv@example.com"
        self.user = {
            "ma_nguoi_dung": 1,
            "email": self.email,
            "ho_ten": "Hoc vien",
            "trang_thai": 1,
            "email_xac_minh_luc": None,
            "mat_khau_bam": "hash",
        }
        self.flows = (
            (resend, resend.deliver_resend_verification, "send_verification_email"),
            (reset, reset.deliver_password_reset_email, "send_password_reset_email"),
        )

    def test_smtp_failure_keeps_existing_token(self):
        for module, deliver, mailer in self.flows:
            with self.subTest(module=module.__name__):
                session = MagicMock()
                db = session.return_value.__enter__.return_value
                with (
                    patch.object(module, "SessionLocal", session),
                    patch.object(module, "find_user_by_email", return_value=self.user) as find,
                    patch.object(module, mailer, side_effect=EmailSendError("SMTP failure")) as send,
                    patch.object(module, "issue_account_token") as issue,
                    self.assertLogs(module.logger, "WARNING"),
                ):
                    deliver(self.email)
                find.assert_called_once_with(db, self.email, for_update=True)
                send.assert_called_once()
                issue.assert_not_called()
                db.commit.assert_not_called()

    def test_smtp_success_precedes_token_replacement_and_commit(self):
        for module, deliver, mailer in self.flows:
            with self.subTest(module=module.__name__):
                session = MagicMock()
                db = session.return_value.__enter__.return_value
                trace = MagicMock()
                db.commit = trace.commit
                with (
                    patch.object(module, "SessionLocal", session),
                    patch.object(module, "find_user_by_email", return_value=self.user),
                    patch.object(module, mailer, trace.send),
                    patch.object(module, "issue_account_token", trace.issue),
                ):
                    deliver(self.email)
                self.assertEqual([c[0] for c in trace.mock_calls], ["send", "issue", "commit"])

    def test_verified_account_gets_no_verification_email(self):
        with (
            patch.object(resend, "SessionLocal"),
            patch.object(resend, "find_user_by_email", return_value={**self.user, "email_xac_minh_luc": "now"}),
            patch.object(resend, "send_verification_email") as send,
        ):
            resend.deliver_resend_verification(self.email)
        send.assert_not_called()

    def test_google_only_account_gets_google_instructions_without_a_token(self):
        with (
            patch.object(reset, "SessionLocal"),
            patch.object(reset, "find_user_by_email", return_value={**self.user, "mat_khau_bam": None}),
            patch.object(reset, "send_google_account_notice") as notice,
            patch.object(reset, "issue_account_token") as issue,
        ):
            reset.deliver_password_reset_email(self.email)
        self.assertEqual(notice.call_args, call(self.email, "Hoc vien"))
        issue.assert_not_called()
