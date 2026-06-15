from __future__ import annotations

import os
import platform
from pathlib import Path
from typing import Any

import yaml

from voice_codex.models.config import AppConfig


APP_NAME = "voice-codex"


def user_config_dir() -> Path:
    system = platform.system()
    if system == "Windows":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / APP_NAME
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_NAME


def config_path() -> Path:
    return user_config_dir() / "config.yaml"


def load_config(path: Path | None = None) -> AppConfig:
    cfg_path = path or config_path()
    if not cfg_path.exists():
        return AppConfig()
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"Config must be a YAML mapping: {cfg_path}")
    return AppConfig.from_mapping(raw)


def save_config(config: AppConfig, path: Path | None = None) -> Path:
    cfg_path = path or config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(dump_config(config), encoding="utf-8")
    return cfg_path


def ensure_config(path: Path | None = None) -> AppConfig:
    cfg_path = path or config_path()
    if not cfg_path.exists():
        save_config(AppConfig(), cfg_path)
    return load_config(cfg_path)


def dump_config(config: AppConfig) -> str:
    data: dict[str, Any] = config.to_dict()
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
