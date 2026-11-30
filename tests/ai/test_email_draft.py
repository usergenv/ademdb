import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from ademdb.writing.email_draft import generate_email_draft


class FakeProvider:
    def __init__(self):
        self.calls = []

    def generate_text(self, prompt, system_prompt, temperature=0.2):
        self.calls.append({"prompt": prompt, "system": system_prompt})
        # First call returns JSON (email draft); subsequent calls return plain text (humanizer).
        if len(self.calls) == 1:
            return json.dumps(
                {
                    "subject": "Application – Junior IT Support – ADEM TEST-0001",
                    "body": (
                        "Dear Hiring Team, I am applying for the Junior IT Support "
                        "position. Please find my CV and motivation letter attached."
                    ),
                }
            )
        return f"Improved: {prompt.strip()}"


class EmailDraftTests(unittest.TestCase):
    def test_generates_subject_and_body_using_profile_and_offer(self):
        provider = FakeProvider()
        offer = SimpleNamespace(
            ref="TEST-0001",
            title="Junior IT Support",
            url="https://example.invalid/job",
            listing_json=json.dumps({"employer": "Example Company"}),
        )

        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "profile.txt"
            profile.write_text(
                "Alex Example. Fictional candidate. IT support training.",
                encoding="utf-8",
            )

            result = generate_email_draft(
                offer=offer,
                employer="Example Company",
                detail_json_str=json.dumps(
                    {"description": "Fictional IT support vacancy"}
                ),
                profile_path=profile,
                provider=provider,
            )

        self.assertIn("subject", result)
        self.assertIn("body", result)
        # Call 1: draft generation; call 2: humanize body; call 3: humanize subject (generic).
        self.assertEqual(len(provider.calls), 3)
        first = provider.calls[0]
        self.assertIn("Alex Example", first["prompt"])
        self.assertIn("Junior IT Support", first["prompt"])
        self.assertIn("Do not invent", first["system"])


    def test_empty_detail_json_is_accepted(self):
        provider = FakeProvider()
        offer = SimpleNamespace(
            ref="TEST-0002",
            title="IT Support",
            url="https://example.invalid/job",
            listing_json="{}",
        )

        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "profile.txt"
            profile.write_text("Fictional candidate with IT support training.", encoding="utf-8")

            result = generate_email_draft(
                offer=offer,
                employer="",
                detail_json_str="",
                profile_path=profile,
                provider=provider,
            )

        self.assertTrue(result["subject"])
        self.assertTrue(result["body"])
        # First call contains the JSON prompt with details.
        first = provider.calls[0]
        self.assertIn('"details": {}', first["prompt"])

    def test_invalid_provider_json_raises_value_error(self):
        class InvalidProvider:
            def generate_text(self, prompt, system_prompt, temperature=0.2):
                return "not valid JSON"

        offer = SimpleNamespace(
            ref="TEST-0003",
            title="IT Support",
            url="https://example.invalid/job",
            listing_json="{}",
        )

        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "profile.txt"
            profile.write_text("Fictional candidate.", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "invalid email JSON"):
                generate_email_draft(
                    offer=offer,
                    detail_json_str="",
                    profile_path=profile,
                    provider=InvalidProvider(),
                )


if __name__ == "__main__":
    unittest.main()
