"""Shared interface and result model for AI providers."""

from dataclasses import asdict, dataclass
from typing import Protocol

from ademdb.core.offer import Offer


@dataclass
class ClassificationResult:
    fit_score: int
    category: str
    summary: str
    reasons: list[str]
    matching_skills: list[str]
    missing_requirements: list[str]
    provider: str
    model: str

    def __post_init__(self) -> None:
        if not 0 <= self.fit_score <= 100:
            raise ValueError("fit_score deve estar entre 0 e 100")

    def to_dict(self) -> dict:
        return asdict(self)


class AIProvider(Protocol):
    """Common interface implemented by each AI provider."""

    name: str

    def classify(
        self,
        offer: Offer,
        profile: str,
    ) -> ClassificationResult:
        """Classify a job offer against a user's professional profile."""
        ...
