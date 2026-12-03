"""
Hana's ears — records audio until silence, then transcribes with faster-whisper.
No wake word — mic is always listening when listen() is called.
"""

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
from backend.core import config

_voice_config = config.get_voice_config()

SAMPLE_RATE = _voice_config["sample_rate"]
WHISPER_MODEL = _voice_config["stt_model"]
WHISPER_DEVICE = _voice_config["stt_device"]
WHISPER_COMPUTE = _voice_config["stt_compute_type"]

_whisper_model = None


def _load_model():
    global _whisper_model
    if _whisper_model is None:
        print("Loading Whisper model (first time may take a few seconds)...")
        _whisper_model = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE,
        )


def record_until_silence(
    silence_duration: float = 0.8,
    max_duration: float = 10.0,
    silence_threshold: float = 0.01,
) -> np.ndarray:
    """Record audio until silence is detected."""
    chunk_size = 1024
    chunk_duration = chunk_size / SAMPLE_RATE
    max_chunks = int(max_duration / chunk_duration)
    silence_chunks_needed = int(silence_duration / chunk_duration)

    collected = []
    silent_chunks = 0

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        blocksize=chunk_size,
        channels=1,
        dtype="float32",
    ) as stream:
        for _ in range(max_chunks):
            data, _ = stream.read(chunk_size)
            chunk = data.flatten()
            collected.append(chunk)

            rms = float(np.sqrt(np.mean(chunk ** 2)))
            if rms < silence_threshold:
                silent_chunks += 1
                if silent_chunks >= silence_chunks_needed:
                    break
            else:
                silent_chunks = 0

    return np.concatenate(collected)


def transcribe(audio: np.ndarray) -> str:
    """Run faster-whisper on the audio array."""
    _load_model()
    segments, _ = _whisper_model.transcribe(
        audio,
        language="en",
        vad_filter=True,
    )
    text = " ".join(seg.text.strip() for seg in segments)
    return text.strip()


def listen() -> str:
    """Record until silence, then transcribe. Return text."""
    audio = record_until_silence()
    if len(audio) == 0:
        return ""
    return transcribe(audio)