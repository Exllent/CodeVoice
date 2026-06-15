from __future__ import annotations

from dataclasses import asdict, dataclass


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

    @classmethod
    def from_mapping(cls, values: dict[str, object]) -> "AppConfig":
        allowed = set(cls.__dataclass_fields__)
        kwargs = {key: value for key, value in values.items() if key in allowed}
        return cls(**kwargs)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
