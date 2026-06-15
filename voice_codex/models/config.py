from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal, get_args


WhisperModelName = Literal[
    "tiny",
    "tiny.en",
    "base",
    "base.en",
    "small",
    "small.en",
    "medium",
    "medium.en",
    "large-v1",
    "large-v2",
    "large-v3",
    "large-v3-turbo",
    "turbo",
    "distil-small.en",
    "distil-medium.en",
    "distil-large-v2",
    "distil-large-v3",
]

WHISPER_MODELS: tuple[WhisperModelName, ...] = get_args(WhisperModelName)


@dataclass(slots=True)
class AppConfig:
    model: WhisperModelName = "small"
    available_models: list[WhisperModelName] = field(default_factory=lambda: list(WHISPER_MODELS))
    language: str = "en"
    device: str = "cpu"
    compute_type: str = "int8"
    hotkey: str = "ctrl+alt+space"
    copy_to_clipboard: bool = True
    paste_after_transcription: bool = True
    auto_enter: bool = False
    vad_filter: bool = True
    sample_rate: int = 16000
    channels: int = 1
    recording_temp_dir: str | None = None
    recording_filename: str = "recording.wav"
    delete_audio_after_transcription: bool = True
    record_queue_timeout: float = 0.2
    ffmpeg_command: str = "ffmpeg"
    shortcut_command: str = "voice-codex toggle"
    x11_clipboard_command: list[str] = field(default_factory=lambda: ["xclip", "-selection", "clipboard"])
    x11_paste_command: list[str] = field(default_factory=lambda: ["xdotool", "key", "--clearmodifiers", "ctrl+shift+v"])
    wayland_clipboard_command: list[str] = field(default_factory=lambda: ["wl-copy"])
    wayland_clipboard_verify_command: list[str] = field(default_factory=lambda: ["wl-paste"])
    wayland_clipboard_verify_timeout: float = 1.0
    wayland_paste_delay: float = 0.15
    wayland_paste_command: list[str] = field(default_factory=lambda: ["ydotool", "key", "ctrl+shift+v"])
    macos_clipboard_command: list[str] = field(default_factory=lambda: ["pbcopy"])
    macos_paste_command: list[str] = field(
        default_factory=lambda: ["osascript", "-e", 'tell application "System Events" to keystroke "v" using command down']
    )
    windows_paste_hotkey: list[str] = field(default_factory=lambda: ["ctrl", "v"])

    def __post_init__(self) -> None:
        if self.model not in self.available_models:
            allowed = ", ".join(self.available_models)
            raise ValueError(f"Unsupported model '{self.model}'. Allowed models: {allowed}")

    @classmethod
    def from_mapping(cls, values: dict[str, object]) -> "AppConfig":
        allowed = set(cls.__dataclass_fields__)
        if "auto_paste" in values and "paste_after_transcription" not in values:
            values = {**values, "paste_after_transcription": values["auto_paste"]}
        kwargs = {key: value for key, value in values.items() if key in allowed}
        return cls(**kwargs)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
