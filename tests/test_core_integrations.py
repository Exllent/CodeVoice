from __future__ import annotations

import signal
import sys
import threading
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
import typer

from voice_codex.adapters.base import PlatformAdapter, command_exists, run_command
from voice_codex.adapters.windows import PyAutoGuiPaste, PyperclipClipboard
from voice_codex.cli import _audio_path, _pid_alive, _signal_process, _start_background_session, record_session, run_hotkey_listener
from voice_codex.core.recorder import AudioRecorder
from voice_codex.core.transcriber import WhisperTranscriber
from voice_codex.models.config import AppConfig
from voice_codex.models.state import AppStatus
from voice_codex.state import StateStore


def test_platform_adapter_delegates() -> None:
    events: list[str] = []

    class Clipboard:
        def copy(self, text: str) -> None:
            events.append(f"copy:{text}")

        def is_available(self) -> bool:
            return True

    class Paste:
        def paste(self) -> None:
            events.append("paste")

        def is_available(self) -> bool:
            return False

    adapter = PlatformAdapter("fake", Clipboard(), Paste())

    adapter.copy("text")
    adapter.paste()

    assert events == ["copy:text", "paste"]
    assert adapter.clipboard_available() is True
    assert adapter.paste_available() is False


def test_base_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], str | None, bool]] = []
    monkeypatch.setattr("voice_codex.adapters.base.shutil.which", lambda command: "/bin/tool")
    monkeypatch.setattr(
        "voice_codex.adapters.base.subprocess.run",
        lambda args, input=None, text=None, check=None: calls.append((args, input, check)),
    )

    assert command_exists("tool") is True
    run_command(["tool"], input_text="value")
    assert calls == [(["tool"], "value", True)]


def test_windows_providers(monkeypatch: pytest.MonkeyPatch) -> None:
    copied: list[str] = []
    hotkeys: list[tuple[str, str]] = []
    monkeypatch.setitem(sys.modules, "pyperclip", SimpleNamespace(copy=lambda text: copied.append(text)))
    monkeypatch.setitem(sys.modules, "pyautogui", SimpleNamespace(hotkey=lambda *keys: hotkeys.append(keys)))

    clipboard = PyperclipClipboard()
    paste = PyAutoGuiPaste(["ctrl", "v"])
    clipboard.copy("hello")
    paste.paste()

    assert clipboard.is_available() is True
    assert paste.is_available() is True
    assert copied == ["hello"]
    assert hotkeys == [("ctrl", "v")]


def test_facade_modules(monkeypatch: pytest.MonkeyPatch) -> None:
    copied: list[str] = []
    pasted: list[bool] = []

    class Adapter:
        clipboard = SimpleNamespace(copy=lambda text: copied.append(text))
        paste_provider = SimpleNamespace(paste=lambda: pasted.append(True))

    monkeypatch.setattr("voice_codex.core.clipboard.get_platform_adapter", lambda config: Adapter())
    monkeypatch.setattr("voice_codex.core.paste.get_platform_adapter", lambda config: Adapter())

    from voice_codex.clipboard import copy_text
    from voice_codex.paste import paste_text

    copy_text("abc")
    paste_text()

    assert copied == ["abc"]
    assert pasted == [True]


def test_recorder_with_fake_sounddevice(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    stop_event = threading.Event()
    stop_event.set()

    class FakeInputStream:
        def __init__(self, callback: object, **kwargs: object) -> None:
            self.callback = callback

        def __enter__(self) -> "FakeInputStream":
            self.callback(b"\x00\x00", 1, None, None)
            return self

        def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
            return None

    sounddevice = SimpleNamespace(InputStream=FakeInputStream, query_devices=lambda: ["mic"])
    monkeypatch.setitem(sys.modules, "sounddevice", sounddevice)

    path = AudioRecorder(AppConfig()).record_until(tmp_path / "audio.wav", stop_event)

    assert path.exists()
    assert AudioRecorder.microphone_available() is True


def test_transcriber_loads_fake_whisper(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class FakeWhisperModel:
        def __init__(self, model: str, device: str, compute_type: str) -> None:
            self.model = model

        def transcribe(self, audio_path: str, language: str | None, vad_filter: bool) -> tuple[list[SimpleNamespace], object]:
            return [SimpleNamespace(text="ok")], object()

    module = ModuleType("faster_whisper")
    module.WhisperModel = FakeWhisperModel
    monkeypatch.setitem(sys.modules, "faster_whisper", module)

    assert WhisperTranscriber.available() is True
    assert WhisperTranscriber(AppConfig()).transcribe(tmp_path / "a.wav") == "ok"


def test_pid_alive(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("voice_codex.cli.os.kill", lambda pid, sig: None)
    assert _pid_alive(1) is True
    assert _pid_alive(None) is False

    def fail(pid: int, sig: int) -> None:
        raise OSError

    monkeypatch.setattr("voice_codex.cli.os.kill", fail)
    assert _pid_alive(1) is False


def test_signal_process_linux(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[int, signal.Signals]] = []
    monkeypatch.setattr("voice_codex.cli.platform.system", lambda: "Linux")
    monkeypatch.setattr("voice_codex.cli.os.kill", lambda pid, sig: calls.append((pid, sig)))

    _signal_process(9)

    assert calls == [(9, signal.SIGINT)]


def test_start_background_session(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")

    class FakeProcess:
        pid = 555

    def fake_popen(command: list[str], **kwargs: object) -> FakeProcess:
        assert "_record-session" in command
        assert kwargs["stdin"] is not None
        return FakeProcess()

    monkeypatch.setattr("voice_codex.cli.Path", Path)
    monkeypatch.setattr("voice_codex.cli.tempfile.gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr("voice_codex.cli.subprocess.Popen", fake_popen)
    monkeypatch.setattr("voice_codex.cli.platform.system", lambda: "Linux")
    monkeypatch.setattr("voice_codex.cli.StateStore", lambda: store)

    assert _start_background_session() == 555
    assert store.read().status == AppStatus.RECORDING
    assert _audio_path().name == "recording.wav"


def test_run_hotkey_listener(monkeypatch: pytest.MonkeyPatch) -> None:
    events: list[str] = []
    monkeypatch.setattr("voice_codex.cli.ensure_config", lambda: AppConfig(hotkey="ctrl+alt+space"))
    monkeypatch.setattr("voice_codex.cli.config_path", lambda: Path("/tmp/config.yaml"))

    class FakeListener:
        def __init__(self, hotkey: str, callback: object) -> None:
            events.append(hotkey)

        def run_forever(self) -> None:
            events.append("run")

    monkeypatch.setattr("voice_codex.cli.HotkeyListener", FakeListener)

    run_hotkey_listener()

    assert events == ["ctrl+alt+space", "run"]


def test_record_session_error_sets_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")
    monkeypatch.setattr("voice_codex.cli.StateStore", lambda: store)
    monkeypatch.setattr("voice_codex.cli.load_config", lambda: AppConfig())

    class FakeSession:
        def __init__(self, config: AppConfig, state_store: StateStore) -> None:
            pass

        def install_signal_handlers(self) -> None:
            pass

        def run(self, audio_path: Path) -> str:
            raise RuntimeError("boom")

    monkeypatch.setattr("voice_codex.cli.RecordingSession", FakeSession)

    with pytest.raises(typer.Exit):
        record_session(tmp_path / "audio.wav")

    assert store.read().status == AppStatus.ERROR
