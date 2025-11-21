# Claude Talk -- Installation Guide

## Prerequisites

- **OS**: Ubuntu/Linux with GNOME (X11 or Wayland with XWayland)
- **GPU**: NVIDIA GPU with CUDA support (tested on RTX 3090)
- **Python**: 3.10+ via conda (miniconda3 expected at `~/miniconda3/`)
- **Audio**: USB microphone (optimized for Blue Yeti, works with any mic)
- **Display Server**: X11 or XWayland (required for xdotool/xclip)

## Automatic Installation

The installer handles everything: system packages, Python packages, runtime files, systemd service, and CLI launcher.

```bash
git clone https://github.com/sanchez314c/claude-talk
cd claude-talk
./install.sh
```

### What the installer does

1. Installs system packages: `xdotool`, `xclip`, `sox`, `libportaudio2`, `portaudio19-dev`
2. Activates conda base environment
3. Installs Python packages: `faster-whisper`, `pyaudio`, `pynput`
4. Copies runtime files to `~/.claude-talk/`
5. Installs and enables `voice-daemon.service` as a systemd user service
6. Creates `claude-talk` CLI launcher in `~/.local/bin/`
7. Starts the service

## Manual Installation

```bash
# System dependencies
sudo apt install xdotool xclip sox libportaudio2 portaudio19-dev

# Activate conda
conda activate base

# Python dependencies
pip install faster-whisper pyaudio pynput

# Optional: Porcupine wake word engine (faster detection)
pip install pvporcupine

# Run directly
./run-source-linux.sh
```

## Porcupine Setup (Optional)

The wake word works out of the box using Whisper-based detection. For faster, lower-latency detection:

1. Create a free account at [console.picovoice.ai](https://console.picovoice.ai/)
2. Copy your **AccessKey** from the dashboard
3. Navigate to **Porcupine**, create a custom wake word, type **"Master Control"**
4. Select platform **Linux (x86_64)**, download the `.ppn` file
5. Place the `.ppn` file in the claude-talk directory
6. Set environment variables:

```bash
export VD_PORCUPINE_KEY="your-access-key-here"
export VD_PORCUPINE_KEYWORD="/path/to/okay-claude_en_linux_v4_0_0.ppn"
```

## Verification

```bash
# Check service is running
systemctl --user status voice-daemon

# Watch live logs
tail -f /tmp/voice-daemon.log

# Test: say "Master Control", dictate something, say "thanks"
```

You should see log output showing model loading, calibration, and "Wake word listening" status.

## Uninstallation

```bash
./uninstall.sh
```

This stops the service, removes the systemd unit, CLI launcher, runtime files, and log file. Optionally removes Python packages. The source repo and Whisper model cache (`~/.cache/huggingface/`) are kept.
