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


if __name__ == "__main__":
    unittest.main()
