"""Render a tailored CV text file as a professional A4 PDF using PyMuPDF."""

import os
import re
from html import escape
from pathlib import Path


def _detect_section(line: str) -> bool:
    """Check if a line looks like a section header (all caps, short, no bullets)."""
    stripped = line.strip()
    if not stripped or len(stripped) > 80:
        return False
    # Section headers are typically all uppercase and relatively short
    if stripped.isupper() and len(stripped) <= 60:
        return True
    # Also detect common section patterns
    lower = stripped.lower()
    section_patterns = [
        r'^(professional|personal|technical|work|education|experience|language|skill|certification|training|reference)',
        r'^(resumo|habilidades|experiência|formação|idiomas|certificação|objetivo)',
    ]
    for pat in section_patterns:
        if re.match(pat, lower):
            return True
    return False


def _detect_bullet(line: str) -> bool:
    """Check if a line is a bullet point."""
    stripped = line.strip()
    return bool(re.match(r'^[\u2022\-\*•]\s', stripped)) or stripped.startswith('•')


def _render_cv_html(text: str) -> str:
    """Convert CV text into styled HTML for PDF rendering."""
    lines = [l.rstrip() for l in text.splitlines()]

    html_parts = []
    html_parts.append('<!DOCTYPE html><html><head><meta charset="utf-8">')
    html_parts.append('''<style>
        @page { size: A4; margin: 50pt 45pt; }
        body {
            font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
            font-size: 10pt;
            line-height: 1.45;
            color: #1a1a1a;
            margin: 0;
            padding: 0;
        }
        h1 {
            font-size: 20pt;
            font-weight: 700;
            color: #1a1a1a;
            margin: 0 0 4pt 0;
            letter-spacing: 0.5pt;
            text-transform: uppercase;
        }
        h2 {
            font-size: 12pt;
            font-weight: 700;
            color: #1a1a1a;
            margin: 14pt 0 6pt 0;
            padding-bottom: 3pt;
            border-bottom: 1.5pt solid #1a1a1a;
            text-transform: uppercase;
            letter-spacing: 1pt;
        }
        h3 {
            font-size: 11pt;
            font-weight: 700;
            color: #1a1a1a;
            margin: 8pt 0 2pt 0;
        }
        p {
            margin: 2pt 0 4pt 0;
            line-height: 1.45;
        }
        .contact {
            font-size: 9pt;
            color: #444;
            margin: 2pt 0 8pt 0;
            line-height: 1.5;
        }
        .bullet {
            margin: 1pt 0 3pt 16pt;
            text-indent: -12pt;
            line-height: 1.4;
        }
        .bullet::before {
            content: "\\2022 ";
            font-weight: bold;
        }
        .section-subtitle {
            font-size: 9.5pt;
            color: #555;
            margin: 1pt 0 4pt 0;
            font-style: italic;
        }
        .inline-section {
            display: inline;
        }
    </style></head><body>''')

    i = 0
    in_section = False
    section_header = None

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            # Empty line - skip (we handle spacing explicitly)
            i += 1
            continue

        # Check for section header
        if _detect_section(stripped):
            # Close previous section context
            in_section = True
            section_header = stripped
            html_parts.append(f'<h2>{escape(stripped)}</h2>')
            i += 1
            continue

        # Check for bullet point
        if _detect_bullet(stripped):
            clean = re.sub(r'^[\u2022\-\*•]\s*', '', stripped)
            html_parts.append(f'<p class="bullet">{escape(clean)}</p>')
            i += 1
            continue

        # Check for contact line (contains | separators, email, phone patterns)
        if '|' in stripped and ('@' in stripped or 'http' in stripped.lower() or re.search(r'\+\d', stripped)):
            html_parts.append(f'<p class="contact">{escape(stripped)}</p>')
            i += 1
            continue

        # Check for LinkedIn URL alone
        if stripped.startswith('linkedin.com/') or stripped.startswith('https://linkedin.com/'):
            html_parts.append(f'<p class="contact">{escape(stripped)}</p>')
            i += 1
            continue

        # Check for nationality line
        if stripped.lower().startswith('nationality:') or stripped.lower().startswith('nacionalidade:'):
            html_parts.append(f'<p class="section-subtitle">{escape(stripped)}</p>')
            i += 1
            continue

        # Regular text - could be a job title, company name, period, description, etc.
        # Heuristic: if previous line was a section header and this is short, it might be a sub-header
        if in_section and len(stripped) < 60 and ':' in stripped and not stripped.startswith('•'):
            # Could be "Role | Period" or "Company - Location" format
            parts = stripped.split('|')
            if len(parts) >= 2:
                html_parts.append(f'<h3>{escape(parts[0].strip())}</h3>')
                if len(parts) > 1:
                    html_parts.append(f'<p class="section-subtitle">{escape("|".join(parts[1:]).strip())}</p>')
            else:
                parts = stripped.split(' - ')
                if len(parts) >= 2:
                    html_parts.append(f'<h3>{escape(parts[0].strip())}</h3>')
                    html_parts.append(f'<p class="section-subtitle">{escape(" - ".join(parts[1:]).strip())}</p>')
                else:
                    parts = stripped.split(' — ')
                    if len(parts) >= 2:
                        html_parts.append(f'<h3>{escape(parts[0].strip())}</h3>')
                        html_parts.append(f'<p class="section-subtitle">{escape(" — ".join(parts[1:]).strip())}</p>')
                    else:
                        html_parts.append(f'<p><strong>{escape(stripped)}</strong></p>')
            i += 1
            continue

        # Regular paragraph text
        html_parts.append(f'<p>{escape(stripped)}</p>')
        i += 1

    html_parts.append('</body></html>')
    return '\n'.join(html_parts)


def render_cv_pdf(
    text_path: str | Path,
    output_path: str | Path,
) -> Path:
    """Render CV text into a professional A4 PDF with proper styling."""
    import pymupdf

    source = Path(text_path).expanduser().resolve()
    destination = Path(output_path).expanduser().resolve()

    if not source.is_file():
        raise FileNotFoundError(f"CV text not found: {source}")

    text = source.read_text(encoding="utf-8").strip()
    if len(text) < 40:
        raise ValueError("CV text is empty or too short.")

    html_content = _render_cv_html(text)

    destination.parent.mkdir(parents=True, exist_ok=True)
    story = pymupdf.Story(html=html_content)
    writer = pymupdf.DocumentWriter(str(destination))

    page_rect = pymupdf.Rect(0, 0, 595, 842)
    content_rect = pymupdf.Rect(48, 45, 547, 797)

    try:
        page_count = 0
        more = True
        while more:
            page_count += 1
            if page_count > 20:
                raise ValueError("CV exceeds the 20-page safety limit.")

            page = writer.begin_page(page_rect)
            more, _ = story.place(content_rect)
            story.draw(page)
            writer.end_page()
    finally:
        writer.close()

    os.chmod(destination, 0o600)
    return destination


def render_profile_pdf(profile: dict, extracted: dict, output_path: str | Path) -> Path:
    """Render a reviewed profile as a two-column A4 CV (no letter content)."""
    import pymupdf

    def esc(value):
        return escape(str(value or ""))

    def section(title, content):
        if not content:
            return ""
        return f'<h2>{esc(title)}</h2>{content}'

    # Old imports occasionally put the section label (or PDF title) in the
    # candidate-name field. Never print that as the person's name.
    name = str(profile.get("name") or "").strip()
    if name.casefold() in {"profile", "cv", "curriculum vitae", "resume", "résumé"}:
        name = ""

    left = []
    if profile.get("summary"):
        left.append(section("Professional Summary", f'<p>{esc(profile["summary"])}</p>'))
    technical = extracted.get("technical_skills", extracted.get("skills", []))
    professional = extracted.get("professional_skills", [])
    if technical:
        left.append(section("Technical Skills", "<ul>" + "".join(f"<li>{esc(str(s).split(':', 1)[-1].strip())}</li>" for s in technical) + "</ul>"))
    if professional:
        left.append(section("Professional Skills", "<ul>" + "".join(f"<li>{esc(str(s).split(':', 1)[-1].strip())}</li>" for s in professional) + "</ul>"))
    education = extracted.get("education", [])
    if education:
        left.append(section("Education", "".join(f'<p><b>{esc(e.get("institution"))}</b><br>{esc(" · ".join(v for v in (e.get("degree", ""), e.get("field", "")) if v))}</p>' for e in education)))
    languages = extracted.get("languages", [])
    if languages:
        # Keep only levels explicitly present in the saved language data; do
        # not infer CEFR from labels such as "Fluent" or "Native".
        language_items = []
        for item in languages:
            for value in re.split(r"\s*[|;]\s*", str(item)):
                value = re.sub(r"^[•●▪*-]\s*", "", value).strip()
                if not value:
                    continue
                level = re.search(r"\b(?:A[12]|B[12]|C[12])\b", value, re.I)
                if level:
                    # A parenthetical label like "Beginner" repeats the CEFR
                    # level and is removed; the saved CEFR value remains exact.
                    value = re.sub(r"\s*\([^)]*\)", "", value).strip()
                language_items.append(f'<div class="language">{esc(value)}</div>')
        if language_items:
            left.append(section("Languages", "<ul>" + "".join(language_items) + "</ul>"))

    experiences = extracted.get("experiences", [])
    right = section("Professional Experience", "".join(
        f'<div class="job"><h3>{esc(e.get("role"))}</h3><p class="meta">{esc(e.get("company"))} · {esc(e.get("period"))}</p>'
        + ("<ul>" + "".join(f"<li>{esc(line)}</li>" for line in e.get("description", "").splitlines() if line.strip()) + "</ul>" if e.get("description") else "")
        + "</div>" for e in experiences
    ))
    contact = " · ".join(str(profile.get(k, "")).strip() for k in ("email", "phone", "linkedin") if profile.get(k))
    base_css = "body{font-family:Helvetica,Arial,sans-serif;font-size:8.5pt;color:#202b35;line-height:1.32;}"
    header_html = (f'<h1>{esc(name)}</h1>' if name else "") + (f'<p>{esc(contact)}</p>' if contact else "")
    column_css = base_css + "h2{font-size:9.5pt;color:#16736d;text-transform:uppercase;border-bottom:1px solid #9db5b2;padding-bottom:3pt;margin:9pt 0 5pt}h3{font-size:9.5pt;margin:6pt 0 1pt;color:#17324d}p{margin:2pt 0 4pt}.meta{color:#536575;font-size:8pt}ul{margin:2pt 0 5pt;padding-left:12pt}li{margin:1pt 0}.job{margin-bottom:5pt}.language{margin:2pt 0 4pt}"
    destination = Path(output_path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    page.insert_htmlbox(pymupdf.Rect(42, 35, 553, 112), header_html, css=base_css + "h1{font-size:21pt;color:#17324d;margin:0 0 4pt}p{color:#536575;font-size:8.5pt}")
    page.draw_line(pymupdf.Point(42, 122), pymupdf.Point(553, 122), color=(0.08, 0.45, 0.43), width=1.1)
    left_box = page.insert_htmlbox(pymupdf.Rect(42, 137, 190, 800), "".join(left), css=column_css, scale_low=0.78)
    right_box = page.insert_htmlbox(pymupdf.Rect(211, 137, 553, 800), right, css=column_css, scale_low=0.78)
    page.draw_line(pymupdf.Point(200, 137), pymupdf.Point(200, 800), color=(0.78, 0.82, 0.85), width=0.7)
    if left_box[0] < 0 or right_box[0] < 0:
        # Long CVs use a legible flowing layout instead of shrinking content into columns.
        document.close()
        blocks = [f"{profile.get('name', '')}", contact, "", "PROFESSIONAL SUMMARY", profile.get("summary", ""), "", "TECHNICAL SKILLS", *[f"• {s}" for s in skills], "", "PROFESSIONAL EXPERIENCE"]
        for e in experiences:
            blocks.extend([e.get("company", ""), " | ".join(v for v in (e.get("role", ""), e.get("period", "")) if v), *[f"• {d}" for d in e.get("description", "").splitlines()]])
        blocks.extend(["", "EDUCATION & TRAINING"])
        for e in education: blocks.extend([e.get("institution", ""), " - ".join(v for v in (e.get("degree", ""), e.get("field", "")) if v)])
        blocks.extend(["", "LANGUAGES", *[f"• {lang}" for lang in languages]])
        temp_source = destination.with_suffix(".txt")
        temp_source.write_text("\n".join(x for x in blocks if x is not None), encoding="utf-8")
        try: render_cv_pdf(temp_source, destination)
        finally: temp_source.unlink(missing_ok=True)
    else:
        document.set_metadata({"title": f"CV - {profile.get('name', '')}", "author": profile.get("name", "")})
        document.save(destination, garbage=4, deflate=True)
        document.close()
    os.chmod(destination, 0o600)
    return destination
