from __future__ import annotations

from voice_codex.adapters.base import PlatformAdapter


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
    def paste(self) -> None:
        import pyautogui

        pyautogui.hotkey("ctrl", "v")

    def is_available(self) -> bool:
        try:
            import pyautogui  # noqa: F401
        except ImportError:
            return False
        return True


class WindowsAdapter(PlatformAdapter):
    def __init__(self) -> None:
        super().__init__("windows", PyperclipClipboard(), PyAutoGuiPaste())
