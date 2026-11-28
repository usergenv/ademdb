"""SQLite database access for ADEMDB."""

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def default_database_path() -> Path:
    """Return the legacy-compatible database path."""
    configured = os.environ.get("ADEMDB_DATABASE")
    if configured:
        return Path(configured).expanduser()

    project_root = Path(__file__).resolve().parents[3]
    return project_root / "data" / "adem_jobs.sqlite3"


def connect(database_path: str | Path | None = None) -> sqlite3.Connection:
    """Open the ADEMDB SQLite database."""
    path = Path(database_path) if database_path else default_database_path()
    path = path.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create tables and apply the existing lightweight migrations."""
    connection.execute("""
        CREATE TABLE IF NOT EXISTS offers (
            ref TEXT PRIMARY KEY,
            title TEXT,
            url TEXT,
            listing_json TEXT NOT NULL,
            detail_json TEXT,
            first_seen TEXT NOT NULL,
            last_seen TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        )
    """)

    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(offers)")
    }

    if "notification_state" not in columns:
        connection.execute("""
            ALTER TABLE offers
            ADD COLUMN notification_state TEXT NOT NULL DEFAULT 'pending'
        """)

    if "telegram_message_id" not in columns:
        connection.execute("""
            ALTER TABLE offers
            ADD COLUMN telegram_message_id INTEGER
        """)

    if "submitted" not in columns:
        connection.execute("""
            ALTER TABLE offers
            ADD COLUMN submitted INTEGER NOT NULL DEFAULT 0
        """)

    if "submitted_at" not in columns:
        connection.execute("""
            ALTER TABLE offers
            ADD COLUMN submitted_at TEXT
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS scan_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scanned_at TEXT NOT NULL,
            listing_count INTEGER NOT NULL,
            details_downloaded INTEGER NOT NULL,
            details_failed INTEGER NOT NULL
        )
    """)

    connection.execute("""
        CREATE TEMP TABLE IF NOT EXISTS current_refs (
            ref TEXT PRIMARY KEY
        )
    """)

    connection.commit()


def save_listing(connection: sqlite3.Connection, items: list[dict]) -> None:
    """Persist a validated listing and deactivate offers no longer present."""
    if not items:
        raise ValueError(
            "Listagem vazia; nenhuma oferta será alterada."
        )

    prepared = []
    refs = set()

    # Validate and prepare the entire listing before changing the database.
    for item in items:
        ref = str(item.get("ref", "")).strip()
        if not ref:
            raise ValueError("Oferta sem referência.")
        if ref in refs:
            raise ValueError(f"Referência duplicada: {ref}")

        refs.add(ref)
        listing_data = item.get("listing_json", item)
        if not isinstance(listing_data, str):
            listing_data = json.dumps(
                listing_data, ensure_ascii=False
            )

        prepared.append((
            ref,
            item.get("title", ""),
            item.get("url", ""),
            listing_data,
        ))

    timestamp = datetime.now(timezone.utc).isoformat()

    try:
        connection.execute("DELETE FROM current_refs")

        for ref, title, url, listing_json in prepared:
            connection.execute(
                "INSERT INTO current_refs(ref) VALUES (?)",
                (ref,),
            )
            connection.execute("""
                INSERT INTO offers (
                    ref, title, url, listing_json,
                    first_seen, last_seen, active
                )
                VALUES (?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(ref) DO UPDATE SET
                    title = excluded.title,
                    url = excluded.url,
                    listing_json = excluded.listing_json,
                    last_seen = excluded.last_seen,
                    active = 1
            """, (
                ref, title, url, listing_json,
                timestamp, timestamp,
            ))

        connection.execute("""
            UPDATE offers
            SET active = 0
            WHERE ref NOT IN (SELECT ref FROM current_refs)
        """)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
