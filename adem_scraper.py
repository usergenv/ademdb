#!/usr/bin/env python3

import argparse
import json
import os
import re
import sqlite3
import time
import unicodedata
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from bs4 import BeautifulSoup


INDEX_ID = (
    "L2NvbnRlbnQvYWRlbTIwMjMvZW4vam9iYm9hcmQvamNyOmNv"
    "bnRlbnQvcm9vdC9yb290LXJlc3BvbnNpdmVncmlkL2NvbnRl"
    "bnQtcmVzcG9uc2l2ZWdyaWQvc2VjdGlvbnMtcmVzcG9uc2l2"
    "ZWdyaWQvc2VjdGlvbl9sb2NhbG5hdi9jb2wxL2pvYmJvYXJk"
)

INDEX_URL = f"https://adem.public.lu/ctie/jobboard?id={INDEX_ID}"
DETAIL_BASE = "https://adem.public.lu/en/jobboard/offre/"

# O banco é criado na mesma pasta do script, não no diretório de execução
def _resolve_db_path():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    db_dir = os.path.join(script_dir, "data")
    os.makedirs(db_dir, exist_ok=True)
    return os.path.join(db_dir, "adem_jobs.sqlite3")


def now():
    return datetime.now(timezone.utc).isoformat()


def slugify(title):
    title = unicodedata.normalize("NFKD", title)
    title = title.encode("ascii", "ignore").decode("ascii")
    title = title.lower()
    title = re.sub(r"[^a-z0-9]+", "-", title)
    return title.strip("-")


def fetch(url):
    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; ADEMJobMonitor/1.0)",
            "Accept": "text/html,application/x-ndjson,*/*",
        },
    )

    with urlopen(request, timeout=30) as response:
        return response.read()


def get_listing():
    print("Baixando listagem ADEM...")
    raw = fetch(INDEX_URL).decode("utf-8", errors="replace")

    total_reported = None
    items = []

    for line in raw.splitlines():
        if not line.strip():
            continue

        data = json.loads(line)

        if data.get("type") == "meta":
            total_reported = int(data.get("total", 0))

        elif data.get("type") == "items":
            items.extend(data.get("items", []))

    refs = [str(item.get("ref", "")) for item in items]

    if (
        not total_reported
        or len(items) != total_reported
        or len(set(refs)) != total_reported
        or "" in refs
    ):
        raise RuntimeError(
            "Listagem incompleta ou com referências duplicadas. "
            "Não será feita remoção de ofertas."
        )

    print(f"Listagem validada: {len(items)} ofertas")
    return items


def init_db(conn):
    conn.execute("""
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

    conn.execute("""
        CREATE TABLE IF NOT EXISTS scan_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scanned_at TEXT NOT NULL,
            listing_count INTEGER NOT NULL,
            details_downloaded INTEGER NOT NULL,
            details_failed INTEGER NOT NULL
        )
    """)

    conn.execute("""
        CREATE TEMP TABLE IF NOT EXISTS current_refs (
            ref TEXT PRIMARY KEY
        )
    """)

    conn.commit()


def save_listing(conn, items):
    timestamp = now()

    conn.execute("DELETE FROM current_refs")

    for item in items:
        ref = str(item["ref"])
        title = item.get("title", "")
        url = DETAIL_BASE + slugify(title) + "-" + ref + ".html"

        conn.execute(
            "INSERT INTO current_refs(ref) VALUES (?)",
            (ref,),
        )

        conn.execute("""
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
            ref,
            title,
            url,
            json.dumps(item, ensure_ascii=False),
            timestamp,
            timestamp,
        ))

    # Só removemos ofertas após a listagem completa ter sido validada.
    conn.execute("""
        UPDATE offers
        SET active = 0
        WHERE ref NOT IN (SELECT ref FROM current_refs)
    """)

    conn.commit()


def get_detail(url, expected_ref):
    html = fetch(url).decode("utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")

    component = soup.select_one(".cmp-jobofferdetail")

    if not component:
        raise ValueError("Componente de detalhes não encontrado")

    config = json.loads(component.get("data-config", "{}"))
    offer = config.get("offer", {})

    if str(offer.get("ref", "")) != str(expected_ref):
        raise ValueError(
            f"Referência incorreta: {offer.get('ref')}"
        )

    description = soup.select_one(".jobboard-offer-description")
    description_text = (
        description.get_text("\n", strip=True)
        if description else ""
    )

    return {
        "ref": str(expected_ref),
        "url": url,
        "offer": offer,
        "description": description_text,
        "fetched_at": now(),
    }


def download_missing_details(conn, limit, delay):
    rows = conn.execute("""
        SELECT ref, title, url
        FROM offers
        WHERE active = 1 AND detail_json IS NULL
    """).fetchall()

    if limit:
        rows = rows[:limit]

    print(f"Detalhes pendentes nesta execução: {len(rows)}")

    downloaded = 0
    failed = 0

    for index, (ref, title, url) in enumerate(rows, 1):
        try:
            detail = get_detail(url, ref)

            conn.execute("""
                UPDATE offers
                SET detail_json = ?
                WHERE ref = ?
            """, (
                json.dumps(detail, ensure_ascii=False),
                ref,
            ))

            conn.commit()
            downloaded += 1
            print(f"[{index}/{len(rows)}] OK {ref} | {title}")

        except Exception as error:
            failed += 1
            print(f"[{index}/{len(rows)}] ERRO {ref} | {error}")

        time.sleep(delay)

    return downloaded, failed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Limita quantas descrições baixar (0 = todas pendentes)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Intervalo entre requisições de detalhes em segundos",
    )
    args = parser.parse_args()

    db_path = _resolve_db_path()
    print(f"Banco: {db_path}")
    conn = sqlite3.connect(db_path)
    init_db(conn)

    try:
        items = get_listing()
        save_listing(conn, items)

        downloaded, failed = download_missing_details(
            conn,
            args.limit,
            args.delay,
        )

        conn.execute("""
            INSERT INTO scan_log (
                scanned_at, listing_count,
                details_downloaded, details_failed
            )
            VALUES (?, ?, ?, ?)
        """, (now(), len(items), downloaded, failed))

        conn.commit()

        active = conn.execute(
            "SELECT COUNT(*) FROM offers WHERE active = 1"
        ).fetchone()[0]

        print("\nResumo:")
        print(f"Ofertas ativas: {active}")
        print(f"Detalhes baixados: {downloaded}")
        print(f"Falhas: {failed}")
        print(f"Banco: {db_path}")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
