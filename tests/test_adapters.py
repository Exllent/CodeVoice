from __future__ import annotations

import pytest

from voice_codex.adapters import get_platform_adapter
from voice_codex.adapters.linux_wayland import LinuxWaylandAdapter, WlCopyClipboard, YdotoolPaste
from voice_codex.adapters.linux_x11 import LinuxX11Adapter, XclipClipboard, XdotoolPaste
from voice_codex.adapters.macos import AppleScriptPaste, MacOSAdapter, PbcopyClipboard
from voice_codex.adapters.windows import WindowsAdapter
from voice_codex.models.config import AppConfig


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

    XclipClipboard(["xclip", "-selection", "clipboard"]).copy("hello")

    assert calls == [(["xclip", "-selection", "clipboard"], "hello")]


def test_x11_adapter_uses_config_commands(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], str | None]] = []
    cfg = AppConfig(x11_clipboard_command=["copy-tool"], x11_paste_command=["paste-tool", "paste"])
    monkeypatch.setattr("voice_codex.adapters.linux_x11.run_command", lambda args, input_text=None: calls.append((args, input_text)))
    monkeypatch.setattr("voice_codex.adapters.linux_x11.command_exists", lambda command: True)

    adapter = LinuxX11Adapter(cfg)
    adapter.copy("hello")
    adapter.paste()

    assert adapter.clipboard_available() is True
    assert adapter.paste_available() is True
    assert calls == [(["copy-tool"], "hello"), (["paste-tool", "paste"], None)]


def test_xdotool_paste_uses_ctrl_v(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], str | None]] = []
    monkeypatch.setattr("voice_codex.adapters.linux_x11.run_command", lambda args, input_text=None: calls.append((args, input_text)))

    XdotoolPaste(["xdotool", "key", "--clearmodifiers", "ctrl+v"]).paste()

    assert calls == [(["xdotool", "key", "--clearmodifiers", "ctrl+v"], None)]


def test_wayland_paste_warns_when_ydotool_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.adapters.linux_wayland.command_exists", lambda command: False)

    with pytest.raises(RuntimeError, match="ydotool"):
        YdotoolPaste(["ydotool", "key", "ctrl+shift+v"]).paste()


def test_wayland_paste_requires_uinput_for_ydotool(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.adapters.linux_wayland.command_exists", lambda command: True)
    monkeypatch.setattr("voice_codex.adapters.linux_wayland.Path.exists", lambda path: False)

    assert YdotoolPaste(["ydotool", "key", "ctrl+shift+v"]).is_available() is False


def test_wayland_copy_verifies_clipboard(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], str | None]] = []

    class Result:
        returncode = 0
        stdout = "hello"

    monkeypatch.setattr("voice_codex.adapters.linux_wayland.run_command", lambda args, input_text=None: calls.append((args, input_text)))
    monkeypatch.setattr("voice_codex.adapters.linux_wayland.command_exists", lambda command: True)
    monkeypatch.setattr("voice_codex.adapters.linux_wayland.subprocess.run", lambda *args, **kwargs: Result())

    WlCopyClipboard(["wl-copy"], ["wl-paste"], 0.1).copy("hello")

    assert calls == [(["wl-copy"], "hello")]


def test_macos_providers(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], str | None]] = []
    monkeypatch.setattr("voice_codex.adapters.macos.run_command", lambda args, input_text=None: calls.append((args, input_text)))

    PbcopyClipboard(["pbcopy"]).copy("hello")
    AppleScriptPaste(["osascript", "-e", 'tell application "System Events" to keystroke "v" using command down']).paste()

    assert calls[0] == (["pbcopy"], "hello")
    assert "osascript" in calls[1][0]
