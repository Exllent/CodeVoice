from __future__ import annotations

import os
import signal
import threading
from pathlib import Path

from voice_codex.adapters import get_platform_adapter
from voice_codex.core.recorder import AudioRecorder
from voice_codex.core.transcriber import WhisperTranscriber
from voice_codex.logger import get_logger
from voice_codex.models.config import AppConfig
from voice_codex.models.state import AppStatus
from voice_codex.state import StateStore


log = get_logger(__name__)


class RecordingSession:
    def __init__(self, config: AppConfig, state_store: StateStore) -> None:
        self.config = config
        self.state_store = state_store
        self.stop_event = threading.Event()

    def install_signal_handlers(self) -> None:
        def handle_stop(signum: int, frame: object) -> None:
            log.info("recording_stop_signal", signal=signum)
            self.stop_event.set()

        signal.signal(signal.SIGINT, handle_stop)
        signal.signal(signal.SIGTERM, handle_stop)

    def cleanup_audio_file(self, audio_path: Path) -> None:
        if not self.config.delete_audio_after_transcription:
            return
        try:
            audio_path.unlink(missing_ok=True)
        except OSError as exc:
            log.warning("audio_cleanup_failed", audio_path=str(audio_path), error=str(exc))

    def run(self, audio_path: Path) -> str:
        try:
            self.state_store.set_status(
                AppStatus.RECORDING,
                pid=os.getpid(),
                audio_path=str(audio_path),
                error=None,
                last_text=None,
            )
            AudioRecorder(self.config).record_until(audio_path, self.stop_event)
            self.state_store.set_status(AppStatus.TRANSCRIBING, audio_path=str(audio_path), error=None)
            text = WhisperTranscriber(self.config).transcribe(audio_path)
            should_copy = self.config.copy_to_clipboard or self.config.paste_after_transcription
            if should_copy and text:
                adapter = get_platform_adapter(self.config)
                adapter.copy(text)
                if self.config.paste_after_transcription:
                    self.state_store.set_status(AppStatus.PASTING, audio_path=str(audio_path), last_text=text, error=None)
                    if adapter.paste_available():
                        adapter.paste()
                    else:
                        log.warning("paste_unavailable", adapter=adapter.name)
            self.state_store.write(
                self.state_store.read().with_status(
                    AppStatus.IDLE,
                    pid=None,
                    audio_path=None,
                    last_text=text,
                    error=None,
                )
            )
            return text
        finally:
            self.cleanup_audio_file(audio_path)
