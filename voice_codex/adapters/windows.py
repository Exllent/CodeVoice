from __future__ import annotations

from voice_codex.adapters.base import PlatformAdapter
from voice_codex.models.config import AppConfig


class PyperclipClipboard:
    def copy(self, text: str) -> None:
        import pyperclip

        pyperclip.copy(text)

    def is_available(self) -> bool:
        try:
            import pyperclip  # noqa: F401
        except ImportError:
            return False
        return True


class PyAutoGuiPaste:
    def __init__(self, hotkey: list[str]) -> None:
        self.hotkey = hotkey

    def paste(self) -> None:
        import pyautogui

        pyautogui.hotkey(*self.hotkey)

    def is_available(self) -> bool:
        try:
            import pyautogui  # noqa: F401
        except ImportError:
            return False
        return True


class WindowsAdapter(PlatformAdapter):
    def __init__(self, config: AppConfig | None = None) -> None:
        cfg = config or AppConfig()
        super().__init__("windows", PyperclipClipboard(), PyAutoGuiPaste(cfg.windows_paste_hotkey))
