from pathlib import Path

from ademdb.profile.cv_import import extract_cv_text
from ademdb.profile.cv_parser import parse_cv_text


def test_reordered_cv_parses_name_summary_contacts_records_and_date_formats():
    text = """PROFILE
An experienced fictional support professional focused on systems, troubleshooting,
and clear technical documentation for end users.
EDUCATION
2021-2023
Fictional University | Example City
Diploma in Information Technology
Focus on infrastructure and user support.
2023
Fictional Cyber School | Sample Town
Cybersecurity Certificate
TECHNICAL SKILLS
Linux • Windows • Network Exploitation • HTML
Python ●●●●
SOFT SKILLS
Adaptability • Communication • Teamwork
LANGUAGES
English — C1 | Portuguese ●●●●●
Full Name:
ALEX
EXAMPLE
alex@example.invalid
+1 202 555 0100
linkedin.com/in/alex-example
EXPERIENCE
11.2025-02.2026
Fictional Security Lab | Luxembourg
Security Analyst
Reviewed network controls and documented security findings.
Coordinated follow-up with the support team.
07.2024 - 09.2024
Example Helpdesk | Esch-sur-Alzette
IT Support Technician
Resolved Linux and Windows support tickets.
2021-2022
Sample Systems
Junior Systems Assistant
Maintained workstation inventory.
2023
Fictional Device Clinic
Computer Repair Assistant
Repaired laptops and recorded each completed repair.
2020 - Present
Example Support Group
Support Coordinator
Documents support processes and trains new colleagues.
"""

    result = parse_cv_text(text)
    profile, extracted = result["profile"], result["extracted"]

    assert profile == {
        "name": "Alex Example",
        "email": "alex@example.invalid",
        "phone": "+1 202 555 0100",
        "linkedin": "linkedin.com/in/alex-example",
        "summary": (
            "An experienced fictional support professional focused on systems, troubleshooting, "
            "and clear technical documentation for end users."
        ),
    }
    assert len(extracted["experiences"]) == 5
    assert len({item["company"] for item in extracted["experiences"]}) == 5
    assert extracted["experiences"] == [
        {
            "company": "Fictional Security Lab", "location": "Luxembourg", "role": "Security Analyst",
            "description": "Reviewed network controls and documented security findings.\nCoordinated follow-up with the support team.",
            "period": "11.2025-02.2026", "start_date": "2025-11", "end_date": "2026-02", "is_current": False,
        },
        {
            "company": "Example Helpdesk", "location": "Esch-sur-Alzette", "role": "IT Support Technician",
            "description": "Resolved Linux and Windows support tickets.",
            "period": "07.2024 - 09.2024", "start_date": "2024-07", "end_date": "2024-09", "is_current": False,
        },
        {
            "company": "Sample Systems", "location": "", "role": "Junior Systems Assistant",
            "description": "Maintained workstation inventory.",
            "period": "2021-2022", "start_date": "2021", "end_date": "2022", "is_current": False,
        },
        {
            "company": "Fictional Device Clinic", "location": "", "role": "Computer Repair Assistant",
            "description": "Repaired laptops and recorded each completed repair.",
            "period": "2023", "start_date": "2023", "end_date": None, "is_current": False,
        },
        {
            "company": "Example Support Group", "location": "", "role": "Support Coordinator",
            "description": "Documents support processes and trains new colleagues.",
            "period": "2020 - Present", "start_date": "2020", "end_date": "Present", "is_current": True,
        },
    ]
    assert extracted["education"] == [
        {
            "institution": "Fictional University", "location": "Example City",
            "degree": "Diploma in Information Technology", "field": "",
            "description": "Focus on infrastructure and user support.", "period": "2021-2023",
            "start_date": "2021", "end_date": "2023", "is_current": False,
        },
        {
            "institution": "Fictional Cyber School", "location": "Sample Town",
            "degree": "Cybersecurity Certificate", "field": "", "description": "",
            "period": "2023", "start_date": "2023", "end_date": None, "is_current": False,
        },
    ]
    assert extracted["technical_skills"] == ["Linux", "Windows", "Network Exploitation", "HTML", "Python (4/5)"]
    assert extracted["professional_skills"] == ["Adaptability", "Communication", "Teamwork"]
    assert extracted["languages"] == ["English — C1", "Portuguese — C2"]


def test_fictional_pdf_reference_keeps_each_experience_and_education_separate():
    fixture = Path(__file__).parents[1] / "fixtures/pdf_samples/sample_master_cv_fictional.pdf"
    text = extract_cv_text(fixture)
    result = parse_cv_text(text)

    assert result["profile"]["name"] == "Alex Example"
    assert "Junior IT support technician" in result["profile"]["summary"]
    assert len(result["extracted"]["experiences"]) == 2
    assert [item["company"] for item in result["extracted"]["experiences"]] == [
        "Northstar IT Services", "Blue Oak Repair"
    ]
    assert "workstation setup" in result["extracted"]["experiences"][0]["description"]
    assert "basic diagnostics" in result["extracted"]["experiences"][1]["description"]
    assert len(result["extracted"]["education"]) == 2
    assert "Customer support" in result["extracted"]["professional_skills"]
    assert "Windows" in result["extracted"]["technical_skills"]
    assert result["extracted"]["languages"] == [
        "Portuguese — Native", "English — B2", "French — A2"
    ]
