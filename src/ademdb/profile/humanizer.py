"""Humanize generated application text while preserving factual accuracy."""

import json
from pathlib import Path

from ademdb.ai.providers.lm_studio import LMStudioProvider


SYSTEM_PROMPT = """
You are a professional writing editor specializing in job applications.

Your task is to improve the naturalness, specificity, and warmth of a
generated motivation letter or email draft — WITHOUT changing any facts.

STRICT RULES:
- Preserve every factual detail: names, dates, employers, skills,
  education, languages, certifications, achievements, contact info.
- Do not add new facts, qualifications, or motivations that are not
  already present in the original text.
- Remove generic filler phrases such as "I am the perfect candidate",
  "I am very interested", "I believe I would be a great fit".
- Replace vague claims with specific references from the text.
- Use natural sentence variety (mix short and long sentences).
- Keep the tone professional, sincere, and confident — never boastful.
- Maintain the original language of the text.
- Return ONLY the improved text, without commentary or placeholders.

If the text is already concise and specific, make only minimal improvements.
"""


def humanize_letter(
    letter_text: str,
    provider: LMStudioProvider | None = None,
) -> str:
    """Improve a motivation letter's tone and specificity."""
    if not letter_text or len(letter_text.strip()) < 40:
        return letter_text

    ai = provider or LMStudioProvider()
    improved = ai.generate_text(
        prompt=letter_text,
        system_prompt=SYSTEM_PROMPT,
        temperature=0.3,
    ).strip()

    # Fallback: if the model returns something too short, keep original.
    if len(improved) < len(letter_text) * 0.5:
        return letter_text

    return improved


def humanize_email(
    email_subject: str,
    email_body: str,
    provider: LMStudioProvider | None = None,
) -> tuple[str, str]:
    """Improve an application email's subject and body."""
    if not email_body or len(email_body.strip()) < 20:
        return email_subject, email_body

    ai = provider or LMStudioProvider()

    improved_body = ai.generate_text(
        prompt=email_body,
        system_prompt=SYSTEM_PROMPT,
        temperature=0.3,
    ).strip()

    if len(improved_body) < len(email_body) * 0.5:
        improved_body = email_body

    # Keep subject as-is unless it's generic.
    generic_subjects = [
        "Application",
        "Job Application",
        "Candidate Application",
        "My Application",
    ]
    if any(s in email_subject for s in generic_subjects):
        improved_subject = ai.generate_text(
            prompt=email_subject,
            system_prompt=(
                "Improve this email subject to be more specific and natural. "
                "Keep it under 80 characters. Return only the improved subject."
            ),
            temperature=0.3,
        ).strip()
        if len(improved_subject) < 10:
            improved_subject = email_subject
    else:
        improved_subject = email_subject

    return improved_subject, improved_body


def humanize_text(
    text: str,
    provider: LMStudioProvider | None = None,
) -> str:
    """Generic humanizer for any generated application text."""
    if not text or len(text.strip()) < 40:
        return text

    ai = provider or LMStudioProvider()
    improved = ai.generate_text(
        prompt=text,
        system_prompt=SYSTEM_PROMPT,
        temperature=0.3,
    ).strip()

    if len(improved) < len(text) * 0.5:
        return text

    return improved
