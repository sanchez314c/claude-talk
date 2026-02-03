#!/bin/bash
# ══════════════════════════════════════════════════════════════
# Claude Talk — Uninstaller
# Stops service, removes systemd unit, CLI launcher, and
# runtime files from ~/.claude-talk/
# ══════════════════════════════════════════════════════════════

set -e

SERVICE_NAME="voice-daemon"
SERVICE_FILE="$HOME/.config/systemd/user/${SERVICE_NAME}.service"
INSTALL_DIR="$HOME/.claude-talk"
CLI_LAUNCHER="$HOME/.local/bin/claude-talk"

# ── Colors ──
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

info()  { echo -e "  ${CYAN}[INFO]${NC} $1"; }
ok()    { echo -e "  ${GREEN}[  OK]${NC} $1"; }
warn()  { echo -e "  ${YELLOW}[WARN]${NC} $1"; }

echo
echo "  ╔══════════════════════════════════════════════╗"
echo "  ║     CLAUDE TALK — Uninstaller                ║"
echo "  ╚══════════════════════════════════════════════╝"
echo

# ── Stop the service ──
info "Stopping voice-daemon service..."
if systemctl --user is-active --quiet "$SERVICE_NAME" 2>/dev/null; then
    systemctl --user stop "$SERVICE_NAME"
    ok "Service stopped"
else
    ok "Service was not running"
fi

# ── Disable the service ──
info "Disabling voice-daemon service..."
if systemctl --user is-enabled --quiet "$SERVICE_NAME" 2>/dev/null; then
    systemctl --user disable "$SERVICE_NAME"
    ok "Service disabled"
else
    ok "Service was not enabled"
fi

# ── Remove service file ──
if [ -f "$SERVICE_FILE" ]; then
    rm "$SERVICE_FILE"
    systemctl --user daemon-reload
    ok "Service file removed"
else
    ok "Service file already removed"
fi

# ── Remove runtime files ──
if [ -d "$INSTALL_DIR" ]; then
    rm -rf "$INSTALL_DIR"
    ok "Runtime directory removed ($INSTALL_DIR)"
else
    ok "Runtime directory already removed"
fi

# ── Remove CLI launcher ──
if [ -f "$CLI_LAUNCHER" ]; then
    rm "$CLI_LAUNCHER"
    ok "CLI launcher removed"
else
    ok "CLI launcher already removed"
fi

# ── Remove log file ──
if [ -f /tmp/voice-daemon.log ]; then
    rm -f /tmp/voice-daemon.log
    ok "Log file removed"
fi

# ── Optional: remove pip packages ──
echo
read -p "  Remove Python packages (faster-whisper, pvporcupine, pyaudio, pynput)? [y/N] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    info "Removing Python packages..."
    pip uninstall -y faster-whisper pvporcupine pyaudio pynput 2>/dev/null || true
    ok "Python packages removed"
else
    info "Keeping Python packages"
fi

echo
echo "  ┌───────────────────────────────────────────────────────┐"
echo "  │              Uninstall Complete                       │"
echo "  ├───────────────────────────────────────────────────────┤"
echo "  │                                                       │"
echo "  │  Removed:                                             │"
echo "  │    - systemd service (voice-daemon.service)           │"
echo "  │    - Runtime files (~/.claude-talk/)                  │"
echo "  │    - CLI launcher (~/.local/bin/claude-talk)          │"
echo "  │    - Log file (/tmp/voice-daemon.log)                │"
echo "  │                                                       │"
echo "  │  Kept:                                                │"
echo "  │    - Source repo (this directory)                     │"
echo "  │    - Whisper model cache (~/.cache/huggingface/)     │"
echo "  │                                                       │"
echo "  └───────────────────────────────────────────────────────┘"
echo
echo "  END OF LINE."
echo
