from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Protocol


class ClipboardProvider(Protocol):
    def copy(self, text: str) -> None:
        ...

    def is_available(self) -> bool:
        ...


class PasteProvider(Protocol):
    def paste(self) -> None:
        ...

    def is_available(self) -> bool:
        ...


def command_exists(command: str) -> bool:
    return shutil.which(command) is not None


def run_command(args: list[str], input_text: str | None = None) -> None:
    subprocess.run(args, input=input_text, text=True, check=True)


@dataclass(slots=True)
class PlatformAdapter:
    name: str
    clipboard: ClipboardProvider
    paste_provider: PasteProvider

    def copy(self, text: str) -> None:
        self.clipboard.copy(text)

    def paste(self) -> None:
        self.paste_provider.paste()

    def clipboard_available(self) -> bool:
        return self.clipboard.is_available()

    def paste_available(self) -> bool:
        return self.paste_provider.is_available()
