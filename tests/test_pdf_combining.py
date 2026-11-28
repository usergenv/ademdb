import fitz

from ademdb.notifications.telegram_legacy import create_combined_pdf


FIXTURES = __import__("pathlib").Path(__file__).parent / "fixtures" / "pdf_samples"


def test_combines_letter_first_and_cv_second(tmp_path, monkeypatch):
    letter = FIXTURES / "sample_motivation_letter_fictional.pdf"
    master_cv = FIXTURES / "sample_master_cv_fictional.pdf"
    expected = FIXTURES / "sample_application_combined_fictional.pdf"

    monkeypatch.setenv("ADEMDB_MASTER_CV", str(master_cv))

    letter_copy = tmp_path / "Motivation_Letter_TEST.pdf"
    letter_copy.write_bytes(letter.read_bytes())

    result = create_combined_pdf(tmp_path, "TEST")
    assert result is not None

    with fitz.open(result) as generated, fitz.open(expected) as reference:
        assert len(generated) == len(reference) == 2
        assert "Junior IT Support" in generated[0].get_text()
        assert "ALEX MARTIN" in generated[1].get_text()
        assert generated[0].get_text() == reference[0].get_text()
        assert generated[1].get_text() == reference[1].get_text()
