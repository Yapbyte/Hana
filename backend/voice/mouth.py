"""
Hana's mouth — speaks text with Piper TTS.
"""

import re
import numpy as np
import sounddevice as sd
from piper import PiperVoice
from backend.core import config

_voice_config = config.get_voice_config()
VOICE_PATH = config.CONFIG_PATH.parent / _voice_config["tts_voice"]

_voice = None


def _load_voice():
    global _voice
    if _voice is None:
        _voice = PiperVoice.load(str(VOICE_PATH))



def speak(text: str) -> None:
    text = text.strip()

    # Remove only a recognized emotion tag at the beginning.
    text = re.sub(
        r"^\[(happy|shy|sad|excited|pouty|sleepy|neutral)\]\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    # Remove outer brackets if the entire response is wrapped in them.
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1].strip()

    if not text:
        return

    _load_voice()

    audio_chunks = []
    sample_rate = None

    for chunk in _voice.synthesize(text):
        if hasattr(chunk, "audio_int16_bytes"):
            audio_chunks.append(chunk.audio_int16_bytes)
            if sample_rate is None:
                sample_rate = chunk.sample_rate
        else:
            audio_chunks.append(chunk)

    if not audio_chunks:
        return

    all_bytes = b"".join(audio_chunks)
    audio_array = np.frombuffer(all_bytes, dtype=np.int16)

    if sample_rate is None:
        sample_rate = _voice.config.sample_rate

    sd.play(audio_array, samplerate=sample_rate)
    sd.wait()