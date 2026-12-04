"""
Hana's entry point. Run with: python -m backend
Pipeline: ears → brain → mouth
"""

import logging
import sys
from pathlib import Path

from backend.core import config
from backend.core.brain import chat
from backend.voice.ears import listen
from backend.voice.mouth import speak

# ---- Logging ----
LOG_DIR = Path(__file__).resolve().parent.parent / config.get_logs_path()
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

            if user_text.lower().strip() in ("exit", "quit", "bye", "goodbye"):
                print(f"{name}: Bye-bye for now~")
                speak("Bye-bye for now")
                break

            logger.info(f"User: {user_text}")
            print(f"You: {user_text}")
            print(f"{name} is thinking...")

            reply = chat(user_text)

            print(f"{name}: {reply}\n")
            logger.info(f"{name}: {reply}")

            try:
                speak(reply)
            except Exception as e:
                logger.error(f"Mouth error: {e}")

    except KeyboardInterrupt:
        print(f"\n{name}: Bye-bye for now")
        try:
            speak("Bye-bye for now")
        except Exception:
            pass


if __name__ == "__main__":
    main()