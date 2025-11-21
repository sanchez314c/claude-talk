# Claude Talk -- Build & Compile

## Build System

Claude Talk is a pure Python project with no compilation step. The daemon runs directly from source via the Python interpreter.

## Running from Source

```bash
./run-source-linux.sh
```

This script:
1. Activates conda base environment
2. Unmutes the default microphone
3. Sets `CUDA_VISIBLE_DEVICES=0`
4. Adds NVIDIA pip-bundled CUDA libraries to `LD_LIBRARY_PATH`
5. Sets `PYTHONUNBUFFERED=1` for real-time log output
6. Executes `voice-daemon.py`

## Service Wrapper

For systemd service operation, the `voice-daemon-service.sh` wrapper does the same as `run-source-linux.sh` plus:
- Sets `DISPLAY`, `XAUTHORITY`, `DBUS_SESSION_BUS_ADDRESS` for X11 access
- Sets `XDG_RUNTIME_DIR` for runtime socket access
- Sets `PULSE_SERVER` for PipeWire/PulseAudio audio routing
- Includes additional CUDA library paths (cufft, cusolver, cusparse)

## Packaging

The `install.sh` script packages the daemon for local deployment:

| Source | Destination | Purpose |
|--------|-------------|---------|
| `voice-daemon.py` | `~/.claude-talk/voice-daemon.py` | Runtime daemon |
| `voice-daemon-service.sh` | `~/.claude-talk/voice-daemon-service.sh` | Service wrapper |
| `voice-daemon.service` | `~/.config/systemd/user/voice-daemon.service` | systemd unit |
| (generated) | `~/.local/bin/claude-talk` | CLI launcher script |

## CUDA Library Resolution

The NVIDIA Python packages (installed via pip alongside faster-whisper) bundle their own CUDA 12 libraries. The wrapper scripts add these to `LD_LIBRARY_PATH`:

```
$SITE_PACKAGES/nvidia/cublas/lib
$SITE_PACKAGES/nvidia/cudnn/lib
$SITE_PACKAGES/nvidia/cuda_runtime/lib
$SITE_PACKAGES/nvidia/cufft/lib       (service wrapper only)
$SITE_PACKAGES/nvidia/cusolver/lib    (service wrapper only)
$SITE_PACKAGES/nvidia/cusparse/lib    (service wrapper only)
```

This avoids requiring a system-wide CUDA toolkit installation.

## Model Download

The faster-whisper model (`large-v3` by default) is downloaded automatically on first run to `~/.cache/huggingface/`. The model is ~3GB and takes a few minutes to download. Subsequent launches load from cache.

## Platform Support

| Platform | Status | Notes |
|----------|--------|-------|
| Ubuntu/Linux + X11 | Supported | Primary target |
| Ubuntu/Linux + Wayland | Partial | xdotool limited, use xdotool type method |
| macOS | Not supported | Requires PortAudio, xdotool alternatives |
| Windows | Not supported | Requires WSL2 with GPU passthrough |
