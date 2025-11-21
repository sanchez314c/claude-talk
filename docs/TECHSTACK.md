# Claude Talk -- Tech Stack

## Language

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.10+ | Core daemon language |

## Speech Recognition

| Technology | Version | Purpose |
|------------|---------|---------|
| faster-whisper | Latest | CTranslate2-based Whisper inference (local, GPU-accelerated) |
| Whisper large-v3 | - | Default STT model (~3GB VRAM, highest accuracy) |
| Silero VAD | Built into faster-whisper | Voice activity detection filter for transcription |

## Wake Word Detection

| Technology | Version | Purpose |
|------------|---------|---------|
| Porcupine (pvporcupine) | Optional | Picovoice wake word engine (CPU, near-instant, requires AccessKey) |
| Whisper sliding window | Fallback | 3s window / 2s stride transcription-based wake word detection |

## Audio

| Technology | Version | Purpose |
|------------|---------|---------|
| PyAudio | Latest | PortAudio Python bindings for microphone input |
| PortAudio (libportaudio2) | System | Cross-platform audio I/O library |
| PipeWire / PulseAudio | System | Linux audio server (device routing, resampling) |
| sox | System | Audio playback for beep feedback (`play` command) |

## Input Simulation

| Technology | Version | Purpose |
|------------|---------|---------|
| xdotool | System | Keyboard simulation (Ctrl+Shift+V paste, Enter submit, Escape cancel) |
| xclip | System | Clipboard access for paste-based text insertion |

## Keyboard Listener

| Technology | Version | Purpose |
|------------|---------|---------|
| pynput | Latest | Global keyboard hook for PTT (Right Alt) and mode toggles |

## GPU / Inference

| Technology | Version | Purpose |
|------------|---------|---------|
| CUDA | 12.x (pip-bundled) | GPU compute for Whisper inference |
| cuBLAS, cuDNN | pip-bundled | Matrix operations and deep learning primitives |
| CTranslate2 | via faster-whisper | Optimized transformer inference engine |

## Runtime

| Technology | Version | Purpose |
|------------|---------|---------|
| conda (miniconda3) | Latest | Python environment management |
| systemd (user service) | System | Service lifecycle, auto-start, restart on failure |
| numpy | Latest | Audio processing (RMS calculation, int16-to-float32 conversion) |

## System Requirements

| Requirement | Details |
|-------------|---------|
| OS | Ubuntu/Linux with GNOME |
| Display | X11 or XWayland (for xdotool/xclip) |
| GPU | NVIDIA with CUDA support (tested on RTX 3090) |
| Mic | Any USB microphone (optimized for Blue Yeti) |
| Audio server | PipeWire or PulseAudio |

## Why These Choices

- **faster-whisper over OpenAI Whisper**: 4x faster inference, lower VRAM usage, same accuracy. CTranslate2 backend with int8/float16 quantization.
- **PyAudio over sounddevice**: More direct control over device selection and format validation. Better error handling for ALSA vs PipeWire devices.
- **xclip+xdotool over direct terminal writes**: Works with any focused window. Clipboard paste handles special characters and long text reliably.
- **pynput over evdev**: Works in user space without root. Cross-platform keyboard hooks.
- **Single file over modular**: The daemon is ~846 lines. Splitting it would add complexity without benefit. All logic is in one place, easy to read and modify.
- **Porcupine as optional**: Near-instant wake word detection, but requires a free API key. Whisper fallback means zero-setup out of the box.
