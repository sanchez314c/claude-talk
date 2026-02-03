#!/bin/bash
# ══════════════════════════════════════════════════════════════
# Claude Talk -- macOS Source Runner
# Use this for development/testing on macOS.
# ══════════════════════════════════════════════════════════════

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== Claude Talk -- macOS Source Runner ==="

# ── Conda activation ──
eval "$($HOME/miniconda3/bin/conda shell.bash hook)" 2>/dev/null || true
conda activate base 2>/dev/null || true

# ── Ensure mic is unmuted ──
# macOS doesn't have pactl -- mic permissions handled by System Preferences

# ── CUDA ──
# macOS typically uses CPU inference (no NVIDIA GPU)
# Set CPU as default unless user overrides
export VD_DEVICE="${VD_DEVICE:-cpu}"
export VD_COMPUTE="${VD_COMPUTE:-float32}"

# ── Environment variables (customize as needed) ──
# export VD_MODEL=large-v3
# export VD_WAKE_SILENCE=2.5
# export VD_WAKE_MAX=30.0

export PYTHONUNBUFFERED=1
exec python "$SCRIPT_DIR/voice-daemon.py" "$@"
