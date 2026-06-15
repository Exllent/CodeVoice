from __future__ import annotations

from voice_codex.adapters.base import PlatformAdapter, command_exists, run_command
from voice_codex.models.config import AppConfig


class WlCopyClipboard:
    def __init__(self, command: list[str]) -> None:
        self.command = command

    def copy(self, text: str) -> None:
        run_command(self.command, input_text=text)

    def is_available(self) -> bool:
        return bool(self.command) and command_exists(self.command[0])


class YdotoolPaste:
    def __init__(self, command: list[str]) -> None:
        self.command = command

    def paste(self) -> None:
        if not self.is_available():
            raise RuntimeError("ydotool is not installed; copied text to clipboard but cannot paste automatically")
        run_command(self.command)

    def is_available(self) -> bool:
        return bool(self.command) and command_exists(self.command[0])


class LinuxWaylandAdapter(PlatformAdapter):
    def __init__(self, config: AppConfig | None = None) -> None:
        cfg = config or AppConfig()
        super().__init__("linux-wayland", WlCopyClipboard(cfg.wayland_clipboard_command), YdotoolPaste(cfg.wayland_paste_command))
