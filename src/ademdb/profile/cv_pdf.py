"""Render a tailored CV text file as a paginated PDF using PyMuPDF."""

import os
from html import escape
from pathlib import Path


def render_cv_pdf(
    text_path: str | Path,
    output_path: str | Path,
) -> Path:
    """Render CV text into a readable A4 PDF."""
    import pymupdf

    source = Path(text_path).expanduser().resolve()
    destination = Path(output_path).expanduser().resolve()

    if not source.is_file():
        raise FileNotFoundError(f"CV text not found: {source}")

    text = source.read_text(encoding="utf-8").strip()
    if len(text) < 40:
        raise ValueError("CV text is empty or too short.")

    paragraphs = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        safe_line = escape(line)
        if line.isupper() and len(line) <= 70:
            paragraphs.append(f'<h2>{safe_line}</h2>')
        else:
            paragraphs.append(f'<p>{safe_line}</p>')

    html = """
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        @page { size: A4; margin: 0; }
        body {
          font-family: sans-serif;
          font-size: 10.5pt;
          line-height: 1.25;
          color: #202124;
        }
        p {
          margin: 0 0 7pt 0;
          overflow-wrap: anywhere;
        }
        h2 {
          font-size: 12pt;
          margin: 12pt 0 5pt 0;
          font-weight: bold;
          color: #202124;
        }
      </style>
    </head>
    <body>
    """ + "\n".join(paragraphs) + """
    </body>
    </html>
    """

    destination.parent.mkdir(parents=True, exist_ok=True)
    story = pymupdf.Story(html=html)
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
