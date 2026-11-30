# ADEMDB — Local Job Application Assistant

ADEMDB is a local-first application designed to help organize and prepare job applications for the Luxembourg employment market, with a focus on opportunities published through ADEM Luxembourg.

The project brings together professional profile management, CV parsing, job offer collection, profile-based matching and application document preparation in a single web interface.

Instead of maintaining separate CVs and manually repeating the same information for every opportunity, ADEMDB aims to provide a reusable professional profile that can be reviewed and adapted to individual job offers.

**ADEMDB prepares application materials for human review. It does not automatically submit job applications to employers.**

---

## Project goals

The main goals of ADEMDB are to:

- Maintain reusable professional profiles.
- Import and structure information from existing CVs.
- Organize job offers in a local database.
- Compare job requirements with a selected professional profile.
- Prepare tailored application documents.
- Keep the application workflow under the user's control.
- Reduce repetitive work while preserving accuracy and privacy.

The application is designed to run locally, keeping personal CVs, profiles and application documents under the user's control.

---

## Features

### Professional profile management

ADEMDB supports structured professional profiles containing information such as:

- Personal and contact information.
- Professional summary.
- Work experience.
- Education and training.
- Skills and technical competencies.
- Languages.

Profiles can be reviewed, edited, saved and reused when evaluating job opportunities.

### CV import and parsing

The profile interface supports importing a CV document and extracting information into structured fields.

The current parser supports text extraction and structured parsing for the profile review workflow. Imported information should always be checked before saving, especially dates, job titles, employers and language proficiency.

### Job offer collection

The application includes a legacy scraper for collecting public job offers and storing them in a local SQLite database.

Collected offers can be browsed and reviewed through the web interface.

### Profile-based job matching

ADEMDB provides lexical matching between a selected professional profile and job offer content.

Matching results are associated with the selected profile, allowing different professional profiles to be evaluated independently.

The current matching approach is based on textual overlap and should be treated as an assistance tool, not as a definitive assessment of suitability.

### Application document preparation

The application includes functionality for preparing application materials, including:

- Tailored CV generation.
- CV document validation and download.
- Modules for motivation letters.
- Email subject and message drafts.

Generated materials must be reviewed before being used in an actual application.

### Web interface

The application includes pages and modules for:

- Dashboard.
- Job offers and offer details.
- Professional profiles.
- Application workflow.
- Database management.
- Statistics.
- Activity.
- AI provider configuration.

The web interface is the primary place to manage and review the application workflow.

---

## Application workflow

The intended workflow is:

1. Import an existing CV into the profile page.
2. Review and correct the extracted information.
3. Save the professional profile.
4. Browse available job offers.
5. Match offers against the selected profile.
6. Select an opportunity for further preparation.
7. Generate and review tailored application materials.
8. Complete the application through the employer's official channel.

The user remains responsible for verifying the information and submitting the application.

### Telegram notifications

Telegram is intended as an optional informational delivery channel for prepared job opportunities and application materials.

It is not the primary interface for operating ADEMDB, and receiving a Telegram message does not mean that an application has been submitted.

---

## Current project status

ADEMDB is under active development.

The repository contains implemented functionality for profile parsing and review, profile-based lexical matching, job offer management and CV document generation.

The project roadmap records automated tests using fictional fixtures for parts of the profile import, review, persistence, matching and document generation workflows.

These tests provide evidence for the tested scenarios, but they do not establish that every feature has been validated with real CVs or through the complete browser workflow.

For the current implementation status, known limitations and remaining work, see [`ROADMAP_ADEMDB.md`](ROADMAP_ADEMDB.md).

---

## Requirements

- Python 3.10 or newer.
- Dependencies declared in `pyproject.toml`.
- SQLite for local job offer storage.
- Optional AI provider configuration for supported provider-related functionality.

Optional dependency groups are available for AI provider support and development/testing.

---

## Installation

Clone the repository and enter the project directory:

```bash
git clone https://github.com/usergenv/ademdb.git
cd ademdb
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the project with the optional AI and development dependencies:

```bash
python -m pip install -e ".[ai,dev]"
```

If you only need the base application, install the project without optional dependency groups:

```bash
python -m pip install -e .
```

---

## Configuration

Create a local environment file from the example:

```bash
cp .env.example .env
```

Edit `.env` and configure only the services you intend to use.

The application supports environment variables for local database paths, document storage, legacy profile/document inputs, scoring output and optional provider integrations.

Documented configuration variables include:

| Variable | Purpose |
|---|---|
| `ADEMDB_DATABASE` | Optional SQLite database path |
| `ADEMDB_APPLICATIONS_DIR` | Optional directory for application documents |
| `ADEMDB_PROFILE_PATH` | Optional legacy text profile path |
| `ADEMDB_MASTER_CV` | Optional CV input for legacy document generation |
| `ADEMDB_SCORE_OUTPUT` | Optional global scoring output path |
| `ADEMDB_LMSTUDIO_BASE_URL` | Optional LM Studio API base URL |
| `ADEMDB_LMSTUDIO_MODEL` | Optional LM Studio model name |
| `ADEMDB_LMSTUDIO_API_KEY` | Optional provider API key |
| `TELEGRAM_BOT_TOKEN` | Optional Telegram bot credential |
| `TELEGRAM_CHAT_ID` | Optional Telegram destination |

The environment loader reads the `.env` file from the working directory. Values already present in the process environment take precedence.

Do not commit `.env` or place real credentials in `.env.example`.

---

## Running the web application

From the repository root, with the virtual environment activated:

```bash
PYTHONPATH=src uvicorn ademdb.web.app:app --host 127.0.0.1 --port 8000
```

Open the application in your browser:

[http://127.0.0.1:8000](http://127.0.0.1:8000)

The web application uses FastAPI and Jinja2 templates.

By default, the server listens only on the local machine. If remote access is required, configure it carefully and restrict access to a trusted network. The application may contain personal CV and profile data.

---

## Data storage

ADEMDB uses local storage for application data, including the SQLite database and generated documents.

Depending on the configuration, local data may include:

- Job offers.
- Professional profiles.
- Application records.
- Generated CVs and other documents.
- Scoring outputs.
- Backups and configuration files.

Keep these files private and ensure that local data directories are excluded from public commits.

---

## Testing

Install the development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Run the test suite:

```bash
PYTHONPATH=src pytest -q
```

The presence of a test command does not mean that the entire suite has been executed or passed in the current project state.

Refer to [`ROADMAP_ADEMDB.md`](ROADMAP_ADEMDB.md) for the latest recorded test evidence and validation status.

---

## Known limitations and ongoing work

The project roadmap currently identifies areas that require additional validation or development, including:

- Importing and reviewing real CVs across different layouts.
- Additional validation of DOCX parsing and document formats.
- OCR support for scanned CVs.
- Persistence and profile switching across complete browser sessions.
- Full browser validation of offer selection and document preparation.
- End-to-end review of motivation letters and email drafts.
- More advanced matching and AI-based scoring per profile.
- Complete integration of the web workflow with informational Telegram delivery.
- Further validation of database selection, backup and restore behavior.

These limitations are tracked in the project roadmap and should not be considered completed until supported by implementation and validation evidence.

---

## Privacy and security

ADEMDB may process sensitive personal and professional information.

Please follow these precautions:

- Do not commit real CVs or personal profiles.
- Do not publish SQLite databases containing personal information.
- Keep `.env`, credentials and API keys private.
- Do not publish backups or generated application documents containing personal data.
- Use fictional fixtures and temporary databases for automated tests.
- Review files before sharing them publicly.
- Restrict remote access to trusted devices and networks.

The repository's example data is intended for demonstration and testing only.

---

## Roadmap

Development priorities, implementation status, validation evidence and known limitations are maintained in:

[`ROADMAP_ADEMDB.md`](ROADMAP_ADEMDB.md)

The roadmap is the reference for the current development plan.

---

## Disclaimer

ADEMDB is an independent personal project intended to assist with job search organization and application preparation.

It is not an official ADEM Luxembourg application and is not affiliated with or endorsed by ADEM.

Users are responsible for verifying job information, reviewing generated documents and submitting applications through the appropriate official channels.
