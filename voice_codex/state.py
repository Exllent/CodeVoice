from __future__ import annotations

import json
import os
import platform
from pathlib import Path

from voice_codex.config import APP_NAME
from voice_codex.models.state import AppState, AppStatus


def user_state_dir() -> Path:
    system = platform.system()
    if system == "Windows":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / APP_NAME
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    return Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / APP_NAME


def state_path() -> Path:
    return user_state_dir() / "state.json"


class StateStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or state_path()

    def read(self) -> AppState:
        if not self.path.exists():
            return AppState()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return AppState(status=AppStatus.ERROR, error=f"Cannot read state file: {self.path}")
        if not isinstance(raw, dict):
            return AppState(status=AppStatus.ERROR, error=f"Invalid state file: {self.path}")
        try:
            return AppState.from_mapping(raw)
        except ValueError as exc:
            return AppState(status=AppStatus.ERROR, error=str(exc))

    def write(self, state: AppState) -> AppState:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(state.to_dict(), indent=2), encoding="utf-8")
        return state

    def set_status(self, status: AppStatus, **changes: object) -> AppState:
        return self.write(self.read().with_status(status, **changes))

    def reset(self) -> AppState:
        return self.write(AppState())
