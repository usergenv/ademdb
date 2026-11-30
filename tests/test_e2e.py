"""Phase 3 end-to-end tests: full application flow from offer selection to Telegram notification."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "adem_jobs.sqlite3"
os.environ["ADEMDB_DATABASE"] = str(DB_PATH)


class FakeLMStudioProvider:
    """Mock LM Studio provider for deterministic end-to-end tests.

    Returns plain text by default; when the prompt contains 'email' or
    'subject', returns a JSON object with subject/body keys so that
    generate_email_draft can parse it.
    """

    def __init__(self):
        self.calls = []

    def generate_text(self, prompt, system_prompt, temperature=0.2):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt, "temperature": temperature})
        # Detect email-draft context by checking the prompt for JSON keys
        try:
            pdata = json.loads(prompt) if isinstance(prompt, str) else {}
        except (json.JSONDecodeError, TypeError):
            pdata = {}
        if pdata.get("language") == "English" and "vacancy" in pdata:
            # Email draft: return JSON with subject + body
            title = pdata["vacancy"].get("title", "Position")
            ref = pdata["vacancy"].get("reference", "REF")
            employer = pdata["vacancy"].get("employer", "Employer")
            return json.dumps({
                "subject": f"Application – {title} – ADEM {ref}",
                "body": (
                    f"Dear Hiring Team,\n\n"
                    f"I am writing to express my interest in the {title} position at {employer}. "
                    f"My background aligns well with the requirements of this role.\n\n"
                    f"Please find my CV and motivation letter attached. "
                    f"I look forward to discussing how my skills can contribute to your team.\n\n"
                    f"Kind regards,\nAlex Example"
                ),
            })
        # Default: plain text for CV/letter generation
        return (
            "Dear Hiring Team,\n\n"
            "I am writing to express my interest in the position. "
            "My background in IT support and hardware troubleshooting "
            "makes me a strong candidate for this role.\n\n"
            "Please find my CV attached. I look forward to discussing "
            "how my skills can contribute to your team.\n\n"
            "Kind regards,\nAlex Example"
        )


class EndToEndTests(unittest.TestCase):
    """End-to-end tests simulating the full application workflow."""

    def test_full_application_flow_for_one_offer(self):
        """Simulate: select offer → generate CV → generate letter → create combined PDF."""
        from ademdb.core.database import connect
        from ademdb.scoring.candidates import load_candidates
        from ademdb.core.offer import Offer
        from ademdb.profile.cv_tailor import tailor_cv
        from ademdb.profile.motivation_letter import generate_motivation_letter
        from ademdb.notifications.telegram_legacy import create_combined_pdf

        conn = connect(str(DB_PATH))
        try:
            candidates = load_candidates(conn, limit=5)
        finally:
            conn.close()

        self.assertGreater(len(candidates), 0, "Expected at least one candidate")

        # Pick first candidate
        candidate = candidates[0]
        ref = candidate["ref"]

        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp) / ref
            app_dir.mkdir(parents=True)

            # Build Offer model from candidate data
            offer = Offer(
                ref=ref,
                title=candidate["title"],
                listing_json=json.dumps({"employer": "Test Employer"}),
                detail_json=json.dumps({
                    "description": candidate.get("description", ""),
                    "offer": {
                        "employer": "Test Employer",
                        "domain": candidate.get("domain", ""),
                    },
                }),
            )

            provider = FakeLMStudioProvider()

            # Step 1: Generate tailored CV
            cv_txt_path = tailor_cv(
                offer=offer,
                output_dir=app_dir,
                master_cv_path=Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "pdf_samples" / "sample_master_cv_fictional.pdf",
                provider=provider,
            )
            self.assertTrue(cv_txt_path.is_file(), "CV TXT should be generated")

            cv_pdf_path = app_dir / f"CV_{ref}.pdf"
            self.assertTrue(cv_pdf_path.is_file(), "CV PDF should be generated")

            # Step 2: Generate motivation letter
            letter_pdf_path = generate_motivation_letter(
                offer=offer,
                output_dir=app_dir,
                master_cv_path=Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "pdf_samples" / "sample_master_cv_fictional.pdf",
                provider=provider,
            )
            self.assertTrue(letter_pdf_path.is_file(), "Motivation letter PDF should be generated")

            # Step 3: Create combined PDF (letter first, CV second)
            combined = create_combined_pdf(app_dir, ref, cv_pdf_path)
            self.assertIsNotNone(combined, "Combined PDF should be created")
            combined_path = Path(combined)
            self.assertTrue(combined_path.is_file(), "Combined PDF file should exist")

            # Step 4: Validate combined PDF has both documents
            import pymupdf
            with pymupdf.open(str(combined_path)) as pdf:
                page_count = len(pdf)
                first_page_text = pdf[0].get_text()
                # Second page might not exist if letter is multi-page
                second_page_text = pdf[1].get_text() if len(pdf) > 1 else ""

            self.assertGreaterEqual(page_count, 2, "Combined PDF should have at least 2 pages")
            self.assertIn("Alex Example", first_page_text, "First page should contain fictional candidate name (from letter)")
            self.assertIn("Alex Example", second_page_text, "Second page should contain fictional candidate name (from CV)")

    def test_email_draft_generation(self):
        """Test email draft generation with real offer data (mocked provider)."""
        from ademdb.core.offer import Offer
        from ademdb.writing.email_draft import generate_email_draft

        offer = Offer(
            ref="E2E-EMAIL-01",
            title="IT Support Specialist",
            listing_json=json.dumps({"employer": "Test Corp"}),
            detail_json=json.dumps({
                "description": "Provide IT support to employees.",
                "offer": {"employer": "Test Corp"},
                "application": {"emails": ["jobs@example.invalid"]},
            }),
        )

        draft = generate_email_draft(
            offer=offer,
            employer="Test Corp",
            detail_json_str=json.dumps({
                "description": "Provide IT support to employees.",
                "offer": {"employer": "Test Corp"},
                "application": {"emails": ["jobs@example.invalid"]},
            }),
            provider=FakeLMStudioProvider(),
        )

        self.assertIn("subject", draft)
        self.assertIn("body", draft)
        self.assertTrue(len(draft["subject"]) > 10, "Subject should be meaningful")
        self.assertTrue(len(draft["body"]) > 20, "Body should have substantial content")

    def test_telegram_markup_generation(self):
        """Test Telegram inline keyboard markup generation."""
        from ademdb.notifications.telegram_legacy import build_notify_markup

        markup = build_notify_markup(
            ref="TEST-001",
            email_subject="Application – IT Support – ADEM TEST-001",
            email_body="Dear Hiring Team, I am applying for the IT Support position.",
            email_recipient="jobs@example.invalid",
            application_url="https://adem.example.com/offer/TEST-001",
            is_submitted=False,
        )

        self.assertIn("inline_keyboard", markup)
        keyboard = markup["inline_keyboard"]

        # Should have copy subject button
        has_copy_subject = any(
            btn.get("copy_text", {}).get("text") == "Application – IT Support – ADEM TEST-001"
            for row in keyboard
            for btn in row
        )
        self.assertTrue(has_copy_subject, "Should have copy subject button")

        # Should have copy recipient button
        has_copy_recipient = any(
            btn.get("copy_text", {}).get("text") == "jobs@example.invalid"
            for row in keyboard
            for btn in row
        )
        self.assertTrue(has_copy_recipient, "Should have copy recipient button")

        # Should have submit button (not submitted yet)
        has_submit = any(
            btn.get("callback_data", "").startswith("/submit")
            for row in keyboard
            for btn in row
        )
        self.assertTrue(has_submit, "Should have submit button when not submitted")

    def test_telegram_markup_undo(self):
        """Test Telegram markup shows undo button after submission."""
        from ademdb.notifications.telegram_legacy import build_notify_markup

        markup = build_notify_markup(
            ref="TEST-001",
            email_subject="",
            email_body="",
            email_recipient="",
            application_url=None,
            is_submitted=True,
        )

        keyboard = markup["inline_keyboard"]
        has_undo = any(
            btn.get("callback_data", "").startswith("/undo")
            for row in keyboard
            for btn in row
        )
        self.assertTrue(has_undo, "Should have undo button when submitted")

    def test_combined_pdf_preserves_order(self):
        """Combined PDF must have motivation letter on first page(s), CV on subsequent pages."""
        from ademdb.notifications.telegram_legacy import create_combined_pdf
        import pymupdf
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            # Create a simple motivation letter PDF
            letter_path = app_dir / "Motivation_Letter_TEST.pdf"
            letter_text = app_dir / "Motivation_Letter_TEST.txt"
            letter_text.write_text("Dear Team,\n\nI am applying for this position.\n\nRegards,\nAlex Example", encoding="utf-8")

            # Use cv_pdf module to create the letter PDF
            from ademdb.profile.cv_pdf import render_cv_pdf
            render_cv_pdf(letter_text, letter_path)

            # Create a simple CV PDF
            cv_path = app_dir / "CV_TEST.pdf"
            cv_text = app_dir / "CV_TEST.txt"
            cv_text.write_text("Alex Example\nIT Support Specialist\nSkills: troubleshooting", encoding="utf-8")
            render_cv_pdf(cv_text, cv_path)

            combined = create_combined_pdf(app_dir, "TEST", cv_path)
            self.assertIsNotNone(combined)

            with pymupdf.open(str(combined)) as pdf:
                first_page = pdf[0].get_text()
                # First page should contain letter content
                self.assertIn("Dear Team", first_page)
                # Should not contain CV-specific content on first page
                self.assertNotIn("IT Support Specialist", first_page)

    def test_scoring_service_incremental_save(self):
        """Scoring service saves scores atomically and incrementally."""
        from ademdb.scoring.service import _save_scores
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmp:
            output_path = Path(tmp) / "scores.json"

            # Save initial scores
            scores1 = {"REF-001": {"career_score": 7, "job_score": 5}}
            _save_scores(output_path, scores1)
            self.assertTrue(output_path.exists())

            # Read and verify
            saved = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["REF-001"]["career_score"], 7)

            # No .tmp file should remain after successful save
            tmp_files = list(Path(tmp).glob("*.tmp"))
            self.assertEqual(len(tmp_files), 0, "No temporary files should remain")


if __name__ == "__main__":
    unittest.main()
