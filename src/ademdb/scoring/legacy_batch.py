"""Legacy-compatible batch scoring using the configured LM Studio endpoint."""

import json
import os

import httpx

from ademdb.config import load_env


SCORING_PROMPT = """Você é um especialista em recrutamento no Luxemburgo. Analise cada vaga usando o perfil do candidato.

{profile}

Para cada vaga, produza DUAS notas independentes de 0 a 10:

1. career_score: compatibilidade com uma carreira em TI.
Priorize suporte técnico, helpdesk, desktop support, hardware, redes, sistemas, infraestrutura e cibersegurança júnior.
Vagas de engenharia ou programação podem ter nota alta apenas se forem realmente compatíveis com o perfil.
Vagas fora de TI normalmente devem receber nota baixa nesta dimensão.

2. job_score: potencial de conseguir e ocupar a vaga, mesmo fora de TI.
Considere se aceita iniciantes, experiência exigida, idiomas obrigatórios, formação exigida e compatibilidade geral com o perfil.
Vagas operacionais, supermercados, cafés, restaurantes, limpeza, logística e atendimento podem receber nota alta quando os requisitos parecem acessíveis.
Não penalize uma vaga apenas por não ser de TI.
Não invente requisitos. Diferencie requisitos obrigatórios de desejáveis.

Produza APENAS um JSON array. Cada objeto deve conter:
- "ref": string, referência ADEM
- "career_score": int de 0 a 10
- "job_score": int de 0 a 10
- "reason": string, explicação breve das duas avaliações
- "key_requirements": string, requisitos principais
- "barriers": string, obstáculos reais ou "Nenhuma barreira importante identificada"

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
            "max_tokens": 8192,
        },
        timeout=timeout,
    )
    response.raise_for_status()

    payload = response.json()
    return payload["choices"][0]["message"]["content"]
