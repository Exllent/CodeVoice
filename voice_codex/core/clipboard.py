from __future__ import annotations

from voice_codex.adapters import get_platform_adapter
from voice_codex.adapters.base import ClipboardProvider


def get_clipboard_provider() -> ClipboardProvider:
    return get_platform_adapter().clipboard


def copy_text(text: str) -> None:
    get_clipboard_provider().copy(text)
