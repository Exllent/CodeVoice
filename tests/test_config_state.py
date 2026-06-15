from __future__ import annotations

from pathlib import Path

import pytest

from voice_codex.config import config_path, dump_config, load_config, save_config
from voice_codex.models.config import AppConfig, WHISPER_MODELS
from voice_codex.models.state import AppStatus
from voice_codex.state import StateStore, state_path


def test_config_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    original = AppConfig(model="base", language="en", paste_after_transcription=False)

    save_config(original, path)

    loaded = load_config(path)
    assert loaded.model == "base"
    assert loaded.language == "en"
    assert loaded.paste_after_transcription is False
    assert "model: base" in dump_config(loaded)
    assert loaded.available_models == list(WHISPER_MODELS)


def test_legacy_auto_paste_maps_to_paste_after_transcription(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("auto_paste: false\n", encoding="utf-8")

    loaded = load_config(path)

    assert loaded.paste_after_transcription is False


def test_config_round_trip_runtime_commands(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    original = AppConfig(
        recording_temp_dir="/tmp/custom-voice",
        recording_filename="custom.wav",
        delete_audio_after_transcription=False,
        record_queue_timeout=0.5,
        ffmpeg_command="custom-ffmpeg",
        shortcut_command="custom-toggle",
        x11_clipboard_command=["copy"],
        x11_paste_command=["paste"],
        wayland_clipboard_command=["wl-copy-custom"],
        wayland_paste_command=["ydotool-custom", "paste"],
        macos_clipboard_command=["pbcopy-custom"],
        macos_paste_command=["osascript-custom"],
        windows_paste_hotkey=["ctrl", "shift", "v"],
    )

    save_config(original, path)
    loaded = load_config(path)

    assert loaded.recording_temp_dir == "/tmp/custom-voice"
    assert loaded.recording_filename == "custom.wav"
    assert loaded.delete_audio_after_transcription is False
    assert loaded.record_queue_timeout == 0.5
    assert loaded.ffmpeg_command == "custom-ffmpeg"
    assert loaded.shortcut_command == "custom-toggle"
    assert loaded.x11_clipboard_command == ["copy"]
    assert loaded.x11_paste_command == ["paste"]
    assert loaded.wayland_clipboard_command == ["wl-copy-custom"]
    assert loaded.wayland_paste_command == ["ydotool-custom", "paste"]
    assert loaded.macos_clipboard_command == ["pbcopy-custom"]
    assert loaded.macos_paste_command == ["osascript-custom"]
    assert loaded.windows_paste_hotkey == ["ctrl", "shift", "v"]


def test_config_ignores_unknown_keys(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("model: tiny\nunknown: value\n", encoding="utf-8")

    assert load_config(path).model == "tiny"


def test_invalid_config_root_raises(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("- not\n- a\n- mapping\n", encoding="utf-8")

    with pytest.raises(ValueError):
        load_config(path)


def test_invalid_model_raises(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("model: no-such-model\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported model"):
        load_config(path)


def test_platform_paths_linux(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("voice_codex.config.platform.system", lambda: "Linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config-root"))
    monkeypatch.setattr("voice_codex.state.platform.system", lambda: "Linux")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state-root"))

    assert config_path() == tmp_path / "config-root" / "voice-codex" / "config.yaml"
    assert state_path() == tmp_path / "state-root" / "voice-codex" / "state.json"


def test_state_store_round_trip(tmp_path: Path) -> None:
    store = StateStore(tmp_path / "state.json")

    state = store.set_status(AppStatus.RECORDING, pid=123, audio_path="/tmp/a.wav")
    assert state.status == AppStatus.RECORDING

    loaded = store.read()
    assert loaded.pid == 123
    assert loaded.audio_path == "/tmp/a.wav"

    reset = store.reset()
    assert reset.status == AppStatus.IDLE


def test_state_store_handles_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "state.json"
    path.write_text("{", encoding="utf-8")

    state = StateStore(path).read()

    assert state.status == AppStatus.ERROR
    assert state.error
