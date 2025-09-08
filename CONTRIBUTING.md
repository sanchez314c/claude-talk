# Contributing to Claude Talk

## Development Setup

**Prerequisites:**
- Python 3.10+ (via conda recommended)
- NVIDIA GPU with CUDA support
- Ubuntu/Linux with X11 or Wayland

```bash
# Clone the repo
git clone https://github.com/sanchez314c/claude-talk
cd claude-talk

# Install system dependencies
sudo apt install xdotool xclip sox libportaudio2 portaudio19-dev

# Activate conda base env
conda activate base

# Install Python dependencies
pip install faster-whisper pyaudio pynput

# Optional: Porcupine wake word engine
pip install pvporcupine

# Run for development
./run-source-linux.sh
```

## Project Structure

```
claude-talk/
├── voice-daemon.py          # Core daemon — all logic lives here
├── voice-daemon-service.sh  # systemd service wrapper
├── voice-daemon.service     # systemd unit file template
├── run-source-linux.sh      # Dev launch script
├── install.sh               # Full installer
├── uninstall.sh             # Clean uninstaller
```

## Code Conventions

- **Single file**: `voice-daemon.py` contains the entire daemon. Keep it that way.
- **Python style**: PEP 8, 4-space indentation, max 120 chars per line.
- **Constants at top**: All tunable parameters are environment-variable-backed constants at the top of the file.
- **Section headers**: Use the `# ──────` comment style to delimit sections within the class.
- **Status output**: Use `self._status(tag, msg)` for all runtime output — never bare `print()` in the main logic.
- **Thread safety**: All state transitions (PTT, always-on, wake mode) go through `self.lock`.

## Testing Changes

There's no automated test suite. Test manually:

```bash
# Kill any running service first
systemctl --user stop voice-daemon

# Run with live output
./run-source-linux.sh

# Test wake word
# Say "Master Control" → verify beep + dictation capture

# Test PTT
# Hold Right Alt → speak → release → verify transcription

# Test stop word
# Speak "Master Control" → dictate → say "thanks" → verify auto-submit
```

Check logs during testing:
```bash
tail -f /tmp/voice-daemon.log
```

## Submitting Changes

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes
4. Test manually using the steps above
5. Update `CHANGELOG.md` with your change under a new version entry
6. Open a pull request using the PR template

## Reporting Bugs

Use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.md). Include:
- Your hardware (GPU, microphone model)
- Python/conda version
- The full log output from `/tmp/voice-daemon.log`

## Code of Conduct

See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
