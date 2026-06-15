# Voice Codex

Voice Codex is a local desktop utility for dictating text into terminal AI tools such as Codex CLI, Claude Code, Gemini CLI, Aider, OpenCode, or any terminal that accepts pasted text.

Audio stays on your machine. Speech recognition uses local `faster-whisper`; no cloud API is used.

## Install

```bash
pipx install .
```

For Linux desktop integration install the platform tools too:

```bash
# Ubuntu/Debian X11
sudo apt install ffmpeg xclip xdotool

# Ubuntu/Debian Wayland
sudo apt install ffmpeg wl-clipboard ydotool

# Fedora X11
sudo dnf install ffmpeg xclip xdotool

# Fedora Wayland
sudo dnf install ffmpeg wl-clipboard ydotool

# Arch X11
sudo pacman -S ffmpeg xclip xdotool

# Arch Wayland
sudo pacman -S ffmpeg wl-clipboard ydotool
```

On macOS, install `ffmpeg`:

```bash
brew install ffmpeg
```

On Windows, install `ffmpeg` and make sure it is available in `PATH`.

## Usage

Start the hotkey listener:

```bash
voice-codex
```

Default hotkey:

```text
Ctrl + Alt + Space
```

Press once to start recording. Press again to stop. Voice Codex transcribes the temporary WAV file locally, copies text to the clipboard, and pastes it into the active terminal input line. It does not press Enter.

On Wayland, global hotkeys from Python apps can be blocked by the compositor. Use your desktop environment's custom keyboard shortcuts and bind the shortcut to:

```bash
voice-codex toggle
```

When running from a local checkout without `pipx install .`, bind it to:

```bash
cd /path/to/voice-codex && uv run voice-codex toggle
```

Manual commands:

```bash
voice-codex toggle
voice-codex status
voice-codex stop
voice-codex doctor
voice-codex config
voice-codex version
```

## Run Without Project Venv

Install the current checkout with `pipx`:

```bash
cd /home/exllent/Desktop/CodeVoice
pipx install --force .
```

After that, use the app directly:

```bash
voice-codex toggle
voice-codex status
voice-codex doctor
```

If your shell still resolves `voice-codex` from `.venv/bin`, close that shell or run `deactivate`.

## systemd User Toggle

The user service below runs one toggle action and exits:

```ini
[Unit]
Description=Toggle Voice Codex recording
Documentation=file:///home/exllent/Desktop/CodeVoice/README.md

[Service]
Type=oneshot
ExecStart=/home/exllent/.local/bin/voice-codex toggle
Environment=PATH=/home/exllent/.local/bin:/usr/local/bin:/usr/bin:/bin

[Install]
WantedBy=default.target
```

Reload user systemd after creating it:

```bash
systemctl --user import-environment DISPLAY WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS
systemctl --user daemon-reload
```

Use it like this:

```bash
systemctl --user start voice-codex-toggle.service
```

Bind your desktop hotkey to that `systemctl --user start ...` command if Wayland blocks Python global hotkeys.

## Config

Config path:

- Linux: `~/.config/voice-codex/config.yaml`
- macOS: `~/Library/Application Support/voice-codex/config.yaml`
- Windows: `%APPDATA%/voice-codex/config.yaml`

Default config:

```yaml
model: small
available_models:
  - tiny
  - tiny.en
  - base
  - base.en
  - small
  - small.en
  - medium
  - medium.en
  - large-v1
  - large-v2
  - large-v3
  - large-v3-turbo
  - turbo
  - distil-small.en
  - distil-medium.en
  - distil-large-v2
  - distil-large-v3
language: ru
device: cpu
compute_type: int8
hotkey: ctrl+alt+space
copy_to_clipboard: true
paste_after_transcription: true
auto_enter: false
vad_filter: true
sample_rate: 16000
channels: 1
recording_temp_dir: null
recording_filename: recording.wav
delete_audio_after_transcription: true
record_queue_timeout: 0.2
ffmpeg_command: ffmpeg
shortcut_command: voice-codex toggle
x11_clipboard_command:
  - xclip
  - -selection
  - clipboard
x11_paste_command:
  - xdotool
  - key
  - --clearmodifiers
  - ctrl+v
wayland_clipboard_command:
  - wl-copy
wayland_paste_command:
  - ydotool
  - key
  - "29:1"
  - "47:1"
  - "47:0"
  - "29:0"
macos_clipboard_command:
  - pbcopy
macos_paste_command:
  - osascript
  - -e
  - tell application "System Events" to keystroke "v" using command down
windows_paste_hotkey:
  - ctrl
  - v
```

`paste_after_transcription: true` means: after Whisper returns text, Voice Codex copies it to the clipboard and triggers the platform paste action into the active terminal. On Linux X11 this is `Ctrl+V` through `xdotool`; on Wayland it uses `ydotool`; on macOS it sends `Command+V`; on Windows it sends `Ctrl+V`.

`delete_audio_after_transcription: true` removes the temporary WAV file after each recording session. Set it to `false` if you want to keep the recorded audio files for debugging.

## Doctor

```bash
voice-codex doctor
```

Checks:

- `ffmpeg`
- microphone access
- `faster-whisper`
- clipboard support
- paste support
- basic permissions placeholder

Wayland auto-paste requires `ydotool`. If it is missing, recognized text is still copied to the clipboard and a warning is logged.

On Ubuntu Wayland, the packaged `ydotool` also needs `/dev/uinput`. If `voice-codex doctor` shows `✗ paste`, check:

```bash
ls -l /dev/uinput
```

Typical durable setup:

```bash
sudo modprobe uinput
echo uinput | sudo tee /etc/modules-load.d/uinput.conf
sudo usermod -aG input "$USER"
printf '%s\n' 'KERNEL=="uinput", GROUP="input", MODE="0660", OPTIONS+="static_node=uinput"' | sudo tee /etc/udev/rules.d/80-uinput.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Log out and log back in after changing groups. Then verify:

```bash
voice-codex doctor
```

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
pytest
```
