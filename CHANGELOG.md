# Claude Talk — Changelog

## v1.2.6 — 2026-03-13 18:05 @ Forensic Audit Remediation (repo-audit)

### Fixed
- voice-daemon.py — replaced 9 stale "Okay Claude" references with "Master Control" in status messages, docstrings, and UI banner
- voice-daemon.py — removed stale "right okay" wake phrase pattern (false positive risk from background speech)
- voice-daemon.py — added try/except around model.transcribe() to prevent GPU errors from crashing daemon
- voice-daemon.py — added error logging for all xdotool/xclip subprocess calls (silent failures now reported)
- voice-daemon.py — added input validation on all env var int/float casts (malformed values fall back to defaults)
- voice-daemon-service.sh — replaced 3 hardcoded /home/user paths with $HOME for portability
- voice-daemon.service — updated Documentation URL from user to sanchez314c
- install.sh — fixed stale "Okay Claude" in post-install message

### Added
- voice-daemon.py — VD_PASTE_DELAY env var for configurable paste-to-Enter delay (default: 0.2s)

## v1.2.5 — 2026-03-13 @ Repository Compliance (repo-prep)

### Added
- .editorconfig — editor configuration for consistent formatting
- .python-version — Python 3.11 version pin
- run-source-mac.sh — macOS development launch script
- run-source-windows.bat — Windows development launch script
- resources/icons/ directory with .gitkeep
- tests/ directory with .gitkeep
- legacy/ directory with .gitkeep
- archive/20260313_180146.tar.gz — timestamped backup

### Fixed
- .gitignore — added missing patterns (legacy/, ._*, coverage/, *.tmp, .cache/, Desktop.ini)
- AGENTS.md — synced with CLAUDE.md per compliance standard

## v1.2.4 — 2026-03-13 @ Documentation Standardization (Full 27-File Standard)

### Added
- AGENTS.md — AI agent interaction guide
- VERSION_MAP.md — version tracking and history
- docs/README.md — documentation index linking all 15 docs/ files
- docs/INSTALLATION.md — full installation guide with prerequisites and verification
- docs/DEVELOPMENT.md — dev environment setup, code structure, conventions
- docs/API.md — voice commands, keyboard controls, class methods, env var reference
- docs/BUILD_COMPILE.md — build system, CUDA library resolution, packaging
- docs/DEPLOYMENT.md — service management, updating, release process
- docs/FAQ.md — common questions about usage, wake word, dictation, GPU
- docs/TROUBLESHOOTING.md — service issues, audio problems, CUDA errors, debugging
- docs/TECHSTACK.md — full technology stack with versions and rationale
- docs/WORKFLOW.md — branching strategy, development cycle, versioning
- docs/QUICK_START.md — clone to running in under 5 minutes
- docs/LEARNINGS.md — development gotchas and lessons learned
- docs/PRD.md — product requirements, goals, scope, success criteria
- docs/TODO.md — known issues, planned features, technical debt

## v1.2.3 — 2026-03-07 22:45 @ Documentation Standardization

### Added
- CODE_OF_CONDUCT.md — community standards (Contributor Covenant 2.1)
- SECURITY.md — vulnerability reporting policy and security considerations
- docs/ARCHITECTURE.md — technical architecture deep dive
- .github/ISSUE_TEMPLATE/bug_report.md — structured bug report template
- .github/ISSUE_TEMPLATE/feature_request.md — structured feature request template
- .github/PULL_REQUEST_TEMPLATE.md — PR checklist template

### Fixed
- README.md — updated all stale "Okay Claude" wake word references to "Master Control" (changed in v1.2.2)
- README.md — updated file structure listing to include all documentation files
- CONTRIBUTING.md — minor wording fix in test instructions

## v1.2.2 — 2026-03-01 21:40 @ Wake Word Changed to "Master Control"

### Changed
- Wake phrase from "Okay Claude" / "Ok So" to "Master Control"
- Status message updated to reflect new wake phrase

## v1.2.1 — 2026-02-28 21:45 @ Additional Wake Word "Ok So"

### Added
- Alternate wake word "ok so" / "OK so" — triggers dictation same as "Okay Claude"

## v1.2.0 — 2026-02-28 20:05 @ Always-On Wake Word + Voice Commands + Filler Detection

### Added
- Always-on wake word — "Okay Claude" listening starts automatically on boot, no key toggle needed
- Voice command "Claude stop" — sends Escape key to cancel current Claude Code operation
- Thinking filler detection — "hang on", "hold on", "uhh", "um", "let me think", "one sec" reset silence timer
- Stop word detection during dictation capture — "thanks" detected in periodic tail check every 2s
- Background noise resilience — stop word is primary dictation terminator, silence is fallback

### Changed
- Removed Right Shift toggle — wake word mode is always active
- Dictation capture rewritten: stop word checked during recording, not just after
- Dictation status shows "say 'thanks' when done" reminder

### Removed
- `WAKE_KEY` (Right Shift) — no longer needed

## v1.1.1 — 2026-02-28 19:10 @ Wake Word Detection Fix + CUDA Service Fix

### Changed
- Wake word detection rewritten: sliding window transcription replaces RMS-based VAD
  - Sends 3s audio windows to Whisper every 2s, Silero VAD handles speech detection
  - Eliminates unreliable RMS threshold guessing with PipeWire noise floor
- Dictation capture rewritten: records all audio, uses Whisper to detect silence periods
- Submit key timing: 200ms post-paste delay for Claude Code input processing

### Fixed
- CUDA inference in systemd service (`libcublas.so.12 not found`)
  - Added `LD_LIBRARY_PATH` for nvidia pip-bundled CUDA 12 libraries in service wrapper
- Service logs to `/tmp/voice-daemon.log` for reliable debugging

## v1.1.0 — 2026-02-28 13:55 @ Wake Word Dictation Mode + Productionization

### Added
- Wake word mode — say "Okay Claude" to start dictation, "thanks" to submit
- Porcupine wake word engine support (optional, near-instant CPU-based detection)
- Whisper-based wake word fallback (zero additional deps, works out of the box)
- Audio beep feedback on wake word detection (via sox)
- Stop word detection — "thanks"/"thank you" strips from text and auto-submits
- Configurable dictation silence timeout (VD_WAKE_SILENCE, default 2.5s)
- Safety cap on max dictation duration (VD_WAKE_MAX, default 30s)
- Initial speech timeout after wake word (VD_WAKE_TIMEOUT, default 5s)
- Porcupine 480→512 frame accumulator for seamless audio pipeline integration
- Mutual exclusion between wake word mode, always-on mode, and push-to-talk
- systemd user service (voice-daemon.service) — auto-starts on login, restarts on failure
- Service wrapper script with conda, CUDA, PipeWire, DISPLAY environment setup
- Auto-unmute default mic source on service start
- install.sh — full installer (deps, service, CLI launcher)
- uninstall.sh — clean uninstaller (service, CLI launcher, optional pip packages)

### Fixed
- Mic selection validates 16kHz support before choosing a device
- open_stream() falls back to system default if selected device rejects 16kHz
- PipeWire device prioritized over raw ALSA devices (resampling support)
- PYTHONUNBUFFERED=1 in service for real-time logs

## v1.0.0 — 2026-02-27 @ Initial Release

### Added
- Push-to-talk mode (Hold Right Alt) — record while held, transcribe on release
- Always-on mode (Tap Right Ctrl) — VAD-based continuous speech detection and transcription
- Auto-calibration of ambient noise threshold on startup
- Clipboard paste method (default) for fast, reliable text insertion via xdotool
- Direct keystroke simulation method as alternative (VD_TYPE_METHOD=xdotool)
- Optional auto-submit (VD_AUTO_SUBMIT=1) to press Enter after typing
- Pre-speech audio buffer (0.5s) to avoid clipping start of speech in always-on mode
- faster-whisper large-v3 on CUDA with Silero VAD filter
- Environment variable configuration for all tunable parameters
- Graceful shutdown on Ctrl+C / SIGTERM
