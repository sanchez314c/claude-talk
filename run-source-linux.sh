#!/bin/bash
# ══════════════════════════════════════════════════════════════
# Claude Talk — Manual Launch Script
# Use this for development/testing. For production use install.sh.
# ══════════════════════════════════════════════════════════════

SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"

# ── Conda activation ──
eval "$($HOME/miniconda3/bin/conda shell.bash hook)" 2>/dev/null
conda activate base 2>/dev/null

# ── Ensure mic is unmuted ──
pactl set-source-mute @DEFAULT_SOURCE@ 0 2>/dev/null || true

# ── CUDA ──
export CUDA_VISIBLE_DEVICES=0
NVIDIA_LIB_BASE="$(python -c 'import site; print(site.getsitepackages()[0])' 2>/dev/null)/nvidia"
if [ -d "$NVIDIA_LIB_BASE" ]; then
    export LD_LIBRARY_PATH="${NVIDIA_LIB_BASE}/cublas/lib:${NVIDIA_LIB_BASE}/cudnn/lib:${NVIDIA_LIB_BASE}/cuda_runtime/lib:${LD_LIBRARY_PATH:-}"
fi

# ── Environment variables (customize as needed) ──
# export VD_MODEL=large-v3
# export VD_DEVICE=cuda
# export VD_COMPUTE=float16
# export VD_WAKE_SILENCE=2.5
# export VD_WAKE_MAX=30.0
# export VD_PORCUPINE_KEY="your-key-here"
# export VD_PORCUPINE_KEYWORD="$SCRIPT_DIR/okay-claude_en_linux_v4_0_0.ppn"

export PYTHONUNBUFFERED=1
exec python "$SCRIPT_DIR/voice-daemon.py" "$@"
