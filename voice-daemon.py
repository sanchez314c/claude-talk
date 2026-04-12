#!/usr/bin/env python3
"""
Claude Talk — Voice-to-Text for Claude Code
Master Control Build — Feb 28, 2026

Say "Master Control" → dictate your message → say "thanks" to submit.
Filler words (uhh, hang on, hold on) keep dictation alive while you think.

Engine: faster-whisper large-v3 on CUDA (RTX 3090)
"""

import os
import sys
import re
import signal
import threading
import subprocess
import time
import struct
import numpy as np
from collections import deque

import pyaudio
from pynput import keyboard
from faster_whisper import WhisperModel

try:
    import pvporcupine
    PORCUPINE_AVAILABLE = True
except ImportError:
    PORCUPINE_AVAILABLE = False


# ══════════════════════════════════════════════════════════════
# CONFIGURATION
# ══════════════════════════════════════════════════════════════

MODEL_SIZE = os.environ.get("VD_MODEL", "large-v3")
DEVICE = os.environ.get("VD_DEVICE", "cuda")
COMPUTE_TYPE = os.environ.get("VD_COMPUTE", "float16")
LANGUAGE = os.environ.get("VD_LANGUAGE", "en")

SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_DURATION_MS = 30          # ms per audio chunk
CHUNK_SIZE = int(SAMPLE_RATE * CHUNK_DURATION_MS / 1000)  # frames per chunk
FORMAT = pyaudio.paInt16

# VAD settings for always-on mode
def _safe_int(key, default):
    try: return int(os.environ.get(key, str(default)))
    except ValueError: return default

def _safe_float(key, default):
    try: return float(os.environ.get(key, str(default)))
    except ValueError: return default

SILENCE_THRESHOLD = _safe_int("VD_SILENCE_THRESHOLD", 400)
SILENCE_DURATION = _safe_float("VD_SILENCE_DURATION", 1.5)       # seconds of silence to end segment
SPEECH_MIN_DURATION = _safe_float("VD_SPEECH_MIN", 0.3)           # minimum speech duration to transcribe
PRE_SPEECH_BUFFER = _safe_float("VD_PRE_BUFFER", 0.5)             # seconds of pre-speech audio to keep

# Keys
PTT_KEY = keyboard.Key.alt_r       # Right Alt = push-to-talk
TOGGLE_KEY = keyboard.Key.ctrl_r   # Right Ctrl = toggle always-on

# Typing method: "xdotool" (keystroke simulation) or "clipboard" (paste via clipboard)
TYPE_METHOD = os.environ.get("VD_TYPE_METHOD", "clipboard")

# Auto-submit: whether to press Enter after typing (default: no — user reviews first)
AUTO_SUBMIT = os.environ.get("VD_AUTO_SUBMIT", "0") == "1"

# Paste delay: time between clipboard paste and Enter key (seconds)
PASTE_DELAY = _safe_float("VD_PASTE_DELAY", 0.2)

# Wake word mode settings
WAKE_SILENCE_DURATION = _safe_float("VD_WAKE_SILENCE", 2.5)    # seconds of silence to end dictation
WAKE_MAX_DURATION = _safe_float("VD_WAKE_MAX", 30.0)            # max dictation recording (safety cap)
WAKE_INITIAL_TIMEOUT = _safe_float("VD_WAKE_TIMEOUT", 5.0)     # seconds to start speaking after wake
WAKE_BEEP_FREQ = 880           # Hz for audio feedback beep
WAKE_BEEP_DURATION = 0.15      # seconds for beep

# Porcupine wake word engine (optional — falls back to Whisper-based detection)
PORCUPINE_ACCESS_KEY = os.environ.get("VD_PORCUPINE_KEY", "")
PORCUPINE_KEYWORD_PATH = os.environ.get(
    "VD_PORCUPINE_KEYWORD",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "okay-claude_en_linux_v4_0_0.ppn")
)
PORCUPINE_SENSITIVITY = _safe_float("VD_PORCUPINE_SENSITIVITY", 0.6)

# Stop word pattern — matches "thanks", "thank you", trailing punctuation
STOP_WORD_PATTERN = re.compile(r'[,.\s]*(thanks?(\s+you)?|thank\s+you)[.!,\s]*$', re.IGNORECASE)

# Wake phrase pattern — matches "master control" (all Whisper variants)
WAKE_PHRASE_PATTERN = re.compile(r'master\s*[,.\s]*\s*control', re.IGNORECASE)

# Voice command pattern — "claude stop" sends Escape to cancel current operation
STOP_CMD_PATTERN = re.compile(r'claude\s+stop', re.IGNORECASE)

# Thinking filler pattern — user is pausing to gather thoughts, keep listening
FILLER_PATTERN = re.compile(
    r'^[\s.,]*(u+h+|u+m+|hmm+|hang\s+on|hold\s+on|let\s+me\s+think|one\s+(sec|second|moment))[\s.,]*$',
    re.IGNORECASE
)


# ══════════════════════════════════════════════════════════════
# VOICE DAEMON
# ══════════════════════════════════════════════════════════════

class VoiceDaemon:
    def __init__(self):
        self.model = None
        self.audio = None
        self.stream = None
        self.mic_index = None

        # State
        self.ptt_active = False
        self.always_on = False
        self.lock = threading.Lock()

        # Always-on VAD thread
        self.vad_thread = None
        self.vad_stop_event = threading.Event()

        # Wake word mode
        self.wake_mode = False
        self.wake_thread = None
        self.wake_stop_event = threading.Event()
        self.porcupine = None
        self.wake_engine = None  # "porcupine" or "whisper"

        # Double-tap Right Shift detection
        self.last_rshift_time = 0.0
        self.double_tap_window = 0.4  # seconds — two taps within this window = toggle

        # Shutdown
        self.shutdown_event = threading.Event()

    # ──────────────────────────────────────────────────────────
    # MODEL
    # ──────────────────────────────────────────────────────────

    def load_model(self):
        print(f"  Loading faster-whisper {MODEL_SIZE} on {DEVICE} ({COMPUTE_TYPE})...")
        t0 = time.time()
        self.model = WhisperModel(
            MODEL_SIZE,
            device=DEVICE,
            compute_type=COMPUTE_TYPE,
        )
        elapsed = time.time() - t0
        print(f"  Model loaded in {elapsed:.1f}s — resident in VRAM")

    # ──────────────────────────────────────────────────────────
    # AUDIO
    # ──────────────────────────────────────────────────────────

    def init_audio(self):
        self.audio = pyaudio.PyAudio()

        # Strategy: find a mic that supports 16kHz, preferring Blue Yeti / Raspberry
        # PipeWire virtual devices support resampling; raw ALSA devices often don't
        candidates = []
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            name = info.get("name", "").lower()
            if info.get("maxInputChannels", 0) > 0:
                # Check if device supports 16kHz
                try:
                    self.audio.is_format_supported(
                        SAMPLE_RATE, input_device=i,
                        input_channels=CHANNELS, input_format=FORMAT,
                    )
                    supports_16k = True
                except ValueError:
                    supports_16k = False

                is_yeti = any(kw in name for kw in ["blue", "raspberry", "yeti"])
                is_pipewire = "pipewire" in name
                is_default = name == "default"

                candidates.append({
                    "index": i, "name": info["name"],
                    "supports_16k": supports_16k,
                    "is_yeti": is_yeti, "is_pipewire": is_pipewire,
                    "is_default": is_default,
                })

        # Priority: Yeti that supports 16k > PipeWire > default > any 16k device
        for label, test_fn in [
            ("Blue Yeti (16kHz)", lambda c: c["is_yeti"] and c["supports_16k"]),
            ("PipeWire", lambda c: c["is_pipewire"] and c["supports_16k"]),
            ("default", lambda c: c["is_default"] and c["supports_16k"]),
            ("fallback (16kHz)", lambda c: c["supports_16k"]),
        ]:
            for c in candidates:
                if test_fn(c):
                    self.mic_index = c["index"]
                    print("  Mic: " + c["name"] + " (index " + str(c["index"]) + ", " + label + ")")
                    return

        # Last resort: system default without 16kHz verification
        self.mic_index = None
        try:
            default = self.audio.get_default_input_device_info()
            print("  Mic: " + default["name"] + " (default — 16kHz support unverified)")
        except Exception:
            print("  Mic: system default")

    def open_stream(self):
        kwargs = {
            "format": FORMAT,
            "channels": CHANNELS,
            "rate": SAMPLE_RATE,
            "input": True,
            "frames_per_buffer": CHUNK_SIZE,
        }
        if self.mic_index is not None:
            kwargs["input_device_index"] = self.mic_index
        try:
            self.stream = self.audio.open(**kwargs)
        except OSError:
            # ALSA device may not support 16kHz directly — fall back to PipeWire default
            if self.mic_index is not None:
                self._status("MIC", "Device index " + str(self.mic_index) +
                             " failed at 16kHz — falling back to system default")
                kwargs.pop("input_device_index", None)
                self.mic_index = None
                self.stream = self.audio.open(**kwargs)
            else:
                raise

    def close_stream(self):
        if self.stream:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except Exception:
                pass
            self.stream = None

    # ──────────────────────────────────────────────────────────
    # AUDIO UTILS
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def get_rms(data):
        """Calculate RMS energy of raw PCM16 audio bytes."""
        audio = np.frombuffer(data, dtype=np.int16)
        if len(audio) == 0:
            return 0
        return np.sqrt(np.mean(audio.astype(np.float64) ** 2))

    @staticmethod
    def frames_to_float32(frames):
        """Convert list of raw PCM16 byte frames to float32 numpy array."""
        audio = np.frombuffer(b"".join(frames), dtype=np.int16)
        return audio.astype(np.float32) / 32768.0

    # ──────────────────────────────────────────────────────────
    # TRANSCRIPTION
    # ──────────────────────────────────────────────────────────

    def transcribe(self, frames):
        """Transcribe audio frames using faster-whisper."""
        if not frames:
            return ""

        audio_float = self.frames_to_float32(frames)

        # Skip if too short
        duration = len(audio_float) / SAMPLE_RATE
        if duration < SPEECH_MIN_DURATION:
            return ""

        try:
            segments, info = self.model.transcribe(
                audio_float,
                beam_size=5,
                language=LANGUAGE,
                vad_filter=True,
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                    speech_pad_ms=200,
                ),
            )
            text = " ".join(seg.text.strip() for seg in segments).strip()
            return text
        except Exception as e:
            self._status("ERR", "Transcription failed: " + str(e))
            return ""

    # ──────────────────────────────────────────────────────────
    # TEXT OUTPUT
    # ──────────────────────────────────────────────────────────

    def type_text(self, text):
        """Type transcribed text into the focused window."""
        if not text:
            return

        if TYPE_METHOD == "clipboard":
            # Copy to clipboard, then paste — faster and handles special chars
            proc = subprocess.Popen(
                ["xclip", "-selection", "clipboard"],
                stdin=subprocess.PIPE,
            )
            proc.communicate(text.encode("utf-8"))
            if proc.returncode != 0:
                self._status("ERR", "xclip failed (returncode " + str(proc.returncode) + ")")
                return
            time.sleep(0.05)
            # Ctrl+Shift+V for terminal emulators
            result = subprocess.run(
                ["xdotool", "key", "--clearmodifiers", "ctrl+shift+v"],
                check=False,
            )
            if result.returncode != 0:
                self._status("ERR", "xdotool paste failed (returncode " + str(result.returncode) + ")")
        else:
            # Direct keystroke simulation
            result = subprocess.run(
                ["xdotool", "type", "--clearmodifiers", "--delay", "0", text],
                check=False,
            )
            if result.returncode != 0:
                self._status("ERR", "xdotool type failed (returncode " + str(result.returncode) + ")")

        if AUTO_SUBMIT:
            time.sleep(0.05)
            subprocess.run(
                ["xdotool", "key", "--clearmodifiers", "ctrl+Return"],
                check=False,
            )

    # ──────────────────────────────────────────────────────────
    # PUSH-TO-TALK (Right Alt)
    # ──────────────────────────────────────────────────────────

    def record_ptt(self):
        """Record while Right Alt is held, transcribe on release."""
        frames = []
        self.open_stream()
        self._status("REC", "Recording... (release Right Alt to transcribe)")

        while self.ptt_active and not self.shutdown_event.is_set():
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                frames.append(data)
            except Exception:
                break

        self.close_stream()

        duration = len(frames) * CHUNK_DURATION_MS / 1000
        self._status("STT", f"Transcribing {duration:.1f}s of audio...")

        t0 = time.time()
        text = self.transcribe(frames)
        elapsed = time.time() - t0

        if text:
            self._status("OUT", f"({elapsed:.1f}s) \"{text}\"")
            self.type_text(text)
        else:
            self._status("---", f"No speech detected ({duration:.1f}s)")

        self._status("RDY", "Standing by...")

    # ──────────────────────────────────────────────────────────
    # ALWAYS-ON VAD MODE (Right Ctrl toggle)
    # ──────────────────────────────────────────────────────────

    def vad_loop(self):
        """Continuously listen, detect speech via VAD, transcribe, type."""
        self.open_stream()
        self._status("AON", "Always-on ACTIVE — listening... (tap Right Ctrl to stop)")

        frames = []
        speaking = False
        silence_count = 0
        silence_chunks_needed = int(SILENCE_DURATION * SAMPLE_RATE / CHUNK_SIZE)
        pre_buffer_size = int(PRE_SPEECH_BUFFER * SAMPLE_RATE / CHUNK_SIZE)
        pre_buffer = deque(maxlen=max(pre_buffer_size, 1))

        while not self.vad_stop_event.is_set() and not self.shutdown_event.is_set():
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
            except Exception:
                break

            rms = self.get_rms(data)

            if not speaking:
                pre_buffer.append(data)
                if rms > SILENCE_THRESHOLD:
                    speaking = True
                    silence_count = 0
                    frames = list(pre_buffer) + [data]
                    self._status("AON", "Speech detected...")
            else:
                frames.append(data)
                if rms < SILENCE_THRESHOLD:
                    silence_count += 1
                    if silence_count >= silence_chunks_needed:
                        # End of speech segment
                        speaking = False
                        duration = len(frames) * CHUNK_DURATION_MS / 1000
                        self._status("STT", f"Transcribing {duration:.1f}s...")

                        t0 = time.time()
                        text = self.transcribe(frames)
                        elapsed = time.time() - t0

                        if text:
                            self._status("OUT", f"({elapsed:.1f}s) \"{text}\"")
                            self.type_text(text)
                        else:
                            self._status("---", f"(filtered noise, {duration:.1f}s)")

                        frames = []
                        pre_buffer.clear()
                        self._status("AON", "Listening...")
                else:
                    silence_count = 0

        self.close_stream()
        self._status("OFF", "Always-on mode OFF")
        self._status("RDY", "Standing by...")

    # ──────────────────────────────────────────────────────────
    # WAKE WORD MODE (Right Shift toggle)
    # ──────────────────────────────────────────────────────────

    def init_porcupine(self):
        """Initialize Porcupine wake word engine, fall back to Whisper-based detection."""
        if not PORCUPINE_AVAILABLE:
            self._status("WKE", "pvporcupine not installed — using Whisper-based wake word detection")
            self.wake_engine = "whisper"
            return

        if not PORCUPINE_ACCESS_KEY:
            self._status("WKE", "VD_PORCUPINE_KEY not set — using Whisper-based wake word detection")
            self.wake_engine = "whisper"
            return

        keyword_path = os.path.expanduser(PORCUPINE_KEYWORD_PATH)
        if not os.path.exists(keyword_path):
            self._status("WKE", "Keyword file not found — using Whisper-based wake word detection")
            self.wake_engine = "whisper"
            return

        try:
            self.porcupine = pvporcupine.create(
                access_key=PORCUPINE_ACCESS_KEY,
                keyword_paths=[keyword_path],
                sensitivities=[PORCUPINE_SENSITIVITY],
            )
            self.wake_engine = "porcupine"
            self._status("WKE", "Porcupine initialized — wake word engine ready")
        except Exception as e:
            self._status("WKE", "Porcupine init failed: " + str(e) + " — using Whisper fallback")
            self.wake_engine = "whisper"

    @staticmethod
    def play_beep():
        """Play a short beep to indicate wake word detection."""
        try:
            subprocess.Popen(
                ["play", "-n", "-q", "synth", str(WAKE_BEEP_DURATION), "sine", str(WAKE_BEEP_FREQ)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    @staticmethod
    def strip_stop_word(text):
        """Check for and remove trailing stop word ('thanks'/'thank you').
        Returns (cleaned_text, stop_word_found)."""
        match = STOP_WORD_PATTERN.search(text)
        if match:
            cleaned = text[:match.start()].rstrip(' ,.')
            return cleaned, True
        return text, False

    def wake_word_loop(self):
        """Listen for wake word, capture dictation, detect stop word, type result."""
        self.open_stream()
        engine_label = self.wake_engine.capitalize()
        self._status("WKE", engine_label + " wake word listening — say 'Master Control' or 'Right Okay'...")

        while not self.wake_stop_event.is_set() and not self.shutdown_event.is_set():
            # Phase 1: Listen for wake word
            detected = self._listen_for_wake_word()
            if not detected:
                break

            # Wake word detected
            self.play_beep()
            self._status("WKE", "'Master Control' detected — listening for dictation...")

            # Phase 2: Capture dictation until silence
            frames = self._capture_dictation()
            if not frames:
                self._status("WKE", "No speech captured, returning to wake word listening...")
                self._status("WKE", "Listening for 'Master Control'...")
                continue

            # Phase 3: Transcribe
            duration = len(frames) * CHUNK_DURATION_MS / 1000
            self._status("STT", "Transcribing " + str(round(duration, 1)) + "s of dictation...")
            t0 = time.time()
            text = self.transcribe(frames)
            elapsed = time.time() - t0

            if not text:
                self._status("---", "No speech detected in dictation (" + str(round(duration, 1)) + "s)")
                self._status("WKE", "Listening for 'Master Control'...")
                continue

            # Phase 4: Stop word check and output
            cleaned, has_stop = self.strip_stop_word(text)

            if cleaned:
                suffix = " [auto-submit]" if has_stop else ""
                self._status("OUT", "(" + str(round(elapsed, 1)) + "s) \"" + cleaned + "\"" + suffix)
                self.type_text(cleaned)
                # Submit: Enter to send in Claude Code
                # Delay after paste so the input box processes clipboard content first
                time.sleep(PASTE_DELAY)
                result = subprocess.run(
                    ["xdotool", "key", "Return"],
                    check=False,
                )
                if result.returncode != 0:
                    self._status("ERR", "xdotool Enter failed (returncode " + str(result.returncode) + ")")
            else:
                self._status("---", "Only stop word detected, nothing to type")

            self._status("WKE", "Listening for 'Master Control'...")

        self.close_stream()
        self._status("OFF", "Wake word mode OFF")
        self._status("RDY", "Standing by...")

    def _listen_for_wake_word(self):
        """Listen until wake word detected. Returns True if detected, False if stopped."""
        if self.wake_engine == "porcupine":
            return self._listen_porcupine()
        else:
            return self._listen_whisper_wake()

    def _listen_porcupine(self):
        """Use Porcupine to detect 'Master Control'. Handles 480→512 frame accumulation."""
        accumulator = bytearray()
        frame_byte_count = self.porcupine.frame_length * 2  # 512 * 2 = 1024 bytes

        while not self.wake_stop_event.is_set() and not self.shutdown_event.is_set():
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
            except Exception:
                return False

            accumulator.extend(data)

            while len(accumulator) >= frame_byte_count:
                frame_bytes = bytes(accumulator[:frame_byte_count])
                del accumulator[:frame_byte_count]

                pcm = struct.unpack_from(str(self.porcupine.frame_length) + 'h', frame_bytes)
                keyword_index = self.porcupine.process(pcm)
                if keyword_index >= 0:
                    return True

        return False

    def _listen_whisper_wake(self):
        """Fallback: sliding window transcription to detect 'Master Control'.
        Bypasses RMS-based VAD entirely — sends audio directly to Whisper every
        stride_seconds, letting Whisper's built-in Silero VAD handle speech detection."""
        # Sliding window: 3s window, transcribe every 2s
        window_seconds = 3.0
        stride_seconds = 2.0
        window_chunks = int(window_seconds * SAMPLE_RATE / CHUNK_SIZE)
        stride_chunks = int(stride_seconds * SAMPLE_RATE / CHUNK_SIZE)

        buffer = deque(maxlen=window_chunks)
        chunk_count = 0
        cycle_count = 0

        while not self.wake_stop_event.is_set() and not self.shutdown_event.is_set():
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
            except Exception as e:
                self._status("DBG", "Wake stream error: " + str(e))
                return False

            buffer.append(data)
            chunk_count += 1

            # Every stride_seconds, transcribe the window
            if chunk_count >= stride_chunks and len(buffer) >= stride_chunks:
                chunk_count = 0
                cycle_count += 1
                frames = list(buffer)

                try:
                    text = self.transcribe(frames)
                except Exception as e:
                    self._status("ERR", "Wake transcription failed: " + str(e))
                    return False

                if text:
                    self._status("DBG", f"Wake heard: \"{text}\"")
                    if WAKE_PHRASE_PATTERN.search(text):
                        return True
                    if STOP_CMD_PATTERN.search(text):
                        self._status("CMD", "\"Claude stop\" — sending Escape")
                        result = subprocess.run(
                            ["xdotool", "key", "Escape"],
                            check=False,
                        )
                        if result.returncode != 0:
                            self._status("ERR", "xdotool Escape failed")
                        buffer.clear()

        return False

    def _capture_dictation(self):
        """Capture dictation audio after wake word.
        Primary terminator: user says 'thanks' (detected in periodic tail check).
        Secondary: prolonged silence (no Whisper output for WAKE_SILENCE_DURATION).
        Filler words (uhh, hang on) reset the silence timer."""
        all_frames = []
        max_chunks = int(WAKE_MAX_DURATION * SAMPLE_RATE / CHUNK_SIZE)

        # Check trailing audio every 2s for stop word + silence detection
        check_interval_chunks = int(2.0 * SAMPLE_RATE / CHUNK_SIZE)
        silence_window_chunks = int(WAKE_SILENCE_DURATION * SAMPLE_RATE / CHUNK_SIZE)
        chunk_count = 0
        speech_ever_detected = False
        silence_streak_chunks = 0
        stop_word_found = False

        self._status("WKE", "Capturing dictation... (say 'thanks' when done)")

        while not self.wake_stop_event.is_set() and not self.shutdown_event.is_set():
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
            except Exception:
                break

            all_frames.append(data)
            chunk_count += 1

            if len(all_frames) >= max_chunks:
                self._status("WKE", "Max dictation duration reached (" +
                             str(round(WAKE_MAX_DURATION, 0)) + "s)")
                break

            # Periodic tail check
            if chunk_count >= check_interval_chunks:
                chunk_count = 0

                tail_count = min(silence_window_chunks, len(all_frames))
                tail_frames = all_frames[-tail_count:]
                tail_text = self.transcribe(tail_frames)

                if tail_text:
                    speech_ever_detected = True
                    silence_streak_chunks = 0

                    # Check for stop word in trailing audio — primary terminator
                    if STOP_WORD_PATTERN.search(tail_text):
                        self._status("WKE", "Stop word detected, ending dictation")
                        stop_word_found = True
                        break

                    # Filler words = user is thinking, keep listening
                    if FILLER_PATTERN.match(tail_text):
                        self._status("WKE", "Thinking... (\"" + tail_text.strip() + "\")")
                else:
                    silence_streak_chunks += check_interval_chunks

                # Initial timeout: no speech at all
                if not speech_ever_detected:
                    total_duration = len(all_frames) * CHUNK_DURATION_MS / 1000
                    if total_duration >= WAKE_INITIAL_TIMEOUT:
                        self._status("WKE", "No speech after wake word (" +
                                     str(round(WAKE_INITIAL_TIMEOUT, 0)) + "s timeout)")
                        return []

                # Silence fallback: no Whisper output for sustained period
                if speech_ever_detected and silence_streak_chunks >= silence_window_chunks:
                    self._status("WKE", "Silence detected, ending dictation")
                    break

        return all_frames

    # ──────────────────────────────────────────────────────────
    # KEYBOARD HOOKS
    # ──────────────────────────────────────────────────────────

    def on_press(self, key):
        if self.shutdown_event.is_set():
            return False

        if key == PTT_KEY and not self.always_on and not self.wake_mode:
            with self.lock:
                if not self.ptt_active:
                    self.ptt_active = True
                    threading.Thread(target=self.record_ptt, daemon=True).start()

    def on_release(self, key):
        if self.shutdown_event.is_set():
            return False

        if key == PTT_KEY:
            with self.lock:
                self.ptt_active = False

        elif key == TOGGLE_KEY:
            with self.lock:
                if self.always_on:
                    # Turn off
                    self.always_on = False
                    self.vad_stop_event.set()

        elif key == keyboard.Key.shift_r:
            now = time.time()
            elapsed = now - self.last_rshift_time
            self.last_rshift_time = now

            if elapsed <= self.double_tap_window:
                # Double-tap detected — toggle wake word mode
                with self.lock:
                    if self.wake_mode:
                        # Disable wake word mode
                        self.wake_mode = False
                        self.wake_stop_event.set()
                        self._status("WKE", "Wake word mode DISABLED (double-tap Right Shift)")
                    else:
                        # Re-enable wake word mode
                        self.wake_mode = True
                        self.wake_stop_event.clear()
                        self.wake_thread = threading.Thread(target=self.wake_word_loop, daemon=True)
                        self.wake_thread.start()
                        self._status("WKE", "Wake word mode ENABLED (double-tap Right Shift)")

    # ──────────────────────────────────────────────────────────
    # STATUS OUTPUT
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def _status(tag, msg):
        ts = time.strftime("%H:%M:%S")
        print(f"  [{ts}] [{tag}] {msg}")

    # ──────────────────────────────────────────────────────────
    # CALIBRATION
    # ──────────────────────────────────────────────────────────

    def calibrate(self):
        """Sample ambient noise to auto-set silence threshold."""
        print("  Calibrating ambient noise (2 seconds — stay quiet)...")
        self.open_stream()

        rms_values = []
        chunks_needed = int(2.0 * SAMPLE_RATE / CHUNK_SIZE)
        for _ in range(chunks_needed):
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                rms_values.append(self.get_rms(data))
            except Exception:
                break

        self.close_stream()

        if rms_values:
            global SILENCE_THRESHOLD
            # Use the 25th percentile to get the quietest ambient readings
            # This rejects speech/noise spikes during calibration
            sorted_rms = sorted(rms_values)
            quiet_rms = float(sorted_rms[len(sorted_rms) // 4])
            # Set threshold at 2.5x the quiet ambient floor
            new_threshold = int(quiet_rms * 2.5)
            # Clamp: minimum 150 (near-silence), maximum 400 (never require shouting)
            new_threshold = max(150, min(new_threshold, 400))
            SILENCE_THRESHOLD = new_threshold
            print("  Ambient RMS (quiet): " + str(round(quiet_rms)) +
                  " → Silence threshold: " + str(SILENCE_THRESHOLD))
        else:
            print(f"  Calibration failed, using default threshold: {SILENCE_THRESHOLD}")

    # ──────────────────────────────────────────────────────────
    # MAIN
    # ──────────────────────────────────────────────────────────

    def run(self):
        print()
        print("  ╔══════════════════════════════════════════════╗")
        print("  ║        VOICE DAEMON — Master Control         ║")
        print("  ╚══════════════════════════════════════════════╝")
        print()

        self.load_model()
        self.init_audio()
        self.calibrate()
        self.init_porcupine()

        print()
        print("  ┌───────────────────────────────────────────────────────┐")
        print("  │  Say 'Master Control' → Dictate → 'Thanks' to submit │")
        print("  │  Hold Right Alt    → Push-to-talk (alternative)      │")
        print("  │  Double-tap RShift → Toggle wake word on/off         │")
        print("  │  Ctrl+C            → Exit                            │")
        print("  └───────────────────────────────────────────────────────┘")
        print()

        # Auto-start wake word mode
        self.wake_mode = True
        self.wake_stop_event.clear()
        self.wake_thread = threading.Thread(target=self.wake_word_loop, daemon=True)
        self.wake_thread.start()
        print()

        # Handle SIGINT/SIGTERM
        def shutdown(signum, frame):
            print("\n  Shutting down...")
            self.shutdown_event.set()
            self.vad_stop_event.set()
            self.wake_stop_event.set()
            self.ptt_active = False
            self.wake_mode = False

        signal.signal(signal.SIGINT, shutdown)
        signal.signal(signal.SIGTERM, shutdown)

        # Start keyboard listener
        listener = keyboard.Listener(
            on_press=self.on_press,
            on_release=self.on_release,
        )
        listener.start()

        # Wait for shutdown
        while not self.shutdown_event.is_set():
            time.sleep(0.1)

        # Cleanup
        listener.stop()
        self.close_stream()
        if self.porcupine:
            self.porcupine.delete()
        if self.audio:
            self.audio.terminate()

        print("  Voice Daemon terminated. END OF LINE.")
        print()


# ══════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    daemon = VoiceDaemon()
    daemon.run()
