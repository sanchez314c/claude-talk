# Claude Talk

**Hands-free voice control for Claude Code.**

Say **"Master Control"**, dictate your message, say **"thanks"** — your words are typed directly into Claude Code and submitted automatically.

Say **"Claude stop"** at any time to send Escape and cancel the current operation.

Built on [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (large-v3) with CUDA acceleration. Runs as a persistent systemd service that starts on login.

---

## Features

- **Always-On Wake Word** — "Master Control" activates dictation automatically on boot
- **Stop Word Submission** — say "thanks" to end dictation, strip the word, and submit via Enter
- **Voice Commands** — "Claude stop" sends Escape to cancel running operations
- **Thinking Fillers** — "hang on", "hold on", "uhh", "um" reset the silence timer while you gather your thoughts
- **Push-to-Talk Fallback** — hold Right Alt to record, release to transcribe
- **Background Noise Resilient** — stop word detection works reliably even with TV/music playing
- **Auto-Calibration** — samples ambient noise on startup to set optimal thresholds
- **Clipboard Paste** — uses xclip + xdotool for fast, reliable text insertion
- **Systemd Service** — starts on login, restarts on failure, persists across reboots
- **Dual Wake Word Engine** — Porcupine (near-instant, CPU) or Whisper-based fallback (zero setup)

## Quick Start

```bash
cd ~/path/to/claude-talk

# Run the installer (installs deps, service, CLI)
./install.sh

# Or run manually
./run-source-linux.sh
```

## Requirements

- **OS**: Ubuntu/Linux with GNOME (Wayland or X11)
- **GPU**: NVIDIA GPU with CUDA support (tested on RTX 3090)
- **Python**: 3.10+ (via conda or system)
- **Audio**: USB microphone (optimized for Blue Yeti, works with any mic)
- **System packages**: `xdotool`, `xclip`, `sox`, `portaudio19-dev`

## Voice Commands

| Command | Action |
|---------|--------|
| **"Master Control"** | Activate dictation (beep confirms) |
| **"thanks"** / **"thank you"** | End dictation, submit text via Enter |
| **"Claude stop"** | Send Escape to cancel current operation |
| **"hang on"** / **"hold on"** / **"uhh"** | Keep listening (thinking pause) |

### Keyboard Controls

| Key | Mode | Behavior |
|-----|------|----------|
| **Hold Right Alt** | Push-to-talk | Record while held, transcribe on release |
| **Ctrl+C** | — | Exit the daemon |

### Dictation Flow

```
"Master Control" detected → *beep*
         ↓
Dictate your message freely
         ↓
"thanks" detected OR 2.5s silence → dictation ends
         ↓
Text typed + Enter pressed → back to listening
```

## Configuration

All settings are configurable via environment variables.

### Core Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `VD_MODEL` | `large-v3` | Whisper model size (`tiny`, `base`, `small`, `medium`, `large-v3`) |
| `VD_DEVICE` | `cuda` | Inference device (`cuda` or `cpu`) |
| `VD_COMPUTE` | `float16` | Compute type (`float16`, `int8`, `float32`) |
| `VD_LANGUAGE` | `en` | Language code for transcription |
| `VD_TYPE_METHOD` | `clipboard` | Text insertion method (`clipboard` or `xdotool`) |
| `VD_AUTO_SUBMIT` | `0` | Auto-press Enter in PTT mode (`1` to enable) |

### Wake Word Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `VD_WAKE_SILENCE` | `2.5` | Seconds of silence to end dictation |
| `VD_WAKE_MAX` | `30.0` | Maximum dictation recording duration (safety cap) |
| `VD_WAKE_TIMEOUT` | `5.0` | Seconds to wait for speech after wake word detection |

### Porcupine Settings (Optional)

| Variable | Default | Description |
|----------|---------|-------------|
| `VD_PORCUPINE_KEY` | *(empty)* | Picovoice AccessKey (free from console.picovoice.ai) |
| `VD_PORCUPINE_KEYWORD` | `./okay-claude_en_linux_v4_0_0.ppn` | Path to custom .ppn wake word file |
| `VD_PORCUPINE_SENSITIVITY` | `0.6` | Wake word detection sensitivity (0.0–1.0) |

## Porcupine Setup (Optional)

The wake word works out of the box using Whisper-based detection (no extra setup needed). For faster, lower-latency detection, set up Porcupine:

1. Create a free account at [console.picovoice.ai](https://console.picovoice.ai/)
2. Copy your **AccessKey** from the dashboard
3. Navigate to **Porcupine** → create a custom wake word → type **"Master Control"**
4. Select platform **Linux (x86_64)** → download the `.ppn` file
5. Place the `.ppn` file in the claude-talk directory
6. Set environment variables:

```bash
export VD_PORCUPINE_KEY="your-access-key-here"
export VD_PORCUPINE_KEYWORD="/path/to/okay-claude_en_linux_v4_0_0.ppn"
```

## Installation

### Automatic

```bash
./install.sh
```

This will:
- Install system packages (`xdotool`, `xclip`, `sox`, `portaudio19-dev`)
- Install Python packages (`faster-whisper`, `pyaudio`, `pynput`, `pvporcupine`)
- Copy runtime files to `~/.claude-talk/`
- Install and enable the systemd user service
- Create `claude-talk` CLI launcher in `~/.local/bin/`

### Manual

```bash
# Install deps
sudo apt install xdotool xclip sox libportaudio2 portaudio19-dev
pip install faster-whisper pyaudio pynput

# Run directly
./run-source-linux.sh
```

## Service Management

```bash
# Check status
systemctl --user status voice-daemon

# View logs (live)
tail -f /tmp/voice-daemon.log

# Restart
systemctl --user restart voice-daemon

# Stop
systemctl --user stop voice-daemon

# Disable auto-start
systemctl --user disable voice-daemon
```

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                     Claude Talk                           │
│                                                           │
│  ┌──────────┐  ┌───────────────┐  ┌───────────────────┐  │
│  │  PyAudio  │──│  Sliding      │──│  faster-whisper   │  │
│  │  16kHz    │  │  Window (3s)  │  │  large-v3 CUDA    │  │
│  │  Mono     │  │  Stride (2s)  │  │  float16          │  │
│  └──────────┘  └───────────────┘  └───────────────────┘  │
│       │                                    │              │
│       │         ┌───────────────┐          │              │
│       └─────────│  Porcupine    │          │              │
│                 │  (optional)   │          │              │
│                 │  CPU wake     │          │              │
│                 └───────────────┘          │              │
│                                            │              │
│  ┌─────────────────────────────────────────┘              │
│  │                                                        │
│  │  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐  │
│  └──│  Stop Word    │──│  Filler      │──│  xclip +    │  │
│     │  "thanks"     │  │  Detector    │  │  xdotool    │  │
│     │  "claude stop"│  │  "hang on"   │  │  paste +    │  │
│     └──────────────┘  └──────────────┘  │  Enter/Esc  │  │
│                                          └─────────────┘  │
│  Voice Commands:                                          │
│    "Master Control" → Start dictation                     │
│    "thanks"       → Submit text                           │
│    "Claude stop"  → Send Escape                           │
│    "hang on"      → Keep listening                        │
└──────────────────────────────────────────────────────────┘
```

## File Structure

```
claude-talk/
├── voice-daemon.py          # Main daemon (wake word, dictation, commands)
├── voice-daemon-service.sh  # systemd service wrapper (env setup + conda)
├── voice-daemon.service     # systemd unit file template
├── run-source-linux.sh      # Manual launch script
├── install.sh               # Full installer (deps, service, CLI)
├── uninstall.sh             # Clean uninstaller
├── README.md                # This file
├── CHANGELOG.md             # Version history
├── CONTRIBUTING.md          # Contributor guide
├── CODE_OF_CONDUCT.md       # Community standards
├── SECURITY.md              # Vulnerability reporting
├── CLAUDE.md                # AI assistant project context
├── AGENTS.md                # AI agent interaction guide
├── VERSION_MAP.md           # Version tracking
├── LICENSE                  # MIT License
├── .gitignore               # Git exclusions
├── docs/                    # Documentation (see docs/README.md for index)
│   ├── README.md            # Documentation index
│   ├── ARCHITECTURE.md      # System architecture deep dive
│   ├── INSTALLATION.md      # Full installation guide
│   ├── DEVELOPMENT.md       # Dev environment and conventions
│   ├── API.md               # Voice commands, methods, env vars
│   ├── BUILD_COMPILE.md     # Build system and CUDA setup
│   ├── DEPLOYMENT.md        # Service deployment and updates
│   ├── FAQ.md               # Frequently asked questions
│   ├── TROUBLESHOOTING.md   # Common issues and fixes
│   ├── TECHSTACK.md         # Technology stack breakdown
│   ├── WORKFLOW.md          # Development workflow
│   ├── QUICK_START.md       # Fastest path to running
│   ├── LEARNINGS.md         # Development lessons learned
│   ├── PRD.md               # Product requirements
│   └── TODO.md              # Known issues and planned work
└── .github/
    ├── PULL_REQUEST_TEMPLATE.md
    └── ISSUE_TEMPLATE/
        ├── bug_report.md
        └── feature_request.md
```

## Troubleshooting

### Service won't start after reboot
The service requires `graphical-session.target`. It starts after you log in to GNOME, not at boot time. Check the logs:
```bash
tail -50 /tmp/voice-daemon.log
```

### No audio input detected
1. Check your mic is set as default: `pactl list sources short`
2. The daemon auto-detects Blue Yeti / USB Audio — other mics use the system default
3. Verify with: `arecord -d 3 -f S16_LE -r 16000 /tmp/test.wav && aplay /tmp/test.wav`

### Wake word not detecting
- Speak clearly and at normal volume
- The sliding window transcribes every 2 seconds, so detection can take up to 2s
- For Porcupine: verify your `.ppn` file and AccessKey are correctly set

### TV/background noise issues
- Use "thanks" to end dictation (silence timeout won't work with constant background audio)
- The stop word is checked every 2 seconds during dictation

### CUDA out of memory
- Use a smaller model: `VD_MODEL=small` or `VD_MODEL=base`
- Use int8 quantization: `VD_COMPUTE=int8`
- Use CPU fallback: `VD_DEVICE=cpu`

### xdotool paste not working
- On **Wayland**: xdotool has limited support. Use `VD_TYPE_METHOD=xdotool` for direct keystroke simulation, or switch to X11 session
- Ensure `xclip` and `xdotool` are installed: `sudo apt install xdotool xclip`

## License

MIT License — see [LICENSE](LICENSE) for details.
