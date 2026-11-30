"""ADEMDB Web Application — FastAPI server with HTMX/Alpine.js frontend."""

import json
import os
import re
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# ── Load .env via config.py (canonical loader) ─────────────────────────
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from ademdb.config import load_env as _load_env
_load_env()
_sys.path.pop(0)
del _sys, _load_env

# ── Paths ────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Dynamic DB path — read from env on each access so the selector works at runtime
_DEFAULT_DB = str(PROJECT_ROOT / "data" / "adem_jobs.sqlite3")
_SCORES_PATH = str(PROJECT_ROOT / "data" / "qwen_scores.json")
_APPS_DIR = str(PROJECT_ROOT / "data" / "Applications")
BACKUPS_DIR = PROJECT_ROOT / "data" / "backups"

# Mutable state for runtime database switching
_active_db_path: Optional[str] = None


def get_db_path() -> Path:
    """Return the currently active database path, reading from env or mutable state."""
    global _active_db_path
    if _active_db_path is not None:
        return Path(_active_db_path).expanduser()
    env_val = os.environ.get("ADEMDB_DATABASE")
    if env_val:
        return Path(env_val).expanduser()
    return Path(_DEFAULT_DB)


def get_scores_path() -> Path:
    env_val = os.environ.get("ADEMDB_SCORE_OUTPUT")
    if env_val:
        return Path(env_val).expanduser()
    return Path(_SCORES_PATH)


def get_apps_dir() -> Path:
    env_val = os.environ.get("ADEMDB_APPLICATIONS_DIR")
    if env_val:
        return Path(env_val).expanduser()
    return Path(_APPS_DIR)

# ── App ──────────────────────────────────────────────────────────────────
app = FastAPI(title="ADEMDB", version="0.3.0")

# Mount static files
app.mount("/static", StaticFiles(directory=str(PROJECT_ROOT / "src" / "ademdb" / "web" / "static")), name="static")

from jinja2 import Environment, FileSystemLoader

class SafeCache:
    """Cache that handles unhashable template keys gracefully."""
    def __init__(self, size=16):
        self._cache = {}
        self.size = size

    def __getitem__(self, key):
        try:
            return self._cache[key]
        except (TypeError, KeyError):
            raise KeyError(key)

    def __setitem__(self, key, value):
        try:
            if len(self._cache) >= self.size:
                self._cache.pop(next(iter(self._cache)))
            self._cache[key] = value
        except TypeError:
            pass  # Skip caching for unhashable keys

    def __delitem__(self, key):
        try:
            del self._cache[key]
        except (TypeError, KeyError):
            pass

    def __contains__(self, key):
        try:
            return key in self._cache
        except TypeError:
            return False

    def get(self, key, default=None):
        try:
            return self._cache[key]
        except (TypeError, KeyError):
            return default

    def set(self, key, value):
        try:
            if len(self._cache) >= self.size:
                self._cache.pop(next(iter(self._cache)))
            self._cache[key] = value
        except TypeError:
            pass

    def delete(self, key):
        try:
            del self._cache[key]
        except (TypeError, KeyError):
            pass

    def clear(self):
        self._cache.clear()

jinja_env = Environment(
    loader=FileSystemLoader(str(PROJECT_ROOT / "src" / "ademdb" / "web" / "templates")),
    cache_size=16,
)
jinja_env.cache = SafeCache(16)
templates = Jinja2Templates(env=jinja_env)

# ── Background task state ───────────────────────────────────────────────
task_state = {
    "running": False,
    "type": None,
    "progress": 0,
    "total": 0,
    "message": "",
    "error": None,
    "completed": False,
}

# ── Helpers ──────────────────────────────────────────────────────────────
def get_db():
    """Connect to the ADEMDB database."""
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    return conn

def load_scores():
    """Load scores from qwen_scores.json."""
    sp = get_scores_path()
    if sp.exists():
        try:
            return json.loads(sp.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

def now_iso():
    return datetime.now(timezone.utc).isoformat()

# ── API Endpoints ────────────────────────────────────────────────────────
@app.get("/api/health")
async def api_health():
    """Health check endpoint."""
    db_ok = False
    try:
        conn = get_db()
        conn.execute("SELECT COUNT(*) FROM offers").fetchone()
        conn.close()
        db_ok = True
    except Exception:
        pass

    sp = get_scores_path()
    scores_ok = sp.exists() and sp.stat().st_size > 0

    lm_studio_ok = False
    try:
        import httpx
        resp = httpx.get("http://127.0.0.1:1234/health", timeout=3)
        lm_studio_ok = resp.status_code == 200
    except Exception:
        pass

    telegram_ok = False
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if tg_token and len(tg_token) > 10:
        telegram_ok = True

    return {
        "database": db_ok,
        "scores": scores_ok,
        "lm_studio": lm_studio_ok,
        "telegram": telegram_ok,
        "timestamp": now_iso(),
    }

@app.get("/api/status")
async def api_status():
    """System status with real metrics."""
    conn = get_db()
    try:
        total = conn.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
        active = conn.execute("SELECT COUNT(*) FROM offers WHERE active=1").fetchone()[0]
        with_details = conn.execute(
            "SELECT COUNT(*) FROM offers WHERE detail_json IS NOT NULL AND length(detail_json)>50"
        ).fetchone()[0]
        notified = conn.execute("SELECT COUNT(*) FROM offers WHERE notification_state='notified'").fetchone()[0]
        submitted = conn.execute("SELECT COUNT(*) FROM offers WHERE submitted=1").fetchone()[0]

        # Score stats
        scores = load_scores()
        score_count = len(scores)
        career_scores = [s.get("career_score", 0) for s in scores.values() if isinstance(s, dict)]
        job_scores = [s.get("job_score", 0) for s in scores.values() if isinstance(s, dict)]

        stats = {
            "total_offers": total,
            "active_offers": active,
            "with_details": with_details,
            "pending_details": total - with_details,
            "notified": notified,
            "submitted": submitted,
            "scores_saved": score_count,
        }

        if career_scores:
            stats["career_score_avg"] = round(sum(career_scores) / len(career_scores), 1)
            stats["job_score_avg"] = round(sum(job_scores) / len(job_scores), 1)
            stats["career_score_min"] = min(career_scores)
            stats["career_score_max"] = max(career_scores)
            stats["job_score_min"] = min(job_scores)
            stats["job_score_max"] = max(job_scores)

        return stats
    finally:
        conn.close()

@app.get("/api/offers")
async def api_offers(
    page: int = 1,
    per_page: int = 25,
    search: str = "",
    domain: str = "",
    contract: str = "",
    min_score: str = "",
    max_score: str = "",
    state: str = "",
    sort_by: str = "last_seen",
    sort_order: str = "desc",
):
    """Paginated offers list with filters."""
    conn = get_db()
    try:
        # Build query
        where_clauses = ["active = 1"]
        params = []

        if search:
            where_clauses.append("(title LIKE ? OR detail_json LIKE ?)")
            like_search = f"%{search}%"
            params.extend([like_search, like_search])

        if domain:
            where_clauses.append("detail_json LIKE ?")
            params.append(f'%"{domain}"%')

        if contract:
            where_clauses.append("detail_json LIKE ?")
            params.append(f'%"contract":"{contract}"%')

        if state == "notified":
            where_clauses.append("notification_state = 'notified'")
        elif state == "submitted":
            where_clauses.append("submitted = 1")

        # Count total
        count_query = f"SELECT COUNT(*) FROM offers WHERE {' AND '.join(where_clauses)}"
        total = conn.execute(count_query, params).fetchone()[0]

        # Get items
        offset = (page - 1) * per_page
        sort_col = sort_by if sort_by in ["ref", "title", "last_seen"] else "last_seen"
        order = "DESC" if sort_order == "desc" else "ASC"

        query = f"""
            SELECT ref, title, url, last_seen, active, notification_state, submitted, detail_json
            FROM offers
            WHERE {' AND '.join(where_clauses)}
            ORDER BY {sort_col} {order}
            LIMIT ? OFFSET ?
        """
        rows = conn.execute(query, params + [per_page, offset]).fetchall()

        # Enrich with scores
        scores = load_scores()
        offers = []
        for row in rows:
            offer = dict(row)
            score = scores.get(offer["ref"], {})
            offer["career_score"] = score.get("career_score")
            offer["job_score"] = score.get("job_score")
            offer["combined_score"] = (score.get("career_score", 0) or 0) + (score.get("job_score", 0) or 0)
            offers.append(offer)

        return {
            "offers": offers,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": max(1, (total + per_page - 1) // per_page),
        }
    finally:
        conn.close()

@app.get("/api/offers/{ref}")
async def api_offer_detail(ref: str):
    """Detailed view of a single offer."""
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM offers WHERE ref = ?", (ref,)).fetchone()
        if not row:
            return JSONResponse(status_code=404, content={"error": "Offer not found"})

        offer = dict(row)

        # Parse detail_json
        try:
            detail = json.loads(offer.get("detail_json") or "{}")
            offer["parsed_detail"] = detail
        except (json.JSONDecodeError, TypeError):
            offer["parsed_detail"] = {}

        # Get score
        scores = load_scores()
        score = scores.get(ref, {})
        offer["career_score"] = score.get("career_score")
        offer["job_score"] = score.get("job_score")
        offer["combined_score"] = (score.get("career_score", 0) or 0) + (score.get("job_score", 0) or 0)
        offer["reason"] = score.get("reason", "")
        offer["key_requirements"] = score.get("key_requirements", "")
        offer["barriers"] = score.get("barriers", "")

        return offer
    finally:
        conn.close()

@app.get("/api/scores/distribution")
async def api_scores_distribution():
    """Score distribution for charts."""
    scores = load_scores()
    career_dist = {}
    job_dist = {}

    for s in scores.values():
        if isinstance(s, dict):
            cs = s.get("career_score")
            js = s.get("job_score")
            if isinstance(cs, int):
                career_dist[cs] = career_dist.get(cs, 0) + 1
            if isinstance(js, int):
                job_dist[js] = job_dist.get(js, 0) + 1

    return {
        "career_distribution": dict(sorted(career_dist.items())),
        "job_distribution": dict(sorted(job_dist.items())),
        "total_scores": len(scores),
    }

@app.get("/api/scores/by-contract")
async def api_scores_by_contract():
    """Score averages grouped by contract type."""
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT detail_json FROM offers WHERE active=1 AND detail_json IS NOT NULL AND length(detail_json)>50"
        ).fetchall()
        scores = load_scores()
        contract_groups = {}
        for row in rows:
            try:
                detail = json.loads(row[0] or "{}")
            except (json.JSONDecodeError, TypeError):
                continue
            contract = detail.get("contract", "Unknown")
            if contract not in contract_groups:
                contract_groups[contract] = {"career_scores": [], "job_scores": [], "count": 0}
            ref = detail.get("ref", "")
            score = scores.get(ref, {})
            cs = score.get("career_score")
            js = score.get("job_score")
            if isinstance(cs, (int, float)):
                contract_groups[contract]["career_scores"].append(cs)
            if isinstance(js, (int, float)):
                contract_groups[contract]["job_scores"].append(js)
            contract_groups[contract]["count"] += 1

        result = []
        for ctype, data in sorted(contract_groups.items()):
            avg_c = round(sum(data["career_scores"]) / len(data["career_scores"]), 1) if data["career_scores"] else None
            avg_j = round(sum(data["job_scores"]) / len(data["job_scores"]), 1) if data["job_scores"] else None
            result.append({
                "type": ctype,
                "count": data["count"],
                "avg_career": avg_c,
                "avg_job": avg_j,
            })
        return {"contracts": result}
    finally:
        conn.close()

@app.get("/api/activity")
async def api_activity(limit: int = 100):
    """Recent activity log with scoring events."""
    conn = get_db()
    try:
        notified = conn.execute(
            "SELECT ref, title, notification_state, telegram_message_id, last_seen FROM offers WHERE notification_state='notified' ORDER BY last_seen DESC LIMIT ?",
            (limit,),
        ).fetchall()

        submitted = conn.execute(
            "SELECT ref, title, submitted_at FROM offers WHERE submitted=1 ORDER BY submitted_at DESC LIMIT ?",
            (limit,),
        ).fetchall()

        # Also include recent offers with scores as scoring activity
        scored_offers = conn.execute(
            "SELECT ref, title, last_seen FROM offers WHERE active=1 AND last_seen IS NOT NULL ORDER BY last_seen DESC LIMIT ?",
            (min(limit, 20),),
        ).fetchall()

        return {
            "notified": [dict(r) for r in notified],
            "submitted": [dict(r) for r in submitted],
            "recent_scored": [dict(r) for r in scored_offers],
        }
    finally:
        conn.close()

@app.post("/api/tasks/scoring")
async def api_start_scoring():
    """Start incremental scoring in background."""
    active_path = _active_profile_path()
    if active_path.suffix == ".json":
        return JSONResponse(status_code=409, content={"error": "O scoring incremental atual grava um ranking compartilhado e não é isolado por perfil. Use os matches específicos do perfil até o pipeline de scoring por perfil ser implementado."})
    if _is_test_profile_file(active_path):
        return JSONResponse(status_code=409, content={"error": "Scoring bloqueado: o perfil legado contém dados de teste."})
    if task_state["running"]:
        return JSONResponse(status_code=409, content={"error": "Task already running"})

    def run_scoring_task():
        try:
            import sys
            sys.path.insert(0, str(PROJECT_ROOT / "src"))
            os.environ.setdefault("ADEMDB_DATABASE", str(get_db_path()))

            from ademdb.scoring.service import run_scoring
            task_state["running"] = True
            task_state["type"] = "scoring"
            task_state["message"] = "Starting scoring..."
            task_state["progress"] = 0
            task_state["total"] = 0

            # Monkey-patch print to capture progress
            import io
            from contextlib import redirect_stdout

            f = io.StringIO()
            with redirect_stdout(f):
                run_scoring(batch_size=5, limit=0)

            output = f.getvalue()
            lines = output.strip().split("\n")
            for line in lines:
                if "Pendentes:" in line:
                    task_state["total"] = int(line.split(":")[1].strip())
                elif "Lote salvo" in line:
                    task_state["progress"] += 5

            task_state["completed"] = True
            task_state["running"] = False
            task_state["message"] = "Scoring completed successfully"
        except Exception as e:
            task_state["error"] = str(e)
            task_state["running"] = False
            task_state["completed"] = True

    threading.Thread(target=run_scoring_task, daemon=True).start()
    return {"status": "started", "message": "Scoring task started in background"}

@app.get("/api/tasks/status")
async def api_task_status():
    """Get current task status."""
    return task_state

# ── Pages ────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def page_home(request: Request):
    """Dashboard page."""
    return templates.TemplateResponse(request, "dashboard.html", {})

@app.get("/offers", response_class=HTMLResponse)
async def page_offers(request: Request):
    """Offers listing page."""
    return templates.TemplateResponse(request, "offers.html", {})

@app.get("/offer/{ref}", response_class=HTMLResponse)
async def page_offer_detail(request: Request, ref: str):
    """Offer detail page with real data."""
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM offers WHERE ref = ?", (ref,)).fetchone()
        if not row:
            return templates.TemplateResponse(request, "offer_detail.html", {
                "offer": {}, "parsed_detail": None, "career_score": None,
                "job_score": None, "combined_score": None, "reason": "",
                "key_requirements": "", "barriers": ""
            })
        offer = dict(row)
        try:
            detail = json.loads(offer.get("detail_json") or "{}")
        except (json.JSONDecodeError, TypeError):
            detail = {}
        scores = load_scores()
        score = scores.get(ref, {})
        cs = score.get("career_score")
        js = score.get("job_score")
        return templates.TemplateResponse(request, "offer_detail.html", {
            "offer": offer,
            "parsed_detail": detail,
            "career_score": cs if isinstance(cs, (int, float)) else None,
            "job_score": js if isinstance(js, (int, float)) else None,
            "combined_score": ((cs or 0) + (js or 0)) if cs is not None and js is not None else None,
            "reason": score.get("reason", ""),
            "key_requirements": score.get("key_requirements", ""),
            "barriers": score.get("barriers", ""),
        })
    finally:
        conn.close()

@app.get("/profile", response_class=HTMLResponse)
async def page_profile(request: Request):
    """Profile page."""
    return templates.TemplateResponse(request, "profile.html", {})

@app.get("/database", response_class=HTMLResponse)
async def page_database(request: Request):
    """Database management page."""
    return templates.TemplateResponse(request, "database.html", {"PROJECT_ROOT": str(PROJECT_ROOT)})

@app.get("/applications", response_class=HTMLResponse)
async def page_applications(request: Request):
    """Applications page."""
    return templates.TemplateResponse(request, "applications.html", {})

@app.get("/statistics", response_class=HTMLResponse)
async def page_statistics(request: Request):
    """Statistics page."""
    return templates.TemplateResponse(request, "statistics.html", {})

@app.get("/activity", response_class=HTMLResponse)
async def page_activity(request: Request):
    """Activity log page."""
    return templates.TemplateResponse(request, "activity.html", {})


@app.get("/config/providers", response_class=HTMLResponse)
async def page_config_providers(request: Request):
    """AI provider configuration page."""
    return templates.TemplateResponse(request, "config_providers.html", {})


# ── Profile API ──────────────────────────────────────────────────────────
PROFILE_PATH = PROJECT_ROOT / "data" / "private" / "candidate_profile.txt"
PROFILES_DIR = PROJECT_ROOT / "data" / "profiles"
ACTIVE_PROFILE_FILE = PROFILES_DIR / "active_profile.json"

def _profile_registry():
    PROFILES_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    try: os.chmod(PROFILES_DIR, 0o700)
    except OSError: pass
    active = "default"
    if ACTIVE_PROFILE_FILE.is_file():
        try:
            active = json.loads(ACTIVE_PROFILE_FILE.read_text(encoding="utf-8")).get("active", "default")
        except (OSError, ValueError, AttributeError):
            pass
    profiles = []
    for path in sorted(PROFILES_DIR.glob("*.json")):
        if path.name == ACTIVE_PROFILE_FILE.name:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            profiles.append({"id": path.stem, "name": data.get("name") or path.stem})
        except (OSError, ValueError):
            continue
    return profiles, active

def _active_profile_path():
    profiles, active = _profile_registry()
    match = next((p for p in profiles if p["id"] == active), None)
    return (PROFILES_DIR / f"{active}.json") if match else PROFILE_PATH

def _profile_file(profile_id):
    if not re.fullmatch(r"[a-z0-9_-]{1,48}", str(profile_id)):
        return None
    return PROFILES_DIR / f"{profile_id}.json"

def _is_test_profile_file(path):
    try:
        text = Path(path).read_text(encoding="utf-8").lower()
    except OSError:
        return False
    return "test summary" in text and "test corp" in text

def _profile_to_cv_text(saved):
    profile = saved.get("profile", {})
    extracted = saved.get("extracted", {})
    lines = [profile.get("name", "")]
    contact = [profile.get(k, "") for k in ("email", "phone", "linkedin") if profile.get(k)]
    if contact: lines.append(" | ".join(contact))
    if profile.get("summary"): lines += ["", "PROFESSIONAL SUMMARY", profile["summary"]]
    skills = extracted.get("skills", [])
    if skills: lines += ["", "TECHNICAL SKILLS", *[f"• {s}" for s in skills]]
    experiences = extracted.get("experiences", [])
    if experiences:
        lines += ["", "PROFESSIONAL EXPERIENCE"]
        for exp in experiences:
            if exp.get("company"): lines.append(exp["company"])
            if exp.get("role") or exp.get("period"): lines.append(" | ".join(v for v in (exp.get("role", ""), exp.get("period", "")) if v))
            lines.extend(f"• {line}" for line in exp.get("description", "").splitlines() if line.strip())
    education = extracted.get("education", [])
    if education:
        lines += ["", "EDUCATION & TRAINING"]
        for edu in education:
            lines.append(edu.get("institution", ""))
            lines.append(" - ".join(v for v in (edu.get("degree", ""), edu.get("field", "")) if v))
    languages = extracted.get("languages", [])
    if languages: lines += ["", "LANGUAGES", *[f"• {lang}" for lang in languages]]
    return "\n".join(line for line in lines if line is not None)

@app.get("/api/profiles")
async def api_list_profiles():
    profiles, active = _profile_registry()
    return {"profiles": profiles, "active": active}

@app.post("/api/profiles")
async def api_create_profile(data: dict):
    name = str(data.get("name", "")).strip()
    if not name:
        return JSONResponse(status_code=400, content={"error": "Informe um nome para o perfil."})
    import re as _re
    profile_id = _re.sub(r"[^a-zA-Z0-9_-]+", "-", name).strip("-").lower()[:48]
    if not profile_id:
        return JSONResponse(status_code=400, content={"error": "Nome de perfil inválido."})
    path = PROFILES_DIR / f"{profile_id}.json"
    if path.exists():
        return JSONResponse(status_code=409, content={"error": "Já existe um perfil com esse nome."})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"name": name, "profile": {"name": "", "email": "", "phone": "", "linkedin": "", "summary": ""}, "extracted": {"experiences": [], "education": [], "skills": [], "languages": []}, "applications": [], "application_states": {}, "matches": []}, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(path, 0o600)
    return {"ok": True, "id": profile_id}

@app.post("/api/profiles/active")
async def api_set_active_profile(data: dict):
    profile_id = str(data.get("id", ""))
    if profile_id == "default":
        ACTIVE_PROFILE_FILE.parent.mkdir(parents=True, exist_ok=True)
        ACTIVE_PROFILE_FILE.write_text(json.dumps({"active": "default"}), encoding="utf-8")
        os.chmod(ACTIVE_PROFILE_FILE, 0o600)
        return {"ok": True, "active": "default"}
    path = _profile_file(profile_id)
    if not path or not path.is_file():
        return JSONResponse(status_code=404, content={"error": "Perfil não encontrado."})
    ACTIVE_PROFILE_FILE.parent.mkdir(parents=True, exist_ok=True)
    ACTIVE_PROFILE_FILE.write_text(json.dumps({"active": profile_id}), encoding="utf-8")
    os.chmod(ACTIVE_PROFILE_FILE, 0o600)
    return {"ok": True, "active": profile_id}

@app.patch("/api/profiles/{profile_id}")
async def api_rename_profile(profile_id: str, data: dict):
    path = _profile_file(profile_id)
    new_name = str(data.get("name", "")).strip()
    if not path or not path.is_file() or not new_name:
        return JSONResponse(status_code=400, content={"error": "Perfil ou novo nome inválido."})
    saved = json.loads(path.read_text(encoding="utf-8")); saved["name"] = new_name
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(path, 0o600)
    return {"ok": True}

@app.delete("/api/profiles/{profile_id}")
async def api_delete_profile(profile_id: str):
    profiles, active = _profile_registry()
    path = _profile_file(profile_id)
    if not path or not path.is_file(): return JSONResponse(status_code=404, content={"error": "Perfil não encontrado."})
    path.unlink()
    if active == profile_id:
        ACTIVE_PROFILE_FILE.write_text(json.dumps({"active": "default"}), encoding="utf-8")
        os.chmod(ACTIVE_PROFILE_FILE, 0o600)
    return {"ok": True}

@app.get("/api/profile/applications")
async def api_profile_applications():
    target = _active_profile_path()
    if target.suffix != ".json": return {"applications": []}
    saved = json.loads(target.read_text(encoding="utf-8"))
    refs = saved.get("applications", [])
    app_states = saved.get("application_states", {})
    conn = get_db()
    try:
        rows = []
        for ref in refs:
            row = conn.execute("SELECT ref,title,url,submitted,submitted_at FROM offers WHERE ref=?", (ref,)).fetchone()
            if row:
                item = dict(row)
                item["profile_state"] = app_states.get(str(ref), "saved")
                rows.append(item)
        return {"applications": rows}
    finally: conn.close()

@app.post("/api/profile/applications")
async def api_save_profile_applications(data: dict):
    target = _active_profile_path()
    if target.suffix != ".json": return JSONResponse(status_code=400, content={"error": "Crie ou selecione um perfil salvo primeiro."})
    saved = json.loads(target.read_text(encoding="utf-8"))
    refs = data.get("refs", [])
    if not isinstance(refs, list): return JSONResponse(status_code=400, content={"error": "refs deve ser uma lista."})
    saved["applications"] = list(dict.fromkeys(str(ref) for ref in refs))
    states = saved.setdefault("application_states", {})
    for ref in saved["applications"]: states.setdefault(ref, "saved")
    target.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(target, 0o600)
    return {"ok": True, "applications": saved["applications"]}

@app.patch("/api/profile/applications/{ref}")
async def api_update_profile_application(ref: str, data: dict):
    target = _active_profile_path()
    if target.suffix != ".json": return JSONResponse(status_code=400, content={"error": "Selecione um perfil nomeado."})
    saved = json.loads(target.read_text(encoding="utf-8"))
    if ref not in saved.get("applications", []): return JSONResponse(status_code=404, content={"error": "Oportunidade não está salva neste perfil."})
    state = str(data.get("state", ""))
    if state not in {"saved", "documents_generated", "submitted", "withdrawn"}:
        return JSONResponse(status_code=400, content={"error": "Estado inválido."})
    saved.setdefault("application_states", {})[ref] = state
    target.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(target, 0o600)
    return {"ok": True, "state": state}

@app.get("/api/profile/matches")
@app.post("/api/profile/matches")
async def api_profile_matches(limit: int = 10, profile_id: str | None = None):
    target = _profile_file(profile_id) if profile_id else _active_profile_path()
    if target is None or target.suffix != ".json" or not target.is_file():
        return JSONResponse(status_code=400, content={"error": "Selecione um perfil nomeado válido para calcular matches."})
    try:
        saved = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return JSONResponse(status_code=500, content={"error": "Não foi possível ler os dados do perfil selecionado."})
    terms = _profile_match_terms(saved)
    if not terms:
        return JSONResponse(status_code=422, content={"error": "O perfil ainda não tem resumo, competências ou experiências comparáveis. Importe o CV, revise esses campos e salve o perfil antes de atualizar o matching."})
    conn = get_db()
    try:
        rows = conn.execute("SELECT ref,title,url,listing_json,detail_json FROM offers WHERE active=1 ORDER BY last_seen DESC").fetchall()
    finally: conn.close()
    matches=[]
    for row in rows:
        text=" ".join(str(row[k] or "") for k in ("title","listing_json","detail_json")).lower()
        common=terms.intersection(set(re.findall(r"[a-zA-ZÀ-ÿ0-9+.#]{3,}",text)))
        if common: matches.append({"ref":row["ref"],"title":row["title"],"url":row["url"],"match_score":len(common),"matched_terms":sorted(common)[:8]})
    matches.sort(key=lambda x:(x["match_score"],x["ref"]),reverse=True)
    limited_matches = matches[:max(1,min(limit,100))]
    saved["matches"]=[m["ref"] for m in limited_matches]
    saved["match_results"] = limited_matches
    try:
        target.write_text(json.dumps(saved,ensure_ascii=False,indent=2),encoding="utf-8")
        os.chmod(target, 0o600)
    except OSError:
        return JSONResponse(status_code=500, content={"error": "O matching foi calculado, mas não foi possível salvar o resultado neste perfil."})
    return {"profile":saved.get("name",target.stem),"profile_id":target.stem,"total_matches":len(matches),"matches":limited_matches}


def _profile_match_terms(saved: dict) -> set[str]:
    """Build lexical comparison terms from the selected, persisted Master CV."""
    profile = saved.get("profile", {})
    extracted = saved.get("extracted", {})
    experience_terms = [
        " ".join(str(experience.get(key, "")) for key in ("role", "description"))
        for experience in extracted.get("experiences", [])
        if isinstance(experience, dict)
    ]
    skills = []
    for key in ("technical_skills", "skills", "professional_skills"):
        values = extracted.get(key, [])
        if isinstance(values, str):
            values = [values]
        if isinstance(values, list):
            skills.extend(str(value) for value in values if str(value).strip())
    languages = extracted.get("languages", [])
    source = " ".join(
        [str(profile.get("summary", "")), *skills, *map(str, languages), *experience_terms]
    ).lower()
    return set(re.findall(r"[a-zA-ZÀ-ÿ0-9+.#]{3,}", source))

@app.get("/api/profile")
async def api_get_profile():
    """Load profile from candidate_profile.txt and return structured data."""
    profile = {"name": "", "email": "", "phone": "", "linkedin": "", "summary": ""}
    experiences = []
    education = []
    skills = []
    languages = []
    target = _active_profile_path()

    if target.suffix == ".json" and target.is_file():
        try:
            saved = json.loads(target.read_text(encoding="utf-8"))
            return {"profile": {**profile, **saved.get("profile", {})}, "extracted": {"experiences": [], "education": [], "skills": [], "languages": [], **saved.get("extracted", {})}, "profile_name": saved.get("name", target.stem)}
        except (OSError, ValueError):
            return JSONResponse(status_code=500, content={"error": "Perfil salvo inválido."})

    if target.exists():
        try:
            text = target.read_text(encoding="utf-8")
            if _is_test_profile_file(target):
                return {"profile": profile, "extracted": {"experiences": [], "education": [], "skills": [], "languages": []}, "warning": "O arquivo legado contém dados de teste; crie um perfil nomeado e importe/revise o CV antes de gerar documentos."}
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            current_section = None
            current_exp = None
            current_edu = None
            name_lines = []  # Collect only the first lines before the first section.
            before_first_section = True

            date_re = re.compile(
                r"^(?:\d{1,2}\.\d{4}(?:\s*-\s*\d{1,2}\.\d{4})?|"
                r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}"
                r"(?:\s*-\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+)?\d{4})?\*?)$",
                re.IGNORECASE,
            )
            section_headers = [
                "professional summary", "resumo profissional",
                "technical skills", "habilidades técnicas", "skills",
                "professional experience", "experiência profissional", "experience",
                "education & training", "formação e treinamento", "education",
                "languages", "idiomas",
                "perfil do candidato", "professional skills",
            ]

            def is_section_header(line):
                return any(line.lower() == k for k in section_headers)

            def is_company_line(line, lower):
                """Detect if a line looks like a company name."""
                return " - " in line or " / " in line or "," in line

            def save_exp():
                nonlocal current_exp
                if current_exp:
                    experiences.append(current_exp)
                    current_exp = None

            def save_edu():
                nonlocal current_edu
                if current_edu:
                    education.append(current_edu)
                    current_edu = None

            for line in lines:
                lower = line.lower()

                # The PDF header commonly stores contact fields on one pipe-delimited line.
                if before_first_section and "|" in line and ("@" in line or re.search(r"\+\d", line)):
                    parts = [part.strip() for part in line.split("|")]
                    for part in parts:
                        if "@" in part:
                            profile["email"] = part
                        elif re.search(r"\+\d", part):
                            profile["phone"] = part
                    continue
                if before_first_section and (lower.startswith("linkedin.com/") or lower.startswith("https://linkedin.com/")):
                    profile["linkedin"] = line
                    continue

                # ── Detect section headers (before any content processing) ──
                if is_section_header(line):
                    before_first_section = False
                    current_section = None  # Will be set below
                    if any(lower == k for k in ["professional summary", "resumo profissional"]):
                        current_section = "summary"
                    elif any(lower == k for k in ["technical skills", "habilidades técnicas", "skills"]):
                        current_section = "skills"
                    elif any(lower == k for k in ["professional experience", "experiência profissional", "experience"]):
                        current_section = "experience"
                    elif any(lower == k for k in ["education & training", "formação e treinamento", "education"]):
                        current_section = "education"
                    elif any(lower == k for k in ["languages", "idiomas"]):
                        current_section = "languages"
                    elif lower == "professional skills":
                        current_section = "skills"
                    continue

                # ── Collect name candidates before any section header ──
                if before_first_section and current_section is None and not name_lines and ":" not in line and len(line) > 1:
                    if lower not in {"profile", "cv", "curriculum vitae", "resume", "résumé"} and "|" not in line and "@" not in line and not lower.startswith(("nationality", "nacionalidade")):
                        name_lines.append(line)
                        continue

                # ── Parse header fields (name, email, phone, linkedin) ──
                if any(lower.startswith(k) for k in ["nome", "email", "telefone", "linkedin"]):
                    if ":" not in line:
                        continue
                    key = lower.split(":")[0].strip().lower()
                    val = ":".join(line.split(":")[1:]).strip()
                    profile[key] = val
                elif lower.startswith("resumo"):
                    profile["summary"] = ":".join(line.split(":", 1)[1:]).strip()

                # ── Parse summary ──
                if current_section == "summary":
                    profile["summary"] += (" " + line) if profile["summary"] else line
                    continue

                # ── Parse skills (strictly within skills section only) ──
                if current_section == "skills":
                    stripped = line.lstrip("• ●✓ ").strip()
                    # Skip proficiency indicators and empty lines
                    if not stripped or re.match(r"^[●•]+$", stripped):
                        continue
                    # Skip lines that look like section headers (shouldn't happen, but safety)
                    if is_section_header(line):
                        continue
                    if ":" in line:
                        skill_name = line.split(":", 1)[0].strip()
                        skill_items = [s.strip() for s in line.split(":", 1)[1].split(",")]
                        skills.extend([f"{skill_name}: {s}" for s in skill_items if s and len(s) > 1])
                    elif stripped and len(stripped) > 1:
                        skills.append(stripped)
                    continue

                # ── Parse experiences ──
                if current_section == "experience":
                    # A new company starts the next entry; finalize the prior entry first.
                    candidate = line.lstrip("•●▪ ").strip()
                    if (
                        not line.startswith(("•", "●", "▪"))
                        and candidate
                        and is_company_line(candidate, candidate.lower())
                        and not date_re.search(candidate)
                        and "|" not in candidate
                    ):
                        save_exp()
                        current_exp = {"company": candidate, "period": "", "role": "", "description": ""}
                        continue

                    # Regular bullet → description of current experience
                    if line.startswith("•"):
                        bullet = line.lstrip("• ").strip()
                        if current_exp and bullet:
                            if current_exp["description"]:
                                current_exp["description"] += "\n" + bullet
                            else:
                                current_exp["description"] = bullet
                        continue

                    # A role may be on its own line, followed by a separate date line.
                    if date_re.fullmatch(line.strip()):
                        if current_exp:
                            current_exp["period"] = line.strip()
                        continue

                    # Role and period may share a line or be split across two lines.
                    if "|" in line and date_re.search(line):
                        role_part, period_part = line.split("|", 1)
                        if current_exp is None:
                            current_exp = {"company": "", "period": "", "role": "", "description": ""}
                        current_exp["role"] = role_part.strip()
                        current_exp["period"] = period_part.strip()
                        continue

                    if line:
                        if current_exp and not current_exp["role"] and not current_exp["description"]:
                            match = re.match(r"^(.+?)\s*\|\s*(.+)$", line)
                            if match and date_re.fullmatch(match.group(2).strip()):
                                current_exp["role"] = match.group(1).strip()
                                current_exp["period"] = match.group(2).strip()
                            else:
                                current_exp["role"] = line
                        elif current_exp and current_exp["description"]:
                            current_exp["description"] += "\n" + line
                        elif current_exp and current_exp["role"]:
                            current_exp["description"] = line
                        else:
                            current_exp = {"company": "", "period": "", "role": line, "description": ""}
                        continue
                    continue

                # ── Parse education ──
                if current_section == "education":
                    if line.startswith("•"):
                        bullet = line.lstrip("• ").strip()
                        if current_edu and bullet:
                            if not current_edu.get("field"):
                                current_edu["field"] = bullet
                            else:
                                current_edu["field"] += " " + bullet
                        continue

                    if "|" in line or ":" in line:
                        save_edu()
                        parts = line.split("|") if "|" in line else line.split(":")
                        current_edu = {
                            "institution": parts[0].strip(),
                            "degree": parts[1].strip() if len(parts) > 1 else "",
                            "field": " | ".join(parts[2:]).strip() if len(parts) > 2 else "",
                        }
                    continue

                # ── Collect name candidates after LANGUAGES section ──
                if current_section == "languages":
                    value = line.lstrip("•●▪*- ").strip()
                    if value:
                        languages.extend(part.strip() for part in re.split(r"\s*[|;]\s*", value) if part.strip())
                    continue

            # ── Save last entries ──
            save_exp()
            save_edu()

            # ── Assemble name from collected lines ──
            if name_lines:
                profile["name"] = " ".join(name_lines)

        except Exception:
            pass

    return {"profile": profile, "extracted": {"experiences": experiences, "education": education, "skills": skills, "languages": languages}}

@app.post("/api/profile")
async def api_save_profile(data: dict):
    """Save reviewed data to the currently selected isolated profile."""
    try:
        profile_data = data.get("profile", {})
        extracted = data.get("extracted", {})
        target = _active_profile_path()
        if target.suffix != ".json":
            return JSONResponse(status_code=409, content={"error": "Crie um perfil nomeado para salvar sem substituir o arquivo legado."})
        saved = json.loads(target.read_text(encoding="utf-8"))
        saved["profile"] = profile_data
        saved["extracted"] = extracted
        target.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
        os.chmod(target, 0o600)
        return {"ok": True}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/profile/download-cv")
async def api_download_cv_pdf():
    """Generate a PDF from the current candidate profile."""
    try:
        import tempfile
        from ademdb.profile.cv_pdf import render_cv_pdf, render_profile_pdf

        target = _active_profile_path()
        if not target.exists():
            return JSONResponse(status_code=404, content={"error": "Profile not found. Upload a CV first."})
        if target.suffix != ".json" and _is_test_profile_file(target):
            return JSONResponse(status_code=409, content={"error": "O perfil legado contém dados de teste. Importe o CV em um perfil nomeado antes de gerar o PDF."})

        # Write profile text to a temp file for PDF rendering
        pdf_path = target.parent / f"profile_cv_{target.stem}.pdf"
        if target.suffix == ".json":
            saved = json.loads(target.read_text(encoding="utf-8"))
            render_profile_pdf(saved.get("profile", {}), saved.get("extracted", {}), pdf_path)
        else:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as tmp:
                tmp.write(target.read_text(encoding="utf-8")); tmp_path = tmp.name
            try: render_cv_pdf(tmp_path, pdf_path)
            finally: os.unlink(tmp_path)

        return FileResponse(str(pdf_path), media_type="application/pdf", filename="CV_Profile.pdf")
    except FileNotFoundError:
        return JSONResponse(status_code=404, content={"error": "Profile not found. Upload a CV first."})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"error": str(e)})

# ── Database API ─────────────────────────────────────────────────────────
@app.get("/api/db/info")
async def api_db_info():
    """Get database info, integrity check, and schema."""
    try:
        db = get_db_path()
        conn = sqlite3.connect(str(db))
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        total = conn.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
        active = conn.execute("SELECT COUNT(*) FROM offers WHERE active=1").fetchone()[0]
        with_details = conn.execute(
            "SELECT COUNT(*) FROM offers WHERE detail_json IS NOT NULL AND length(detail_json)>50"
        ).fetchone()[0]
        tables_info = []
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        for (tbl_name,) in tables:
            if tbl_name == "sqlite_sequence":
                continue
            cols = conn.execute(f"PRAGMA table_info([{tbl_name}])").fetchall()
            columns = [{"name": c[1], "type": c[2], "notnull": bool(c[3]), "dflt_value": c[4]} for c in cols]
            tables_info.append({"name": tbl_name, "columns": columns})
        conn.close()
        return {
            "path": str(db),
            "shared_offers_database": True,
            "active_profile": _profile_registry()[1],
            "profile_stores": [{"id": p["id"], "name": p["name"], "path": str(PROFILES_DIR / f"{p['id']}.json")} for p in _profile_registry()[0]],
            "integrity": integrity,
            "stats": {"total": total, "active": active, "with_details": with_details, "scores": len(load_scores())},
            "tables": tables_info,
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/db/backup")
async def api_db_backup():
    """Create a backup of the current database."""
    try:
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"adem_jobs_{timestamp}.sqlite3"
        backup_path = BACKUPS_DIR / backup_name
        import shutil
        shutil.copy2(str(get_db_path()), str(backup_path))
        return {"ok": True, "backup": backup_name}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/db/reset")
async def api_db_reset():
    """Reset database to most recent backup."""
    try:
        backups = sorted(BACKUPS_DIR.glob("adem_jobs_*.sqlite3"), reverse=True)
        if not backups:
            return JSONResponse(status_code=404, content={"error": "No backups found"})
        import shutil
        shutil.copy2(str(backups[0]), str(get_db_path()))
        return {"ok": True, "restored_from": backups[0].name}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/api/db/backups")
async def api_db_backups():
    """List existing backups with metadata."""
    try:
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        backups = sorted(BACKUPS_DIR.glob("adem_jobs_*.sqlite3"), reverse=True)
        result = []
        for bp in backups:
            stat = bp.stat()
            dt = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
            result.append({
                "name": bp.name,
                "size": stat.st_size,
                "date": dt.strftime("%Y-%m-%d %H:%M"),
                "size_human": f"{stat.st_size / 1024:.1f} KB",
            })
        return {"backups": result}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/db/restore")
async def api_db_restore(data: dict):
    """Restore from a specific backup."""
    try:
        backup_name = data.get("name", "")
        backup_path = BACKUPS_DIR / backup_name
        if not backup_path.exists():
            return JSONResponse(status_code=404, content={"error": "Backup not found"})
        import shutil
        shutil.copy2(str(backup_path), str(get_db_path()))
        return {"ok": True}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/db/select")
async def api_db_select(data: dict):
    """Select and connect to a new database file."""
    try:
        db_path_str = data.get("path", "").strip()
        if not db_path_str:
            return JSONResponse(status_code=400, content={"error": "Caminho do banco não fornecido"})

        candidate = Path(db_path_str).expanduser().resolve()

        # Validate file exists
        if not candidate.is_file():
            return JSONResponse(status_code=404, content={"error": f"Arquivo não encontrado: {candidate}"})

        # Validate it's a SQLite database
        try:
            conn = sqlite3.connect(str(candidate))
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            total = conn.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
            active = conn.execute("SELECT COUNT(*) FROM offers WHERE active=1").fetchone()[0]
            with_details = conn.execute(
                "SELECT COUNT(*) FROM offers WHERE detail_json IS NOT NULL AND length(detail_json)>50"
            ).fetchone()[0]
            conn.close()
        except Exception as e:
            return JSONResponse(status_code=400, content={"error": f"Não é um banco SQLite válido: {e}"})

        if integrity != "ok":
            return JSONResponse(status_code=400, content={"error": f"Banco com integridade comprometida: {integrity}"})

        # Persist the path in .env
        env_path = PROJECT_ROOT / ".env"
        if env_path.exists():
            env_content = env_path.read_text(encoding="utf-8")
            lines = env_content.splitlines()
            found = False
            new_lines = []
            for line in lines:
                stripped = line.strip()
                if stripped.startswith("ADEMDB_DATABASE=") or stripped.startswith("# ADEMDB_DATABASE="):
                    if stripped.startswith("#"):
                        new_lines.append(f"ADEMDB_DATABASE={candidate}")
                        found = True
                    else:
                        new_lines.append(f"ADEMDB_DATABASE={candidate}")
                        found = True
                else:
                    new_lines.append(line)
            if not found:
                new_lines.insert(0, f"# Database path\nADEMDB_DATABASE={candidate}\n")
            env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

        # Update mutable state so all subsequent requests use the new path
        global _active_db_path
        _active_db_path = str(candidate)

        return {
            "ok": True,
            "path": str(candidate),
            "stats": {"total": total, "active": active, "with_details": with_details},
            "message": f"Banco conectado: {candidate}",
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

# ── Telegram API ─────────────────────────────────────────────────────────
@app.post("/api/telegram/test")
async def api_telegram_test():
    """Send a test message via Telegram."""
    import os
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        return JSONResponse(status_code=400, content={"ok": False, "message": "Token ou Chat ID não configurado"})
    try:
        import httpx
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        resp = httpx.post(url, json={
            "chat_id": chat_id,
            "text": "🤖 Teste ADEMDB\n\nEsta é uma mensagem de teste. O bot está funcionando corretamente.",
        }, timeout=10)
        if resp.status_code == 200:
            return {"ok": True, "message": "Mensagem enviada com sucesso!"}
        else:
            return {"ok": False, "message": f"Erro: {resp.text}"}
    except Exception as e:
        return {"ok": False, "message": str(e)}

# ── AI Provider Configuration (Fase G.0) ────────────────────────────────
PROVIDERS_CONFIG = {
    "active_provider": os.environ.get("ADEMDB_ACTIVE_PROVIDER", "lm_studio"),
    "lm_studio": {
        "base_url": os.environ.get("ADEMDB_LMSTUDIO_BASE_URL", "http://127.0.0.1:1234/v1"),
        "model": os.environ.get("ADEMDB_LMSTUDIO_MODEL", "local-model"),
        "api_key": os.environ.get("ADEMDB_LMSTUDIO_API_KEY", ""),
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": os.environ.get("ADEMDB_GEMINI_MODEL", "gemini-2.0-flash"),
        "api_key": os.environ.get("ADEMDB_GEMINI_API_KEY", ""),
    },
    "anthropic": {
        "base_url": "https://api.anthropic.com/v1/",
        "model": os.environ.get("ADEMDB_ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
        "api_key": os.environ.get("ADEMDB_ANTHROPIC_API_KEY", ""),
    },
}


def _save_provider_config():
    """Persist provider config to .env file atomically."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        return
    lines = env_path.read_text(encoding="utf-8").splitlines()
    keys_to_update = {
        "ADEMDB_ACTIVE_PROVIDER": PROVIDERS_CONFIG["active_provider"],
        "ADEMDB_LMSTUDIO_BASE_URL": PROVIDERS_CONFIG["lm_studio"]["base_url"],
        "ADEMDB_LMSTUDIO_MODEL": PROVIDERS_CONFIG["lm_studio"]["model"],
        "ADEMDB_LMSTUDIO_API_KEY": PROVIDERS_CONFIG["lm_studio"]["api_key"],
        "ADEMDB_GEMINI_MODEL": PROVIDERS_CONFIG["gemini"]["model"],
        "ADEMDB_GEMINI_API_KEY": PROVIDERS_CONFIG["gemini"]["api_key"],
        "ADEMDB_ANTHROPIC_MODEL": PROVIDERS_CONFIG["anthropic"]["model"],
        "ADEMDB_ANTHROPIC_API_KEY": PROVIDERS_CONFIG["anthropic"]["api_key"],
    }
    new_lines = []
    updated_keys = set()
    for line in lines:
        stripped = line.strip()
        matched = False
        for key, val in keys_to_update.items():
            if stripped.startswith(key + "=") or stripped.startswith(key + "="):
                new_lines.append(f"{key}={val}")
                updated_keys.add(key)
                matched = True
                break
        if not matched:
            new_lines.append(line)
    # Add missing keys
    for key, val in keys_to_update.items():
        if key not in updated_keys:
            new_lines.append(f"{key}={val}")
    tmp_path = env_path.with_suffix(".env.tmp")
    tmp_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    tmp_path.rename(env_path)


@app.get("/api/config/providers")
async def api_get_providers():
    """Get current provider configuration."""
    return PROVIDERS_CONFIG


@app.post("/api/config/providers")
async def api_save_providers(data: dict):
    """Save provider configuration to .env."""
    try:
        active = data.get("active_provider", "lm_studio")
        PROVIDERS_CONFIG["active_provider"] = active
        for provider in ["lm_studio", "gemini", "anthropic"]:
            if provider in data:
                pconf = data[provider]
                if provider == "lm_studio":
                    PROVIDERS_CONFIG["lm_studio"]["base_url"] = pconf.get("base_url", PROVIDERS_CONFIG["lm_studio"]["base_url"])
                    PROVIDERS_CONFIG["lm_studio"]["model"] = pconf.get("model", PROVIDERS_CONFIG["lm_studio"]["model"])
                    if pconf.get("api_key"):
                        PROVIDERS_CONFIG["lm_studio"]["api_key"] = pconf["api_key"]
                elif provider == "gemini":
                    PROVIDERS_CONFIG["gemini"]["model"] = pconf.get("model", PROVIDERS_CONFIG["gemini"]["model"])
                    if pconf.get("api_key"):
                        PROVIDERS_CONFIG["gemini"]["api_key"] = pconf["api_key"]
                elif provider == "anthropic":
                    PROVIDERS_CONFIG["anthropic"]["model"] = pconf.get("model", PROVIDERS_CONFIG["anthropic"]["model"])
                    if pconf.get("api_key"):
                        PROVIDERS_CONFIG["anthropic"]["api_key"] = pconf["api_key"]
        _save_provider_config()
        # Update os.environ for current process
        os.environ["ADEMDB_ACTIVE_PROVIDER"] = active
        return {"ok": True, "message": "Configuração salva com sucesso"}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.post("/api/config/providers/test")
async def api_test_provider(data: dict):
    """Test connection to the configured AI provider."""
    try:
        import httpx
        provider = data.get("provider", "lm_studio")
        base_url = data.get("base_url", "")
        model = data.get("model", "")
        api_key = data.get("api_key", "")

        if not base_url or not model:
            return {"ok": False, "message": "Endpoint e modelo são obrigatórios"}

        headers = {}
        if provider == "anthropic" and api_key:
            headers["x-api-key"] = api_key
            headers["anthropic-version"] = "2023-06-01"
            url = f"{base_url}messages"
            payload = {"model": model, "max_tokens": 10, "messages": [{"role": "user", "content": "Hi"}]}
        else:
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            url = f"{base_url}/chat/completions"
            payload = {"model": model, "max_tokens": 10, "messages": [{"role": "user", "content": "Hi"}]}

        start = time.time()
        resp = httpx.post(url, json=payload, headers=headers, timeout=15)
        latency_ms = round((time.time() - start) * 1000)

        if resp.status_code == 200:
            return {"ok": True, "message": f"Conexão estabelecida ({latency_ms}ms)", "latency_ms": latency_ms}
        else:
            return {"ok": False, "message": f"Erro {resp.status_code}: {resp.text[:200]}", "latency_ms": latency_ms}
    except Exception as e:
        return {"ok": False, "message": str(e)}


# ── CV Upload / Extraction API ───────────────────────────────────────────
@app.post("/api/cv/upload")
async def api_cv_upload(request: Request):
    """Upload and extract text from a CV (PDF or DOCX)."""
    try:
        form = await request.form()
        file = form.get("file")
        if not file:
            return JSONResponse(status_code=400, content={"error": "No file provided"})

        filename = file.filename or ""
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in ("pdf", "docx"):
            return JSONResponse(status_code=400, content={"error": "Apenas PDF e DOCX são suportados"})

        import sys
        sys.path.insert(0, str(PROJECT_ROOT / "src"))
        os.environ.setdefault("ADEMDB_DATABASE", str(get_db_path()))

        from ademdb.profile.cv_import import extract_cv_text
        from ademdb.profile.cv_parser import parse_cv_text
        import tempfile
        content = await file.read()
        # Write to temp file so extract_cv_text can read it (expects a path)
        tmp = tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False)
        try:
            tmp.write(content)
            tmp.close()
            text = extract_cv_text(tmp.name)
        finally:
            try:
                os.unlink(tmp.name)
            except OSError:
                pass

        structured = parse_cv_text(text)
        return {"ok": True, "text": text, "filename": filename, **structured}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

# ── Applications API ─────────────────────────────────────────────────────
@app.post("/api/applications/generate")
async def api_generate_applications(data: dict):
    """Generate documents for selected offers."""
    refs = data.get("refs", [])
    if not refs:
        return JSONResponse(status_code=400, content={"error": "No refs provided"})
    try:
        profile_path = _active_profile_path()
        if profile_path.suffix != ".json":
            return JSONResponse(status_code=409, content={"error": "Selecione ou crie um perfil nomeado antes de gerar documentos."})
        if profile_path.suffix == ".json":
            saved_profile = json.loads(profile_path.read_text(encoding="utf-8"))
            saved_profile["applications"] = list(dict.fromkeys([*saved_profile.get("applications", []), *[str(r) for r in refs]]))
            states = saved_profile.setdefault("application_states", {})
            for ref in refs: states[str(ref)] = "documents_generated"
            profile_path.write_text(json.dumps(saved_profile, ensure_ascii=False, indent=2), encoding="utf-8")
            os.chmod(profile_path, 0o600)
        profile_apps_dir = get_apps_dir() / (profile_path.stem if profile_path.suffix == ".json" else "default")
        import sys
        sys.path.insert(0, str(PROJECT_ROOT / "src"))
        os.environ.setdefault("ADEMDB_DATABASE", str(get_db_path()))
        from ademdb.core.offer import Offer
        documents = []
        for ref in refs:
            conn = get_db()
            cursor = conn.execute("SELECT * FROM offers WHERE ref = ?", (ref,))
            columns = [desc[0] for desc in cursor.description]
            row = cursor.fetchone()
            conn.close()
            if not row:
                continue
            # Build Offer object from DB row using column names
            row_dict = dict(zip(columns, row))
            offer = Offer.from_row(row_dict)
            try:
                detail = json.loads(offer.detail_json or "{}")
            except (json.JSONDecodeError, TypeError):
                detail = {}
            docs = []
            # Generate CV
            try:
                from ademdb.profile.cv_tailor import tailor_cv
                cv_path = tailor_cv(offer, output_dir=profile_apps_dir / ref, profile_path=profile_path)
                if cv_path and cv_path.exists():
                    content = cv_path.read_text(errors="replace")[:2000]
                else:
                    content = "CV gerado com sucesso"
                docs.append({"type": "cv", "title": "CV Personalizado", "content": content, "status": "ready"})
            except Exception as e:
                docs.append({"type": "cv", "title": "CV Personalizado", "content": f"Erro: {e}", "status": "error"})
            # Generate motivation letter
            try:
                from ademdb.profile.motivation_letter import generate_motivation_letter
                letter_path = generate_motivation_letter(offer, output_dir=profile_apps_dir / ref, profile_path=profile_path)
                if letter_path and letter_path.exists():
                    content = letter_path.read_text(errors="replace")[:2000]
                else:
                    content = "Carta gerada com sucesso"
                docs.append({"type": "letter", "title": "Carta de Motivação", "content": content, "status": "ready"})
            except Exception as e:
                docs.append({"type": "letter", "title": "Carta de Motivação", "content": f"Erro: {e}", "status": "error"})
            # Generate email draft
            try:
                from ademdb.writing.email_draft import generate_email_draft
                employer = detail.get("offer", {}).get("employer", "") or ""
                email_draft = generate_email_draft(offer, employer=employer, detail_json_str=json.dumps(detail, ensure_ascii=False), profile_path=profile_path)
                if isinstance(email_draft, dict):
                    content = json.dumps(email_draft, ensure_ascii=False, indent=2)[:2000]
                else:
                    content = str(email_draft)[:2000]
                docs.append({"type": "email", "title": "Rascunho de Email", "content": content, "status": "ready"})
            except Exception as e:
                docs.append({"type": "email", "title": "Rascunho de Email", "content": f"Erro: {e}", "status": "error"})
            documents.extend(docs)
        return {"documents": documents}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/api/applications/download/{ref}")
async def api_download_application(ref: str):
    """Download generated application PDF for an offer."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", ref):
        return JSONResponse(status_code=400, content={"error": "Referência de oferta inválida."})
    profile_path = _active_profile_path()
    apps_dir = get_apps_dir() / (profile_path.stem if profile_path.suffix == ".json" else "default") / ref
    tailored_pdf = apps_dir / f"CV_{ref}.pdf"
    if tailored_pdf.is_file():
        return FileResponse(str(tailored_pdf), media_type="application/pdf", filename=tailored_pdf.name)
    return JSONResponse(status_code=404, content={"error": "PDF not found"})
