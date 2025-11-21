# Claude Talk -- Product Requirements Document

## What This Is

Claude Talk is a hands-free voice-to-text daemon for Claude Code. It runs in the background, listens for a wake word, captures spoken commands, and types them directly into the active Claude Code session.

## Why It Exists

Typing long prompts to Claude Code is slow and breaks flow. Voice input lets you think out loud and dictate naturally. The daemon runs as a persistent system service so it's always available without manual startup.

## Target Users

- Developers using Claude Code as their primary coding assistant
- Users with NVIDIA GPUs who want local, private speech recognition
- Linux desktop users (Ubuntu/GNOME)

## Core Features

| Feature | Priority | Status |
|---------|----------|--------|
| Wake word activation ("Master Control") | P0 | Done |
| Dictation capture with stop word ("thanks") | P0 | Done |
| Auto-submit via Enter key | P0 | Done |
| Local Whisper inference (no cloud) | P0 | Done |
| systemd service (auto-start on login) | P0 | Done |
| Voice cancel command ("Claude stop") | P1 | Done |
| Filler word detection (keep-alive) | P1 | Done |
| Push-to-talk fallback (Right Alt) | P1 | Done |
| Auto-calibration of noise threshold | P1 | Done |
| Porcupine wake word engine (optional) | P2 | Done |
| Always-on VAD mode (Right Ctrl) | P2 | Done |

## Non-Goals

- **Not a general dictation tool.** It's designed for Claude Code's input workflow (paste + Enter).
- **Not cross-platform.** Linux only. macOS and Windows are not supported.
- **Not a cloud service.** All processing is local. No audio leaves the machine.
- **Not a multi-language tool.** English is the primary target. Other languages work via `VD_LANGUAGE` but are untested.
- **Not a real-time transcription display.** Text appears only after dictation ends, not during speech.

## Success Criteria

- Wake word detection works reliably in a quiet room
- Stop word terminates dictation even with background noise (TV/music)
- Transcription accuracy is high enough that Claude Code understands the intent
- Service starts automatically on login without user intervention
- VRAM footprint is stable (no memory leaks over hours of operation)
- Latency from "thanks" to text appearing is under 3 seconds
