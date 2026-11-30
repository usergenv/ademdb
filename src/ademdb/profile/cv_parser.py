"""Heuristic, reviewable parsing for selectable-text CVs.

The parser keeps source periods alongside normalized date fields and does not
try to infer fields that are absent from the document.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict


SECTION_ALIASES = {
    "summary": {
        "profile", "professional profile", "career profile", "summary",
        "professional summary", "career summary", "about me", "objective",
        "professional objective", "perfil", "resumo", "resumo profissional",
    },
    "experience": {
        "experience", "work experience", "professional experience",
        "employment history", "career history", "employment", "work history",
        "experiencia", "experiencias profissionais", "experiencia profissional",
    },
    "education": {
        "education", "education & training", "education and training",
        "academic background", "academic history", "training", "formacao",
        "formacao academica", "formacao e treinamento",
    },
    "technical_skills": {
        "technical skills", "technical competencies", "technical expertise",
        "hard skills", "software skills", "it skills", "habilidades tecnicas",
        "competencias tecnicas",
    },
    "professional_skills": {
        "professional skills", "soft skills", "behavioral skills",
        "behavioural skills", "interpersonal skills", "personal skills",
        "habilidades comportamentais", "competencias comportamentais",
    },
    "skills": {"skills", "key skills", "core skills", "competencies", "competencias"},
    "languages": {"languages", "language skills", "idiomas", "linguas"},
}

_ALL_HEADERS = {alias for aliases in SECTION_ALIASES.values() for alias in aliases}
_GENERIC_HEADERS = {
    "certification", "certifications", "projects", "references", "awards", "activities",
    "interests", "publications", "volunteer experience", "additional information", "contact",
}
_NAME_STOP_WORDS = {
    "assistant", "associate", "administrator", "analyst", "architect", "career",
    "certification", "coordinator", "cybersecurity", "degree", "developer", "director",
    "education", "engineer", "experience", "institute", "intern", "internship",
    "junior", "laboratory", "lab", "manager", "networking", "operator", "professional",
    "project", "repair", "senior", "services", "skills", "specialist", "student",
    "support", "systems", "technical", "technician", "technology", "training", "university",
}
_TECHNICAL_TERMS = {
    "html", "css", "javascript", "python", "java", "linux", "windows", "network",
    "networking", "exploitation", "sql", "database", "cloud", "aws", "azure", "git",
    "support", "troubleshooting", "hardware", "software", "programming", "security",
    "cybersecurity", "office", "excel", "powerpoint", "ticket", "systems", "operating",
    "technical", "computer", "computerized", "remote", "server", "api", "docker",
}
_SOFT_TERMS = {
    "adaptability", "adaptable", "communication", "communicator", "teamwork", "team",
    "leadership", "collaboration", "creative", "creativity", "organization", "organised",
    "organized", "problem-solving", "problem", "solving", "customer", "interpersonal",
    "flexibility", "reliable", "reliability", "initiative", "time-management",
}
_JOB_TITLE_TERMS = _NAME_STOP_WORDS | {
    "accountant", "designer", "executive", "officer", "professor", "teacher", "consultant",
    "technologist", "sales", "marketing", "operations", "human", "resources", "legal",
}
_DATE_ATOM = r"(?:\d{1,2}[./]\d{4}|\d{4}|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{4}|present|current|now)"
_DATE_RANGE = re.compile(rf"^\s*({_DATE_ATOM})(?:\s*(?:-|–|—|to|until|a)\s*({_DATE_ATOM}))?\s*$", re.I)
_CEFR = re.compile(r"\b(A1|A2|B1|B2|C1|C2)\b", re.I)


def _plain(value: str) -> str:
    value = value.strip().strip(":;|•▪*- ")
    value = re.sub(r"\s+", " ", value)
    return value


def _key(value: str) -> str:
    value = _plain(value).casefold()
    value = "".join(char for char in unicodedata.normalize("NFKD", value) if not unicodedata.combining(char))
    value = re.sub(r"[&+]", " and ", value)
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def _section_header(line: str) -> tuple[str | None, bool]:
    value = _plain(line)
    normalized = _key(value)
    for section, aliases in SECTION_ALIASES.items():
        if normalized in aliases:
            return section, True

    # Treat conventional all-caps headings as section boundaries, but leave
    # plausible all-caps personal names for name recognition.
    if normalized in _GENERIC_HEADERS:
        return None, True
    return None, False


def _split_sections(text: str) -> tuple[dict[str, list[tuple[int, str]]], list[tuple[int, str]], list[str]]:
    sections: dict[str, list[tuple[int, str]]] = defaultdict(list)
    lines = [(index, _plain(raw)) for index, raw in enumerate(text.replace("\r", "\n").split("\n"))]
    lines = [(index, value) for index, value in lines if value]
    current: str | None = None
    for index, value in lines:
        section, is_header = _section_header(value)
        if is_header:
            current = section
            continue
        if current:
            sections[current].append((index, value))
    return sections, lines, [value for _, value in lines]


def _looks_like_name(value: str) -> bool:
    if len(value) > 48 or any(mark in value for mark in "@|/\\:•●▪·"):
        return False
    words = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'’-]*", value)
    if not 2 <= len(words) <= 4 or len(words) != len(value.split()):
        return False
    lowered = {word.casefold() for word in words}
    if lowered.intersection(_JOB_TITLE_TERMS):
        return False
    return all(word.isupper() or word[:1].isupper() or word.casefold() in {"da", "de", "do", "dos", "van", "von"} for word in words)


def _format_name(value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip())
    return value.title() if value.isupper() else value


def _extract_name(lines: list[tuple[int, str]], email: str) -> tuple[str, int | None]:
    explicit = re.compile(r"^(?:full\s+)?(?:candidate\s+)?name\s*[:\-]\s*(.+)$", re.I)
    for position, (index, line) in enumerate(lines):
        labelled = explicit.match(line)
        if labelled and _looks_like_name(labelled.group(1).strip()):
            return _format_name(labelled.group(1)), index
        if re.fullmatch(r"(?:full\s+)?(?:candidate\s+)?name\s*[:\-]?", line, re.I):
            following = " ".join(value for _, value in lines[position + 1:position + 3])
            if _looks_like_name(following):
                return _format_name(following), lines[position + 1][0]

    email_parts = set(re.findall(r"[a-z]+", email.partition("@")[0].casefold()))
    candidates: list[tuple[int, str, int]] = []
    for position, (index, line) in enumerate(lines):
        options = [(line, index)]
        if line.isupper() and len(line.split()) <= 3 and position + 1 < len(lines):
            next_line = lines[position + 1][1]
            if next_line.isupper() and len(next_line.split()) <= 3:
                options.append((f"{line} {next_line}", index))
        for value, candidate_index in options:
            if not _looks_like_name(value):
                continue
            words = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", value.casefold())
            score = 2 + len(words)
            if email_parts.intersection(words):
                score += 8
            if value.isupper():
                score += 1
            if position >= max(0, len(lines) - 8):
                score += 1
            previous = " ".join(text.casefold() for _, text in lines[max(0, position - 2):position])
            if any(label in previous for label in ("email", "phone", "contact", "linkedin")):
                score += 3
            candidates.append((score, value.title() if value.isupper() else value, candidate_index))
    if not candidates:
        return "", None
    candidates.sort(key=lambda item: (item[0], item[2]), reverse=True)
    return _format_name(candidates[0][1]), candidates[0][2]


def _is_contact_or_noise(line: str) -> bool:
    return bool(
        re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", line, re.I)
        or re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/", line, re.I)
        or re.match(r"^(?:address|location|phone|telephone|tel|email|nationality)\s*:", line, re.I)
        or re.match(r"^(?:full\s+)?name\s*:", line, re.I)
        or re.fullmatch(r"\+?[\d\s().-]{7,}", line)
    )


def _contact_values(text: str) -> dict[str, str]:
    email = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", text, re.I)
    phone = None
    for line in text.splitlines():
        candidate = re.search(r"(?:\+\s*)?\d[\d\s().-]{6,}\d", line)
        if candidate and not _period_fields(candidate.group(0)) and not re.fullmatch(r"\d{4}[-–—]\d{4}", candidate.group(0).strip()):
            digits = re.sub(r"\D", "", candidate.group(0))
            if 8 <= len(digits) <= 15:
                phone = candidate
                break
    linkedin = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/(?:in|pub)/[^\s|,;]+", text, re.I)
    return {
        "email": email.group(0) if email else "",
        "phone": re.sub(r"\s+", " ", phone.group(0)).strip() if phone else "",
        "linkedin": linkedin.group(0).rstrip(".,;") if linkedin else "",
    }


def _normalize_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    if value.casefold() in {"present", "current", "now"}:
        return "Present"
    month_year = re.fullmatch(r"(\d{1,2})[./](\d{4})", value)
    if month_year:
        return f"{month_year.group(2)}-{int(month_year.group(1)):02d}"
    named_month = re.fullmatch(r"([A-Za-z]+)\s+(\d{4})", value)
    if named_month:
        month_map = {"jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06", "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12"}
        month = named_month.group(1).casefold()[:3]
        if month in month_map:
            return f"{named_month.group(2)}-{month_map[month]}"
    return value if re.fullmatch(r"\d{4}", value) else None


def _period_fields(value: str) -> dict | None:
    match = _DATE_RANGE.fullmatch(_plain(value))
    if not match:
        return None
    start_raw, end_raw = match.groups()
    start = _normalize_date(start_raw)
    end = _normalize_date(end_raw)
    current = bool(end_raw and end_raw.casefold() in {"present", "current", "now"})
    if not end_raw and start_raw.casefold() in {"present", "current", "now"}:
        current, start, end = True, None, "Present"
    return {
        "period": _plain(value),
        "start_date": start,
        "end_date": end,
        "is_current": current,
    }


def _split_location(value: str) -> tuple[str, str]:
    for separator in (" | ", " — ", " – ", " - "):
        if separator in value:
            first, rest = value.split(separator, 1)
            if first.strip() and rest.strip():
                return first.strip(), rest.strip()
    return value.strip(), ""


def _inline_record(value: str, kind: str) -> dict | None:
    parts = [part.strip() for part in re.split(r"\s*\|\s*", value) if part.strip()]
    if len(parts) < 2:
        return None
    date_index = next((idx for idx, part in enumerate(parts) if _period_fields(part)), None)
    if date_index is None:
        return None
    period = _period_fields(parts[date_index])
    if kind == "experience":
        remaining = parts[:date_index] + parts[date_index + 1:]
        if not remaining:
            return None
        company, location = _split_location(remaining[0])
        role = " | ".join(remaining[1:])
        return {"company": company, "location": location, "role": role, "description": "", **period}
    remaining = parts[:date_index] + parts[date_index + 1:]
    institution, location = _split_location(remaining[0])
    degree = " | ".join(remaining[1:])
    return {"institution": institution, "location": location, "degree": degree, "field": "", "description": "", **period}


def _has_experience(record: dict | None) -> bool:
    return bool(record and any(record.get(key) for key in ("company", "role", "description")))


def _parse_experiences(rows: list[tuple[int, str]]) -> list[dict]:
    records: list[dict] = []
    current: dict | None = None

    def save() -> None:
        nonlocal current
        if _has_experience(current):
            records.append(current)
        current = None

    for position, (_, raw) in enumerate(rows):
        line = _plain(raw)
        inline = _inline_record(line, "experience")
        if inline:
            save()
            current = inline
            continue
        date_match = _period_fields(line)
        if date_match:
            if current and not current.get("period") and any(current.get(key) for key in ("company", "role", "description")):
                current.update(date_match)
                continue
            if current and current.get("period"):
                save()
            current = {"company": "", "location": "", "role": "", "description": "", **date_match}
            continue
        # Also recognize a date prefix followed by an employer on the same row.
        prefix = re.match(rf"^({_DATE_ATOM}(?:\s*(?:-|–|—|to|until|a)\s*{_DATE_ATOM})?)\s{{1,}}(.+)$", line, re.I)
        if prefix and _period_fields(prefix.group(1)):
            if current and current.get("period"):
                save()
            current = {"company": "", "location": "", "role": "", "description": "", **_period_fields(prefix.group(1))}
            line = prefix.group(2).strip()
        if current and current.get("period") and current.get("role") and current.get("description") and not re.match(r"^[•●▪·*-]\s*", line):
            following = rows[position + 1:position + 4]
            has_nearby_period = any(_period_fields(value) for _, value in following[:3])
            company_like = len(line) <= 90 and not re.search(r"[.!?]$", line)
            if has_nearby_period and company_like:
                save()
        if current is None:
            # Some selectable PDFs place employer/title before a date. Start a
            # record only when a nearby date confirms the entry structure.
            if any(_period_fields(value) for _, value in rows[position + 1:position + 4]):
                current = {"company": "", "location": "", "role": "", "description": "", "period": "", "start_date": None, "end_date": None, "is_current": False}
        if current is None:
            continue
        line = re.sub(r"^[•●▪·*-]\s*", "", line).strip()
        if not line:
            continue
        if not current.get("company"):
            company, location = _split_location(line)
            current["company"], current["location"] = company, location
        elif not current.get("role"):
            current["role"] = line
        else:
            current["description"] = "\n".join(filter(None, (current.get("description", ""), line)))
    save()

    # Avoid accidental duplicate entries from text extraction overlap.
    unique: list[dict] = []
    seen: set[tuple] = set()
    for record in records:
        key = tuple(re.sub(r"\s+", " ", str(record.get(field) or "")).casefold() for field in ("company", "role", "period", "description"))
        if key not in seen:
            seen.add(key)
            unique.append(record)
    return unique


def _parse_education(rows: list[tuple[int, str]]) -> list[dict]:
    records: list[dict] = []
    current: dict | None = None

    def save() -> None:
        nonlocal current
        if current and (current.get("institution") or current.get("degree") or current.get("description")):
            records.append(current)
        current = None

    for _, raw in rows:
        line = _plain(raw)
        inline = _inline_record(line, "education")
        if inline:
            save()
            records.append(inline)
            continue
        date_fields = _period_fields(line)
        if date_fields:
            if current and not current.get("period") and any(current.get(key) for key in ("institution", "degree", "field", "description")):
                current.update(date_fields)
                continue
            if current and current.get("period"):
                save()
            current = {"institution": "", "location": "", "degree": "", "field": "", "description": "", **date_fields}
            continue
        line = re.sub(r"^[•●▪·*-]\s*", "", line).strip()
        if not line:
            continue
        if current is None:
            # Pipe-separated education rows without a recognized date remain a
            # single degree record rather than disappearing.
            parts = [part.strip() for part in re.split(r"\s*\|\s*", line) if part.strip()]
            if len(parts) > 1:
                institution, location = _split_location(parts[0])
                records.append({"institution": institution, "location": location, "degree": " | ".join(parts[1:]), "field": "", "description": "", "period": "", "start_date": None, "end_date": None, "is_current": False})
            else:
                current = {"institution": line, "location": "", "degree": "", "field": "", "description": "", "period": "", "start_date": None, "end_date": None, "is_current": False}
        elif not current.get("institution"):
            current["institution"], current["location"] = _split_location(line)
        elif not current.get("degree"):
            current["degree"] = line
        elif not current.get("field"):
            if re.search(r"[.!?]$", line):
                current["description"] = line
            else:
                current["field"] = line
        else:
            current["description"] = "\n".join(filter(None, (current.get("description", ""), line)))
    save()
    unique: list[dict] = []
    seen: set[tuple] = set()
    for record in records:
        key = tuple(re.sub(r"\s+", " ", str(record.get(field) or "")).casefold() for field in ("institution", "degree", "period", "description"))
        if key not in seen:
            seen.add(key)
            unique.append(record)
    return unique


def _split_items(line: str) -> list[str]:
    line = re.sub(r"^[•▪·*-]\s*", "", line).strip()
    if not line:
        return []
    pieces = re.split(r"\s*[•▪]\s*|(?<!·)\s*·\s*(?!·)|\s*\|\s*|\s*;\s*|\s*,\s*", line)
    result = []
    for piece in pieces:
        value = _plain(piece)
        dots = re.search(r"([●○◦◉◯·★☆✓]{1,6})\s*$", value)
        if dots:
            value = value[:dots.start()].rstrip(" -–—:")
            count = len(dots.group(1))
            if value:
                value = f"{value} ({count}/5)"
        if len(value) > 1:
            result.append(value)
    return result


def _classify_skills(sections: dict[str, list[tuple[int, str]]]) -> tuple[list[str], list[str]]:
    technical: list[str] = []
    professional: list[str] = []
    for section in ("technical_skills", "professional_skills", "skills"):
        destination = technical if section == "technical_skills" else professional if section == "professional_skills" else None
        for _, line in sections.get(section, []):
            if _is_contact_or_noise(line):
                continue
            for item in _split_items(line):
                words = {word.casefold() for word in re.findall(r"[A-Za-zÀ-ÿ0-9+#.]+", item)}
                if destination is not None:
                    destination.append(item)
                elif words.intersection(_SOFT_TERMS) and not words.intersection({"linux", "windows", "html", "python", "java", "sql", "network", "networking", "hardware", "software", "database", "cloud", "server", "api", "docker"}):
                    professional.append(item)
                elif words.intersection(_TECHNICAL_TERMS):
                    technical.append(item)
                else:
                    professional.append(item)
    return list(dict.fromkeys(technical)), list(dict.fromkeys(professional))


def _parse_languages(rows: list[tuple[int, str]]) -> list[str]:
    languages: list[str] = []
    dot_levels = {1: "A1", 2: "A2", 3: "B1", 4: "B2", 5: "C2", 6: "C2"}
    for _, line in rows:
        for part in re.split(r"\s*\|\s*|\s*;\s*|\s*•\s*", line):
            value = _plain(part)
            if not value or _is_contact_or_noise(value) or _key(value) in {"name", "full name"}:
                continue
            markers = re.search(r"([●○◦◉◯·★☆]{1,6})\s*$", value)
            cefr = _CEFR.search(value)
            descriptive = re.search(r"\b(native|fluent|advanced|intermediate|basic|beginner|proficient|conversational)\b", value, re.I)
            if markers:
                label = value[:markers.start()].rstrip(" -–—:")
                level = dot_levels[min(len(markers.group(1)), 6)]
            elif cefr:
                label = value[:cefr.start()] + value[cefr.end():]
                label = label.strip(" -–—():")
                level = cefr.group(1).upper()
            elif descriptive:
                label = value[:descriptive.start()] + value[descriptive.end():]
                label = label.strip(" -–—():")
                level = descriptive.group(1).title()
            else:
                label, level = value, ""
            if len(label) > 40 or re.search(r"[.!?]$", label):
                continue
            item = f"{label} — {level}" if label and level else label
            if item and item.casefold() not in {existing.casefold() for existing in languages}:
                languages.append(item)
    return languages


def parse_cv_text(text: str) -> dict:
    """Convert extracted CV text to editable profile and experience records."""
    sections, lines, _ = _split_sections(text)
    contacts = _contact_values(text)
    name, name_index = _extract_name(lines, contacts["email"])
    name_indices = {name_index} if name_index is not None else set()
    name_tokens = {word.casefold() for word in re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", name)}
    for index, line in lines:
        line_tokens = {word.casefold() for word in re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", line)}
        if line_tokens and line_tokens.issubset(name_tokens) and len(line_tokens) <= 3:
            name_indices.add(index)
    if name_index is not None:
        candidate_line = next((line for index, line in lines if index == name_index), "")
        if candidate_line.isupper() and len(name.split()) > len(candidate_line.split()):
            next_line = next((line for index, line in lines if index > name_index), "")
            if next_line.isupper():
                name_indices.add(next(index for index, line in lines if index > name_index))
    for key, rows in list(sections.items()):
        sections[key] = [(index, line) for index, line in rows if index not in name_indices]

    summary_lines = []
    for index, line in sections.get("summary", []):
        if index in name_indices or _is_contact_or_noise(line) or _key(line) in {"name", "full name"}:
            continue
        if _section_header(line)[1]:
            break
        summary_lines.append(line)
    summary = re.sub(r"\s+", " ", " ".join(summary_lines)).strip()

    technical, professional = _classify_skills(sections)
    experiences = _parse_experiences(sections.get("experience", []))
    education = _parse_education(sections.get("education", []))
    languages = _parse_languages(sections.get("languages", []))

    return {
        "profile": {"name": name, **contacts, "summary": summary},
        "extracted": {
            "experiences": experiences,
            "education": education,
            "skills": technical,
            "technical_skills": technical,
            "professional_skills": professional,
            "languages": languages,
        },
    }
