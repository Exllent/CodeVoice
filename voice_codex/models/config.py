from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class AppConfig:
    model: str = "small"
    language: str = "ru"
    device: str = "cpu"
    compute_type: str = "int8"
    hotkey: str = "ctrl+alt+space"
    auto_paste: bool = True
    auto_enter: bool = False
    vad_filter: bool = True
    sample_rate: int = 16000
    channels: int = 1
    recording_temp_dir: str | None = None
    recording_filename: str = "recording.wav"
    record_queue_timeout: float = 0.2
    ffmpeg_command: str = "ffmpeg"
    shortcut_command: str = "voice-codex toggle"
    x11_clipboard_command: list[str] = field(default_factory=lambda: ["xclip", "-selection", "clipboard"])
    x11_paste_command: list[str] = field(default_factory=lambda: ["xdotool", "key", "--clearmodifiers", "ctrl+v"])
    wayland_clipboard_command: list[str] = field(default_factory=lambda: ["wl-copy"])
    wayland_paste_command: list[str] = field(default_factory=lambda: ["ydotool", "key", "29:1", "47:1", "47:0", "29:0"])
    macos_clipboard_command: list[str] = field(default_factory=lambda: ["pbcopy"])
    macos_paste_command: list[str] = field(
        default_factory=lambda: ["osascript", "-e", 'tell application "System Events" to keystroke "v" using command down']
    )
    windows_paste_hotkey: list[str] = field(default_factory=lambda: ["ctrl", "v"])

    @classmethod
    def from_mapping(cls, values: dict[str, object]) -> "AppConfig":
        allowed = set(cls.__dataclass_fields__)
        kwargs = {key: value for key, value in values.items() if key in allowed}
        return cls(**kwargs)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
