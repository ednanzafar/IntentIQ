"""Honest engine status for the header pill."""
from __future__ import annotations

from intentiq.config import models_dir


def engine_status() -> tuple[str, str]:
    """Return (label, kind) where kind is 'success' or 'warning'.

    "Offline ready" is shown only when a local embedding model is actually installed. Phase 1 ships no
    model, so the pill reports "Model not installed" until Phase 3 adds one.
    """
    if (models_dir() / "embedding" / "config.json").exists():
        return "Offline ready", "success"
    return "Model not installed", "warning"
