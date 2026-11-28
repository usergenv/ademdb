"""Import text from a candidate CV into local, private ADEMDB data."""

from pathlib import Path
import os


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PROFILE_PATH = PROJECT_ROOT / "data" / "private" / "candidate_profile.txt"


def extract_cv_text(cv_path: str | Path) -> str:
    """Extract readable text from a PDF or DOCX CV."""
    source = Path(cv_path).expanduser().resolve()

    if not source.is_file():
        raise FileNotFoundError(f"CV não encontrado: {source}")

    suffix = source.suffix.lower()

    if suffix == ".pdf":
        import pymupdf

        with pymupdf.open(source) as document:
            text = "\n".join(page.get_text() for page in document)

    elif suffix == ".docx":
        from docx import Document

        document = Document(source)
        parts = [paragraph.text for paragraph in document.paragraphs]

        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))

        text = "\n".join(parts)

    else:
        raise ValueError("Formato não suportado. Use PDF ou DOCX.")

    text = "\n".join(line.strip() for line in text.splitlines())
    text = "\n".join(line for line in text.splitlines() if line)
    text = text.strip()

    if len(text) < 40:
        raise ValueError(
            "Pouco texto foi extraído. O CV pode ser uma imagem digitalizada "
            "ou estar vazio."
        )

    return text


def import_cv(
    cv_path: str | Path,
    output_path: str | Path = DEFAULT_PROFILE_PATH,
) -> Path:
    """Extract a CV and store its text in a private local profile file."""
    text = extract_cv_text(cv_path)
    destination = Path(output_path).expanduser().resolve()

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text + "\n", encoding="utf-8")
    os.chmod(destination, 0o600)

    return destination
