#!/bin/bash
# ══════════════════════════════════════════════════════════════
# Claude Talk — Installer
# Installs deps, copies runtime to ~/.claude-talk/, sets up
# systemd user service, and creates CLI launcher
# ══════════════════════════════════════════════════════════════

set -e

SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
INSTALL_DIR="$HOME/.claude-talk"
SERVICE_NAME="voice-daemon"
SERVICE_FILE="$HOME/.config/systemd/user/${SERVICE_NAME}.service"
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
fail()  { echo -e "  ${RED}[FAIL]${NC} $1"; exit 1; }

echo
echo "  ╔══════════════════════════════════════════════╗"
echo "  ║     CLAUDE TALK — Installer                  ║"
echo "  ╚══════════════════════════════════════════════╝"
echo

# ── System packages ──
info "Checking system packages..."
PKGS_NEEDED=()
for pkg in xdotool xclip sox libportaudio2 portaudio19-dev; do
    if ! dpkg -s "$pkg" &>/dev/null; then
        PKGS_NEEDED+=("$pkg")
    fi
done

if [ ${#PKGS_NEEDED[@]} -gt 0 ]; then
    info "Installing: ${PKGS_NEEDED[*]}"
    sudo apt-get install -y "${PKGS_NEEDED[@]}" || warn "Some packages may require manual installation"
    ok "System packages installed"
else
    ok "System packages already installed"
fi

# ── Conda activation ──
info "Activating conda..."
eval "$($HOME/miniconda3/bin/conda shell.bash hook)" 2>/dev/null || true
conda activate base 2>/dev/null || true

# ── Python packages ──
info "Checking Python packages..."
PIP_PKGS=()
python -c "import faster_whisper" 2>/dev/null || PIP_PKGS+=("faster-whisper")
python -c "import pyaudio" 2>/dev/null || PIP_PKGS+=("pyaudio")
python -c "import pynput" 2>/dev/null || PIP_PKGS+=("pynput")

if [ ${#PIP_PKGS[@]} -gt 0 ]; then
    info "Installing: ${PIP_PKGS[*]}"
    pip install "${PIP_PKGS[@]}"
    ok "Python packages installed"
else
    ok "Python packages already installed"
fi

# Optional: pvporcupine
if ! python -c "import pvporcupine" 2>/dev/null; then
    info "pvporcupine not installed (optional — Whisper fallback will be used)"
    info "To install: pip install pvporcupine"
fi

# ── Copy runtime files to ~/.claude-talk/ ──
info "Installing runtime files to $INSTALL_DIR..."
mkdir -p "$INSTALL_DIR"
cp "$SCRIPT_DIR/voice-daemon.py" "$INSTALL_DIR/"
cp "$SCRIPT_DIR/voice-daemon-service.sh" "$INSTALL_DIR/"
chmod +x "$INSTALL_DIR/voice-daemon-service.sh"
ok "Runtime files installed"

# ── systemd user service ──
info "Installing systemd service..."
mkdir -p "$HOME/.config/systemd/user"
cp "$SCRIPT_DIR/voice-daemon.service" "$SERVICE_FILE"
systemctl --user daemon-reload
systemctl --user enable "$SERVICE_NAME"
ok "Service installed and enabled"

# ── CLI launcher ──
info "Creating CLI launcher..."
mkdir -p "$HOME/.local/bin"
cat > "$CLI_LAUNCHER" << 'LAUNCHER'
#!/bin/bash
# Claude Talk — CLI launcher
exec "$HOME/.claude-talk/voice-daemon-service.sh" "$@"
LAUNCHER
chmod +x "$CLI_LAUNCHER"
ok "CLI launcher: claude-talk"

# ── Start the service ──
info "Starting Claude Talk service..."
rm -f /tmp/voice-daemon.log
systemctl --user restart "$SERVICE_NAME"
sleep 3

if systemctl --user is-active --quiet "$SERVICE_NAME"; then
    ok "Service is running"
else
    warn "Service may still be starting (model loading takes ~4s)"
fi

echo
echo "  ┌───────────────────────────────────────────────────────┐"
echo "  │              Installation Complete                     │"
echo "  ├───────────────────────────────────────────────────────┤"
echo "  │                                                       │"
echo "  │  Say 'Master Control' to start dictation              │"
echo "  │  Say 'thanks' to submit your message                 │"
echo "  │  Say 'Claude stop' to send Escape                    │"
echo "  │                                                       │"
echo "  │  Logs:    tail -f /tmp/voice-daemon.log              │"
echo "  │  Status:  systemctl --user status voice-daemon       │"
echo "  │  Restart: systemctl --user restart voice-daemon      │"
echo "  │                                                       │"
echo "  └───────────────────────────────────────────────────────┘"
echo
echo "  END OF LINE."
echo
