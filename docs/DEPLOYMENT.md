# Claude Talk -- Deployment

## Deployment Target

Claude Talk deploys locally as a systemd user service. There is no server, cloud, or container deployment.

## Installation Deployment

```bash
./install.sh
```

The installer copies runtime files to `~/.claude-talk/`, installs the systemd service, and starts it.

## Service Management

```bash
# Status
systemctl --user status voice-daemon

# Start / Stop / Restart
systemctl --user start voice-daemon
systemctl --user stop voice-daemon
systemctl --user restart voice-daemon

# Disable auto-start on login
systemctl --user disable voice-daemon

# Re-enable auto-start
systemctl --user enable voice-daemon

# View logs
tail -f /tmp/voice-daemon.log
```

## Service Lifecycle

1. User logs in to GNOME graphical session
2. systemd activates `graphical-session.target`
3. `voice-daemon.service` starts (depends on graphical-session.target)
4. The service wrapper sets up conda, CUDA, display, and audio environment
5. `voice-daemon.py` loads the Whisper model (~4s), calibrates mic, starts listening
6. On failure, systemd restarts the service after 5 seconds

## Updating

To update the daemon after code changes:

```bash
# Re-run installer (overwrites runtime files, restarts service)
./install.sh

# Or manually copy and restart
cp voice-daemon.py ~/.claude-talk/
systemctl --user restart voice-daemon
```

## Release Process

1. Make changes to `voice-daemon.py`
2. Test manually with `./run-source-linux.sh`
3. Update `CHANGELOG.md` with a new version entry
4. Commit and push
5. Users pull and re-run `./install.sh`

## Distribution

Currently distributed as a git repository. No PyPI package, no container image, no binary releases.

```bash
git clone https://github.com/sanchez314c/claude-talk
cd claude-talk
./install.sh
```
