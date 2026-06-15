from __future__ import annotations

from pathlib import Path

from voice_codex.models.config import AppConfig


class WhisperTranscriber:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._model: object | None = None

    def _load_model(self) -> object:
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise RuntimeError("faster-whisper is not installed") from exc
            self._model = WhisperModel(
                self.config.model,
                device=self.config.device,
                compute_type=self.config.compute_type,
            )
        return self._model

    def transcribe(self, audio_path: Path) -> str:
        model = self._load_model()
        segments, _info = model.transcribe(
            str(audio_path),
            language=self.config.language or None,
            vad_filter=self.config.vad_filter,
        )
        text = " ".join(segment.text.strip() for segment in segments if segment.text.strip())
        return " ".join(text.split())

    @staticmethod
    def available() -> bool:
        try:
            import faster_whisper  # noqa: F401
        except (ImportError, OSError):
            return False
        return True
