"""
Hana's entry point. Run with: python -m backend
Full pipeline: ears → brain → mouth → memory
"""

import logging
import sys
from pathlib import Path
import re

from backend.core import config
from backend.core.brain import chat
from backend.voice.ears import listen
from backend.voice.mouth import speak

# ---- Logging ----
LOG_DIR = Path(__file__).resolve().parent.parent / config.get_path("logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s — %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "backend.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("hana")


def main():
    name = config.get_name()
    print(f"\n{name} is ready!")
    print("Speak into your microphone. Press Ctrl+C to leave.\n")

    try:
        while True:
            print(f"{name} is listening...")
            try:
                user_text = listen()
            except Exception as e:
                logger.error(f"Ears error: {e}")
                continue

            if not user_text.strip():
                continue

            exit_commands = {"exit", "quit", "bye", "goodbye", "stop"}
            normalized_text = user_text.lower().strip()
            normalized_text = normalized_text.strip(".,!? ")

            if normalized_text in exit_commands:
                print(f"{name}: [sad] Bye-bye for now~")

                try:
                    speak("Bye-bye for now~")
                except Exception as e:
                    logger.error(f"Mouth error during exit: {e}")

                break

            logger.info(f"User: {user_text}")
            print(f"You: {user_text}")
            print(f"{name} is thinking...")

            clean_text, emotion = chat(user_text)

            print(f"{name}: [{emotion}] {clean_text}\n")
            logger.info(f"{name}: [{emotion}] {clean_text}")

            try:
                speak(clean_text)
            except Exception as e:
                logger.error(f"Mouth error: {e}")

    except KeyboardInterrupt:
        print(f"\n{name}: [sad] Bye-bye for now~")
        try:
            speak("Bye-bye for now~")
        except Exception:
            pass


if __name__ == "__main__":
    main()