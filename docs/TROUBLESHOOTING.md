# Claude Talk -- Troubleshooting

## Service Issues

### Service won't start after reboot

The service requires `graphical-session.target`. It starts after you log in to GNOME, not at boot time.

```bash
# Check status
systemctl --user status voice-daemon

# Check logs
tail -50 /tmp/voice-daemon.log

# Force restart
systemctl --user restart voice-daemon
```

### Service starts but crashes immediately

Check for missing CUDA libraries:

```bash
tail -20 /tmp/voice-daemon.log
# Look for: "libcublas.so.12 not found" or similar
```

The service wrapper (`voice-daemon-service.sh`) sets `LD_LIBRARY_PATH` for pip-bundled NVIDIA libraries. If you installed CUDA differently, you may need to edit the wrapper.

### Service hangs during model loading

The large-v3 model takes ~4 seconds to load into VRAM. If it takes longer, check GPU memory:

```bash
nvidia-smi
```

If VRAM is full, use a smaller model: `export VD_MODEL=small`

## Audio Issues

### No audio input detected

1. Check your mic is set as default:
   ```bash
   pactl list sources short
   ```
2. The daemon auto-detects Blue Yeti / USB Audio. Other mics use the system default.
3. Verify mic works:
   ```bash
   arecord -d 3 -f S16_LE -r 16000 /tmp/test.wav && aplay /tmp/test.wav
   ```

### Mic works in apps but not in the daemon

The systemd service may not have PulseAudio/PipeWire access. Check:

```bash
# Is PulseAudio/PipeWire running?
pactl info

# Check the service wrapper has correct PULSE_SERVER
grep PULSE_SERVER ~/.claude-talk/voice-daemon-service.sh
```

### Calibration threshold too high/low

The daemon calibrates on startup. If your environment is noisy during startup, the threshold may be wrong.

```bash
# Override manually
export VD_SILENCE_THRESHOLD=300
./run-source-linux.sh
```

Valid range: 150 (very sensitive) to 400 (requires louder speech).

## Wake Word Issues

### Wake word not detecting

- Speak clearly at normal volume
- The Whisper fallback transcribes every 2 seconds, so detection can take up to 2s
- Check logs for `[DBG] Wake heard:` messages to see what Whisper is hearing
- For Porcupine: verify `.ppn` file path and AccessKey are set correctly

### Wake word triggers on TV/background audio

The Whisper-based detector processes all audio. If background speech matches "Master Control", it will trigger. Options:
- Switch to Porcupine (more targeted detection)
- Lower the mic gain
- Use push-to-talk mode instead (Right Alt)

### "Claude stop" not sending Escape

This command is only detected during wake word listening, not during active dictation. If you're mid-dictation, say "thanks" first to end dictation, then "Claude stop".

## Text Output Issues

### xdotool paste not working

On **Wayland**: xdotool has limited support. Options:
- Use `VD_TYPE_METHOD=xdotool` for direct keystroke simulation
- Switch to an X11 session
- Use XWayland (GNOME default for most apps)

```bash
# Verify xclip and xdotool are installed
which xclip xdotool
sudo apt install xdotool xclip
```

### Text appears in wrong window

The daemon types into whatever window is focused when transcription completes. If you switch windows during dictation, the text goes to the new window. Keep Claude Code focused while dictating.

### Double-pasted text or missing text

The daemon waits 200ms between clipboard paste and Enter keypress. If your system is slow, this may not be enough. The delay is hardcoded in `voice-daemon.py` at line 511 (`time.sleep(0.2)`).

## CUDA Issues

### CUDA out of memory

```bash
# Check current VRAM usage
nvidia-smi

# Use a smaller model
export VD_MODEL=small   # ~1GB VRAM
export VD_MODEL=base    # ~500MB VRAM

# Use int8 quantization
export VD_COMPUTE=int8

# Use CPU (slow but no GPU needed)
export VD_DEVICE=cpu
```

### libcublas.so.12 not found

The pip-installed NVIDIA packages bundle CUDA libraries. The wrapper scripts add them to `LD_LIBRARY_PATH`. If you see this error:

```bash
# Check if nvidia packages are installed
python -c "import nvidia.cublas; print(nvidia.cublas.__path__)"

# Verify the library path
ls $(python -c 'import site; print(site.getsitepackages()[0])')/nvidia/cublas/lib/
```

## Debugging

### Enable verbose logging

The daemon already logs all operations via `self._status()`. Watch live:

```bash
tail -f /tmp/voice-daemon.log
```

Key tags to watch:
- `[WKE]` -- wake word detection events
- `[STT]` -- transcription events
- `[OUT]` -- text output events
- `[DBG]` -- debug/diagnostic events
- `[ERR]` -- errors
- `[MIC]` -- microphone selection
