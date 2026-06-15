from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from voice_codex.cli import app, toggle_recording
from voice_codex.models.config import AppConfig
from voice_codex.models.state import AppStatus
from voice_codex.state import StateStore


runner = CliRunner()


@pytest.fixture(autouse=True)
def isolated_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setattr("voice_codex.config.platform.system", lambda: "Linux")
    monkeypatch.setattr("voice_codex.state.platform.system", lambda: "Linux")
    monkeypatch.setattr("voice_codex.logger.platform.system", lambda: "Linux")


def test_version_command() -> None:
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert "0.1.0" in result.stdout


def test_config_command_creates_default_config() -> None:
    result = runner.invoke(app, ["config"])

    assert result.exit_code == 0
    assert "model: small" in result.stdout
    assert "available_models:" in result.stdout
    assert "copy_to_clipboard: true" in result.stdout
    assert "paste_after_transcription: true" in result.stdout
    assert "auto_paste" not in result.stdout
    assert "auto_enter: false" in result.stdout


def test_status_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")
    store.set_status(AppStatus.RECORDING, pid=42, audio_path="/tmp/a.wav")
    monkeypatch.setattr("voice_codex.cli.StateStore", lambda: store)

    result = runner.invoke(app, ["status"])

    assert result.exit_code == 0
    assert "status: RECORDING" in result.stdout
    assert "pid: 42" in result.stdout


def test_toggle_starts_when_idle(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")
    monkeypatch.setattr("voice_codex.cli.StateStore", lambda: store)
    monkeypatch.setattr("voice_codex.cli._start_background_session", lambda: 777)

    assert toggle_recording() == "Recording started (pid 777)"


def test_toggle_stops_when_recording(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")
    store.set_status(AppStatus.RECORDING, pid=777)
    signaled: list[int] = []
    monkeypatch.setattr("voice_codex.cli.StateStore", lambda: store)
    monkeypatch.setattr("voice_codex.cli._pid_alive", lambda pid: True)
    monkeypatch.setattr("voice_codex.cli._signal_process", lambda pid: signaled.append(pid))

    assert toggle_recording() == "Stopping recording"
    assert signaled == [777]


def test_stop_resets_when_no_recording(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")
    monkeypatch.setattr("voice_codex.cli.StateStore", lambda: store)

    result = runner.invoke(app, ["stop"])

    assert result.exit_code == 0
    assert "No active recording" in result.stdout
    assert store.read().status == AppStatus.IDLE


def test_doctor_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeAdapter:
        def clipboard_available(self) -> bool:
            return True

        def paste_available(self) -> bool:
            return True

    monkeypatch.setattr("voice_codex.cli.load_config", lambda: AppConfig())
    monkeypatch.setattr("voice_codex.cli.get_platform_adapter", lambda config: FakeAdapter())
    monkeypatch.setattr("voice_codex.cli.shutil.which", lambda command: "/usr/bin/ffmpeg")
    monkeypatch.setattr("voice_codex.cli.AudioRecorder.microphone_available", lambda: True)
    monkeypatch.setattr("voice_codex.cli.WhisperTranscriber.available", lambda: True)

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "✓ ffmpeg" in result.stdout
    assert "✓ paste" in result.stdout


def test_doctor_warns_about_wayland_hotkey(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeAdapter:
        def clipboard_available(self) -> bool:
            return True

        def paste_available(self) -> bool:
            return True

    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setattr("voice_codex.cli.platform.system", lambda: "Linux")
    monkeypatch.setattr("voice_codex.cli.load_config", lambda: AppConfig())
    monkeypatch.setattr("voice_codex.cli.get_platform_adapter", lambda config: FakeAdapter())
    monkeypatch.setattr("voice_codex.cli.shutil.which", lambda command: "/usr/bin/ffmpeg")
    monkeypatch.setattr("voice_codex.cli.AudioRecorder.microphone_available", lambda: True)
    monkeypatch.setattr("voice_codex.cli.WhisperTranscriber.available", lambda: True)

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "wayland hotkey" in result.stdout
    assert "voice-codex toggle" in result.stdout


def test_doctor_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeAdapter:
        def clipboard_available(self) -> bool:
            return False

        def paste_available(self) -> bool:
            return False

    monkeypatch.setattr("voice_codex.cli.load_config", lambda: AppConfig())
    monkeypatch.setattr("voice_codex.cli.get_platform_adapter", lambda config: FakeAdapter())
    monkeypatch.setattr("voice_codex.cli.shutil.which", lambda command: None)
    monkeypatch.setattr("voice_codex.cli.AudioRecorder.microphone_available", lambda: False)
    monkeypatch.setattr("voice_codex.cli.WhisperTranscriber.available", lambda: False)

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 1
    assert "✗ ffmpeg" in result.stdout
    assert "✗ clipboard" in result.stdout


def test_doctor_explains_missing_wayland_uinput(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeAdapter:
        def clipboard_available(self) -> bool:
            return True

        def paste_available(self) -> bool:
            return False

    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setattr("voice_codex.cli.platform.system", lambda: "Linux")
    monkeypatch.setattr("voice_codex.cli.load_config", lambda: AppConfig())
    monkeypatch.setattr("voice_codex.cli.get_platform_adapter", lambda config: FakeAdapter())
    monkeypatch.setattr("voice_codex.cli.shutil.which", lambda command: "/usr/bin/ffmpeg")
    monkeypatch.setattr("voice_codex.cli.AudioRecorder.microphone_available", lambda: True)
    monkeypatch.setattr("voice_codex.cli.WhisperTranscriber.available", lambda: True)
    monkeypatch.setattr("voice_codex.cli.Path.exists", lambda path: False)

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 1
    assert "/dev/uinput is missing" in result.stdout
