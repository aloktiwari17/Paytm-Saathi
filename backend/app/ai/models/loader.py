from __future__ import annotations

import hashlib
import json
import logging
import threading
from pathlib import Path
from typing import Any

import joblib
import sklearn

from app.ai.models import runtime_artifacts

logger = logging.getLogger(__name__)

ARTIFACTS_DIR = runtime_artifacts(sklearn.__version__)
MODEL_CARD_PATH = ARTIFACTS_DIR / "model_card.json"
MULTILINGUAL_EMBED_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

_SELF_HEAL_LOCK = threading.Lock()
_EMBEDDER_LOCK = threading.Lock()
_EMBEDDER_INSTANCE: Any = None
_EMBEDDER_TRIED: bool = False


def sha256_prefix(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _load_model_card() -> dict[str, Any]:
    if not MODEL_CARD_PATH.exists():
        return {}
    try:
        return json.loads(MODEL_CARD_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _is_artifact_valid(filename: str, card: dict[str, Any]) -> bool:
    path = ARTIFACTS_DIR / filename
    if not path.exists():
        return False
    card_sklearn = card.get("sklearn_version")
    if card_sklearn and card_sklearn != sklearn.__version__:
        logger.warning(
            "Artifact %s sklearn_version mismatch (%s != %s); will self-heal.",
            filename,
            card_sklearn,
            sklearn.__version__,
        )
        return False
    trained = card.get("trained_models", {})
    for meta in trained.values():
        if meta.get("path") == filename:
            expected_hash = meta.get("sha256_prefix")
            if expected_hash and sha256_prefix(path) != expected_hash:
                logger.warning("Artifact %s sha256 mismatch; will self-heal.", filename)
                return False
            break
    return True


def load_verified_artifact(filename: str, *, allow_self_heal: bool = True) -> Any | None:
    """Load a persisted `.joblib` artifact with sklearn_version & sha256 verification.

    If missing, corrupt, or trained on an incompatible scikit-learn version, automatically
    triggers `train_and_save_all()` once to self-heal artifacts in place.
    """
    card = _load_model_card()
    path = ARTIFACTS_DIR / filename
    if not _is_artifact_valid(filename, card):
        if not allow_self_heal:
            return None
        with _SELF_HEAL_LOCK:
            card = _load_model_card()
            if not _is_artifact_valid(filename, card):
                try:
                    from app.ai.models.train_models import train_and_save_all

                    logger.info("Self-healing ML artifacts via train_and_save_all()...")
                    train_and_save_all(include_multilingual_embeddings=False)
                except Exception as exc:
                    logger.warning("Artifact self-heal failed: %s", exc)
                    return None
    if not path.exists():
        return None
    try:
        return joblib.load(path)
    except Exception as exc:
        logger.warning("Failed to load artifact %s (%s); attempting self-heal.", filename, exc)
        if not allow_self_heal:
            return None
        with _SELF_HEAL_LOCK:
            try:
                from app.ai.models.train_models import train_and_save_all

                train_and_save_all(include_multilingual_embeddings=False)
                return joblib.load(path) if path.exists() else None
            except Exception:
                return None


def get_multilingual_embedder() -> Any | None:
    """Return a cached fastembed TextEmbedding instance for multilingual MiniLM, or None."""
    global _EMBEDDER_INSTANCE, _EMBEDDER_TRIED
    if _EMBEDDER_TRIED:
        return _EMBEDDER_INSTANCE
    with _EMBEDDER_LOCK:
        if _EMBEDDER_TRIED:
            return _EMBEDDER_INSTANCE
        _EMBEDDER_TRIED = True
        try:
            from fastembed import TextEmbedding

            _EMBEDDER_INSTANCE = TextEmbedding(MULTILINGUAL_EMBED_MODEL_NAME)
        except Exception as exc:
            logger.info("fastembed multilingual embedder unavailable: %s", exc)
            _EMBEDDER_INSTANCE = None
        return _EMBEDDER_INSTANCE


def embed_texts_multilingual(texts: list[str]) -> list[list[float]] | None:
    """Encode texts into 384-d L2-normalized multilingual MiniLM embeddings."""
    emb = get_multilingual_embedder()
    if emb is None:
        return None
    vecs = list(emb.embed(texts))
    return [v.tolist() for v in vecs]


def is_multilingual_embed_available() -> bool:
    """Return True if optional fastembed/ONNX multilingual embedder can be loaded."""
    return get_multilingual_embedder() is not None


def reset_multilingual_embedder_cache() -> None:
    """Reset cached embedder state (used in tests for available vs unavailable fallback paths)."""
    global _EMBEDDER_INSTANCE, _EMBEDDER_TRIED
    with _EMBEDDER_LOCK:
        _EMBEDDER_INSTANCE = None
        _EMBEDDER_TRIED = False
