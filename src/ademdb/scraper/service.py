"""Modular scraper service using the validated legacy ADEM collector."""

import argparse
import json
from datetime import datetime, timezone

from ademdb.core.database import (
    connect,
    initialize_schema,
    save_listing,
)
from ademdb.scraper import legacy_scraper as legacy


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def run(limit=0, delay=0.5):
    conn = connect()
    print(f"Banco ADEMDB: {conn.execute('PRAGMA database_list').fetchone()[2]}")

    try:
        initialize_schema(conn)

        # Reuse the existing ADEM listing collector.
        items = legacy.get_listing()

        if not items:
            raise RuntimeError(
                "A ADEM retornou uma listagem vazia; banco não será alterado."
            )

        # Prepare records for the modular database layer.
        prepared = []
        for item in items:
            ref = str(item["ref"])
            title = item.get("title", "")
            url = (
                legacy.DETAIL_BASE
                + legacy.slugify(title)
                + "-"
                + ref
                + ".html"
            )

            prepared.append({
                "ref": ref,
                "title": title,
                "url": url,
                "listing_json": json.dumps(item, ensure_ascii=False),
            })

        save_listing(conn, prepared)

        # Reuse the existing detail downloader.
        downloaded, failed = legacy.download_missing_details(
            conn,
            limit,
            delay,
        )

        conn.execute("""
            INSERT INTO scan_log (
                scanned_at, listing_count,
                details_downloaded, details_failed
            )
            VALUES (?, ?, ?, ?)
        """, (now_iso(), len(items), downloaded, failed))
        conn.commit()

        active = conn.execute(
            "SELECT COUNT(*) FROM offers WHERE active = 1"
        ).fetchone()[0]

        print("\nResumo:")
        print(f"Ofertas ativas: {active}")
        print(f"Detalhes baixados: {downloaded}")
        print(f"Falhas: {failed}")

    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="ADEMDB modular ADEM scraper"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Limite de detalhes para baixar (0 = todos pendentes)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Intervalo entre requisições de detalhes",
    )
    args = parser.parse_args()
    run(args.limit, args.delay)


if __name__ == "__main__":
    main()
