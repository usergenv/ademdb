"""Convert modular ADEMDB offers into the legacy scoring candidate format."""

import json


def _as_list(value):
    if isinstance(value, list):
        return value
    if value is None or value == "":
        return []
    return [value]


def load_candidates(conn, limit=0):
    """Load active offers with details in the format expected by score_all."""
    query = """
        SELECT ref, title, url, listing_json, detail_json
        FROM offers
        WHERE active = 1 AND detail_json IS NOT NULL
        ORDER BY last_seen DESC
    """

    rows = conn.execute(query).fetchall()
    candidates = []

    for row in rows:
        try:
            listing = json.loads(row["listing_json"] or "{}")
            detail = json.loads(row["detail_json"] or "{}")
        except (json.JSONDecodeError, TypeError):
            continue

        offer = detail.get("offer") or {}

        def get_value(key, detail_key=None, default=""):
            return offer.get(
                detail_key or key,
                listing.get(key, default),
            )

        candidate = {
            "ref": str(row["ref"]),
            "title": row["title"] or offer.get("title", ""),
            "url": detail.get("url") or row["url"] or "",
            "commune": get_value("commune"),
            "canton": get_value("canton"),
            "domain": get_value("domain"),
            "contract": get_value("contract"),
            "duration": get_value("duration"),
            "time_type": get_value("time_type", "time"),
            "experience": get_value("experience"),
            "languages": _as_list(get_value("languages")),
            "required_languages": _as_list(
                get_value("required_languages", "requiredLanguages")
            ),
            "skills": _as_list(get_value("skills")),
            "description": detail.get("description", ""),
        }

        candidates.append(candidate)

        if limit > 0 and len(candidates) >= limit:
            break

    return candidates
