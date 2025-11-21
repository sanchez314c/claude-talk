# Claude Talk — Architecture

## Overview

Claude Talk is a single-file Python daemon (`voice-daemon.py`) that provides hands-free voice control for Claude Code. It runs as a systemd user service, starts on login, and persists across reboots.

## Core Components

### Audio Pipeline

```
Microphone (16kHz mono PCM16)
    │
    ├── PyAudio stream (480-sample chunks @ 30ms)
    │
    ├── Wake Word Detection
    │   ├── Porcupine (optional, CPU, near-instant)
    │   │   └── 480→512 frame accumulator for Porcupine's fixed frame size
    │   └── Whisper fallback (3s sliding window, 2s stride)
    │       └── Sends audio to faster-whisper with Silero VAD
    │
    └── Dictation Capture
        ├── Records all audio after wake word detection
        ├── Periodic tail check every 2s for stop word
        ├── Filler detection resets silence timer
        └── Terminates on stop word OR sustained silence
```

### Whisper Inference

- **Engine**: faster-whisper (CTranslate2 backend)
- **Model**: large-v3 by default (configurable via `VD_MODEL`)
- **Device**: CUDA with float16 (configurable)
- **VAD**: Silero VAD filter built into faster-whisper
- **Beam size**: 5

The model loads once at startup and stays resident in VRAM. All transcription calls reuse the same model instance.

### Text Output

Transcribed text goes to the focused window via one of two methods:

1. **Clipboard paste** (default): `xclip` to clipboard, then `xdotool key ctrl+shift+v`
2. **Keystroke simulation**: `xdotool type` for direct character injection

After pasting, the daemon sends `Return` to submit the text to Claude Code. A 200ms delay between paste and Enter lets the input field process the clipboard content.

### State Machine

The daemon has three mutually exclusive input modes, all managed through `self.lock`:

| Mode | Trigger | Behavior |
|------|---------|----------|
| Wake Word | Auto-starts on boot | Listens for "Master Control", captures dictation, submits |
| Push-to-Talk | Hold Right Alt | Records while held, transcribes on release |
| Always-On | Right Ctrl toggle | VAD-based continuous speech detection |

Wake word mode is the primary mode. PTT and always-on are alternatives for different use cases.

### Wake Word Detection Flow

```
┌─────────────────┐
│ Listening        │ ← sliding window transcription every 2s
│ (idle, low CPU)  │   or Porcupine frame processing (near-zero CPU)
└────────┬────────┘
         │ wake phrase detected
         ▼
┌─────────────────┐
│ Dictation        │ ← records all audio
│ Capture          │   checks tail every 2s for stop word
│                  │   filler words reset silence timer
└────────┬────────┘
         │ "thanks" detected OR silence timeout
         ▼
┌─────────────────┐
│ Transcribe       │ ← full dictation audio sent to Whisper
│ + Output         │   stop word stripped, text pasted + Enter
└────────┬────────┘
         │
         ▼
       (back to Listening)
```

### Voice Commands

Detected during wake word listening (not during dictation):

| Command | Pattern | Action |
|---------|---------|--------|
| Wake phrase | `master control` or `right okay` | Start dictation capture |
| Cancel | `claude stop` | Send Escape key via xdotool |
| Stop word | `thanks` / `thank you` | End dictation, submit text |
| Fillers | `uhh`, `hang on`, `hold on`, `let me think`, `one sec` | Reset silence timer |

### Mic Selection

Priority order for microphone selection:
1. Blue Yeti / Raspberry USB mic with 16kHz support
2. PipeWire virtual device (supports resampling)
3. System default input device
4. Any device that supports 16kHz
5. System default (unverified)

### Calibration

On startup, the daemon samples 2 seconds of ambient noise. It calculates the 25th percentile RMS (rejecting spikes) and sets the silence threshold to 2.5x that floor, clamped between 150 and 400.

## Service Architecture

```
systemd --user
    └── voice-daemon.service
        └── voice-daemon-service.sh (wrapper)
            ├── Activates conda environment
            ├── Sets DISPLAY, XAUTHORITY, DBUS for X11 access
            ├── Sets LD_LIBRARY_PATH for CUDA libraries
            ├── Unmutes default mic via pactl
            └── exec python voice-daemon.py
```

The service wrapper exists because systemd user services don't inherit the full graphical session environment. The wrapper explicitly sets DISPLAY, XAUTHORITY, DBUS_SESSION_BUS_ADDRESS, PULSE_SERVER, and the CUDA library paths needed for GPU inference.

## Dependencies

### System packages
- `xdotool` — keyboard/mouse simulation
- `xclip` — clipboard access
- `sox` — audio beep feedback (via `play` command)
- `libportaudio2` / `portaudio19-dev` — PyAudio backend

### Python packages
- `faster-whisper` — CTranslate2-based Whisper inference
- `pyaudio` — microphone input
- `pynput` — keyboard listener for PTT and mode toggles
- `pvporcupine` (optional) — Picovoice wake word engine
- `numpy` — audio processing (RMS, float32 conversion)

### Runtime requirements
- NVIDIA GPU with CUDA support (for default float16 inference)
- PipeWire or PulseAudio for audio routing
- X11 or XWayland for xdotool/xclip
- conda environment with Python 3.10+
