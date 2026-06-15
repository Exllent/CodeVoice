from __future__ import annotations

import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from voice_codex.core.hotkey import pynput_hotkey
from voice_codex.core.recorder import AudioRecorder
from voice_codex.core.session import RecordingSession
from voice_codex.core.transcriber import WhisperTranscriber
from voice_codex.models.config import AppConfig
from voice_codex.models.state import AppStatus
from voice_codex.state import StateStore


class FakeModel:
    def transcribe(self, audio_path: str, language: str | None, vad_filter: bool) -> tuple[list[SimpleNamespace], object]:
        assert audio_path.endswith(".wav")
        assert language == "ru"
        assert vad_filter is True
        return [SimpleNamespace(text=" Привет "), SimpleNamespace(text=" мир ")], object()


def test_transcriber_normalizes_text(tmp_path: Path) -> None:
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"fake")
    transcriber = WhisperTranscriber(AppConfig())
    transcriber._model = FakeModel()

    assert transcriber.transcribe(audio) == "Привет мир"


def test_transcriber_available_false_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = __import__

    def fake_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "faster_whisper":
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", fake_import)

    assert WhisperTranscriber.available() is False


def test_microphone_available_false_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = __import__

    def fake_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "sounddevice":
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", fake_import)

    assert AudioRecorder.microphone_available() is False


def test_pynput_hotkey_conversion() -> None:
    assert pynput_hotkey("ctrl+alt+space") == "<ctrl>+<alt>+<space>"


def test_recording_session_copies_and_pastes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")
    copied: list[str] = []
    pasted: list[bool] = []

    class FakeRecorder:
        def __init__(self, config: AppConfig) -> None:
            self.config = config

        def record_until(self, output_path: Path, stop_event: threading.Event) -> Path:
            output_path.write_bytes(b"wav")
            return output_path

    class FakeTranscriber:
        def __init__(self, config: AppConfig) -> None:
            self.config = config

        def transcribe(self, audio_path: Path) -> str:
            return "hello"

    class FakeAdapter:
        name = "fake"

        def copy(self, text: str) -> None:
            copied.append(text)

        def paste_available(self) -> bool:
            return True

        def paste(self) -> None:
            pasted.append(True)

    monkeypatch.setattr("voice_codex.core.session.AudioRecorder", FakeRecorder)
    monkeypatch.setattr("voice_codex.core.session.WhisperTranscriber", FakeTranscriber)
    monkeypatch.setattr("voice_codex.core.session.get_platform_adapter", lambda config: FakeAdapter())

    text = RecordingSession(AppConfig(), store).run(tmp_path / "recording.wav")

    assert text == "hello"
    assert copied == ["hello"]
    assert pasted == [True]
    state = store.read()
    assert state.status == AppStatus.IDLE
    assert state.last_text == "hello"
    assert not (tmp_path / "recording.wav").exists()


def test_recording_session_keeps_audio_when_configured(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")

    class FakeRecorder:
        def __init__(self, config: AppConfig) -> None:
            self.config = config

        def record_until(self, output_path: Path, stop_event: threading.Event) -> Path:
            output_path.write_bytes(b"wav")
            return output_path

    class FakeTranscriber:
        def __init__(self, config: AppConfig) -> None:
            self.config = config

        def transcribe(self, audio_path: Path) -> str:
            return "hello"

    monkeypatch.setattr("voice_codex.core.session.AudioRecorder", FakeRecorder)
    monkeypatch.setattr("voice_codex.core.session.WhisperTranscriber", FakeTranscriber)

    audio_path = tmp_path / "recording.wav"
    config = AppConfig(copy_to_clipboard=False, paste_after_transcription=False, delete_audio_after_transcription=False)

    text = RecordingSession(config, store).run(audio_path)

    assert text == "hello"
    assert audio_path.exists()
