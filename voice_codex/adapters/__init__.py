from __future__ import annotations

import os
import platform

from voice_codex.adapters.base import PlatformAdapter
from voice_codex.adapters.linux_wayland import LinuxWaylandAdapter
from voice_codex.adapters.linux_x11 import LinuxX11Adapter
from voice_codex.adapters.macos import MacOSAdapter
from voice_codex.adapters.windows import WindowsAdapter
from voice_codex.models.config import AppConfig


def get_platform_adapter(config: AppConfig | None = None) -> PlatformAdapter:
    cfg = config or AppConfig()
    system = platform.system()
    if system == "Darwin":
        return MacOSAdapter(cfg)
    if system == "Windows":
        return WindowsAdapter(cfg)
    if system == "Linux":
        session_type = os.environ.get("XDG_SESSION_TYPE", "").lower()
        if session_type == "wayland":
            return LinuxWaylandAdapter(cfg)
        return LinuxX11Adapter(cfg)
    raise RuntimeError(f"Unsupported platform: {system}")


__all__ = [
    "LinuxWaylandAdapter",
    "LinuxX11Adapter",
    "MacOSAdapter",
    "PlatformAdapter",
    "WindowsAdapter",
    "get_platform_adapter",
]
