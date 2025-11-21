# Claude Talk -- Development Guide

## Dev Environment Setup

```bash
# Clone
git clone https://github.com/sanchez314c/claude-talk
cd claude-talk

# System deps
sudo apt install xdotool xclip sox libportaudio2 portaudio19-dev

# Conda
conda activate base
pip install faster-whisper pyaudio pynput
pip install pvporcupine  # optional
```

## Running for Development

Always stop the production service first to avoid conflicts:

```bash
systemctl --user stop voice-daemon
./run-source-linux.sh
```

The script activates conda, sets up CUDA paths, unmutes the mic, and launches `voice-daemon.py` with unbuffered output.

## Project Structure

```
claude-talk/
├── voice-daemon.py          # The entire daemon (single file, ~846 lines)
├── voice-daemon-service.sh  # systemd wrapper (conda, CUDA, display env)
├── voice-daemon.service     # systemd unit file template
├── run-source-linux.sh      # Dev launch script
├── install.sh               # Full installer
├── uninstall.sh             # Clean uninstaller
└── docs/                    # Documentation
```

## Code Structure (voice-daemon.py)

The file is organized into sections with `# ──────` dividers:

1. **Configuration** (lines 34-93) -- env var constants, regex patterns
2. **VoiceDaemon class** (line 100+):
   - Model loading (`load_model`)
   - Audio init and mic selection (`init_audio`, `open_stream`, `close_stream`)
   - Audio utilities (`get_rms`, `frames_to_float32`)
   - Transcription (`transcribe`)
   - Text output (`type_text`)
   - Push-to-talk (`record_ptt`)
   - Always-on VAD (`vad_loop`)
   - Wake word mode (`wake_word_loop`, `_listen_for_wake_word`, `_capture_dictation`)
   - Keyboard hooks (`on_press`, `on_release`)
   - Calibration (`calibrate`)
   - Main entry (`run`)

## Code Conventions

- **Single file**: All logic lives in `voice-daemon.py`. Don't split it.
- **PEP 8**: 4-space indentation, max 120 chars per line
- **Constants**: UPPER_SNAKE_CASE with `os.environ.get()` fallbacks at the top
- **Output**: Always use `self._status(tag, msg)`, never bare `print()` in logic
- **Thread safety**: State changes go through `self.lock`
- **No config files**: Everything is environment variables

## Testing

No automated tests. Manual testing:

```bash
# Wake word test
# Say "Master Control" -> verify beep + dictation capture -> say "thanks" -> verify submit

# PTT test
# Hold Right Alt -> speak -> release -> verify transcription

# Stop word test
# "Master Control" -> dictate -> "thanks" -> verify text is submitted without "thanks"

# Filler test
# "Master Control" -> speak -> "hang on" -> speak more -> "thanks"

# Cancel test
# Say "Claude stop" -> verify Escape is sent
```

Check logs during testing:

```bash
tail -f /tmp/voice-daemon.log
```

## Environment Variables

Override any setting by exporting before launch:

```bash
export VD_MODEL=small          # Use smaller model (less VRAM)
export VD_DEVICE=cpu           # CPU inference (no GPU needed)
export VD_SILENCE_THRESHOLD=300  # Adjust sensitivity
./run-source-linux.sh
```

See `README.md` for the full list of environment variables.
