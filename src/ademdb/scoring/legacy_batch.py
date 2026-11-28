"""Legacy-compatible batch scoring using the configured LM Studio endpoint."""

import json
import os

import httpx

from ademdb.config import load_env


SCORING_PROMPT = """Você é um especialista em recrutamento técnico. Analise cada vaga abaixo e pontue sua compatibilidade com o perfil do candidato.

{profile}

Para cada vaga, avalie compatibilidade com suporte técnico / helpdesk / desktop support.

Produza APENAS um JSON array com os resultados. Cada objeto deve ter:
- "ref": string - referência ADEM
- "score": int 0-10
- "reason": string (2-3 frases)
- "key_requirements": string (1 frase)
- "barriers": string (1 frase)

Regras de pontuação:
- 8-10: Forte compatibilidade com suporte técnico/helpdesk/desktop support
- 6-7: Compatível mas com alguma ressalva
- 4-5: Parcialmente compatível
- 2-3: Pouco compatível
- 0-1: Incompatível (engenharia de software pura)

Aqui estão as vagas:

{vagas}

Retorne APENAS o JSON array."""


def format_batch(candidates):
    """Format candidates using the same fields as the original score_all.py."""
    parts = []

    for candidate in candidates:
        parts.append(
            f"""
--- VAGA {candidate['ref']} ---
Título: {candidate['title']}
Local: {candidate['commune']}, {candidate['canton']}
Domínio: {candidate['domain']}
Contrato: {candidate['duration']} {candidate['contract']} ({candidate['time_type']})
Experiência: {candidate['experience']}
Idiomas exigidos: {', '.join(candidate.get('required_languages', candidate['languages']))}
Habilidades: {', '.join(candidate['skills']) if candidate['skills'] else 'Nenhuma listada'}
Descrição: {candidate['description'][:500]}
"""
        )

    return "\n".join(parts)


def score_batch(candidates, profile, timeout=120.0):
    """Score a batch of candidates; returns the model's raw JSON text."""
    if not candidates:
        raise ValueError("O lote de candidatos está vazio.")

    load_env()

    base_url = os.getenv(
        "ADEMDB_LMSTUDIO_BASE_URL",
        "http://127.0.0.1:1234/v1",
    ).rstrip("/")
    model = os.getenv("ADEMDB_LMSTUDIO_MODEL", "local-model")
    api_key = os.getenv("ADEMDB_LMSTUDIO_API_KEY", "")

    user_prompt = SCORING_PROMPT.format(
        profile=profile,
        vagas=format_batch(candidates),
    )

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    response = httpx.post(
        f"{base_url}/chat/completions",
        headers=headers,
        json={
            "model": model,
            "messages": [{"role": "user", "content": user_prompt}],
            "temperature": 0.3,
            "max_tokens": 4096,
        },
        timeout=timeout,
    )
    response.raise_for_status()

    payload = response.json()
    return payload["choices"][0]["message"]["content"]
