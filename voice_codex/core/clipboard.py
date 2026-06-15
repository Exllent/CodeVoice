from __future__ import annotations

from voice_codex.adapters import get_platform_adapter
from voice_codex.adapters.base import ClipboardProvider
from voice_codex.config import load_config


def get_clipboard_provider() -> ClipboardProvider:
    return get_platform_adapter(load_config()).clipboard


def copy_text(text: str) -> None:
    get_clipboard_provider().copy(text)
