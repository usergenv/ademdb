import json
import tempfile
import unittest
from pathlib import Path

from ademdb.profile.humanizer import (
    humanize_letter,
    humanize_email,
    humanize_text,
)


class FakeProvider:
    """Return predictable improved text for testing."""

    def __init__(self):
        self.calls = []

    def generate_text(self, prompt, system_prompt, temperature=0.3):
        self.calls.append({"prompt": prompt[:120], "system": system_prompt[:80]})
        # Simulate a slightly improved version of the input.
        return f"Improved: {prompt.strip()}"


class HumanizerLetterTests(unittest.TestCase):
    def test_humanize_letter_improves_generic_text(self):
        provider = FakeProvider()
        letter = (
            "I am very interested in this position. "
            "I believe I would be a great fit because I have experience. "
            "I am the perfect candidate for this role."
        )
        result = humanize_letter(letter, provider=provider)

        self.assertIn("Improved:", result)
        self.assertEqual(len(provider.calls), 1)
        self.assertIn("system", provider.calls[0])

    def test_humanize_letter_short_text_returns_original(self):
        result = humanize_letter("Hi", provider=FakeProvider())
        self.assertEqual(result, "Hi")

    def test_humanize_letter_fallback_on_too_short_output(self):
        class ShortProvider:
            def generate_text(self, prompt, system_prompt, temperature=0.3):
                return "OK"

        result = humanize_letter(
            "This is a longer letter with enough content to not trigger the short fallback.",
            provider=ShortProvider(),
        )
        self.assertEqual(result, "This is a longer letter with enough content to not trigger the short fallback.")


class HumanizerEmailTests(unittest.TestCase):
    def test_humanize_email_improves_body(self):
        provider = FakeProvider()
        subject, body = humanize_email(
            "Candidate for Junior IT Support – Ref 804142",
            "Applying for the position. My CV includes relevant knowledge.",
            provider=provider,
        )

        self.assertIn("Improved:", body)
        # Non-generic subject is kept as-is.
        self.assertEqual(subject, "Candidate for Junior IT Support – Ref 804142")

    def test_humanize_email_rewrites_generic_subject(self):
        class SubjectProvider:
            calls = []

            def generate_text(self, prompt, system_prompt, temperature=0.3):
                self.calls.append({"prompt": prompt})
                return "Application for Junior IT Support Role – Ref 804142"

        provider = SubjectProvider()
        subject, body = humanize_email(
            "Job Application",
            "Applying for the position.",
            provider=provider,
        )

        self.assertIn("Junior IT Support", subject)
        self.assertEqual(len(provider.calls), 2)  # body + subject

    def test_humanize_email_short_body_returns_original(self):
        provider = FakeProvider()
        subject, body = humanize_email("Test", "Hi", provider=provider)
        self.assertEqual(body, "Hi")


class HumanizerTextTests(unittest.TestCase):
    def test_humanize_text_generic(self):
        provider = FakeProvider()
        text = "This is a generic paragraph that needs improvement."
        result = humanize_text(text, provider=provider)

        self.assertIn("Improved:", result)

    def test_humanize_text_short_returns_original(self):
        result = humanize_text("Short", provider=FakeProvider())
        self.assertEqual(result, "Short")


if __name__ == "__main__":
    unittest.main()
