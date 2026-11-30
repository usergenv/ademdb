import json
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient

from ademdb import config

# Prevent app import from implicitly reading a project-local .env.
with patch.object(config, "load_env", lambda path=None: None):
    from ademdb.web import app as web_app


def test_profile_matching_is_scoped_to_selected_profile(tmp_path, monkeypatch):
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    monkeypatch.setattr(web_app, "PROFILES_DIR", profiles)
    monkeypatch.setattr(web_app, "ACTIVE_PROFILE_FILE", profiles / "active_profile.json")
    monkeypatch.setattr(web_app, "_active_db_path", str(tmp_path / "offers.sqlite3"))

    (profiles / "alpha.json").write_text(json.dumps({
        "name": "Alpha", "profile": {"summary": "Python engineer"},
        "extracted": {"skills": ["Python"], "experiences": []},
        "matches": [], "applications": [],
    }), encoding="utf-8")
    (profiles / "beta.json").write_text(json.dumps({
        "name": "Beta", "profile": {"summary": "Designer"},
        "extracted": {"skills": ["Illustration"], "experiences": []},
        "matches": [], "applications": [],
    }), encoding="utf-8")

    conn = sqlite3.connect(tmp_path / "offers.sqlite3")
    conn.execute("CREATE TABLE offers (ref TEXT, title TEXT, url TEXT, listing_json TEXT, detail_json TEXT, active INTEGER, last_seen TEXT)")
    conn.executemany("INSERT INTO offers VALUES (?, ?, ?, ?, ?, ?, ?)", [
        ("offer-python", "Python developer", "https://example.test/1", "Python engineer", "", 1, "2026-01-02"),
        ("offer-design", "Illustration designer", "https://example.test/2", "Illustration", "", 1, "2026-01-01"),
    ])
    conn.commit()
    conn.close()

    client = TestClient(web_app.app)
    activated = client.post("/api/profiles/active", json={"id": "alpha"})
    assert activated.status_code == 200
    saved = client.post("/api/profile", json={
        "profile": {"name": "Sample Candidate", "summary": "Python engineer"},
        "extracted": {
            "technical_skills": ["Python"], "skills": ["Python"],
            "professional_skills": ["Communication"],
            "languages": ["English — B1"], "experiences": [], "education": [],
        },
    })
    assert saved.status_code == 200
    reloaded = client.get("/api/profile").json()
    assert reloaded["profile"]["name"] == "Sample Candidate"
    assert reloaded["extracted"]["professional_skills"] == ["Communication"]
    assert reloaded["extracted"]["languages"] == ["English — B1"]

    alpha = client.post("/api/profile/matches?profile_id=alpha").json()
    beta = client.post("/api/profile/matches?profile_id=beta").json()
    assert alpha["profile_id"] == "alpha"
    assert [item["ref"] for item in alpha["matches"]] == ["offer-python"]
    assert beta["profile_id"] == "beta"
    assert [item["ref"] for item in beta["matches"]] == ["offer-design"]

    alpha_saved = json.loads((profiles / "alpha.json").read_text(encoding="utf-8"))
    beta_saved = json.loads((profiles / "beta.json").read_text(encoding="utf-8"))
    assert alpha_saved["matches"] == ["offer-python"]
    assert beta_saved["matches"] == ["offer-design"]

    # Generic SKILLS headings are classified as professional_skills by the
    # profile parser; they still need to participate in matching.
    skills_only = profiles / "skills-only.json"
    skills_only.write_text(json.dumps({
        "name": "Skills Only",
        "profile": {"summary": ""},
        "extracted": {"professional_skills": ["Illustration"]},
        "matches": [],
    }), encoding="utf-8")
    skills_result = client.post("/api/profile/matches?profile_id=skills-only")
    assert skills_result.status_code == 200
    assert [item["ref"] for item in skills_result.json()["matches"]] == ["offer-design"]

    empty = profiles / "empty.json"
    empty.write_text(json.dumps({"name": "Empty", "profile": {}, "extracted": {}, "matches": []}), encoding="utf-8")
    response = client.post("/api/profile/matches?profile_id=empty")
    assert response.status_code == 422
    assert "revise esses campos e salve" in response.json()["error"]
