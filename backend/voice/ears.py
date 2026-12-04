"""
Hana's ears — records audio until silence, then transcribes with faster-whisper.
Includes hallucination filtering.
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

# Common Whisper hallucinations on silence or noise
HALLUCINATIONS = {
    "no", "replay", "thank you", "thanks", "bye", "you",
    "thank you.", "thanks.", "bye.", "you.", "no.",
    "please subscribe", "subscribe", "like and subscribe",
    "thank you for watching", "see you next time",
    "hello", "hi", "okay", "ok",
    "no no", "replay replay",
}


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
    max_duration: float = 12.0,
    silence_threshold: float = 0.02,   # raised from 0.008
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
    """Run faster-whisper on the audio array. Filter hallucinations."""
    _load_model()
    segments, _ = _whisper_model.transcribe(
        audio,
        language="en",
        vad_filter=True,
        vad_parameters=dict(threshold=0.3),
        beam_size=5,
    )
    text = " ".join(seg.text.strip() for seg in segments).strip()

    # Filter 1 — exact hallucination match
    if text.lower() in HALLUCINATIONS:
        return ""

    # Filter 2 — single word (probably noise)
    if len(text.split()) < 2:
        return ""

    return text


def listen() -> str:
    """Record until silence, then transcribe. Return text."""
    audio = record_until_silence()

    # Filter 3 — audio too short (less than 0.5 seconds)
    if len(audio) < SAMPLE_RATE * 0.5:
        return ""

    return transcribe(audio)