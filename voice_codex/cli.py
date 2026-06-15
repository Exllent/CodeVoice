from __future__ import annotations

import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

import typer

from voice_codex import __version__
from voice_codex.adapters import get_platform_adapter
from voice_codex.config import config_path, dump_config, ensure_config, load_config
from voice_codex.core.hotkey import HotkeyListener
from voice_codex.core.recorder import AudioRecorder
from voice_codex.core.session import RecordingSession
from voice_codex.core.transcriber import WhisperTranscriber
from voice_codex.logger import configure_logging
from voice_codex.models.config import AppConfig
from voice_codex.models.state import AppStatus
from voice_codex.state import StateStore


app = typer.Typer(no_args_is_help=False, add_completion=False)


def _pid_alive(pid: int | None) -> bool:
    if pid is None:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _signal_process(pid: int) -> None:
    if platform.system() == "Windows":
        try:
            os.kill(pid, signal.CTRL_BREAK_EVENT)
        except (AttributeError, OSError):
            os.kill(pid, signal.SIGTERM)
        return
    os.kill(pid, signal.SIGINT)


def _audio_path(config: AppConfig | None = None) -> Path:
    cfg = config or load_config()
    directory = Path(cfg.recording_temp_dir) if cfg.recording_temp_dir else Path(tempfile.gettempdir()) / "voice-codex"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / cfg.recording_filename


def _is_wayland() -> bool:
    return platform.system() == "Linux" and os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"


def _shortcut_command(config: AppConfig | None = None) -> str:
    cfg = config or load_config()
    return cfg.shortcut_command


def _wayland_paste_hint(config: AppConfig) -> str | None:
    if not _is_wayland() or not config.wayland_paste_command:
        return None
    if config.wayland_paste_command[0] != "ydotool":
        return None
    uinput = Path("/dev/uinput")
    if not uinput.exists():
        return "paste: /dev/uinput is missing; load uinput or create the udev node"
    if not os.access(uinput, os.R_OK | os.W_OK):
        return "paste: current user cannot read/write /dev/uinput; log out/in after joining the input group"
    return None


def _start_background_session() -> int:
    cfg = load_config()
    audio_path = _audio_path(cfg)
    command = [
        sys.executable,
        "-m",
        "voice_codex.cli",
        "_record-session",
        "--audio-path",
        str(audio_path),
    ]
    kwargs: dict[str, object] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if platform.system() == "Windows":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True
    process = subprocess.Popen(command, **kwargs)
    StateStore().set_status(
        AppStatus.RECORDING,
        pid=process.pid,
        audio_path=str(audio_path),
        error=None,
        last_text=None,
    )
    return process.pid


def toggle_recording() -> str:
    store = StateStore()
    current = store.read()
    if current.status == AppStatus.RECORDING and _pid_alive(current.pid):
        _signal_process(current.pid)
        return "Stopping recording"
    pid = _start_background_session()
    return f"Recording started (pid {pid})"


def run_hotkey_listener() -> None:
    cfg = ensure_config()
    typer.echo(f"Voice Codex {__version__}")
    typer.echo(f"Config: {config_path()}")
    typer.echo(f"Hotkey: {cfg.hotkey}")
    if _is_wayland():
        typer.echo("Warning: Wayland may block global hotkeys from Python apps.")
        typer.echo(f"Recommended: bind your desktop shortcut to `{_shortcut_command(cfg)}`.")
    typer.echo("Press Ctrl+C to quit.")

    def on_hotkey() -> None:
        typer.echo(toggle_recording())

    HotkeyListener(cfg.hotkey, on_hotkey).run_forever()


@app.callback(invoke_without_command=True)
def callback(ctx: typer.Context) -> None:
    configure_logging()
    if ctx.invoked_subcommand is None:
        run_hotkey_listener()


@app.command()
def toggle() -> None:
    """Toggle recording."""
    typer.echo(toggle_recording())


@app.command()
def status() -> None:
    """Show current status."""
    current = StateStore().read()
    typer.echo(f"status: {current.status.value}")
    if current.pid:
        typer.echo(f"pid: {current.pid}")
    if current.audio_path:
        typer.echo(f"audio_path: {current.audio_path}")
    if current.last_text:
        typer.echo(f"last_text: {current.last_text}")
    if current.error:
        typer.echo(f"error: {current.error}")


@app.command()
def stop() -> None:
    """Force recording stop."""
    store = StateStore()
    current = store.read()
    if current.status == AppStatus.RECORDING and _pid_alive(current.pid):
        assert current.pid is not None
        _signal_process(current.pid)
        typer.echo("Stopping recording")
        return
    store.reset()
    typer.echo("No active recording")


@app.command()
def doctor() -> None:
    """Check local dependencies and platform integration."""
    cfg = load_config()
    adapter = get_platform_adapter(cfg)
    checks = [
        ("ffmpeg", shutil.which(cfg.ffmpeg_command) is not None),
        ("microphone", AudioRecorder.microphone_available()),
        ("whisper", WhisperTranscriber.available()),
        ("clipboard", adapter.clipboard_available()),
        ("paste", adapter.paste_available()),
        ("permissions", True),
    ]
    if cfg.model:
        typer.echo(f"model: {cfg.model}")
    failed = False
    for name, ok in checks:
        typer.echo(f"{'✓' if ok else '✗'} {name}")
        failed = failed or not ok
    paste_hint = _wayland_paste_hint(cfg)
    if paste_hint:
        typer.echo(f"! {paste_hint}")
    if _is_wayland():
        typer.echo(f"! wayland hotkey: bind a desktop shortcut to `{_shortcut_command(cfg)}`")
    if failed:
        raise typer.Exit(1)


@app.command(name="config")
def show_config() -> None:
    """Show current config."""
    cfg = ensure_config()
    typer.echo(dump_config(cfg))


@app.command(name="version")
def version_command() -> None:
    """Show application version."""
    typer.echo(__version__)


@app.command(name="_record-session", hidden=True)
def record_session(audio_path: Path = typer.Option(...)) -> None:
    configure_logging()
    store = StateStore()
    session = RecordingSession(load_config(), store)
    session.install_signal_handlers()
    try:
        session.run(audio_path)
    except Exception as exc:
        store.set_status(AppStatus.ERROR, pid=None, audio_path=str(audio_path), error=str(exc))
        raise typer.Exit(1) from exc


def main() -> None:
    app()


if __name__ == "__main__":
    main()
