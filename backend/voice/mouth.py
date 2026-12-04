"""
Hana's mouth — Kokoro TTS (offline, free forever).
Clean text preprocessing — no stutters, no letter sounds.
"""

import re
import numpy as np
import sounddevice as sd
from kokoro import KPipeline

# ---- Config ----
VOICE = "af_heart"          # try af_bella, af_nicole, af_sky
SAMPLE_RATE = 24000
USE_EMOTIONIZE = True

_pipeline = None


def _load_pipeline():
    global _pipeline
    if _pipeline is None:
        print("Loading Kokoro TTS...")
        _pipeline = KPipeline(lang_code="a")


# ============================================================
# TEXT PREPROCESSING
# ============================================================

SOUND_REPLACEMENTS = {
    "tch": "",
    "pfft": "heh",
    "hmph": "hmph",
    "hmm": "hmm",
    "ugh": "ugh",
    "eh": "eh",
    "hah": "hah",
    "grr": "grr",
    "tsk": "tsk",
    "y-you": "y-you",
}

EMPHASIS_WORDS = [
    "idiot", "dummy", "moron", "dork", "clueless",
    "ridiculous", "hopeless", "annoying", "whatever", "seriously"]



def preprocess_text(text: str) -> str:
    """Clean text so Kokoro pronounces it naturally."""
    if not text:
        return text

    for sound, replacement in SOUND_REPLACEMENTS.items():
        text = re.sub(rf"\b{sound}\b", replacement, text, flags=re.IGNORECASE)

    text = re.sub(r"\b[A-Za-z]-(?=[A-Za-z])", "", text)
    text = text.replace("...", ". . .")

    for word in EMPHASIS_WORDS:
        text = re.sub(rf"\b{word}\b", word.upper(), text, flags=re.IGNORECASE)

    text = re.sub(r"\s+", " ", text).strip()
    return text


# ============================================================
# SPEAK
# ============================================================

def speak(text: str) -> None:
    """Synthesize and play text with Kokoro."""
    if not text.strip():
        return

    if USE_EMOTIONIZE:
        text = preprocess_text(text)

    if not text.strip():
        return

    _load_pipeline()

    audio_chunks = []
    for _, _, audio in _pipeline(text, voice=VOICE):
        if audio is not None:
            audio_chunks.append(audio)

    if not audio_chunks:
        return

    full_audio = np.concatenate(audio_chunks)
    sd.play(full_audio, samplerate=SAMPLE_RATE)
    sd.wait()