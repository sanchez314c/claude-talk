# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.2.x   | Yes       |
| < 1.2   | No        |

## Reporting a Vulnerability

If you discover a security vulnerability in Claude Talk, please report it responsibly.

**Do not open a public issue for security vulnerabilities.**

Instead, please report them by emailing the project maintainer directly or by opening a private security advisory on GitHub.

### What to include

- A description of the vulnerability
- Steps to reproduce the issue
- The potential impact
- Any suggested fixes (if you have them)

### What to expect

- Acknowledgment within 48 hours
- A fix or mitigation plan within 7 days for confirmed vulnerabilities
- Credit in the changelog (unless you prefer to remain anonymous)

## Security Considerations

Claude Talk interacts with several system-level components. Here are the known security boundaries:

### Clipboard Access
The daemon uses `xclip` to paste transcribed text. This means transcribed audio temporarily passes through the system clipboard. The clipboard is overwritten on each paste operation.

### xdotool / Input Simulation
The daemon simulates keyboard input via `xdotool`. This requires X11 access (or XWayland). The daemon only types text that was explicitly captured via wake word activation.

### Audio Recording
The daemon continuously listens to the microphone for wake word detection. Audio is processed locally using faster-whisper. No audio data is sent to any external service (unless using a cloud-based Whisper endpoint, which is not the default).

### Porcupine (Optional)
If Porcupine is enabled, the AccessKey is stored as an environment variable. Keep it out of version control. The `.ppn` keyword files are excluded via `.gitignore`.

### systemd Service
The daemon runs as a user-level systemd service (not root). It inherits the user's graphical session environment for clipboard and display access.
