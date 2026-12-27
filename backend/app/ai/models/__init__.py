from __future__ import annotations

import hashlib
import json
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent / "artifacts"


def runtime_artifacts(version: str) -> Path:
    """Keep automatic retraining on other sklearn versions out of tracked files."""
    try:
        raw = (MODELS_DIR / "model_card.json").read_bytes()
        if json.loads(raw).get("sklearn_version") == version:
            return MODELS_DIR
    except (OSError, ValueError):
        raw = b""
    revision = hashlib.sha256(raw).hexdigest()[:12]
    return MODELS_DIR.parents[3] / ".eval-cache" / "models" / f"{version}-{revision}"
