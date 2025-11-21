# Claude Talk -- FAQ

## General

**What is Claude Talk?**
A voice-to-text daemon for Claude Code. Say "Master Control" to start dictation, speak your message, say "thanks" to submit. It types your words directly into the terminal.

**Does it send my audio to the cloud?**
No. All speech recognition runs locally using faster-whisper on your GPU. No audio leaves your machine.

**Do I need a paid API key?**
No. The Whisper model runs locally. The optional Porcupine wake word engine has a free tier. Claude Talk itself is free and open source.

**What GPU do I need?**
Any NVIDIA GPU with CUDA support. The default `large-v3` model needs ~3GB VRAM. You can use smaller models (`VD_MODEL=small` or `VD_MODEL=base`) for less capable GPUs, or set `VD_DEVICE=cpu` for no-GPU operation (slower).

## Wake Word

**Why "Master Control" instead of "Hey Claude" or "Okay Claude"?**
The wake phrase was changed in v1.2.2. "Master Control" was chosen as a distinctive phrase less likely to trigger from background conversation.

**How fast is wake word detection?**
With Porcupine: near-instant (CPU-based, sub-100ms). With Whisper fallback: up to 2 seconds (transcribes a 3-second window every 2 seconds).

**Can I change the wake word?**
With Porcupine: yes, create a custom keyword at console.picovoice.ai. With Whisper fallback: edit the `WAKE_PHRASE_PATTERN` regex in `voice-daemon.py`.

## Dictation

**How do I end dictation?**
Say "thanks" or "thank you". The word is stripped from the text before submission. Alternatively, just stop talking for 2.5 seconds.

**What if I need to think mid-sentence?**
Say filler words like "hang on", "hold on", "uhh", "um", or "let me think". These reset the silence timer so dictation keeps going.

**What's the maximum dictation length?**
30 seconds by default (configurable via `VD_WAKE_MAX`).

**Does "thanks" always end dictation?**
Yes. The daemon checks for the stop word every 2 seconds during dictation. It's the primary terminator. If you actually need the word "thanks" in your dictation, you'll need to edit the `STOP_WORD_PATTERN` regex.

## Input & Output

**How does it type into the terminal?**
By default: copies text to clipboard via `xclip`, then simulates Ctrl+Shift+V to paste. After pasting, it sends Enter to submit.

**Does it work with Wayland?**
Partially. xdotool has limited Wayland support. The clipboard paste method works under XWayland. For pure Wayland, you may need alternative input simulation tools.

**Does it work with applications other than Claude Code?**
It types into whatever window is focused. But the auto-submit (Enter key after paste) is designed for Claude Code's input field. Other apps may behave differently.

## Service

**Does it start automatically?**
Yes, after running `./install.sh`. The systemd user service starts on graphical login.

**Where are the logs?**
`/tmp/voice-daemon.log`. View live with `tail -f /tmp/voice-daemon.log`.

**How much VRAM does it use?**
The large-v3 model uses ~3GB VRAM once loaded. It stays resident for the life of the process.

**Can I run it alongside other CUDA applications?**
Yes, as long as total VRAM usage fits. The model loads once and stays in memory.
