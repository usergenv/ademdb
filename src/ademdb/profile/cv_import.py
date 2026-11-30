"""Import text from a candidate CV into local, private ADEMDB data."""

from pathlib import Path
import os


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PROFILE_PATH = PROJECT_ROOT / "data" / "private" / "candidate_profile.txt"


def profile_data_to_text(data: dict) -> str:
    """Serialize a structured saved profile into factual plain text."""
    profile = data.get("profile", {})
    extracted = data.get("extracted", {})
    lines = [profile.get("name", "")]
    contacts = [profile.get(k, "") for k in ("email", "phone", "linkedin") if profile.get(k)]
    if contacts: lines.append(" | ".join(contacts))
    for title, value in (("PROFESSIONAL SUMMARY", profile.get("summary")),):
        if value: lines.extend(["", title, value])
    skill_sections = (
        ("TECHNICAL SKILLS", extracted.get("technical_skills", extracted.get("skills", []))),
        ("PROFESSIONAL SKILLS", extracted.get("professional_skills", [])),
        ("LANGUAGES", extracted.get("languages", [])),
    )
    for title, values in skill_sections:
        if values: lines.extend(["", title, *[f"• {v}" for v in values]])
    experiences = extracted.get("experiences", [])
    if experiences:
        lines.extend(["", "PROFESSIONAL EXPERIENCE"])
        for e in experiences:
            if e.get("company"): lines.append(e["company"])
            if e.get("role") or e.get("period"): lines.append(" | ".join(v for v in (e.get("role", ""), e.get("period", "")) if v))
            lines.extend(f"• {d}" for d in e.get("description", "").splitlines() if d.strip())
    education = extracted.get("education", [])
    if education:
        lines.extend(["", "EDUCATION & TRAINING"])
        for e in education:
            if e.get("institution"): lines.append(e["institution"])
            if e.get("degree") or e.get("field"): lines.append(" - ".join(v for v in (e.get("degree", ""), e.get("field", "")) if v))
    return "\n".join(line for line in lines if line)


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
