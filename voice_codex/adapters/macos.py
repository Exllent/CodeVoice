from __future__ import annotations

from voice_codex.adapters.base import PlatformAdapter, command_exists, run_command


class PbcopyClipboard:
    def copy(self, text: str) -> None:
        run_command(["pbcopy"], input_text=text)

    def is_available(self) -> bool:
        return command_exists("pbcopy")


class AppleScriptPaste:
    def paste(self) -> None:
        run_command(["osascript", "-e", 'tell application "System Events" to keystroke "v" using command down'])

    def is_available(self) -> bool:
        return command_exists("osascript")


class MacOSAdapter(PlatformAdapter):
    def __init__(self) -> None:
        super().__init__("macos", PbcopyClipboard(), AppleScriptPaste())
