from __future__ import annotations

import threading
from collections.abc import Callable


def pynput_hotkey(hotkey: str) -> str:
    parts = [part.strip().lower() for part in hotkey.split("+") if part.strip()]
    aliases = {
        "ctrl": "<ctrl>",
        "control": "<ctrl>",
        "alt": "<alt>",
        "cmd": "<cmd>",
        "command": "<cmd>",
        "space": "<space>",
        "shift": "<shift>",
    }
    return "+".join(aliases.get(part, part) for part in parts)


class HotkeyListener:
    def __init__(self, hotkey: str, callback: Callable[[], None]) -> None:
        self.hotkey = hotkey
        self.callback = callback
        self._stop_event = threading.Event()

    def run_forever(self) -> None:
        try:
            from pynput import keyboard
        except ImportError as exc:
            raise RuntimeError("pynput is not installed") from exc

        hotkey = keyboard.HotKey(keyboard.HotKey.parse(pynput_hotkey(self.hotkey)), self.callback)

        def for_canonical(method: Callable[[object], None]) -> Callable[[object], None]:
            return lambda key: method(listener.canonical(key))

        with keyboard.Listener(
            on_press=for_canonical(hotkey.press),
            on_release=for_canonical(hotkey.release),
        ) as listener:
            try:
                self._stop_event.wait()
            finally:
                listener.stop()

    def stop(self) -> None:
        self._stop_event.set()
