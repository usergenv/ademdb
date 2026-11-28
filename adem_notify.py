#!/usr/bin/env python3
"""Send pending ADEM job offers to Telegram."""

import argparse
import json
import os
import sqlite3
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("ADEMDB_DB_PATH", ROOT / "data" / "adem_jobs.sqlite3"))
ENV_PATH = ROOT / ".env"


def load_env():
    """Load simple KEY=value entries from a local .env file."""
    if not ENV_PATH.exists():
        return

    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


def send_telegram(text):
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    if not token or not chat_id:
        raise RuntimeError(
            "Configure TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID no .env"
        )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urlencode({
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": "true",
    }).encode()

    request = Request(
        url,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )

    with urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("ok"):
        raise RuntimeError("Telegram API não confirmou o envio")

    return int(result["result"]["message_id"])


def make_message(ref, title, url, detail_json):
    try:
        detail = json.loads(detail_json or "{}")
    except (TypeError, json.JSONDecodeError):
        detail = {}

    application = detail.get("application") or {}

    lines = [
        f"Oferta ADEM: {title or 'Título não informado'}",
        f"Referência: {ref}",
    ]

    employer_ref = application.get("employer_ref")
    if employer_ref:
        lines.append(f"Referência empregador: {employer_ref}")

    method = application.get("method")
    if method:
        lines.append(f"Método: {method}")

    emails = application.get("emails") or []
    if emails:
        lines.append("Email: " + ", ".join(emails[:3]))

    links = application.get("portal_links") or []
    for item in links[:2]:
        if isinstance(item, dict) and item.get("url"):
            label = item.get("text") or "Candidatura externa"
            lines.append(f"{label}: {item['url']}")

    if url:
        lines.append(f"Oferta: {url}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Pré-visualiza ou envia ofertas ADEM pendentes ao Telegram."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Número máximo de ofertas (padrão: 10)",
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="Envia ao Telegram e marca as ofertas como enviadas",
    )
    parser.add_argument(
        "--keywords",
        default="support,helpdesk,help desk,service desk,technicien informatique,"
                "technicien IT,technicien itinérant,serveur,serveuse,barman,"
                "barista,restauration,réceptionniste,receptionniste,"
                "hôte de caisse,hote de caisse,employé polyvalent,employe polyvalent,"
                "caissier,caisse",
        help="Palavras-chave separadas por vírgula para filtrar títulos",
    )
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit deve ser maior que zero")

    load_env()

    if not DB_PATH.exists():
        raise SystemExit(f"Banco não encontrado: {DB_PATH}")

    if args.send and (
        not os.environ.get("TELEGRAM_BOT_TOKEN")
        or not os.environ.get("TELEGRAM_CHAT_ID")
    ):
        raise SystemExit(
            "Configure TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID no .env"
        )

    conn = sqlite3.connect(DB_PATH)

    try:
        keywords = [word.strip().lower() for word in args.keywords.split(",") if word.strip()]
        if not keywords:
            parser.error("Informe pelo menos uma palavra-chave em --keywords")

        conditions = " OR ".join("lower(title) LIKE ?" for _ in keywords)
        query = f"""
            SELECT ref, title, url, detail_json
            FROM offers
            WHERE active = 1
              AND detail_json IS NOT NULL
              AND notification_state = 'pending'
              AND ({conditions})
            ORDER BY first_seen DESC
            LIMIT ?
        """
        params = tuple(f"%{word}%" for word in keywords) + (args.limit,)
        rows = conn.execute(query, params).fetchall()

        if not rows:
            print("Nenhuma oferta pendente com detalhes.")
            return

        print(f"Ofertas encontradas: {len(rows)}")
        print("Modo:", "ENVIO" if args.send else "PRÉ-VISUALIZAÇÃO")

        for ref, title, url, detail_json in rows:
            message = make_message(ref, title, url, detail_json)
            print("\n" + "-" * 40)
            print(message)

            if not args.send:
                continue

            try:
                message_id = send_telegram(message)
            except Exception as error:
                print(f"Falha no envio da oferta {ref}: {error}")
                continue

            conn.execute("""
                UPDATE offers
                SET notification_state = 'notified',
                    telegram_message_id = ?
                WHERE ref = ?
            """, (message_id, ref))
            conn.commit()
            print(f"Enviada e marcada: {ref}")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
