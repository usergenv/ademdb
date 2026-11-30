import json
import tempfile
import unittest
from pathlib import Path

from ademdb.core.offer import Offer
from ademdb.profile.cv_tailor import tailor_cv
from ademdb.profile.cv_import import extract_cv_text


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "pdf_samples"


class FakeProvider:
    def __init__(self):
        self.prompt = None
        self.system_prompt = None

    def generate_text(self, prompt, system_prompt, temperature=0.2):
        self.prompt = prompt
        self.system_prompt = system_prompt
        return "Alex Example\nJunior IT Support\nSkills: troubleshooting and hardware support."


class CVTailorTests(unittest.TestCase):
    def test_tailor_cv_uses_master_and_offer_and_saves_private_text(self):
        provider = FakeProvider()
        offer = Offer(
            ref="TEST-0001",
            title="Junior IT Support",
            listing_json=json.dumps({"employer": "Example Company"}),
            detail_json=json.dumps({"requirements": ["IT support"]}),
        )

        with tempfile.TemporaryDirectory() as tmp:
            output = tailor_cv(
                offer=offer,
                output_dir=tmp,
                master_cv_path=FIXTURES / "sample_master_cv_fictional.pdf",
                provider=provider,
            )

            self.assertTrue(output.is_file())
            self.assertEqual(output.name, "CV_TEST-0001.txt")
            self.assertIn("master_cv", provider.prompt)
            self.assertIn("Junior IT Support", provider.prompt)
            self.assertIn("Never invent", provider.system_prompt)
            self.assertIn("Alex Example", output.read_text(encoding="utf-8"))
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)

            pdf_output = Path(tmp) / "CV_TEST-0001.pdf"
            self.assertTrue(pdf_output.is_file())

            import pymupdf
            with pymupdf.open(pdf_output) as pdf:
                extracted_pdf_text = "\\n".join(
                    page.get_text() for page in pdf
                )
            self.assertIn("Alex Example", extracted_pdf_text)
            self.assertIn("Junior IT Support", extracted_pdf_text)

    def test_tailor_cv_rejects_unmodified_or_unrelated_model_output(self):
        source_text = extract_cv_text(FIXTURES / "sample_master_cv_fictional.pdf")
        offer = Offer(ref="TEST-0002", title="Junior IT Support")

        class StaticProvider:
            def __init__(self, value):
                self.value = value

            def generate_text(self, **kwargs):
                return self.value

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "sem personalização"):
                tailor_cv(offer, tmp, master_cv_path=FIXTURES / "sample_master_cv_fictional.pdf",
                          provider=StaticProvider(source_text))
            with self.assertRaisesRegex(ValueError, "não menciona o cargo"):
                tailor_cv(offer, tmp, master_cv_path=FIXTURES / "sample_master_cv_fictional.pdf",
                          provider=StaticProvider("A factual but generic candidate document " * 4))


if __name__ == "__main__":
    unittest.main()
