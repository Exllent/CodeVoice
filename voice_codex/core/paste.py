from __future__ import annotations

from voice_codex.adapters import get_platform_adapter
from voice_codex.adapters.base import PasteProvider


def get_paste_provider() -> PasteProvider:
    return get_platform_adapter().paste_provider


def paste_text() -> None:
    get_paste_provider().paste()
