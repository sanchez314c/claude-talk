# Claude Talk -- Quick Start

Get from zero to voice-controlled Claude Code in under 5 minutes.

## Steps

```bash
# 1. Clone
git clone https://github.com/sanchez314c/claude-talk
cd claude-talk

# 2. Install (handles everything: system deps, Python deps, service)
./install.sh

# 3. Verify it's running
systemctl --user status voice-daemon
```

## Use It

1. Open Claude Code in a terminal
2. Say **"Master Control"** (you'll hear a beep)
3. Speak your message
4. Say **"thanks"** to submit

Your words are typed into Claude Code and submitted automatically.

## Other Commands

- **"Claude stop"** -- sends Escape to cancel the current operation
- **"hang on"** / **"hold on"** -- keeps listening while you think
- **Hold Right Alt** -- push-to-talk alternative (release to transcribe)

## Check Logs

```bash
tail -f /tmp/voice-daemon.log
```

## Troubleshooting

Not hearing the beep? Check:
- Your GPU has CUDA support: `nvidia-smi`
- Your mic is working: `arecord -d 3 -f S16_LE -r 16000 /tmp/test.wav && aplay /tmp/test.wav`
- The service is running: `systemctl --user status voice-daemon`

See `docs/TROUBLESHOOTING.md` for more.
