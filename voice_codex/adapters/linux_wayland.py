from __future__ import annotations

from voice_codex.adapters.base import PlatformAdapter, command_exists, run_command


class WlCopyClipboard:
    def copy(self, text: str) -> None:
        run_command(["wl-copy"], input_text=text)

    def is_available(self) -> bool:
        return command_exists("wl-copy")


class YdotoolPaste:
    def paste(self) -> None:
        if not self.is_available():
            raise RuntimeError("ydotool is not installed; copied text to clipboard but cannot paste automatically")
        run_command(["ydotool", "key", "29:1", "47:1", "47:0", "29:0"])

    def is_available(self) -> bool:
        return command_exists("ydotool")


class LinuxWaylandAdapter(PlatformAdapter):
    def __init__(self) -> None:
        super().__init__("linux-wayland", WlCopyClipboard(), YdotoolPaste())
