#!/bin/bash
# ══════════════════════════════════════════════════════════════
# Voice Daemon — systemd Service Wrapper
# Handles conda activation, DISPLAY/audio session inheritance
# ══════════════════════════════════════════════════════════════

SCRIPT_DIR="$HOME/.claude-talk"

# ── Inherit graphical session environment ──
# systemd user services need explicit DISPLAY, XAUTHORITY, DBUS for xdotool/xclip
if [ -z "$DISPLAY" ]; then
    export DISPLAY=":1"
fi

if [ -z "$XAUTHORITY" ]; then
    export XAUTHORITY="$HOME/.Xauthority"
fi

if [ -z "$DBUS_SESSION_BUS_ADDRESS" ]; then
    export DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus"
fi

if [ -z "$XDG_RUNTIME_DIR" ]; then
    export XDG_RUNTIME_DIR="/run/user/$(id -u)"
fi

# ── PipeWire/PulseAudio audio access ──
if [ -z "$PULSE_SERVER" ]; then
    export PULSE_SERVER="unix:/run/user/$(id -u)/pulse/native"
fi

# ── Conda activation ──
eval "$($HOME/miniconda3/bin/conda shell.bash hook)"
conda activate base

# ── Ensure default mic is unmuted ──
pactl set-source-mute @DEFAULT_SOURCE@ 0 2>/dev/null || true

# ── CUDA visibility + library path (nvidia pip packages bundle CUDA 12 libs) ──
export CUDA_VISIBLE_DEVICES=0
NVIDIA_LIB_BASE="$(python -c 'import site; print(site.getsitepackages()[0])')/nvidia"
export LD_LIBRARY_PATH="${NVIDIA_LIB_BASE}/cublas/lib:${NVIDIA_LIB_BASE}/cudnn/lib:${NVIDIA_LIB_BASE}/cuda_runtime/lib:${NVIDIA_LIB_BASE}/cufft/lib:${NVIDIA_LIB_BASE}/cusolver/lib:${NVIDIA_LIB_BASE}/cusparse/lib:/usr/local/cuda-11.4/lib64:${LD_LIBRARY_PATH:-}"

# ── Unbuffered Python output for journalctl ──
export PYTHONUNBUFFERED=1

# ── Launch daemon ──
exec python "$SCRIPT_DIR/voice-daemon.py" "$@"
