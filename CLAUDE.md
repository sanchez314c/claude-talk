# Claude Talk -- AI Agent Instructions

## Project Overview

Claude Talk is a hands-free voice-to-text daemon for Claude Code. It's a single Python file (`voice-daemon.py`) that runs as a systemd user service, listening for the wake phrase "Master Control" and transcribing spoken commands directly into the terminal.

## Tech Stack

- **Language**: Python 3.10+
- **STT Engine**: faster-whisper (CTranslate2 backend), large-v3 model, CUDA float16
- **Wake Word**: Porcupine (optional) or Whisper-based sliding window fallback
- **Audio**: PyAudio (PortAudio), 16kHz mono PCM16
- **Input Simulation**: xdotool + xclip (clipboard paste)
- **Service**: systemd user service, auto-starts on graphical login
- **Runtime**: conda base environment

## Key Files

| File | Purpose |
|------|---------|
| `voice-daemon.py` | The entire daemon. All logic lives here. Single file, single class (`VoiceDaemon`). |
| `voice-daemon-service.sh` | systemd service wrapper. Sets up conda, DISPLAY, CUDA, PulseAudio env vars. |
| `voice-daemon.service` | systemd unit file. User-level service, depends on graphical-session.target. |
| `run-source-linux.sh` | Manual launch script for development. |
| `install.sh` | Full installer (system packages, pip packages, systemd service, CLI launcher). |
| `uninstall.sh` | Clean uninstaller. |

## Architecture Notes

- The daemon is intentionally a single file. Do not split it into modules.
- All tunable parameters are environment-variable-backed constants at the top of `voice-daemon.py`.
- Three mutually exclusive modes: wake word (default, auto-starts), push-to-talk (Right Alt), always-on VAD (Right Ctrl).
- Wake word detection uses a 3-second sliding window with 2-second stride, transcribing via Whisper with Silero VAD.
- Stop word "thanks" is the primary dictation terminator. Silence is the fallback.
- Filler words ("uhh", "hang on", "hold on") reset the silence timer during dictation.

## Development Commands

```bash
# Run from source
./run-source-linux.sh

# Check service status
systemctl --user status voice-daemon

# View live logs
tail -f /tmp/voice-daemon.log

# Restart service
systemctl --user restart voice-daemon
```

## Environment Variables

Core: `VD_MODEL`, `VD_DEVICE`, `VD_COMPUTE`, `VD_LANGUAGE`, `VD_TYPE_METHOD`, `VD_AUTO_SUBMIT`
Wake: `VD_WAKE_SILENCE`, `VD_WAKE_MAX`, `VD_WAKE_TIMEOUT`
Porcupine: `VD_PORCUPINE_KEY`, `VD_PORCUPINE_KEYWORD`, `VD_PORCUPINE_SENSITIVITY`
VAD: `VD_SILENCE_THRESHOLD`, `VD_SILENCE_DURATION`, `VD_SPEECH_MIN`, `VD_PRE_BUFFER`

## Coding Conventions

- Use `self._status(tag, msg)` for all runtime output. Never bare `print()` in logic.
- All state transitions go through `self.lock`.
- Section headers use the `# ──────` comment style.
- Constants use UPPER_SNAKE_CASE with env var fallbacks.
- No external config files. Everything is environment variables.
