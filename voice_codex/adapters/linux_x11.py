from __future__ import annotations

from voice_codex.adapters.base import PlatformAdapter, command_exists, run_command
from voice_codex.models.config import AppConfig


class XclipClipboard:
    def __init__(self, command: list[str]) -> None:
        self.command = command

    def copy(self, text: str) -> None:
        run_command(self.command, input_text=text)

    def is_available(self) -> bool:
        return bool(self.command) and command_exists(self.command[0])


class XdotoolPaste:
    def __init__(self, command: list[str]) -> None:
        self.command = command

    def paste(self) -> None:
        run_command(self.command)

    def is_available(self) -> bool:
        return bool(self.command) and command_exists(self.command[0])


class LinuxX11Adapter(PlatformAdapter):
    def __init__(self, config: AppConfig | None = None) -> None:
        cfg = config or AppConfig()
        super().__init__("linux-x11", XclipClipboard(cfg.x11_clipboard_command), XdotoolPaste(cfg.x11_paste_command))
