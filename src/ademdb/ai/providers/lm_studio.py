"""LM Studio provider using its OpenAI-compatible API."""

import json
import os

import httpx

from ademdb.ai.provider import ClassificationResult
from ademdb.config import load_env
from ademdb.core.offer import Offer


class LMStudioProvider:
    name = "lm_studio"

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
        timeout: float = 120.0,
    ):
        load_env()
        self.base_url = (
            base_url or os.getenv("ADEMDB_LMSTUDIO_BASE_URL", "http://127.0.0.1:1234/v1")
        ).rstrip("/")
        self.model = model or os.getenv("ADEMDB_LMSTUDIO_MODEL", "local-model")
        self.api_key = api_key or os.getenv("ADEMDB_LMSTUDIO_API_KEY", "")
        self.timeout = timeout

    def generate_text(
        self,
        prompt: str,
        system_prompt: str,
        temperature: float = 0.2,
    ) -> str:
        """Generate text using the configured local LM Studio model."""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json={
                "model": self.model,
                "temperature": temperature,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=self.timeout,
        )
        response.raise_for_status()

        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("LM Studio retornou texto vazio")

        return content.strip()

    def classify(
        self,
        offer: Offer,
        profile: str,
    ) -> ClassificationResult:
        detail = offer.detail_json or "{}"

        try:
            detail_data = json.loads(detail)
        except json.JSONDecodeError:
            detail_data = {"raw_detail": detail}

        system_prompt = """
You classify job offers against a candidate profile.
Respond only with a valid JSON object containing:
fit_score (integer 0-100),
category (short category),
summary (brief explanation),
reasons (array of strings),
matching_skills (array of strings),
missing_requirements (array of strings).
Do not invent candidate experience or qualifications.
If information is missing, state that uncertainty.
""".strip()

        user_prompt = json.dumps(
            {
                "candidate_profile": profile,
                "job_offer": {
                    "ref": offer.ref,
                    "title": offer.title,
                    "url": offer.url,
                    "listing": offer.listing_json,
                    "details": detail_data,
                },
            },
            ensure_ascii=False,
        )

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json={
                "model": self.model,
                "temperature": 0.1,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=self.timeout,
        )
        response.raise_for_status()

        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        data = json.loads(content)

        score = int(data["fit_score"])
        if not 0 <= score <= 100:
            raise ValueError("fit_score retornado pelo modelo fora de 0-100")

        return ClassificationResult(
            fit_score=score,
            category=str(data["category"]),
            summary=str(data["summary"]),
            reasons=list(data["reasons"]),
            matching_skills=list(data["matching_skills"]),
            missing_requirements=list(data["missing_requirements"]),
            provider=self.name,
            model=self.model,
        )
