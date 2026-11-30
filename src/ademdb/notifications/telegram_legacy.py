#!/usr/bin/env python3
"""
ADEMDB — Telegram notification, /adem notify, /adem enviados, submit/undo commands.

Usage:
    python adem_notify.py notify [--top N]          # Send top N prepared vacancies via Telegram
    python adem_notify.py enviados                   # List submitted applications
    python adem_notify.py callback <callback_data>   # Handle inline button callbacks
    python adem_notify.py status                     # Show project status summary

Database: configured by ADEMDB_DATABASE
Applications dir: configured by ADEMDB_APPLICATIONS_DIR
CV: generated per application from imported profile data
"""

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from ademdb.config import load_env
from ademdb.core.database import connect
from ademdb.core.offer import Offer
from ademdb.profile.cv_tailor import tailor_cv
from ademdb.profile.motivation_letter import generate_motivation_letter
from ademdb.writing.email_draft import generate_email_draft

# ── Paths and environment ─────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_env(PROJECT_ROOT / ".env")

DB_PATH = os.environ.get("ADEMDB_DATABASE", str(PROJECT_ROOT / "data" / "adem_jobs.sqlite3"))
APPS_DIR = Path(os.environ.get("ADEMDB_APPLICATIONS_DIR", str(PROJECT_ROOT / "data" / "Applications"))).expanduser()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

# ── Helpers ─────────────────────────────────────────────────────────────

def get_db():
    """Connect to the configured ADEMDB database."""
    load_env(PROJECT_ROOT / ".env")
    return connect(DB_PATH)



def now_iso():
    return datetime.now(timezone.utc).isoformat()


def _tg_api(method, chat_id=TELEGRAM_CHAT_ID, **kwargs):
    """Call Telegram Bot API method and return parsed JSON response."""
    import requests

    url = f"{TELEGRAM_API}/{method}"
    data = {**kwargs, "chat_id": chat_id}

    try:
        resp = requests.post(url, json=data, timeout=30)
        return resp.json()
    except Exception as e:
        print(f"Telegram API error ({method}): {e}", file=sys.stderr)
        return None


def send_telegram_message(
    text,
    chat_id=TELEGRAM_CHAT_ID,
    reply_markup=None,
    disable_preview=True,
    parse_mode="Markdown",
):
    """Send a message via Telegram Bot API (sendMessage)."""
    kwargs = {
        "text": text,
        "disable_web_page_preview": disable_preview,
        "reply_markup": json.dumps(reply_markup) if reply_markup else None,
    }
    if parse_mode:
        kwargs["parse_mode"] = parse_mode

    result = _tg_api("sendMessage", chat_id=chat_id, **kwargs)
    if result and result.get("ok"):
        return result["result"].get("message_id")
    print(f"Telegram sendMessage failed: {result}", file=sys.stderr)
    return None


def send_telegram_document(photo_path, caption="", chat_id=TELEGRAM_CHAT_ID, reply_markup=None):
    """Send a document (PDF) via Telegram Bot API (sendDocument)."""
    if not os.path.isfile(photo_path):
        print(f"File not found: {photo_path}", file=sys.stderr)
        return None

    import requests

    url = f"{TELEGRAM_API}/sendDocument"
    files = {"document": (os.path.basename(photo_path), open(photo_path, "rb"), "application/pdf")}
    data = {
        "chat_id": chat_id,
        "caption": caption,
        "parse_mode": "Markdown",
    }
    if reply_markup:
        data["reply_markup"] = json.dumps(reply_markup)

    try:
        resp = requests.post(url, files=files, data=data, timeout=60)
        result = resp.json()
        if result.get("ok"):
            return result["result"].get("message_id")
        print(f"Telegram sendDocument failed: {result}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"Telegram sendDocument error: {e}", file=sys.stderr)
        return None


def update_telegram_message(chat_id, message_id, text, reply_markup=None):
    """Edit an existing Telegram message (caption + buttons)."""
    result = _tg_api(
        "editMessageText",
        chat_id=chat_id,
        message_id=message_id,
        text=text,
        parse_mode="Markdown",
        reply_markup=json.dumps(reply_markup) if reply_markup else None,
    )
    return result and result.get("ok")


def update_telegram_caption(chat_id, message_id, caption):
    """Edit the caption of a document message."""
    result = _tg_api(
        "editMessageCaption",
        chat_id=chat_id,
        message_id=message_id,
        caption=caption,
        parse_mode="Markdown",
        reply_markup=json.dumps({"inline_keyboard": []}) if not caption else None,
    )
    return result and result.get("ok")


def update_telegram_buttons(chat_id, message_id, reply_markup):
    """Update inline keyboard buttons on an existing message."""
    result = _tg_api(
        "editMessageReplyMarkup",
        chat_id=chat_id,
        message_id=message_id,
        reply_markup=json.dumps(reply_markup),
    )
    return result and result.get("ok")


# ── Email & Subject/Body Generation ─────────────────────────────────────

def extract_email_from_detail(detail_json_str):
    """Extract application email from the offer's detail JSON."""
    if not detail_json_str:
        return None
    try:
        detail = json.loads(detail_json_str)
    except (json.JSONDecodeError, TypeError):
        return None

    # Check application field for emails
    app = detail.get("application", {})
    if isinstance(app, dict):
        emails = app.get("emails", [])
        if emails:
            return emails[0]

    # Search the full JSON for email patterns (filter out ADEM/noreply)
    import re as re2
    text = json.dumps(detail)
    emails = re2.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    filtered = [e for e in emails if "adem" not in e.lower() and "noreply" not in e.lower()]
    return filtered[0] if filtered else None


def get_application_method(detail_json_str):
    """Determine the application method from offer data."""
    if not detail_json_str:
        return "Email (not verified)"

    try:
        detail = json.loads(detail_json_str)
    except (json.JSONDecodeError, TypeError):
        return "Email (not verified)"

    offer = detail.get("offer", {})
    offer_type = offer.get("offerType", "")

    if not offer_type:
        return "Email (not verified)"

    ot_lower = offer_type.lower()
    if "directe" in ot_lower or "direct" in ot_lower:
        email = extract_email_from_detail(detail_json_str)
        return f"Email: {email}" if email else "Direct application — email not found"
    elif "présélection" in ot_lower or "presélection" in ot_lower or "pre-selection" in ot_lower:
        return "ADEM preselection required"
    elif "réservée" in ot_lower or "reserved" in ot_lower:
        return "Reserved to registered candidates"
    else:
        email = extract_email_from_detail(detail_json_str)
        return f"Email: {email}" if email else "Application method not verified"


def generate_email_subject(title, ref):
    """Generate a personalized email subject for the vacancy."""
    # Clean up title - remove extra spaces and (m/f/x/) variants
    clean_title = re.sub(r'\s*\([^)]*\)\s*$', '', title).strip()
    return f"Application – {clean_title} – ADEM {ref}"


def generate_email_body(title, ref, employer, detail_json_str):
    """Create a short application message using only facts present in the CV."""
    try:
        detail = json.loads(detail_json_str) if detail_json_str else {}
        description = detail.get("description", "")
    except (json.JSONDecodeError, TypeError):
        description = ""

    profile_path = Path(
        os.environ.get(
            "ADEMDB_PROFILE_PATH",
            str(PROJECT_ROOT / "data" / "private" / "candidate_profile.txt"),
        )
    ).expanduser()

    try:
        profile_text = profile_path.read_text(encoding="utf-8").lower()
    except OSError:
        profile_text = ""

    verified_skills = []
    skill_keywords = [
        ("IT support", ("it support", "helpdesk", "service desk", "suporte técnico", "suporte informático", "support informatique")),
        ("hardware troubleshooting", ("hardware troubleshooting", "troubleshooting", "computer repair", "montagem e manutenção", "manutenção de computadores")),
        ("networking", ("networking", "computer network", "redes", "réseau informatique")),
        ("cybersecurity", ("cybersecurity", "cyber security", "cyber segurança", "cibersegurança", "tryhackme")),
        ("Windows/Linux", ("windows", "linux")),
        ("customer service", ("customer service", "atendimento ao cliente", "service client")),
    ]

    for label, keywords in skill_keywords:
        if any(keyword in profile_text for keyword in keywords):
            verified_skills.append(label)

    clean_title = re.sub(r"\\s*\\([^)]*\\)\\s*$", "", title).strip()
    body = f"Applying for {clean_title} (ADEM {ref})."

    if verified_skills:
        skills = ", ".join(verified_skills[:2])
        body += f" My CV includes relevant knowledge of {skills}."

    body += " Please find my CV and motivation letter attached. Kind regards,"
    return body


# ── Candidate & Application Helpers ─────────────────────────────────────

def get_scores_file():
    """Return the path to qwen_scores.json (primary) or _final_results.json (fallback)."""
    scores_path = Path(os.environ.get("ADEMDB_SCORE_OUTPUT", str(PROJECT_ROOT / "data" / "qwen_scores.json"))).expanduser()
    if scores_path.exists():
        return scores_path
    legacy_path = Path(os.environ.get("ADEMDB_RESULTS_FILE", str(PROJECT_ROOT / "data" / "_final_results.json"))).expanduser()
    if legacy_path.exists():
        return legacy_path
    return None


def get_top_candidates(limit=10):
    """Get top-scoring candidates from qwen_scores.json (primary) or _final_results.json (fallback).

    Uses career_score + job_score for ranking when available.
    Falls back to legacy combined score format when only _final_results.json exists.
    """
    scores_file = get_scores_file()
    if not scores_file:
        print("ERROR: No scoring file found (qwen_scores.json or _final_results.json)", file=sys.stderr)
        return []

    with open(scores_file) as f:
        all_data = json.load(f)

    # Handle both dict format (qwen_scores.json) and list format (_final_results.json)
    if isinstance(all_data, dict):
        candidates = list(all_data.values())
    elif isinstance(all_data, list):
        candidates = all_data
    else:
        print(f"ERROR: Unexpected scoring file format: {type(all_data)}", file=sys.stderr)
        return []

    scored = []
    for c in candidates:
        ref = str(c.get("ref", ""))
        if not ref:
            continue

        # Try new format (qwen_scores.json): career_score + job_score
        career = c.get("career_score")
        job = c.get("job_score")
        if isinstance(career, int) and isinstance(job, int):
            combined = career + job  # Simple sum for ranking
            scored.append({
                "ref": ref,
                "title": c.get("title", "Unknown"),
                "career_score": career,
                "job_score": job,
                "combined_score": combined,
                "reason": c.get("reason", ""),
                "key_requirements": c.get("key_requirements", ""),
                "barriers": c.get("barriers", ""),
            })
        else:
            # Fallback to legacy format (_final_results.json)
            qwen_score = int(c.get("qwen_score", 0))
            deepseek_score = int(c.get("deepseek_score", 0))
            agrees = c.get("agrees_with_qwen", False)
            combined = qwen_score * 0.6 + deepseek_score * 0.4
            if agrees:
                combined += 1.0
            scored.append({**c, "combined_score": combined})

    scored.sort(key=lambda x: x["combined_score"], reverse=True)
    return scored[:limit]


def create_combined_pdf(app_dir, ref, generated_cv_path=None):
    """Combine the motivation letter and tailored CV (letter first)."""
    import fitz

    app_dir = Path(app_dir)
    letter_path = app_dir / f"Motivation_Letter_{ref}.pdf"
    generated_path = (
        Path(generated_cv_path).expanduser()
        if generated_cv_path
        else app_dir / f"CV_{ref}.pdf"
    )
    master_cv = Path(
        os.environ.get(
            "ADEMDB_MASTER_CV",
            str(PROJECT_ROOT / "data" / "private" / "master_cv.pdf"),
        )
    ).expanduser()
    cv_path = generated_path if generated_path.is_file() else master_cv
    combined_path = app_dir / f"Application_{ref}_Combined.pdf"

    if not letter_path.is_file() or not cv_path.is_file():
        print(
            f"Missing motivation letter ({letter_path}) or CV ({cv_path}). "
            "Set ADEMDB_MASTER_CV or provide a generated CV.",
            file=sys.stderr,
        )
        return None

    try:
        with fitz.open(str(letter_path)) as letter_doc, fitz.open(str(cv_path)) as cv_doc:
            combined = fitz.open()
            combined.insert_pdf(letter_doc)
            combined.insert_pdf(cv_doc)
            combined.save(str(combined_path))
            combined.close()

        return str(combined_path) if combined_path.is_file() else None
    except Exception as e:
        print(f"PDF merge error for {ref}: {e}", file=sys.stderr)
        return None


# ── Button Builders ─────────────────────────────────────────────────────

def build_notify_markup(ref, email_subject, email_body, email_recipient, application_url=None, is_submitted=False):
    """Build inline keyboard with copy-text buttons + submit/undo callbacks.

    Uses Telegram's native copyText button type for subject/body/recipient.
    Buttons are designed for the user workflow:
      Copy subject → Copy body → Copy recipient → Attach PDF → Send email → Mark as sent
    """
    buttons = []

    # Row 1: Copy subject
    buttons.append([{
        "text": "📋 Copy subject",
        "copy_text": {"text": email_subject}
    }])

    # Row 2: Copy email body (Telegram copyText limit is 256 characters)
    if email_body and len(email_body) <= 256:
        buttons.append([{
            "text": "📋 Copy email body",
            "copy_text": {"text": email_body}
        }])

    # Row 3: Copy recipient (only if available)
    if email_recipient:
        buttons.append([{
            "text": "📋 Copy recipient",
            "copy_text": {"text": email_recipient}
        }])

    # Row 4: Open application link (if available)
    if application_url:
        buttons.append([{
            "text": "🔗 Open application",
            "url": application_url
        }])

    # Row 5: Submit / Undo action
    if is_submitted:
        buttons.append([{"text": "↩️ Undo sent", "callback_data": f"/undo {ref}"}])
    else:
        buttons.append([{"text": "✅ Mark as sent", "callback_data": f"/submit {ref}"}])

    return {"inline_keyboard": buttons}


def build_enviados_markup(ref):
    """Build inline keyboard for enviado list item."""
    return {"inline_keyboard": [[{"text": "↩️ Remove from sent", "callback_data": f"/undo {ref}"}]]}


# ── Validation ──────────────────────────────────────────────────────────

def validate_notification(ref, title, employer, detail_json_str):
    """Validate that all data belongs to the same ADEM reference.

    Returns (ok: bool, reason: str). If ok is False, do not send the notification.
    """
    if not ref or not isinstance(ref, str) or not ref.strip():
        return False, "Empty reference"

    if not title or not isinstance(title, str) or not title.strip():
        return False, f"Reference {ref}: empty title"

    # Verify detail_json is valid and contains matching ref
    try:
        detail = json.loads(detail_json_str) if detail_json_str else {}
    except (json.JSONDecodeError, TypeError):
        return False, f"Reference {ref}: invalid detail JSON"

    detail_ref = str(detail.get("ref", ""))
    if detail_ref and detail_ref != ref:
        return False, f"Reference {ref}: detail JSON has mismatched ref {detail_ref}"

    offer = detail.get("offer", {})
    offer_title = offer.get("title", "")
    if offer_title and title not in offer_title and offer_title not in title:
        return False, f"Reference {ref}: title mismatch (DB='{title}', offer='{offer_title}')"

    # Verify employer consistency
    if employer:
        offer_employer = offer.get("employer", "")
        if offer_employer and employer != offer_employer:
            return False, f"Reference {ref}: employer mismatch (DB='{employer}', offer='{offer_employer}')"

    return True, "OK"


# ── Commands ────────────────────────────────────────────────────────────

def cmd_notify(top_n=5):
    """Send top N prepared vacancies via Telegram with copy-text button menu.

    Scans beyond the initial top_n to find non-notified candidates.
    Each vacancy gets exactly one notification with inline copy buttons.
    """
    print(f"📤 Sending up to {top_n} prepared applications via Telegram...")

    # Get enough candidates to account for already-notified ones
    all_candidates = get_top_candidates(limit=top_n * 5)
    if not all_candidates:
        print("No candidates found in _final_results.json")
        return

    conn = get_db()
    sent_count = 0
    skipped_count = 0

    for candidate in all_candidates:
        ref = str(candidate["ref"])
        title = candidate.get("title", "Unknown")
        qwen_score = candidate.get("qwen_score", "?")
        deepseek_score = candidate.get("deepseek_score", "?")

        app_dir = APPS_DIR / ref
        if not app_dir.exists():
            print(f"  ⏭️ {ref} — No application folder")
            skipped_count += 1
            continue

        row = conn.execute(
            "SELECT * FROM offers WHERE ref = ?", (ref,)
        ).fetchone()

        if not row:
            print(f"  ⏭️ {ref} — Not in database")
            skipped_count += 1
            continue

        if row["notification_state"] == "notified":
            print(f"  ⏭️ {ref} — Already notified")
            skipped_count += 1
            continue

        # Get employer and detail info
        detail_json = row["detail_json"] or ""
        employer = ""
        try:
            if detail_json:
                detail = json.loads(detail_json)
                employer = detail.get("offer", {}).get("employer", "")
        except (json.JSONDecodeError, TypeError):
            pass

        # Validate all data belongs to the same reference
        ok, reason = validate_notification(ref, title, employer, detail_json)
        if not ok:
            print(f"  ⏭️ {ref} — Validation failed: {reason}")
            skipped_count += 1
            continue

        # Generate the motivation letter and fact-preserving CV using local LM Studio.
        try:
            offer_model = Offer.from_row(row)
            generate_motivation_letter(offer_model, app_dir)
            tailor_cv(offer_model, app_dir)
        except Exception as exc:
            print(f"  ❌ {ref} — Application document generation failed: {exc}")
            skipped_count += 1
            continue

        # Build combined PDF: motivation letter first, tailored CV second.
        combined_path = create_combined_pdf(app_dir, ref, app_dir / f"CV_{ref}.pdf")
        if not combined_path:
            print(f"  ❌ {ref} — Failed to create combined PDF")
            continue

        # Extract application URL from detail_json
        app_url = ""
        try:
            if detail_json:
                dj = json.loads(detail_json)
                app_url = dj.get("url", "")
        except (json.JSONDecodeError, TypeError):
            pass

        # Generate email content (always, even for preselection vacancies)
        score_info = f"QWEN: {qwen_score}/10 | DeepSeek: {deepseek_score}/10"
        application_method = get_application_method(detail_json)
        email_recipient = extract_email_from_detail(detail_json)
        try:
            email_draft = generate_email_draft(
                offer_model,
                employer=employer,
                detail_json_str=detail_json,
            )
            email_subject = email_draft['subject']
            email_body = email_draft['body']
        except Exception as exc:
            print(f'  ⚠️ {ref} — AI email draft failed; using fallback: {exc}')
            email_subject = generate_email_subject(title, ref)
            email_body = generate_email_body(title, ref, employer, detail_json)

        # Build short caption for the document (under 1024 chars)
        recipient_display = f"`{email_recipient}`" if email_recipient else "No direct email available — ADEM preselection"
        app_link_text = f"[Open application page]({app_url})" if app_url else "Application link not available"
        caption = (
            f"🔔 *APPLICATION READY*\n\n"
            f"📌 ADEM Reference: {ref}\n"
            f"💼 Position: {title}\n"
            f"🏢 Company: {employer or 'Not specified'}\n"
            f"📧 Recipient: {recipient_display}\n"
            f"🔗 Application: {app_link_text}\n"
            f"📊 Compatibility: {score_info}\n"
            f"📨 Method: {application_method}\n\n"
            f"Use the buttons below to copy subject and recipient.\n"
            f"Attach the PDF and send your email manually."
        )

        # Build inline keyboard with copy-text buttons + application link
        markup = build_notify_markup(ref, email_subject, email_body, email_recipient, application_url=app_url, is_submitted=False)

        result = send_telegram_document(
            combined_path,
            caption=caption,
            reply_markup=markup,
        )

        if result:
            # Telegram copyText supports up to 256 characters.
            # Send longer email bodies as plain-text messages after the PDF.
            if email_body and len(email_body) > 256:
                print(f"  📨 {ref} — Sending long email body separately")
                for offset in range(0, len(email_body), 4000):
                    body_chunk = email_body[offset:offset + 4000]
                    body_msg_id = send_telegram_message(
                        body_chunk,
                        parse_mode=None,
                    )
                    if not body_msg_id:
                        print(
                            f"  ⚠️ {ref} — Email body message failed; "
                            "PDF notification was still sent"
                        )
                        break

            msg_id = int(result)

            conn.execute(
                "UPDATE offers SET notification_state = 'notified', telegram_message_id = ? WHERE ref = ?",
                (msg_id, ref)
            )
            conn.commit()
            print(f"  ✅ {ref} — Sent (msg_id={msg_id})")
            sent_count += 1
            if sent_count >= top_n:
                break
        else:
            print(f"  ❌ {ref} — Telegram send failed")

    conn.close()
    print(f"\n📊 Summary: {sent_count} sent, {skipped_count} skipped")


def cmd_enviados():
    """List submitted applications with remove buttons."""
    print("📋 Submitted Applications\n" + "=" * 40)

    conn = get_db()
    rows = conn.execute(
        "SELECT ref, title, submitted_at, detail_json FROM offers WHERE submitted = 1 ORDER BY submitted_at DESC"
    ).fetchall()

    if not rows:
        print("No submitted applications.")
        conn.close()
        return

    for row in rows:
        submitted_date = row["submitted_at"][:16].replace("T", " ") if row["submitted_at"] else "Unknown"
        employer = ""
        try:
            if row["detail_json"]:
                detail = json.loads(row["detail_json"])
                employer = detail.get("offer", {}).get("employer", "")
        except (json.JSONDecodeError, TypeError):
            pass

        print(f"\n📌 {row['ref']} — {row['title']}")
        if employer:
            print(f"   🏢 Company: {employer}")
        print(f"   Submitted: {submitted_date}")

    conn.close()


def cmd_submit(ref):
    """Mark an application as submitted."""
    conn = get_db()

    row = conn.execute("SELECT ref, title, submitted, notification_state, telegram_message_id, detail_json FROM offers WHERE ref = ?", (ref,)).fetchone()
    if not row:
        print(f"Reference {ref} not found in database")
        conn.close()
        return False

    # Idempotent: if already submitted, just confirm
    is_submitted = row["submitted"] == 1
    old_state = row["notification_state"]

    conn.execute(
        "UPDATE offers SET submitted = 1, submitted_at = ?, notification_state = 'submitted' WHERE ref = ?",
        (now_iso(), ref)
    )
    conn.commit()

    # Update Telegram message if it exists
    msg_id = row["telegram_message_id"]
    if msg_id:
        employer = ""
        app_url = ""
        try:
            detail_json = row["detail_json"] or ""
            if detail_json:
                detail = json.loads(detail_json)
                employer = detail.get("offer", {}).get("employer", "")
                app_url = detail.get("url", "")
        except (json.JSONDecodeError, TypeError):
            pass

        message = (
            f"✅ *APPLICATION SENT*\n\n"
            f"📌 ADEM Reference: {ref}\n"
            f"💼 Position: {row['title']}\n"
            f"🏢 Company: {employer or 'Not specified'}\n"
            f"📨 Application sent on: {now_iso()[:16].replace('T', ' ')}\n\n"
            f"📎 CV and motivation letter attached."
        )
        markup = build_notify_markup(ref, "", "", employer, application_url=app_url, is_submitted=True)

        if update_telegram_message(TELEGRAM_CHAT_ID, msg_id, message, markup):
            print(f"✅ Marked {ref} ({row['title']}) as submitted at {now_iso()}")
            print(f"   Telegram message updated (msg_id={msg_id})")
        else:
            print(f"✅ Marked {ref} ({row['title']}) as submitted at {now_iso()}")
            print(f"   ⚠️ Could not update Telegram message")
    else:
        print(f"✅ Marked {ref} ({row['title']}) as submitted at {now_iso()}")

    conn.close()
    return True


def cmd_undo(ref):
    """Undo submitted status for an application."""
    conn = get_db()

    row = conn.execute(
        "SELECT ref, title, submitted, notification_state, telegram_message_id, detail_json FROM offers WHERE ref = ?", (ref,)
    ).fetchone()
    if not row:
        print(f"Reference {ref} not found in database")
        conn.close()
        return False

    if row["submitted"] != 1:
        print(f"Reference {ref} is not currently submitted")
        conn.close()
        return False

    old_state = row["notification_state"]
    msg_id = row["telegram_message_id"]

    conn.execute(
        "UPDATE offers SET submitted = 0, submitted_at = NULL, notification_state = 'prepared' WHERE ref = ?", (ref,)
    )
    conn.commit()

    # Update Telegram message if it exists
    if msg_id:
        employer = ""
        app_url = ""
        try:
            detail_json = row["detail_json"] or ""
            if detail_json:
                detail = json.loads(detail_json)
                employer = detail.get("offer", {}).get("employer", "")
                app_url = detail.get("url", "")
        except (json.JSONDecodeError, TypeError):
            pass

        message = (
            f"🔔 *APPLICATION READY*\n\n"
            f"📌 ADEM Reference: {ref}\n"
            f"💼 Position: {row['title']}\n"
            f"🏢 Company: {employer or 'Not specified'}\n\n"
            f"📎 CV and motivation letter attached."
        )
        markup = build_notify_markup(ref, "", "", employer, application_url=app_url, is_submitted=False)

        if update_telegram_message(TELEGRAM_CHAT_ID, msg_id, message, markup):
            print(f"↩️ Removed submitted status from {ref} ({row['title']})")
            print(f"   Telegram message updated (msg_id={msg_id})")
        else:
            print(f"↩️ Removed submitted status from {ref} ({row['title']})")
            print(f"   ⚠️ Could not update Telegram message")
    else:
        print(f"↩️ Removed submitted status from {ref} ({row['title']})")

    conn.close()
    return True


def cmd_callback(callback_data):
    """Handle inline button callbacks — routes to command handler."""
    data = callback_data.strip()

    # Route /submit and /undo through the command handler
    if data.startswith("/submit "):
        ref = data.split(" ", 1)[1].strip()
        return cmd_submit(ref)
    elif data.startswith("/undo "):
        ref = data.split(" ", 1)[1].strip()
        return cmd_undo(ref)

    # Legacy format: adem:submit:REF or adem:undo:REF
    parts = data.split(":", 2)
    if len(parts) == 3 and parts[0] == "adem":
        action, ref = parts[1], parts[2]
        if action == "submit":
            return cmd_submit(ref)
        elif action == "undo":
            return cmd_undo(ref)

    print(f"Unknown callback: {callback_data}")
    return False


def cmd_status():
    """Show project status summary."""
    conn = get_db()

    total = conn.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
    active = conn.execute("SELECT COUNT(*) FROM offers WHERE active = 1").fetchone()[0]
    notified = conn.execute("SELECT COUNT(*) FROM offers WHERE notification_state = 'notified'").fetchone()[0]
    submitted = conn.execute("SELECT COUNT(*) FROM offers WHERE submitted = 1").fetchone()[0]

    print(f"📊 ADEMDB Status")
    print(f"   Total offers: {total}")
    print(f"   Active: {active}")
    print(f"   Notified: {notified}")
    print(f"   Submitted: {submitted}")
    print(f"   Pending notification: {active - notified}")

    app_count = sum(1 for d in APPS_DIR.iterdir() if d.is_dir()) if APPS_DIR.is_dir() else 0
    print(f"   Application folders: {app_count}")

    conn.close()


# ── Main ────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="ADEMDB Telegram notifications and management")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # notify
    notify_parser = subparsers.add_parser("notify", help="Send top N prepared vacancies via Telegram")
    notify_parser.add_argument("--top", type=int, default=5, help="Number of top candidates to send (default: 5)")

    # enviados
    subparsers.add_parser("enviados", help="List submitted applications")

    # callback
    callback_parser = subparsers.add_parser("callback", help="Handle inline button callback")
    callback_parser.add_argument("callback_data", help="Callback data string (e.g., /submit 794254)")

    # submit
    submit_parser = subparsers.add_parser("submit", help="Mark application as submitted")
    submit_parser.add_argument("ref", help="ADEM reference (e.g., 794254)")

    # undo
    undo_parser = subparsers.add_parser("undo", help="Undo submitted status")
    undo_parser.add_argument("ref", help="ADEM reference (e.g., 794254)")

    # status
    subparsers.add_parser("status", help="Show project status summary")

    args = parser.parse_args()

    if args.command == "notify":
        cmd_notify(args.top)
    elif args.command == "enviados":
        cmd_enviados()
    elif args.command == "callback":
        cmd_callback(args.callback_data)
    elif args.command == "submit":
        cmd_submit(args.ref)
    elif args.command == "undo":
        cmd_undo(args.ref)
    elif args.command == "status":
        cmd_status()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
