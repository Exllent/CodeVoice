from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import StrEnum


class AppStatus(StrEnum):
    IDLE = "IDLE"
    RECORDING = "RECORDING"
    TRANSCRIBING = "TRANSCRIBING"
    PASTING = "PASTING"
    ERROR = "ERROR"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class AppState:
    status: AppStatus = AppStatus.IDLE
    pid: int | None = None
    audio_path: str | None = None
    last_text: str | None = None
    error: str | None = None
    updated_at: str = field(default_factory=utc_now_iso)

    @classmethod
    def from_mapping(cls, values: dict[str, object]) -> "AppState":
        status = AppStatus(str(values.get("status", AppStatus.IDLE)))
        return cls(
            status=status,
            pid=values.get("pid") if isinstance(values.get("pid"), int) else None,
            audio_path=values.get("audio_path") if isinstance(values.get("audio_path"), str) else None,
            last_text=values.get("last_text") if isinstance(values.get("last_text"), str) else None,
            error=values.get("error") if isinstance(values.get("error"), str) else None,
            updated_at=values.get("updated_at") if isinstance(values.get("updated_at"), str) else utc_now_iso(),
        )

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    def with_status(self, status: AppStatus, **changes: object) -> "AppState":
        data = self.to_dict()
        data.update(changes)
        data["status"] = status.value
        data["updated_at"] = utc_now_iso()
        return AppState.from_mapping(data)
