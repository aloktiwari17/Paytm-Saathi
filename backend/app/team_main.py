"""Backward-compatible ASGI import. Both entry points serve the same app."""
from .main import app, create_app

__all__ = ["app", "create_app"]
