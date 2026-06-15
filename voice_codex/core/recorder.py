from __future__ import annotations

import queue
import threading
import wave
from pathlib import Path

from voice_codex.models.config import AppConfig


class AudioRecorder:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def record_until(self, output_path: Path, stop_event: threading.Event) -> Path:
        try:
            import sounddevice as sd
        except (ImportError, OSError) as exc:
            raise RuntimeError("sounddevice is not installed or PortAudio is unavailable") from exc

        frames: queue.Queue[bytes] = queue.Queue()

        def callback(indata: object, frames_count: int, time_info: object, status: object) -> None:
            if status:
                pass
            frames.put(bytes(indata))

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(self.config.channels)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.config.sample_rate)
            with sd.InputStream(
                samplerate=self.config.sample_rate,
                channels=self.config.channels,
                dtype="int16",
                callback=callback,
            ):
                while not stop_event.is_set():
                    try:
                        wav_file.writeframes(frames.get(timeout=self.config.record_queue_timeout))
                    except queue.Empty:
                        continue
                while not frames.empty():
                    wav_file.writeframes(frames.get_nowait())
        return output_path

    @staticmethod
    def microphone_available() -> bool:
        try:
            import sounddevice as sd
        except (ImportError, OSError):
            return False
        try:
            devices = sd.query_devices()
        except Exception:
            return False
        return bool(devices)
