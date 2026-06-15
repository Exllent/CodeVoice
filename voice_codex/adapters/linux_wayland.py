from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from voice_codex.adapters.base import PlatformAdapter, command_exists, run_command
from voice_codex.models.config import AppConfig


class WlCopyClipboard:
    def __init__(self, command: list[str], verify_command: list[str], verify_timeout: float) -> None:
        self.command = command
        self.verify_command = verify_command
        self.verify_timeout = verify_timeout

    def copy(self, text: str) -> None:
        run_command(self.command, input_text=text)
        self._wait_until_clipboard_contains(text)

    def is_available(self) -> bool:
        return bool(self.command) and command_exists(self.command[0])

    def _wait_until_clipboard_contains(self, text: str) -> None:
        if not self.verify_command or not command_exists(self.verify_command[0]):
            return
        deadline = time.monotonic() + self.verify_timeout
        while time.monotonic() <= deadline:
            result = subprocess.run(self.verify_command, text=True, capture_output=True, check=False)
            if result.returncode == 0 and result.stdout.rstrip("\n") == text:
                return
            time.sleep(0.05)
        raise RuntimeError("clipboard verification failed after wl-copy")


class YdotoolPaste:
    def __init__(self, command: list[str], delay: float = 0.0) -> None:
        self.command = command
        self.delay = delay

    def paste(self) -> None:
        if not self.is_available():
            raise RuntimeError("ydotool is not installed; copied text to clipboard but cannot paste automatically")
        if self.delay > 0:
            time.sleep(self.delay)
        run_command(self.command)

    def is_available(self) -> bool:
        if not self.command or not command_exists(self.command[0]):
            return False
        if self.command[0] != "ydotool":
            return True
        uinput = Path("/dev/uinput")
        return uinput.exists() and os.access(uinput, os.R_OK | os.W_OK)


class LinuxWaylandAdapter(PlatformAdapter):
    def __init__(self, config: AppConfig | None = None) -> None:
        cfg = config or AppConfig()
        super().__init__(
            "linux-wayland",
            WlCopyClipboard(
                cfg.wayland_clipboard_command,
                cfg.wayland_clipboard_verify_command,
                cfg.wayland_clipboard_verify_timeout,
            ),
            YdotoolPaste(cfg.wayland_paste_command, cfg.wayland_paste_delay),
        )
