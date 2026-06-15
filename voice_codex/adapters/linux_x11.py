from __future__ import annotations

from voice_codex.adapters.base import PlatformAdapter, command_exists, run_command


class XclipClipboard:
    def copy(self, text: str) -> None:
        run_command(["xclip", "-selection", "clipboard"], input_text=text)

    def is_available(self) -> bool:
        return command_exists("xclip")


class XdotoolPaste:
    def paste(self) -> None:
        run_command(["xdotool", "key", "--clearmodifiers", "ctrl+v"])

    def is_available(self) -> bool:
        return command_exists("xdotool")


class LinuxX11Adapter(PlatformAdapter):
    def __init__(self) -> None:
        super().__init__("linux-x11", XclipClipboard(), XdotoolPaste())
