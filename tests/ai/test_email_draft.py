import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from ademdb.writing.email_draft import generate_email_draft


class FakeProvider:
    def __init__(self):
        self.prompt = ""
        self.system_prompt = ""

    def generate_text(self, prompt, system_prompt, temperature=0.2):
        self.prompt = prompt
        self.system_prompt = system_prompt
        return json.dumps(
            {
                "subject": "Application – Junior IT Support – ADEM TEST-0001",
                "body": (
                    "Dear Hiring Team, I am applying for the Junior IT Support "
                    "position. Please find my CV and motivation letter attached."
                ),
            }
        )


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
                "Alex Martin. Fictional candidate. IT support training.",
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
        self.assertIn("Alex Martin", provider.prompt)
        self.assertIn("Junior IT Support", provider.prompt)
        self.assertIn("Do not invent", provider.system_prompt)
        self.assertEqual(result["subject"].split("ADEM ")[-1], "TEST-0001")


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
        self.assertIn('"details": {}', provider.prompt)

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
