"""Incremental scoring service for ADEMDB offers."""

import json
import os
from pathlib import Path

from ademdb.config import load_env
from ademdb.profile.cv_import import DEFAULT_PROFILE_PATH
from ademdb.core.database import connect, default_database_path
from ademdb.scoring.candidates import load_candidates
from ademdb.scoring.legacy_batch import score_batch


BATCH_SIZE = 5


def _parse_response(raw, expected_refs):
    """Parse and validate a complete batch response."""
    text = raw.strip()

    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    results = json.loads(text)

    if not isinstance(results, list):
        raise ValueError("A resposta do modelo não é uma lista JSON.")

    parsed = {}
    for item in results:
        if not isinstance(item, dict):
            raise ValueError("Resultado inválido: esperado objeto JSON.")

        ref = str(item.get("ref", "")).strip()
        career_score = item.get("career_score")
        job_score = item.get("job_score")

        if not ref or ref not in expected_refs:
            raise ValueError(f"Referência inesperada na resposta: {ref!r}")
        if ref in parsed:
            raise ValueError(f"Referência duplicada na resposta: {ref}")

        for field, score in (
            ("career_score", career_score),
            ("job_score", job_score),
        ):
            if (
                isinstance(score, bool)
                or not isinstance(score, int)
                or not 0 <= score <= 10
            ):
                raise ValueError(f"Nota {field} inválida para {ref}: {score!r}")

        for field in ("reason", "key_requirements", "barriers"):
            if not isinstance(item.get(field), str):
                raise ValueError(f"Campo {field!r} inválido para {ref}")

        # Compatibilidade com código antigo que ainda lê "score".
        item["score"] = career_score
        parsed[ref] = item

    missing = expected_refs - parsed.keys()
    if missing:
        raise ValueError(
            "O modelo não retornou todas as referências do lote: "
            + ", ".join(sorted(missing))
        )

    return parsed


def _save_scores(path, scores):
    """Write results atomically to avoid corrupting the file on interruption."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(scores, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary.replace(path)


def run_scoring(batch_size=BATCH_SIZE, limit=0):
    load_env()

    database_path = default_database_path().expanduser()
    if not database_path.is_file():
        raise FileNotFoundError(
            f"Banco não encontrado: {database_path}. "
            "Configure ADEMDB_DATABASE ou execute primeiro a coleta."
        )

    profile_path = Path(
        os.getenv("ADEMDB_PROFILE_PATH", str(DEFAULT_PROFILE_PATH))
    ).expanduser()
    if not profile_path.is_file():
        raise FileNotFoundError(
            f"Perfil do CV não encontrado: {profile_path}. "
            "Importe seu CV para gerar o perfil local antes do scoring."
        )

    output_path = Path(
        os.getenv("ADEMDB_SCORE_OUTPUT", "data/qwen_scores.json")
    ).expanduser()

    profile = profile_path.read_text(encoding="utf-8").strip()
    if not profile:
        raise ValueError(f"O perfil está vazio: {profile_path}")

    if batch_size < 1:
        raise ValueError("batch_size deve ser pelo menos 1.")

    if output_path.exists():
        existing = json.loads(output_path.read_text(encoding="utf-8"))
        if isinstance(existing, list):
            scores = {
                str(item["ref"]): item
                for item in existing
                if isinstance(item, dict) and item.get("ref")
            }
        elif isinstance(existing, dict):
            scores = existing
        else:
            raise ValueError("Formato inválido no arquivo de scores.")
    else:
        scores = {}

    conn = connect(database_path)
    try:
        candidates = load_candidates(conn, limit=limit)
    finally:
        conn.close()

    pending = [
        candidate for candidate in candidates
        if candidate["ref"] not in scores
    ]

    print(f"Vagas detalhadas carregadas: {len(candidates)}")
    print(f"Já pontuadas: {len(candidates) - len(pending)}")
    print(f"Pendentes: {len(pending)}")

    if not pending:
        print("Não há vagas pendentes de scoring.")
        return

    for start in range(0, len(pending), batch_size):
        batch = pending[start:start + batch_size]
        refs = {candidate["ref"] for candidate in batch}

        print(
            f"Scoring lote {start // batch_size + 1}: "
            f"{len(batch)} vaga(s)"
        )

        raw = score_batch(batch, profile=profile)
        batch_scores = _parse_response(raw, refs)

        scores.update(batch_scores)
        _save_scores(output_path, scores)

        print(
            f"Lote salvo. Total no arquivo: {len(scores)} "
            f"({output_path})"
        )

    print("Scoring concluído.")


if __name__ == "__main__":
    run_scoring()
