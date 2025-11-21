# Claude Talk -- TODO

## Known Issues

- **Wayland support is limited.** xdotool doesn't fully work on native Wayland. Clipboard paste via XWayland works, but direct keystroke simulation may fail.
- **install.sh shows "Okay Claude" in post-install message** instead of "Master Control" (stale text in the installer echo block).
- **Hardcoded paths in voice-daemon-service.sh.** The SCRIPT_DIR and XAUTHORITY paths reference `/home/user/` rather than using `$HOME`.
- **No graceful handling of GPU being unavailable at runtime.** If CUDA becomes unavailable after model load (e.g., GPU reset), the daemon crashes.

## Planned Features

- **Wayland-native input** -- replace xdotool with wtype or ydotool for native Wayland support
- **Configurable wake phrase** -- allow changing the wake word via environment variable instead of editing regex
- **Audio feedback for dictation end** -- play a different tone when dictation completes (currently only beeps on wake word detection)
- **Multi-language wake words** -- support wake phrases in languages other than English

## Technical Debt

- **Stop word pattern is hardcoded.** Making "thanks" configurable via env var would be useful for non-English users.
- **The 200ms paste delay is hardcoded.** Different systems may need different timing. Should be an env var.
- **No health check endpoint.** The service relies on systemd's restart-on-failure. A periodic self-check (mic still working, model still loaded) would be more robust.
- **Log rotation.** `/tmp/voice-daemon.log` grows indefinitely. Should rotate or truncate periodically.

## Nice-to-Haves

- **Visual indicator** -- tray icon or desktop notification showing listening/dictating/idle state
- **Dictation history** -- log of all transcribed text for review
- **Hotword customization UI** -- simple GUI for changing wake word and settings
- **Automated tests** -- mock audio input for testing transcription pipeline without hardware
