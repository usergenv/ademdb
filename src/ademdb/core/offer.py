"""Core data model for an ADEM job offer."""

from dataclasses import asdict, dataclass, fields
from typing import Any


@dataclass
class Offer:
    ref: str
    title: str | None = None
    url: str | None = None
    listing_json: str = "{}"
    detail_json: str | None = None
    first_seen: str | None = None
    last_seen: str | None = None
    active: bool = True
    notification_state: str = "pending"
    telegram_message_id: int | None = None

    @classmethod
    def from_row(cls, row: Any) -> "Offer":
        """Create an Offer from a SQLite row or mapping."""
        data = dict(row)
        allowed_fields = {field.name for field in fields(cls)}
        data = {
            key: value
            for key, value in data.items()
            if key in allowed_fields
        }
        if "active" in data:
            data["active"] = bool(data["active"])
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        """Return the offer as a plain dictionary."""
        return asdict(self)
