import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ademdb.core.offer import Offer
import ademdb.notifications.telegram_legacy as telegram


class TelegramNotifyEmailTests(unittest.TestCase):
    def run_notify_with_email(self, email_result=None, email_error=None, send_message_result=456):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            apps_dir = root / "Applications"
            app_dir = apps_dir / "TEST-0001"
            app_dir.mkdir(parents=True)

            db_path = root / "test.sqlite3"
            detail_json = json.dumps({
                "ref": "TEST-0001",
                "offer": {
                    "title": "Junior IT Support",
                    "employer": "Fictional Company",
                },
                "url": "https://example.invalid/apply",
            })

            conn = sqlite3.connect(db_path)
            conn.execute("""
                CREATE TABLE offers (
                    ref TEXT PRIMARY KEY,
                    title TEXT,
                    url TEXT,
                    listing_json TEXT,
                    detail_json TEXT,
                    notification_state TEXT DEFAULT 'pending',
                    telegram_message_id INTEGER
                )
            """)
            conn.execute("""
                INSERT INTO offers
                (ref, title, url, listing_json, detail_json)
                VALUES (?, ?, ?, ?, ?)
            """, (
                "TEST-0001",
                "Junior IT Support",
                "https://example.invalid/job",
                "{}",
                detail_json,
            ))
            conn.commit()
            conn.close()

            def get_test_db():
                db = sqlite3.connect(db_path)
                db.row_factory = sqlite3.Row
                return db

            email_mock = patch.object(
                telegram,
                "generate_email_draft",
                side_effect=email_error or None,
                return_value=email_result,
            )
            markup_mock = patch.object(
                telegram,
                "build_notify_markup",
                return_value={"mock": True},
            )
            send_message_mock = patch.object(
                telegram,
                "send_telegram_message",
                return_value=send_message_result,
            )

            with (
                patch.object(telegram, "APPS_DIR", apps_dir),
                patch.object(
                    telegram,
                    "get_top_candidates",
                    return_value=[{
                        "ref": "TEST-0001",
                        "title": "Junior IT Support",
                        "qwen_score": 8,
                        "deepseek_score": 7,
                    }],
                ),
                patch.object(telegram, "get_db", side_effect=get_test_db),
                patch.object(telegram, "validate_notification", return_value=(True, "OK")),
                patch.object(telegram, "generate_motivation_letter"),
                patch.object(telegram, "tailor_cv"),
                patch.object(
                    telegram,
                    "create_combined_pdf",
                    return_value=app_dir / "combined.pdf",
                ),
                patch.object(telegram, "get_application_method", return_value="Direct"),
                patch.object(telegram, "extract_email_from_detail", return_value="jobs@example.invalid"),
                email_mock as email_mock_call,
                markup_mock as markup_mock_call,
                send_message_mock as send_message_mock_call,
                patch.object(telegram, "send_telegram_document", return_value=123),
                patch.object(telegram, "generate_email_subject", return_value="Fallback subject"),
                patch.object(telegram, "generate_email_body", return_value="Fallback body"),
            ):
                telegram.cmd_notify(top_n=1)

            db = sqlite3.connect(db_path)
            state = db.execute(
                "SELECT notification_state, telegram_message_id FROM offers WHERE ref = ?",
                ("TEST-0001",),
            ).fetchone()
            db.close()

            return email_mock_call, markup_mock_call, send_message_mock_call, state

    def test_ai_email_draft_is_passed_to_telegram_markup(self):
        result = {
            "subject": "AI subject",
            "body": "AI email body",
        }

        email_mock, markup_mock, send_message_mock, state = self.run_notify_with_email(
            email_result=result,
        )

        self.assertTrue(email_mock.called)
        args, kwargs = markup_mock.call_args
        self.assertEqual(args[1], "AI subject")
        self.assertEqual(args[2], "AI email body")
        self.assertEqual(state, ("notified", 123))
        send_message_mock.assert_not_called()

    def test_email_generation_failure_uses_fallback(self):
        email_mock, markup_mock, send_message_mock, state = self.run_notify_with_email(
            email_error=RuntimeError("fake provider failure"),
        )

        self.assertTrue(email_mock.called)
        args, kwargs = markup_mock.call_args
        self.assertEqual(args[1], "Fallback subject")
        self.assertEqual(args[2], "Fallback body")
        self.assertEqual(state, ("notified", 123))
        send_message_mock.assert_not_called()


    def test_long_email_body_is_sent_as_plain_text_after_pdf(self):
        body = "Long email body. " * 40
        result = {"subject": "AI subject", "body": body}

        email_mock, markup_mock, send_message_mock, state = self.run_notify_with_email(
            email_result=result,
        )

        send_message_mock.assert_called_once_with(body, parse_mode=None)
        self.assertEqual(state, ("notified", 123))

    def test_long_body_send_failure_keeps_notification_state(self):
        body = "Long email body. " * 40
        result = {"subject": "AI subject", "body": body}

        email_mock, markup_mock, send_message_mock, state = self.run_notify_with_email(
            email_result=result,
            send_message_result=None,
        )

        send_message_mock.assert_called_once_with(body, parse_mode=None)
        self.assertEqual(state, ("notified", 123))

    def test_markup_omits_copy_button_for_body_over_256_characters(self):
        body = "x" * 257
        markup = telegram.build_notify_markup(
            "TEST-0001",
            "Email subject",
            body,
            "jobs@example.invalid",
        )

        buttons = [
            button
            for row in markup["inline_keyboard"]
            for button in row
        ]
        copy_texts = [
            button["copy_text"]["text"]
            for button in buttons
            if "copy_text" in button
        ]

        self.assertEqual(copy_texts, ["Email subject", "jobs@example.invalid"])


if __name__ == "__main__":
    unittest.main()
