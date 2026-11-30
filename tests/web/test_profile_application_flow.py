import json
import re
import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from ademdb import config
from ademdb.core.database import connect, initialize_schema

# Do not let app import discover any checkout-local configuration.
with patch.object(config, "load_env", lambda path=None: None):
    from ademdb.web import app as web_app


def _dashboard_loads_matches(profile_id, match_payload):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required to exercise the existing Dashboard controller")
    template = (web_app.PROJECT_ROOT / "src/ademdb/web/templates/dashboard.html").read_text()
    script = re.search(
        r"\{% raw %\}<script>\s*(function dashboard\(\)[\s\S]*?)</script>\{% endraw %\}",
        template,
    )
    assert script, "dashboard controller script was not found"
    program = (
        "const factory = new Function("
        + json.dumps(script.group(1) + "; return dashboard;")
        + ")(); const page=factory(); page.activeProfile="
        + json.dumps(profile_id)
        + "; const requested=[]; global.fetch=async url=>{requested.push(String(url));"
        + "if(String(url).includes('/api/profile/matches')) return {ok:true,status:200,json:async()=>"
        + "JSON.parse(" + json.dumps(json.dumps(match_payload))
        + ")}; return {ok:true,status:200,json:async()=>({applications:[]})};};"
        + "page.loadTopOffers().then(()=>console.log(JSON.stringify({requested,profileMatches:page.profileMatches,topOffers:page.topOffers})));"
    )
    result = subprocess.run([node, "-e", program], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


class FakeTailoringProvider:
    def generate_text(self, prompt, system_prompt, temperature=0.1):
        payload = json.loads(prompt)
        assert "Example Systems" in payload["master_cv"]
        assert "Junior IT Support Assistant" in json.dumps(payload["vacancy"])
        return (
            "Alex Example\nJunior IT Support Assistant\n"
            "Professional Summary\nIT support professional with Linux and Windows experience.\n"
            "Relevant Skills\nLinux, Windows, ticket resolution.\n"
            "Selected Experience\nExample Systems — IT Support Assistant, 2024.\n"
            "Resolved support tickets and documented fixes."
        )


def test_fictional_cv_to_saved_profile_matches_and_tailored_download(tmp_path, monkeypatch):
    pytest.importorskip("pymupdf")
    import pymupdf

    profiles = tmp_path / "profiles"
    profiles.mkdir()
    db_path = tmp_path / "offers.sqlite3"
    connection = connect(db_path)
    initialize_schema(connection)
    connection.execute(
        """INSERT INTO offers (
            ref, title, url, listing_json, detail_json, first_seen, last_seen, active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
        (
            "FIXTURE-IT-01", "Junior IT Support Assistant", "https://example.test/jobs/it",
            json.dumps({"requirements": ["Linux", "Windows", "ticket resolution"]}),
            json.dumps({"requirements": ["Linux", "Windows", "ticket resolution"]}),
            "2026-01-01", "2026-01-01",
        ),
    )
    connection.commit()
    connection.close()

    monkeypatch.setattr(web_app, "PROFILES_DIR", profiles)
    monkeypatch.setattr(web_app, "ACTIVE_PROFILE_FILE", profiles / "active_profile.json")
    monkeypatch.setattr(web_app, "_active_db_path", str(db_path))
    monkeypatch.setattr(web_app, "_APPS_DIR", str(tmp_path / "applications"))
    monkeypatch.delenv("ADEMDB_DATABASE", raising=False)
    monkeypatch.delenv("ADEMDB_APPLICATIONS_DIR", raising=False)

    original_cv = tmp_path / "fictional_cv.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text(
        (72, 72),
        "Alex Example\n"
        "alex@example.invalid\n"
        "+1 202 555 0100\n"
        "linkedin.com/in/alex-example\n"
        "PROFESSIONAL SUMMARY\n"
        "IT support professional experienced with Linux and troubleshooting.\n"
        "SKILLS\nLinux • Windows • Ticket resolution\n"
        "SOFT SKILLS\nAdaptability • Communication\n"
        "EXPERIENCE\nExample Systems | IT Support Assistant | 2024\n"
        "• Resolved support tickets and documented fixes.\n"
        "Fictional Tech Cooperative\nCybersecurity Intern\n2023\n"
        "• Documented security findings and reviewed Linux configurations.\n"
        "EDUCATION\nFictional University | Diploma in Information Technology | 2022\n"
        "LANGUAGES\nEnglish ●●●●●\nPortuguese ●●●●",
    )
    document.save(original_cv)
    document.close()
    original_bytes = original_cv.read_bytes()

    client = TestClient(web_app.app)
    uploaded = client.post(
        "/api/cv/upload",
        files={"file": ("fictional_cv.pdf", original_bytes, "application/pdf")},
    )
    assert uploaded.status_code == 200
    assert "Example Systems" in uploaded.json()["text"]
    upload_data = uploaded.json()
    parsed = {
        "profile": upload_data["profile"],
        "extracted": {**upload_data["extracted"], "raw_text": upload_data["text"]},
    }
    parsed["savePayload"] = {"profile": parsed["profile"], "extracted": parsed["extracted"]}
    assert parsed["profile"]["name"] == "Alex Example"
    assert parsed["profile"]["email"] == "alex@example.invalid"
    assert parsed["profile"]["phone"] == "+1 202 555 0100"
    assert parsed["profile"]["linkedin"] == "linkedin.com/in/alex-example"
    assert "Linux" in parsed["profile"]["summary"]
    assert len(parsed["extracted"]["experiences"]) == 2
    assert parsed["extracted"]["experiences"] == [
        {
            "company": "Example Systems", "location": "", "role": "IT Support Assistant", "period": "2024",
            "start_date": "2024", "end_date": None, "is_current": False,
            "description": "Resolved support tickets and documented fixes.",
        },
        {
            "company": "Fictional Tech Cooperative", "location": "", "role": "Cybersecurity Intern", "period": "2023",
            "start_date": "2023", "end_date": None, "is_current": False,
            "description": "Documented security findings and reviewed Linux configurations.",
        },
    ]
    assert parsed["extracted"]["education"] == [
        {"institution": "Fictional University", "location": "", "degree": "Diploma in Information Technology", "field": "", "description": "", "period": "2022", "start_date": "2022", "end_date": None, "is_current": False}
    ]
    assert parsed["extracted"]["technical_skills"] == ["Linux", "Windows", "Ticket resolution"]
    assert parsed["extracted"]["professional_skills"] == ["Adaptability", "Communication"]
    assert parsed["extracted"]["languages"] == ["English — C2", "Portuguese — B2"]

    created = client.post("/api/profiles", json={"name": "Alex Example"})
    assert created.status_code == 200
    profile_id = created.json()["id"]
    assert client.post("/api/profiles/active", json={"id": profile_id}).status_code == 200
    saved = client.post("/api/profile", json=parsed["savePayload"])
    assert saved.status_code == 200
    persisted_before_match = json.loads((profiles / f"{profile_id}.json").read_text())
    assert persisted_before_match["profile"] == parsed["profile"]
    assert persisted_before_match["extracted"] == parsed["savePayload"]["extracted"]
    reloaded = client.get("/api/profile").json()
    assert reloaded["profile"]["summary"] == parsed["profile"]["summary"]
    assert reloaded["extracted"]["experiences"] == parsed["extracted"]["experiences"]
    assert reloaded["extracted"]["education"] == parsed["extracted"]["education"]
    assert reloaded["extracted"]["languages"] == parsed["extracted"]["languages"]

    matcher_payloads = []
    original_match_terms = web_app._profile_match_terms
    monkeypatch.setattr(
        web_app, "_profile_match_terms",
        lambda value: (matcher_payloads.append(value) or original_match_terms(value)),
    )
    matches = client.post(f"/api/profile/matches?profile_id={profile_id}")
    assert matches.status_code == 200
    assert [item["ref"] for item in matches.json()["matches"]] == ["FIXTURE-IT-01"]
    assert matches.json()["matches"][0]["match_score"] > 0
    assert matches.json()["profile_id"] == profile_id
    assert len(matcher_payloads) == 1
    assert matcher_payloads[0]["profile"] == reloaded["profile"]
    assert matcher_payloads[0]["extracted"] == reloaded["extracted"]
    persisted_after_match = json.loads((profiles / f"{profile_id}.json").read_text())
    assert persisted_after_match["match_results"] == matches.json()["matches"]
    assert persisted_after_match["matches"] == ["FIXTURE-IT-01"]
    assert client.get("/").status_code == 200
    dashboard_data = _dashboard_loads_matches(profile_id, matches.json())
    assert any(f"profile_id={profile_id}" in url for url in dashboard_data["requested"])
    assert dashboard_data["topOffers"][0]["ref"] == "FIXTURE-IT-01"

    from ademdb.profile import cv_tailor, motivation_letter
    from ademdb.writing import email_draft

    monkeypatch.setattr(cv_tailor, "LMStudioProvider", FakeTailoringProvider)
    def fake_letter(offer, output_dir, profile_path=None, **kwargs):
        path = Path(output_dir) / f"Motivation_Letter_{offer.ref}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Fictional motivation letter for the selected offer.", encoding="utf-8")
        return path
    monkeypatch.setattr(motivation_letter, "generate_motivation_letter", fake_letter)
    monkeypatch.setattr(
        email_draft, "generate_email_draft",
        lambda *args, **kwargs: {"subject": "Junior IT Support Assistant", "body": "Fictional draft."},
    )

    app_dir = tmp_path / "applications" / profile_id / "FIXTURE-IT-01"
    app_dir.mkdir(parents=True, exist_ok=True)
    (app_dir / "original.pdf").write_bytes(original_bytes)
    generated = client.post("/api/applications/generate", json={"refs": ["FIXTURE-IT-01"]})
    assert generated.status_code == 200
    cv_result = next(item for item in generated.json()["documents"] if item["type"] == "cv")
    assert cv_result["status"] == "ready"
    assert "Junior IT Support Assistant" in cv_result["content"]

    downloaded = client.get("/api/applications/download/FIXTURE-IT-01")
    assert downloaded.status_code == 200
    assert downloaded.content != original_bytes
    tailored_pdf = app_dir / "CV_FIXTURE-IT-01.pdf"
    assert downloaded.content == tailored_pdf.read_bytes()
    with pymupdf.open(stream=downloaded.content, filetype="pdf") as result_pdf:
        result_text = "\n".join(page.get_text() for page in result_pdf)
    assert "Junior IT Support Assistant" in result_text
    assert "Linux" in result_text
    assert "Example Systems" in result_text
