from __future__ import annotations

from voice_codex.adapters import get_platform_adapter
from voice_codex.adapters.base import PasteProvider
from voice_codex.config import load_config


def get_paste_provider() -> PasteProvider:
    return get_platform_adapter(load_config()).paste_provider


def paste_text() -> None:
    get_paste_provider().paste()
