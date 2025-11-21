# Claude Talk -- Learnings

Gotchas, surprises, and lessons learned during development.

## Wake Word Detection

**RMS-based VAD doesn't work for wake word detection on PipeWire.** PipeWire's noise floor is near-zero even with ambient room noise, making RMS thresholds unreliable. The fix was switching to Whisper's built-in Silero VAD, which handles speech detection internally. The daemon now sends 3-second audio windows directly to Whisper every 2 seconds, bypassing RMS entirely for wake word mode (v1.1.1).

**The sliding window approach introduces up to 2 seconds of latency** for wake word detection. This is acceptable for hands-free operation. For lower latency, Porcupine provides near-instant detection.

## CUDA in systemd Services

**systemd user services don't see pip-installed CUDA libraries.** The NVIDIA Python packages bundle their own CUDA 12 libraries (cublas, cudnn, cuda_runtime). These aren't on the system `LD_LIBRARY_PATH`. The service wrapper must explicitly add them. Without this, you get `libcublas.so.12 not found` at runtime (v1.1.1).

## Dictation Stop Word

**Checking for "thanks" after recording the full dictation doesn't work with background noise.** With TV or music playing, silence never comes, so the dictation never ends. The fix was checking for the stop word every 2 seconds during recording using a periodic tail transcription check (v1.2.0).

**Filler words need explicit handling.** Without filler detection, saying "uhh" or "hang on" while thinking triggers the silence timeout. The daemon now recognizes common filler patterns and resets the silence timer (v1.2.0).

## Microphone Selection

**Not all audio devices support 16kHz sampling.** Raw ALSA devices (like built-in laptop mics) may only support 44.1kHz or 48kHz. PipeWire virtual devices handle resampling automatically. The daemon validates 16kHz support before selecting a device and falls back gracefully (v1.1.0).

**The Blue Yeti is identified by "blue" or "raspberry" in the device name.** PyAudio reports it differently depending on the audio server (ALSA vs PipeWire).

## Text Input

**A 200ms delay is needed between clipboard paste and Enter key.** Claude Code's input field needs time to process clipboard content before submission. Without the delay, the Enter key fires before the text appears (v1.1.1).

**Ctrl+Shift+V is the correct paste shortcut for terminal emulators.** Regular Ctrl+V doesn't work in most Linux terminals.

## Single-File Design

**Keeping everything in one file was the right call.** The daemon is ~846 lines. Module splitting would add import complexity, make debugging harder, and provide no real benefit. The `# ──────` section headers provide enough organization.
