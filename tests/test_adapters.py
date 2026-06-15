from __future__ import annotations

import pytest

from voice_codex.adapters import get_platform_adapter
from voice_codex.adapters.linux_wayland import LinuxWaylandAdapter, YdotoolPaste
from voice_codex.adapters.linux_x11 import LinuxX11Adapter, XclipClipboard, XdotoolPaste
from voice_codex.adapters.macos import AppleScriptPaste, MacOSAdapter, PbcopyClipboard
from voice_codex.adapters.windows import WindowsAdapter


def test_select_linux_wayland(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.adapters.platform.system", lambda: "Linux")
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")

    assert isinstance(get_platform_adapter(), LinuxWaylandAdapter)


def test_select_linux_x11_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.adapters.platform.system", lambda: "Linux")
    monkeypatch.delenv("XDG_SESSION_TYPE", raising=False)

    assert isinstance(get_platform_adapter(), LinuxX11Adapter)


def test_select_macos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.adapters.platform.system", lambda: "Darwin")

    assert isinstance(get_platform_adapter(), MacOSAdapter)


def test_select_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.adapters.platform.system", lambda: "Windows")

    assert isinstance(get_platform_adapter(), WindowsAdapter)


def test_unsupported_platform(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.adapters.platform.system", lambda: "Plan9")

    with pytest.raises(RuntimeError):
        get_platform_adapter()


def test_xclip_copy_uses_xclip(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], str | None]] = []
    monkeypatch.setattr("voice_codex.adapters.linux_x11.run_command", lambda args, input_text=None: calls.append((args, input_text)))

    XclipClipboard().copy("hello")

    assert calls == [(["xclip", "-selection", "clipboard"], "hello")]


def test_xdotool_paste_uses_ctrl_v(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], str | None]] = []
    monkeypatch.setattr("voice_codex.adapters.linux_x11.run_command", lambda args, input_text=None: calls.append((args, input_text)))

    XdotoolPaste().paste()

    assert calls == [(["xdotool", "key", "--clearmodifiers", "ctrl+v"], None)]


def test_wayland_paste_warns_when_ydotool_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.adapters.linux_wayland.command_exists", lambda command: False)

    with pytest.raises(RuntimeError, match="ydotool"):
        YdotoolPaste().paste()


def test_macos_providers(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], str | None]] = []
    monkeypatch.setattr("voice_codex.adapters.macos.run_command", lambda args, input_text=None: calls.append((args, input_text)))

    PbcopyClipboard().copy("hello")
    AppleScriptPaste().paste()

    assert calls[0] == (["pbcopy"], "hello")
    assert "osascript" in calls[1][0]
