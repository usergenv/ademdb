import json
import tempfile
import unittest
from pathlib import Path

from ademdb.core.offer import Offer
from ademdb.profile.motivation_letter import generate_motivation_letter


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "pdf_samples"


class FakeProvider:
    def __init__(self):
        self.calls = []

    def generate_text(self, prompt, system_prompt, temperature=0.2):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        return (
            "Dear Hiring Team,\n\n"
            "I would like to apply for the Junior IT Support position. "
            "My training in computer maintenance and my knowledge of "
            "hardware troubleshooting are relevant to this opportunity. "
            "I would welcome the opportunity to discuss my application "
            "and how my background could support your team.\n\n"
            "Kind regards,\nAlex Example"
        )


class MotivationLetterTests(unittest.TestCase):
    def test_generates_letter_text_and_pdf_from_fictional_data(self):
        provider = FakeProvider()
        offer = Offer(
            ref="LETTER-TEST-01",
            title="Junior IT Support",
            listing_json=json.dumps({"employer": "Example Company"}),
            detail_json=json.dumps({
                "description": "Provide first-line IT support.",
                "offer": {"employer": "Example Company"},
            }),
        )

        with tempfile.TemporaryDirectory() as tmp:
            output = generate_motivation_letter(
                offer=offer,
                output_dir=tmp,
                master_cv_path=FIXTURES / "sample_master_cv_fictional.pdf",
                provider=provider,
            )

            self.assertTrue(output.is_file())
            self.assertEqual(
                output.name,
                "Motivation_Letter_LETTER-TEST-01.pdf",
            )

            text_path = Path(tmp) / "Motivation_Letter_LETTER-TEST-01.txt"
            self.assertTrue(text_path.is_file())
            self.assertEqual(text_path.stat().st_mode & 0o777, 0o600)
            self.assertIn("Alex Example", text_path.read_text(encoding="utf-8"))
            # The first call is the generation step; the second is humanization.
            self.assertEqual(len(provider.calls), 2)
            first = provider.calls[0]
            self.assertIn("candidate_cv", first["prompt"])
            self.assertIn("Junior IT Support", first["prompt"])
            self.assertIn("Never invent", first["system_prompt"])

            import pymupdf
            with pymupdf.open(output) as pdf:
                text = "\n".join(page.get_text() for page in pdf)

            self.assertIn("Alex Example", text)
            self.assertIn("Junior IT Support", text)


if __name__ == "__main__":
    unittest.main()
