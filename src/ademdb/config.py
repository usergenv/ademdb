"""Local configuration loading for ADEMDB."""

import os
from pathlib import Path


def load_env(path: str | Path | None = None) -> None:
    """Load KEY=value entries from a local .env file.

    Existing environment variables take precedence over values in the file.
    """
    env_path = Path(path) if path else Path.cwd() / ".env"

    if not env_path.is_file():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value
