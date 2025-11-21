# Claude Talk -- API Reference

Claude Talk is a standalone daemon with no HTTP API or IPC protocol. Interaction happens through voice commands and keyboard shortcuts.

## Voice Commands

These are detected during wake word listening mode:

| Command | Regex Pattern | Action |
|---------|---------------|--------|
| Wake phrase | `master\s*control` or `right\s*okay` | Start dictation capture, play beep |
| Cancel | `claude\s+stop` | Send Escape key via xdotool |

## Dictation Commands

These are detected during active dictation capture (after wake word):

| Command | Regex Pattern | Action |
|---------|---------------|--------|
| Stop word | `thanks?\s*you?` / `thank\s+you` (trailing) | End dictation, strip word, paste + Enter |
| Fillers | `u+h+`, `u+m+`, `hmm+`, `hang\s+on`, `hold\s+on`, `let\s+me\s+think`, `one\s+(sec\|second\|moment)` | Reset silence timer, keep listening |

## Keyboard Controls

| Key | Mode | Action |
|-----|------|--------|
| Hold Right Alt | Push-to-talk | Record while held, transcribe on release |
| Right Ctrl | Always-on toggle | Toggle VAD-based continuous listening |
| Double-tap Right Shift | Wake word toggle | Enable/disable wake word mode |
| Ctrl+C | Global | Graceful shutdown |

## VoiceDaemon Class

### Public Methods

| Method | Description |
|--------|-------------|
| `run()` | Main entry point. Loads model, inits audio, calibrates, starts wake word loop and keyboard listener |
| `load_model()` | Loads faster-whisper model into VRAM. Called once at startup |
| `init_audio()` | Initializes PyAudio, selects best microphone |
| `calibrate()` | Samples 2s of ambient noise, sets `SILENCE_THRESHOLD` |
| `init_porcupine()` | Initializes Porcupine wake word engine (or falls back to Whisper) |
| `transcribe(frames)` | Converts PCM16 frames to float32, runs faster-whisper inference. Returns text string |
| `type_text(text)` | Types text into focused window via clipboard paste or xdotool |
| `record_ptt()` | Push-to-talk recording loop |
| `vad_loop()` | Always-on VAD continuous listening loop |
| `wake_word_loop()` | Wake word listening + dictation capture loop |

### Static Methods

| Method | Description |
|--------|-------------|
| `get_rms(data)` | Calculate RMS energy of raw PCM16 audio bytes |
| `frames_to_float32(frames)` | Convert list of PCM16 byte frames to float32 numpy array |
| `play_beep()` | Play 880Hz beep via sox to indicate wake word detection |
| `strip_stop_word(text)` | Check for and remove trailing "thanks"/"thank you". Returns `(cleaned_text, found_bool)` |

## Environment Variable API

All configuration is done through environment variables. See `README.md` for the full reference table.

### Categories

- **Core**: `VD_MODEL`, `VD_DEVICE`, `VD_COMPUTE`, `VD_LANGUAGE`, `VD_TYPE_METHOD`, `VD_AUTO_SUBMIT`
- **Wake word**: `VD_WAKE_SILENCE`, `VD_WAKE_MAX`, `VD_WAKE_TIMEOUT`
- **Porcupine**: `VD_PORCUPINE_KEY`, `VD_PORCUPINE_KEYWORD`, `VD_PORCUPINE_SENSITIVITY`
- **VAD**: `VD_SILENCE_THRESHOLD`, `VD_SILENCE_DURATION`, `VD_SPEECH_MIN`, `VD_PRE_BUFFER`
